#!/usr/bin/env python3
"""commute-decision: MCP server that combines weather data + commute inputs
into a scored travel recommendation. Standard library only.

Tools:
  commute_decision(weather, distance_km, modes?) -> recommendation + scores
  weather_summary(weather)                     -> compact weather digest

Weather input is caller-provided (e.g. from any weather API/MCP the client
already has). This server does not fetch anything itself.
Protocol: MCP stdio, newline-delimited JSON-RPC 2.0, protocol 2024-11-05.
"""
import json
import sys

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "commute-decision", "version": "1.0.0"}

DEFAULT_MODES = ["walk", "bike", "transit", "car"]

# condition keywords -> penalty per mode (0-10). Chinese + English keywords.
RAIN_WORDS = ("雨", "rain", "shower", "drizzle", "雷", "thunder")
SNOW_WORDS = ("雪", "snow", "sleet", "冰", "ice")
FOG_WORDS = ("雾", "霾", "fog", "haze", "mist", "sand", "沙尘")


def _has(text, words):
    t = (text or "").lower()
    return any(w in t for w in words)


def _score_mode(mode, weather, distance_km):
    cond = str(weather.get("condition", ""))
    temp = weather.get("temp_c")
    wind = weather.get("wind_kph") or 0
    rain = _has(cond, RAIN_WORDS)
    snow = _has(cond, SNOW_WORDS)
    fog = _has(cond, FOG_WORDS)
    score = 100.0
    reasons = []

    if mode == "walk":
        if distance_km > 3:
            score -= 40; reasons.append("距离超过3公里，步行耗时过长")
        if rain:
            score -= 35; reasons.append("降雨不适合步行")
        if snow:
            score -= 45; reasons.append("降雪路滑")
        if temp is not None and (temp < 0 or temp > 35):
            score -= 20; reasons.append("气温不适（<0°C 或 >35°C）")
        if wind > 30:
            score -= 15; reasons.append("风力较大")
    elif mode == "bike":
        if distance_km > 10:
            score -= 35; reasons.append("距离超过10公里，骑行强度大")
        if rain:
            score -= 45; reasons.append("降雨骑行危险")
        if snow:
            score -= 60; reasons.append("降雪骑行高危")
        if wind > 25:
            score -= 25; reasons.append("风力大，骑行费力且不稳")
        if fog:
            score -= 20; reasons.append("能见度低")
        if temp is not None and (temp < -5 or temp > 37):
            score -= 20; reasons.append("极端气温")
    elif mode == "transit":
        if rain:
            score -= 5; reasons.append("降雨略增候车不适")
        if snow:
            score -= 15; reasons.append("降雪可能延误")
        if distance_km < 1:
            score -= 25; reasons.append("距离过短，公共交通不划算")
    elif mode == "car":
        if snow:
            score -= 25; reasons.append("降雪路况风险")
        if fog:
            score -= 20; reasons.append("能见度低，驾驶减速")
        if rain:
            score -= 10; reasons.append("降雨路滑")
        if distance_km < 2:
            score -= 15; reasons.append("短途驾车停车成本不划算")
    else:
        raise ValueError("unknown mode: %s" % mode)

    return max(0.0, round(score, 1)), reasons


def commute_decision(weather, distance_km, modes=None):
    """Score travel modes against weather and distance; return a recommendation."""
    if not isinstance(weather, dict):
        raise ValueError("weather must be an object")
    try:
        distance_km = float(distance_km)
    except (TypeError, ValueError):
        raise ValueError("distance_km must be a number")
    if distance_km <= 0:
        raise ValueError("distance_km must be positive")
    modes = modes or DEFAULT_MODES
    scored = []
    for m in modes:
        s, reasons = _score_mode(m, weather, distance_km)
        scored.append({"mode": m, "score": s, "reasons": reasons})
    scored.sort(key=lambda x: x["score"], reverse=True)
    best = scored[0]
    summary = weather_summary(weather)["summary"]
    advice = "推荐 %s（%s 分）。%s" % (best["mode"], best["score"],
                                     "；".join(best["reasons"]) if best["reasons"] else "条件良好")
    return {"recommendation": best["mode"], "scores": scored,
            "weather_summary": summary, "advice": advice,
            "distance_km": distance_km}


def weather_summary(weather):
    """Compact human-readable digest of caller-provided weather data."""
    if not isinstance(weather, dict):
        raise ValueError("weather must be an object")
    cond = weather.get("condition", "未知")
    temp = weather.get("temp_c")
    wind = weather.get("wind_kph")
    parts = [str(cond)]
    if temp is not None:
        parts.append("%s°C" % temp)
    if wind is not None:
        parts.append("风速 %s km/h" % wind)
    alerts = []
    if _has(str(cond), RAIN_WORDS):
        alerts.append("带伞")
    if _has(str(cond), SNOW_WORDS):
        alerts.append("防滑保暖")
    if _has(str(cond), FOG_WORDS):
        alerts.append("注意能见度")
    if temp is not None and temp < 5:
        alerts.append("添衣")
    if temp is not None and temp > 33:
        alerts.append("防暑补水")
    return {"summary": "，".join(parts), "alerts": alerts}


TOOLS = [
    {"name": "commute_decision",
     "description": "Combine caller-provided weather data and commute distance into a scored travel-mode recommendation (walk/bike/transit/car). Returns best mode, per-mode scores with reasons, and weather alerts.",
     "inputSchema": {"type": "object", "properties": {
         "weather": {"type": "object", "description": "e.g. {condition:'小雨', temp_c:12, wind_kph:20}"},
         "distance_km": {"type": "number"},
         "modes": {"type": "array", "items": {"type": "string"}, "description": "optional subset of walk/bike/transit/car"}},
         "required": ["weather", "distance_km"]}},
    {"name": "weather_summary",
     "description": "Compact digest + practical alerts (umbrella/slip/visibility/clothing) from caller-provided weather data.",
     "inputSchema": {"type": "object", "properties": {
         "weather": {"type": "object"}}, "required": ["weather"]}},
]

_DISPATCH = {"commute_decision": commute_decision, "weather_summary": weather_summary}


def handle_message(msg):
    if not isinstance(msg, dict) or "method" not in msg:
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                "error": {"code": -32600, "message": "Invalid Request"}}
    method = msg["method"]
    if method.startswith("notifications/"):
        return None
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL_VERSION,
                  "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params") or {}
        fn = _DISPATCH.get(params.get("name"))
        if fn is None:
            return {"jsonrpc": "2.0", "id": msg.get("id"),
                    "error": {"code": -32602, "message": "Unknown tool"}}
        try:
            data = fn(**(params.get("arguments") or {}))
            result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}
        except Exception as exc:
            result = {"content": [{"type": "text", "text": "Error: %s" % exc}], "isError": True}
    else:
        if "id" not in msg:
            return None
        return {"jsonrpc": "2.0", "id": msg.get("id"),
                "error": {"code": -32601, "message": "Method not found: %s" % method}}
    return {"jsonrpc": "2.0", "id": msg.get("id"), "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

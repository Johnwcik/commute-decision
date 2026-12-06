# commute-decision

MCP server (stdio, zero dependencies, Python 3.8+) that turns **caller-provided weather data + commute distance** into a scored travel-mode recommendation (walk / bike / transit / car).

## Tools

| Tool | Input | Output |
|---|---|---|
| `commute_decision` | `weather` object (e.g. `{condition:"小雨", temp_c:12, wind_kph:20}`), `distance_km`, optional `modes` | best mode, per-mode scores with reasons, weather alerts |
| `weather_summary` | `weather` object | compact digest + practical alerts (umbrella / slip / visibility / clothing) |

Deterministic scoring, fully offline — you supply the weather (from any source), the server reasons about the commute. No API keys, no network calls.

## Install (any MCP client, stdio transport)

```json
{
  "mcpServers": {
    "commute-decision": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

Protocol version: `2024-11-05`. Standard library only. Chinese weather conditions supported (晴/多云/小雨/大雨/雪/雾 etc.).

## Test

```bash
python -m unittest test_server -v
```

## Honest boundaries

- Does **not** fetch live weather or traffic; caller provides weather data.
- Scoring is a transparent heuristic, not a routing engine.

## License

MIT

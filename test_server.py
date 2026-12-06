# -*- coding: utf-8 -*-
"""Tests for commute-decision. Run: python -m unittest test_server -v"""
import json
import unittest

import server


class TestDecision(unittest.TestCase):
    def test_rain_prefers_transit_or_car(self):
        r = server.commute_decision({"condition": u"小雨", "temp_c": 12, "wind_kph": 15}, 6)
        self.assertIn(r["recommendation"], ("transit", "car"))
        bike = [s for s in r["scores"] if s["mode"] == "bike"][0]
        self.assertLess(bike["score"], 60)

    def test_sunny_short_distance_walk(self):
        r = server.commute_decision({"condition": u"晴", "temp_c": 22, "wind_kph": 8}, 1.2)
        self.assertEqual(r["recommendation"], "walk")

    def test_snow_bike_heavily_penalized(self):
        r = server.commute_decision({"condition": u"大雪", "temp_c": -3, "wind_kph": 10}, 5)
        bike = [s for s in r["scores"] if s["mode"] == "bike"][0]
        self.assertLessEqual(bike["score"], 40)

    def test_long_distance_walk_penalized(self):
        r = server.commute_decision({"condition": u"晴", "temp_c": 20}, 8)
        walk = [s for s in r["scores"] if s["mode"] == "walk"][0]
        self.assertLess(walk["score"], 70)

    def test_custom_modes(self):
        r = server.commute_decision({"condition": u"晴"}, 3, modes=["car", "transit"])
        self.assertEqual(len(r["scores"]), 2)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            server.commute_decision({"condition": u"晴"}, -1)
        with self.assertRaises(ValueError):
            server.commute_decision("not-a-dict", 3)
        with self.assertRaises(ValueError):
            server.commute_decision({"condition": u"晴"}, 3, modes=["fly"])

    def test_alerts(self):
        r = server.weather_summary({"condition": u"小雨", "temp_c": 3})
        self.assertIn(u"带伞", r["alerts"])
        self.assertIn(u"添衣", r["alerts"])


class TestProtocol(unittest.TestCase):
    def test_initialize_and_list(self):
        init = server.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["name"], "commute-decision")
        lst = server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(lst["result"]["tools"]), 2)

    def test_call_roundtrip(self):
        resp = server.handle_message({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                      "params": {"name": "commute_decision",
                                                 "arguments": {"weather": {"condition": u"晴", "temp_c": 22},
                                                               "distance_km": 1.5}}})
        data = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(data["recommendation"], "walk")

    def test_notification_and_errors(self):
        self.assertIsNone(server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        bad = server.handle_message({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                     "params": {"name": "nope", "arguments": {}}})
        self.assertEqual(bad["error"]["code"], -32602)


if __name__ == "__main__":
    unittest.main()

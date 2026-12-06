"""Checks on the generated data. Run: python -m unittest discover -s tests"""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load():
    text = (ROOT / "src" / "data" / "data.js").read_text()
    return json.loads(re.sub(r"^//.*\n|^window\.DATA = |;\s*$", "", text, flags=re.M))


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = load()

    def test_threshold_and_tau_are_consistent(self):
        # eq. 38: tau = 3.46e34 erg / 8e27 erg/s  ->  about 50 days
        self.assertEqual(self.d["meta"]["threshold_erg_s"], 8e27)
        self.assertAlmostEqual(self.d["meta"]["tau_days"], 49.8, delta=0.5)

    def test_planet_selection(self):
        planets = self.d["planets"]
        self.assertEqual(len(planets), self.d["summary"]["planets"])
        for p in planets:
            self.assertLess(p["dist_ly"], 500.1)
            self.assertTrue(0.25 <= p["s_earth"] <= 1.6, p["name"])
        self.assertEqual(planets, sorted(planets, key=lambda p: p["dist_ly"]))

    def test_every_planet_below_flare_threshold(self):
        for h in self.d["hosts"]:
            self.assertGreaterEqual(h["power_ratio"], 0)
        for p in self.d["planets"]:
            if p["flare_ratio"] is not None:
                self.assertLess(p["flare_ratio"], 1, p["name"])
                self.assertAlmostEqual(p["flare_ratio"], p["power_ratio"] * p["s_earth"], places=12)
        self.assertLess(self.d["summary"]["max_ratio"], 1)

    def test_scaled_threshold_matches_guenther_eq10(self):
        # 25.5 flares per day of 1e34 erg for a solar-luminosity star, as a power
        for h in self.d["hosts"]:
            if h["power_u"]:
                expect = h["power_u"] / (25.5e34 / 86400 * h["lum_sun"])
                self.assertAlmostEqual(h["power_ratio"], expect, places=12)

    def test_boost_is_inverse_of_ratio(self):
        for p in self.d["planets"]:
            if p["boost"]:
                self.assertAlmostEqual(p["boost"] * p["flare_ratio"], 1.0, places=6)

    def test_census_totals(self):
        c = self.d["census"]
        total = sum(sum(v.values()) for v in c["matrix"].values())
        self.assertEqual(total, c["classes"])
        self.assertEqual(sum(c["c14_by_status"].values()), c["classes"])

    def test_nuv_accounting(self):
        s, planets = self.d["summary"], self.d["planets"]
        with_ratio = [p for p in planets if p["nuv_ratio"] is not None]
        self.assertEqual(len(with_ratio), s["nuv_planets_detected"] + s["nuv_limits_below"] + s["nuv_limits_open"])
        self.assertEqual(len(planets), len(with_ratio) + s["nuv_planets_unassessed"])
        self.assertEqual(s["nuv_planets_detected"], s["nuv_planets_above"] + s["nuv_planets_below"])
        for p in with_ratio:
            self.assertIn(p["nuv_status"], ("detected", "upper-limit"))
            self.assertEqual(p["nuv_limit"], p["nuv_status"] == "upper-limit")
            self.assertLess(p["nuv_ratio_lo"], p["nuv_ratio"])
            self.assertLess(p["nuv_ratio"], p["nuv_ratio_hi"])

    def test_best_value_accounting(self):
        s, planets = self.d["summary"], self.d["planets"]
        self.assertEqual(len(planets), s["best_measured"] + s["best_limits"] + s["best_none"])
        for p in planets:
            if p["best_kind"] == "spectrum":
                self.assertEqual(p["best_ratio"], p["musc_ratio"])
                self.assertTrue(0 <= p["musc_observed"] <= 1)
            if p["best_kind"] is None:
                self.assertLess(p["nuv_analog_lo"], p["nuv_analog_hi"])
        self.assertLessEqual(s["best_above_observed"], s["best_above"])

    def test_distance_overrides_are_closer_than_archive(self):
        fixed = [p for p in self.d["planets"] if "dist_archive_ly" in p]
        self.assertEqual(len(fixed), self.d["summary"]["dist_corrected"])
        for p in fixed:
            self.assertLess(p["dist_ly"], p["dist_archive_ly"])

    def test_provenance_accounting(self):
        s, planets = self.d["summary"], self.d["planets"]
        self.assertEqual(s["n_transit"] + s["n_rv_only"], len(planets))
        for p in planets:
            self.assertIn(p["mass_kind"], ("measured", "minimum", "estimated"))
            self.assertIn(p["radius_kind"], ("measured", "estimated"))
            if not p["transit"]:
                self.assertEqual(p["radius_kind"], "estimated")      # no transit, no measured radius
            self.assertAlmostEqual(p["shore_metric"], p["s_earth"] * (p["r_earth"] / p["m_earth"]) ** 2, places=6)

    def test_injection_fractions(self):
        for host, curve in self.d["injection"].items():
            for k, v in curve.items():
                self.assertTrue(0 <= v <= 1, (host, k))


if __name__ == "__main__":
    unittest.main()

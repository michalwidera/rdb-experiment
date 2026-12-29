#!/usr/bin/env python3
"""Testy zmian wniesionych do aparatury K6c przez kampanie R735 (uruchamiane na nadzorcy).

Dowodem calosci sa zamrozone dane: ten analizator na surowych `runs.csv` K6c i R593 musi oddac
ich zapisane werdykty co do liczby. Reszta sprawdza trzy nowe reguly: nasycenie rodziny ze
zrodla, warunek sum artefaktow w dwoch stanach R1 i licznik r3 w wierszu REWRITE_APPLIED.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(HERE))

import analyze  # noqa: E402
import calibrate  # noqa: E402
import check_counters  # noqa: E402
import generate  # noqa: E402
import summarize_run  # noqa: E402

K6C = EXP / "results_20260730_K6c"
R593 = EXP / "results_20261103_R593_K6c"


def run_analysis(campaign, output, *extra):
    runs = sorted(str(path) for path in (campaign / "ablation").glob("study_*/runs.csv"))
    return subprocess.run([sys.executable, str(HERE / "analyze.py"), "--runs", *runs, "--rate-json",
                           str(campaign / "results" / "rate.json"), "--output", str(output), *extra],
                          capture_output=True, text=True, check=False)


class SaturationRule(unittest.TestCase):
    CELLS = {
        "W8_Q32": {"family": "W8", "mean_ns": 2_940_000.0, "slot_ns": 1_388_888.9},
        "W8_Q08": {"family": "W8", "mean_ns": 1_000_000.0, "slot_ns": 1_388_888.9},
        "W4_Q32": {"family": "W4", "mean_ns": 99_000_000.0, "slot_ns": 66_666_666.0},
    }

    def test_only_saturated_source_cells_drop_out(self):
        found = calibrate.saturated_source_cases(self.CELLS, {"W8"})
        self.assertEqual([(entry["case"], entry["family"]) for entry in found], [("W8_Q32", "W8")])
        self.assertIn("212%", found[0]["reason"])

    def test_mean_equal_to_slot_stays(self):
        cell = {"W8_Q32": {"family": "W8", "mean_ns": 1000.0, "slot_ns": 1000.0}}
        self.assertEqual(calibrate.saturated_source_cases(cell, {"W8"}), [])


class ChecksumControl(unittest.TestCase):
    @staticmethod
    def rows(**sums):
        return [{"case": "W2_Q01", "profile": profile, "artifacts_sha256": value}
                for profile, values in sums.items() for value in values]

    def test_equal_everywhere(self):
        rows = self.rows(OFF="a", STRUCT="a", STRUCT_R1="a", ALGSTRUCT="aa")
        self.assertEqual(analyze.checksum_control(rows, {}), ([], []))

    def test_split_between_r1_states_needs_confirmation_of_these_sums(self):
        rows = self.rows(OFF="a", STRUCT="a", STRUCT_R1="b", ALGSTRUCT="b")
        problems, splits = analyze.checksum_control(rows, {})
        self.assertEqual((len(problems), splits), (1, ["W2_Q01"]))
        stale = {"W2_Q01": {"R1_ON": "c", "R1_OFF": "a"}}
        self.assertEqual(len(analyze.checksum_control(rows, stale)[0]), 1)
        good = {"W2_Q01": {"R1_ON": "b", "R1_OFF": "a"}}
        self.assertEqual(analyze.checksum_control(rows, good), ([], ["W2_Q01"]))

    def test_difference_inside_one_state_is_never_excused(self):
        rows = self.rows(OFF="a", STRUCT="ab", STRUCT_R1="b", ALGSTRUCT="b")
        report = {"W2_Q01": {"R1_ON": "b", "R1_OFF": "a|b"}}
        self.assertEqual(len(analyze.checksum_control(rows, report)[0]), 1)


class RewriteCounter(unittest.TestCase):
    def test_r3_is_optional(self):
        for module in (check_counters, summarize_run):
            for line in ("REWRITE_APPLIED r1=4 r2=0", "REWRITE_APPLIED r1=4 r2=0 r3=2"):
                self.assertEqual(module.COUNTER_RE.search(line).groups(), ("4", "0"))
            self.assertIsNone(module.COUNTER_RE.search("REWRITE_APPLIED r1=4 r2=0 r3="))


class PlanTable(unittest.TestCase):
    def test_table_covers_the_whole_ladder(self):
        rows = generate.read_table(generate.TABLE)
        self.assertEqual(len(rows), 276)
        for scale in generate.LADDER:
            self.assertEqual(sum(int(row["scale"]) == scale for row in rows), 46)

    def test_derivation_refuses_a_change_outside_the_interval(self):
        plan = "DECLARE a INTEGER STREAM A, 1/15 FILE 'a.txt'\nSELECT A[0] STREAM x FROM A\n"
        with self.assertRaises(generate.DerivationError):
            generate.derive(plan, plan, plan.replace("A[0]", "A[1]"))
        self.assertEqual(generate.derive(plan, plan, plan.replace("1/15", "1/30")), plan.replace("1/15", "1/30"))


class FrozenCampaigns(unittest.TestCase):
    """Nowe klucze wolno dodac; kazdy klucz zapisanego werdyktu musi zostac bez zmian."""

    def compare(self, campaign, allowed, returncode, *extra):
        with tempfile.TemporaryDirectory() as root:
            completed = run_analysis(campaign, root, *extra)
            self.assertEqual(completed.returncode, returncode, completed.stdout + completed.stderr)
            new = json.loads((Path(root) / "analysis.json").read_text(encoding="utf-8"))
        old = json.loads((campaign / "results" / "analysis.json").read_text(encoding="utf-8"))
        self.assertEqual({key for key in old if old[key] != new.get(key)}, allowed)
        self.assertEqual(set(new) - set(old), {"r1_state_splits"})
        return new

    def test_k6c_verdict(self):
        new = self.compare(K6C, set(), 0, "--compile-runs", str(K6C / "results" / "compile_runs.csv"))
        self.assertEqual((new["counts"], new["r1_state_splits"]), ({"A": 0, "B": 12, "C": 1}, []))

    def test_r593_needs_the_obs_report(self):
        new = self.compare(R593, {"checksum_problems"}, 1)
        self.assertEqual((len(new["checksum_problems"]), len(new["r1_state_splits"])), (7, 7))


if __name__ == "__main__":
    unittest.main()

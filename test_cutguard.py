import json
import subprocess
import sys
import unittest
from pathlib import Path

from cutguard import audit, load_words

ROOT = Path(__file__).parent
EXAMPLE = ROOT / "examples/words.json"


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.words = load_words(json.loads(EXAMPLE.read_text()))

    def test_midword_boundary_pause_and_unverified(self):
        results = list(audit(self.words, [1.3, 1.6, 1.8, 8]))
        self.assertEqual([r["status"] for r in results],
                         ["inside_word", "near_word", "between_words", "unverified"])
        self.assertEqual(results[0]["words"][0]["word"], "crowd")

    def test_exact_start_is_uncertain(self):
        self.assertEqual(next(audit(self.words, [1.08], margin=0))["status"], "near_word")

    def test_long_transcript_gap_is_unverified(self):
        self.assertEqual(next(audit([(0, 1, "one"), (4, 5, "two")], [2]))["status"], "unverified")

    def test_overlapping_words(self):
        result = next(audit([(0, 2, "one"), (1, 3, "two")], [1.5]))
        self.assertEqual(len(result["words"]), 2)

    def test_flat_timestamps_and_bad_inputs(self):
        self.assertEqual(load_words({"words": [{"start": .1, "end": .8, "text": "гол"}]})[0][2], "гол")
        for value in [float("nan"), -1, float("inf")]:
            with self.assertRaises(ValueError):
                list(audit(self.words, [value]))
        with self.assertRaises(ValueError):
            load_words({"segments": [{"text": "no word timestamps"}]})

    def test_cli_and_exit_codes(self):
        for cuts, code in [(["1.80"], 0), (["1.30", "1.80"], 1), (["NaN"], 2)]:
            p = subprocess.run([sys.executable, str(ROOT / "cutguard.py"), str(EXAMPLE),
                                *cuts, "--json"], capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stderr)
            if code != 2:
                self.assertEqual(len(json.loads(p.stdout)), len(cuts))


if __name__ == "__main__":
    unittest.main()

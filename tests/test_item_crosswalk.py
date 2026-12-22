import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1] / ".claude/skills/verify-item-crosswalk"
HELPER = ROOT / "scripts/verify_crosswalk.py"
FIELDS = "brand,model,size,load_index,speed_rating,load_range,service_type,sidewall\n"
SIGNATURE = "Sample Tread,Trail Road,215/55R17,94,V,XL,Passenger,Black"


def run(master, inbound):
    return subprocess.run(
        [sys.executable, "-B", str(HELPER), str(master), str(inbound)],
        capture_output=True, encoding="utf-8", check=False,
    )


class CrosswalkTests(unittest.TestCase):
    def sample(self, master, inbound):
        with TemporaryDirectory() as folder:
            master_file = Path(folder) / "master.csv"
            inbound_file = Path(folder) / "inbound.csv"
            master_file.write_text("item_id," + FIELDS + master, encoding="utf-8")
            inbound_file.write_text("line_id," + FIELDS + inbound, encoding="utf-8")
            return run(master_file, inbound_file)

    def test_fictional_intake_preserves_id_and_reports_exceptions(self):
        check = run(ROOT / "examples/master.csv", ROOT / "examples/inbound.csv")
        self.assertEqual(check.returncode, 1, check.stderr)
        entries = json.loads(check.stdout)["lines"]
        self.assertEqual([entry["status"] for entry in entries],
                         ["MATCHED", "NO_EXACT_MATCH", "MISSING_SPEC"])
        self.assertEqual(entries[0]["item_id"], "0007")
        self.assertEqual(entries[1]["candidates"][0]["different_fields"], ["speed_rating"])
        self.assertIsNone(entries[1]["item_id"])
        self.assertEqual(entries[2]["missing_fields"], ["speed_rating"])

    def test_complete_duplicate_variants_stay_unresolved(self):
        check = self.sample(f"01,{SIGNATURE}\n02,{SIGNATURE}\n", f"A,{SIGNATURE}\n")
        row = json.loads(check.stdout)["lines"][0]
        self.assertEqual(check.returncode, 1, check.stderr)
        self.assertEqual(row["status"], "AMBIGUOUS")
        self.assertIsNone(row["item_id"])
        self.assertEqual([item["item_id"] for item in row["candidates"]], ["01", "02"])

    def test_close_size_spelling_keeps_punctuation(self):
        resized = SIGNATURE.replace("215/55R17", "21555R17")
        check = self.sample(f"01,{SIGNATURE}\n", f"A,{resized}\n")
        self.assertEqual(check.returncode, 1, check.stderr)
        row = json.loads(check.stdout)["lines"][0]
        self.assertEqual(row["status"], "NO_EXACT_MATCH")
        self.assertEqual(row["nearby_count"], 0)

    def test_invalid_master_or_duplicate_line_stops_the_report(self):
        incomplete = SIGNATURE.replace(",V,", ",unknown,")
        checks = (
            self.sample(f"01,{incomplete}\n", f"A,{SIGNATURE}\n"),
            self.sample(f"01,{SIGNATURE}\n", f"A,{SIGNATURE}\nA,{SIGNATURE}\n"),
        )
        for check in checks:
            self.assertEqual(check.returncode, 2)
            self.assertEqual(check.stdout, "")

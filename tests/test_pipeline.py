import json
import tempfile
import unittest
from pathlib import Path
from clinicalmesh.pipeline import connect, ingest, gold

class ClinicalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = connect(Path(self.tmp.name) / "clinical.db")
        self.lines = Path("data/events.jsonl").read_text().splitlines()
    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()
    def test_correction_and_hl7(self):
        result = ingest(self.db, self.lines, b"key")
        self.assertEqual(result, {"accepted":3,"duplicate":0,"quarantine":1,"stale":0,"patient":1})
        self.assertEqual(gold(self.db)[0]["mean"], 80.0)
        self.assertEqual(gold(self.db)[0]["patients"], 2)
    def test_replay_and_privacy(self):
        ingest(self.db, self.lines, b"key")
        self.assertEqual(ingest(self.db, self.lines, b"key")["duplicate"], 5)
        patient_keys = [r[0] for r in self.db.execute("SELECT patient_key FROM silver")]
        self.assertTrue(all(len(x) == 64 for x in patient_keys))
        self.assertNotIn("synthetic-001", json.dumps(gold(self.db)))
    def test_bad_json_and_older_version(self):
        ingest(self.db, self.lines, b"key")
        older = json.loads(self.lines[1])
        older["payload"]["valueQuantity"]["value"] = 99
        result = ingest(self.db, [json.dumps(older), "invalid"], b"key")
        self.assertEqual(result["stale"], 1)
        self.assertEqual(result["quarantine"], 1)
        self.assertEqual(gold(self.db)[0]["mean"], 80.0)

if __name__ == "__main__":
    unittest.main()

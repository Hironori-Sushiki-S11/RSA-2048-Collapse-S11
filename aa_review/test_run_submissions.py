import copy
import json
import tempfile
import unittest
from pathlib import Path

from run_submissions import run


PACKET = {
    "reviewer": "Review-A", "repository": "example/repo", "commit_sha": "fixed123",
    "evidence": [{
        "id": "E1", "source": "formal.md", "status": "READ",
        "location": "section 7", "type": "FORMAL",
        "statement": "A finite collision state has a separating prime.",
        "establishes": "existence of a separating prime",
        "does_not_establish": "efficient prime discovery"
    }],
    "claims": [{
        "id": "C1", "state": "SUPPORTED",
        "proposition": "Separating prime existence for finite collisions",
        "conditions": "finite set of distinct integers",
        "layer": "formal proof", "evidence_ids": ["E1"]
    }]
}


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.indir = self.root / "submissions"
        self.indir.mkdir()
        self.output = self.root / "result.json"

    def add(self, name, p):
        (self.indir / name).write_text(json.dumps(p), encoding="utf-8")

    def test_wait_no_submissions(self):
        code, report = run(self.indir, self.output)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "WAITING_FOR_INDEPENDENT_PACKETS")
        self.assertTrue(self.output.exists())

    def test_wait_single_submission(self):
        self.add("one.json", PACKET)
        _, report = run(self.indir, self.output)
        self.assertEqual(report["received"], 1)
        self.assertEqual(report["status"], "WAITING_FOR_INDEPENDENT_PACKETS")

    def test_matching_packets(self):
        self.add("a.json", PACKET)
        b = copy.deepcopy(PACKET)
        b["reviewer"] = "Review-B"
        self.add("b.json", b)
        code, report = run(self.indir, self.output)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "PACKET_COMPARISON_COMPLETE")
        self.assertEqual(report["comparison"]["comparisons"][0]["result"], "AGREEMENT")

    def test_disagreement_is_reported_not_suppressed(self):
        self.add("a.json", PACKET)
        b = copy.deepcopy(PACKET)
        b["reviewer"] = "Review-B"
        b["claims"][0]["state"] = "NOT ESTABLISHED"
        self.add("b.json", b)
        code, report = run(self.indir, self.output)
        self.assertEqual(code, 0)
        self.assertEqual(report["comparison"]["comparisons"][0]["result"], "DISAGREEMENT")

    def test_mismatching_commit_fails(self):
        self.add("a.json", PACKET)
        b = copy.deepcopy(PACKET)
        b["reviewer"] = "Review-B"
        b["commit_sha"] = "different"
        self.add("b.json", b)
        code, report = run(self.indir, self.output)
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "BLOCKED")

    def test_bad_json_fails(self):
        self.add("a.json", PACKET)
        (self.indir / "b.json").write_text("{broken", encoding="utf-8")
        code, report = run(self.indir, self.output)
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()

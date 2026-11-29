import copy
import unittest

from aa_review_compare import compare

BASE = {
    "reviewer": "Reviewer-A", "repository": "owner/repo", "commit_sha": "abc123",
    "evidence": [{
        "id": "E1", "source": "README.md", "status": "READ",
        "location": "sec.1", "type": "PROTOCOL",
        "statement": "A documented protocol",
        "establishes": "a protocol was documented",
        "does_not_establish": "that the protocol is valid"
    }],
    "claims": [{
        "id": "C1", "proposition": "The protocol is documented",
        "state": "SUPPORTED", "conditions": "README section 1",
        "layer": "interpretation", "evidence_ids": ["E1"]
    }]
}


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.a = copy.deepcopy(BASE)
        self.b = copy.deepcopy(BASE)
        self.b["reviewer"] = "Reviewer-B"

    def test_agreement(self):
        self.assertEqual(compare([self.a, self.b])["comparisons"][0]["result"], "AGREEMENT")

    def test_state_collision(self):
        self.b["claims"][0]["state"] = "NOT ESTABLISHED"
        self.assertEqual(compare([self.a, self.b])["comparisons"][0]["result"], "DISAGREEMENT")

    def test_condition_collision(self):
        self.b["claims"][0]["conditions"] = "different sample"
        self.assertTrue(compare([self.a, self.b])["comparisons"][0]["source_divergence"])

    def test_missing_claim(self):
        self.b["claims"][0]["id"] = "C2"
        self.assertEqual(compare([self.a, self.b])["comparisons"][0]["result"], "INCOMPLETE_COVERAGE")

    def test_missing_evidence_blocks(self):
        self.b["claims"][0]["evidence_ids"] = ["unknown"]
        self.assertEqual(compare([self.a, self.b])["gate"], "BLOCKED")

    def test_different_commit_blocks(self):
        self.b["commit_sha"] = "other"
        self.assertEqual(compare([self.a, self.b])["gate"], "BLOCKED")

    def test_unread_evidence_blocks(self):
        self.a["evidence"][0]["status"] = "UNAVAILABLE"
        self.assertEqual(compare([self.a, self.b])["gate"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()

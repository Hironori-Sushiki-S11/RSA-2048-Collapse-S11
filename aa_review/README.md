# AA independent-review comparison (prototype)

This module supports the existing [Evidence-Gated Multi-Stage Evaluation Protocol](../AI_EVIDENCE_GATED_EVALUATION_PROTOCOL.md) and [AI Review Guide](../AI_REVIEW_GUIDE.md). It is **not** an AI API integration and does **not** decide whether any mathematical claim is true.

## Review packet format

Each reviewer supplies a separate UTF-8 JSON file with the same `repository` and exact `commit_sha`, their own `reviewer` name, an `evidence` array, and a `claims` array.

```json
{
  "reviewer": "Reviewer-A",
  "repository": "Hironori-Sushiki-S11/RSA-2048-Collapse-S11",
  "commit_sha": "<exact commit SHA here>",
  "evidence": [{
    "id": "E1",
    "source": "AI_REVIEW_GUIDE.md",
    "status": "READ",
    "location": "Review Orientation",
    "type": "PROTOCOL",
    "statement": "The guide defines the review orientation.",
    "establishes": "the orientation is documented",
    "does_not_establish": "all mathematical claims are true"
  }],
  "claims": [{
    "id": "C1",
    "proposition": "The review orientation is documented",
    "conditions": "the exact revision under review",
    "layer": "interpretation",
    "state": "SUPPORTED",
    "evidence_ids": ["E1"]
  }]
}
```

Use the **same claim IDs and proposition wording** for each reviewer. Reviewers may differ on state or conditions. Allowed states are SUPPORTED, CONTRADICTED, NOT ESTABLISHED, NOT ASSESSED, as in the existing protocol. Evidence records preserve source, location, type, direct consequence, and explicit boundary.

## Run locally / in CI

```sh
python -m unittest discover -s aa_review -p 'test_*.py' -v
python aa_review/aa_review_compare.py reviewer_a.json reviewer_b.json
```

The comparer produces AGREEMENT, DISAGREEMENT or INCOMPLETE_COVERAGE per claim. It blocks packets with incomplete declared evidence, invalid claim references or mismatching repository/commit SHA.

**Evidence gate limitation:** this is a structural *packet validator*, not a source-reading validator. It does not independently verify the claimed READ status, evidence truth, proof correctness, AI independence, or unbiased evaluation. Those remain separate Collector → Validator → Evaluator → Claim-State Lock steps. A synthetic test pass cannot be reported as independent review of AA. Do not submit secret API keys or private data. No repository mutation is performed by the comparer. The [submitted small-semiprime benchmark summary](aa_semiprime_smoke_20261220/README.md) records output provided for publication; it is not a reproducible external review because the source and raw execution evidence were not provided. The [unstructured-stream benchmark source](aa_unstructured_stream_20261220/README.md) preserves supplied C++ code and explains the evidence needed to reproduce it.

## Submit an external review

1. Follow the [independent review task](REVIEW_TASK_20261129.md), including its fixed source commit and claim wording. Review the sources yourself; do not copy another review.
2. Create one JSON packet per reviewer using the format above. Save it as `aa_review/submissions/<reviewer>-<date>.json`.
3. Open a Pull Request against `main`. The [submission workflow](../.github/workflows/aa-review-submissions.yml) runs the packet tests and comparison. GitHub may require maintainer approval before running workflows from a fork.
4. Read the workflow run and its `aa-independent-review-report` artifact from the repository's [Actions page](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-review-submissions.yml). Fewer than two packets produces a waiting report, not a completed review.

The repository, source history, Pull Requests, workflow logs, and reports are public. This does **not** make GitHub account or organization audit logs public. The workflow validates packet structure and compares reviewer assessments; it does not prove mathematical correctness, independently verify evidence, or establish reviewer independence.

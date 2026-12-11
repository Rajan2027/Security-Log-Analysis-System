# DIFFERENTIATION STRATEGY — Security Log Analysis System

**Phase:** 02 | **Status:** IN PROGRESS (recommendation, needs approval)

## 1. Positioning Statement (draft)

> A lightweight, explainable log analysis and investigation workspace for learners and small teams: upload logs, see exactly which documented rule fired, which raw lines triggered it, and investigate the surrounding timeline.

Not a production SIEM. No claims of real-time intelligence or enterprise scale.

## 2. Differentiators (achievable for a solo MVP)

| # | Differentiator | Why it matters | Cost to build |
|---|---|---|---|
| D1 | **Explainable alerts:** every alert links to its rule, threshold, time window and the exact raw log lines | Beginners and auditors can verify detections | Low–Medium |
| D2 | **Raw-to-normalized side-by-side viewer** | Teaches parsing and aids forensics | Low |
| D3 | **Investigation timeline around an alert** (before/after events for same IP/user/host) | Core analyst question: "what happened before and after?" | Medium |
| D4 | **Zero-infrastructure setup** (single Docker Compose or local run, relational DB only) | Lowers the barrier vs. Wazuh/Elastic | Low |
| D5 | **Honest limitations panel** per rule (known false positives and negatives) | Builds trust, supports learning | Low |
| D6 | **Safe sample-log lab pack** with documented expected detections | Makes the tool verifiable and teachable | Medium |

## 3. Explicitly Not Differentiators

Real-time ingestion, ML anomaly detection, threat-intel feeds, agent collection, large scale, dark neon "hacker" UI.

## 4. Recommendation

Build around **D1 + D3** as the product's core story, with D2, D4, D5 as low-cost supporting items. D6 doubles as the test-data strategy for Phase 08.

## 5. Risks

- Rule quality: weak rules undermine the story → document each rule's logic and limits.
- Over-reliance on one log format → plan a second format in P1.
- Differentiators are hypotheses until tested with real users.

## 6. Decisions Needed

1. Confirm positioning (learning and small-scale investigation).
2. Confirm D1 and D3 as core.
3. Decide whether to study Sigma-style rule definitions in Phase 07.

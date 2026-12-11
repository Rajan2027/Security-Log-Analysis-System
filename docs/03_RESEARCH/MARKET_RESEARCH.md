# MARKET RESEARCH — Security Log Analysis System

**Phase:** 02 | **Status:** IN PROGRESS (awaiting approval) | **Research date:** 2 Dec 2026

> **Evidence note:** Findings marked **[Web]** come from web sources retrieved on this date (mostly vendor blogs, review aggregators and comparison sites, i.e. secondary and sometimes commercially biased). Findings marked **[Background]** are general domain knowledge and should be verified before being cited in any report. Nothing here is primary market data.

## 1. Market Context

- SIEM and log monitoring is an established category. Buyers range from large enterprises (commercial SIEMs) to small teams wanting low-cost, open-source options. **[Web]**
- Open-source options in 2026 repeatedly cited: **Wazuh, Elastic Security, Graylog Open, Security Onion, CrowdSec** (CrowdSec is closer to collaborative intrusion prevention than a SIEM). **[Web]**
- Free does not mean zero cost: comparison sources warn that "free" SIEMs carry setup, hardware and maintenance cost, and some "free" tiers are not open source (e.g., Splunk Free, which has a small daily ingestion cap). **[Web]**
- Reviewers note open-source SIEMs often lack, or only partly cover, reporting, correlation and remote collector management. **[Web]**
- Setup and configuration expertise is a common complaint across tools. **[Web]**

## 2. Customer Segments

| Segment | Need | Fit for this project |
|---|---|---|
| Enterprise SOC | Scale, compliance, integrations | Poor (out of scope) |
| Small teams / SMEs | Low-cost visibility | Partial (needs maturity) |
| Students, trainees, researchers | Learn log analysis and detection safely | **Strong** |
| Educators / labs | Transparent, explainable detection | **Strong** |

## 3. Market Gap (hypothesis, to validate)

Mature tools are powerful but heavy to deploy and opaque to beginners. A lightweight, explainable, upload-driven analyzer where every alert shows *which rule fired and which log lines caused it* is a plausible niche for **learning and small-scale analysis**. This is a hypothesis, not a validated market need.

## 4. Implications for the Project

1. Do not compete on scale or agent coverage.
2. Compete on **clarity, explainability and ease of setup**.
3. Position honestly as a learning-grade and small-scale analysis platform, not a production SIEM.

## 5. Limitations of This Research

- No interviews or surveys with real analysts.
- Sources are mostly secondary; version numbers and prices change quickly.
- Recommended next step: validate with 2–3 students/analysts or your instructors.

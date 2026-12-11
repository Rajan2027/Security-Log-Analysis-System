# COMPETITOR ANALYSIS — Security Log Analysis System

**Phase:** 02 | **Status:** IN PROGRESS | **Research date:** 2 Dec 2026

> Version numbers are from a secondary comparison site (Aug–Oct 2026) and may change. Items tagged **[Background]** are domain knowledge to verify.

## 1. Comparison Matrix

| Tool | Type | Cost / License | Strengths | Weaknesses / Barriers | Relevance to us |
|---|---|---|---|---|---|
| **Wazuh** (≈4.14.x) | Open-source XDR + SIEM, agent-based | Free, Apache 2.0 **[Web]** | Closest open-source tool to a full SIEM; endpoint monitoring, rules, compliance dashboards **[Web]** | Heavy setup; scalability limits reported by users **[Web]** | Primary reference for rule and alert concepts |
| **Elastic Security** (≈9.5) | Search-based SIEM | Free basic tier; paid higher tiers **[Web]** | Powerful search, high volume | Elasticsearch is a log analytics platform more than a SIEM by itself **[Web]**; resource-hungry | Reference for search UX only |
| **Graylog Open** (≈7.x) | Log management with SIEM extras | Free (SSPL) with paid tiers **[Web]** | Good log management and pipelines | SIEM features mostly in paid tier **[Web]** | Reference for log pipeline design |
| **Security Onion** (≈3.x) | Network security monitoring distro | Free **[Web]** | Integrates Suricata/Zeek/Wazuh | Substantial hardware footprint **[Web]** | Out of scope (network-focused) |
| **Splunk Free** | Commercial, limited free tier | Free with small daily cap **[Web]** | Industry-standard search language | Cap, not open source **[Web]** | Reference for investigation UX |
| **Sigma rules / Chainsaw / Hayabusa** | Open detection-rule format and log-hunting CLI tools **[Background]** | Free | Portable, community rules; ideal for Windows event hunting | CLI-oriented, no case management | **Strong inspiration**: consider Sigma-style rule definitions (verify in Phase 07) |
| **Fail2ban / CrowdSec** | Auto-blocking from auth logs **[Background]** / collaborative IPS **[Web]** | Free | Simple, effective for brute force | Prevention-focused, little investigation | Similar detection logic, different goal |

## 2. What Competitors Do Well (we should learn from)

- Clear rule-to-alert traceability (Wazuh rule IDs and levels).
- Fast structured search with time filters.
- Compliance and summary reporting.

## 3. Where Competitors Are Weak for Our Audience

- High setup and hardware burden.
- Black-box feel for beginners: hard to see *why* an alert fired.
- Investigation workflow often requires combining several tools (SIEM + case management).

## 4. Where We Cannot Compete (be honest)

- Real-time, large-scale ingestion.
- Agent coverage and endpoint response.
- Threat intelligence feeds and compliance packs.
- Years of rule tuning and community maturity.

## 5. Open Items

- Verify current Sigma specifics and licensing before adopting any format.
- Optionally hands-on test Wazuh in a VM to study its alert UX (needs your approval and lab availability).

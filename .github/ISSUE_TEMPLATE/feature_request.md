---
name: Feature or improvement proposal
about: Suggest an improvement aligned with privacy, fairness, and accessibility constraints
title: "[FEATURE] "
labels: enhancement
assignees: ''

---

### Motivation & Problem
What institutional inclusion or statistical rigor gap does this solve?

### Design & Constraints Checklist
- [ ] Enforces $k < 5$ primary and complementary suppression
- [ ] Excludes protected attributes (`gender`, `ethnicity`) from ML training/inference features
- [ ] Includes confidence intervals or capability gating where sample size / data provenance requires it
- [ ] Meets WCAG 2.1 AA contrast & keyboard navigation rules
- [ ] Passes `scripts/audit/overclaim_scan.py` without unqualified assertions

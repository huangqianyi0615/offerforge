---
repo_name: offerforge
main_branch: main
staging_branch: ai-staging
verify_cmd: python3 -m compileall -q offerforge tests && python3 -m unittest discover -s tests -q
concurrency_cap: 2
max_review_rounds: 2
forbidden_paths:
  - .github
  - WORKFLOW.md
  - offerforge/license.py
extra_path:
  - /opt/homebrew/bin
  - /opt/homebrew/sbin
---

# OfferForge Autonomous Workflow Rules

- Preserve 100% zero-dependency Python stdlib backend and pure static `web/` frontend (NO external CDN `<link>`/`<script>` tags, NO npm build requirement).
- Preserve clean warm editorial daylight aesthetic (`#FAF8F4` paper surface, `#16795A` emerald match, `#C2412D` coral gap) and zero horizontal overflow on 390px mobile & 1440px desktop.
- Preserve ATS print-to-PDF `@media print` single-column selectable text fidelity.
- Keep `offerforge/license.py` untouched (protected billing/license boundary).
- Every feature or UX improvement must include automated unit tests in `tests/` and pass `python3 -m compileall -q offerforge tests && python3 -m unittest discover -s tests -q`.

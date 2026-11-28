# Patch C local release checks

- Run `python -m pip show google-genai` and `python -m pip check`; record the actual SDK version, then pin it in requirements.txt if verified. Do not claim a fresh install until tested.
- Run `python -m pytest -v` and save output; expected 71 cases. Check Streamlit default date and rule count label. Set reference date to 2026-11-28 and confirm 25/20/8.
- Existing runtime exports are tracked historically. Preserve local files and use `git rm --cached -- outputs/llm_review_findings.csv outputs/validation_findings.csv outputs/validation_test_results.txt` to stop tracking them (check `git ls-files outputs` first). Historical commits remain unchanged.
- Verify `.env` and `outputs/review_decisions.csv` are ignored. Never stage credentials. Review staged changes before committing.
- Live UAT remains BLOCKED until a real successful response. Do not upgrade status based on mock fixtures.

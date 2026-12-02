> **Attribution:** This repository is a copy of [PlacementPilot by Harsh Jindal](https://github.com/HarshJ05/placementpilot). The original project and README were created by Harsh Jindal. The MIT license and copyright notice are preserved in LICENSE. This copy is not a claim of original authorship.

# PlacementPilot

An AI placement copilot for students: from a job post to an offer.

I built this after applying to several companies in one month and redoing the same work for each one:
checking whether I fit, rewriting my resume, writing to recruiters, and finding out what the test looks like.

**Live:** https://placementpilot-mocha.vercel.app (if the AI badge says "no API key", the AI tabs are switched off; everything else works)

## What it does

| Tab | What you get | How |
|---|---|---|
| 1. Resume | Upload a PDF once; kept in your browser only | `pypdf` text extraction |
| 2. Job match | Fit score out of 100, required and nice-to-have skills you have or miss | Fixed list of 57 skills with ~200 aliases, no AI: same answer every time |
| 3. Tailor | Summary, reordered projects and rewritten bullets for this job | Gemini, then **every number and skill in the output is checked against your resume**; anything not found is flagged |
| 4. Outreach | Cold email, LinkedIn note (under 300 characters) and a follow-up | Gemini + the same claim check |
| 5. Prep pack | Test sections, timings, past questions, interview rounds, tips | Curated packs from public candidate reports (with sources), or paste experiences and the AI structures them, quoting only the text |
| 6. Planner | Day-by-day plan to the test date | Deterministic: time split by topic weight, daily drill, last day = mock + revision |
| 7. Tracker | Applications with a funnel: applied → OA → interview → offer, with conversion rates | Stored in your browser |

## Design choices

- **The fit score doesn't use an LLM.** A score that changes each time you click is useless for comparing jobs.
  It's 75% weighted skill coverage (required skills count double) + 25% text similarity, and the page shows each part.
- **No invented claims.** AI writing is checked after generation: a number or skill that isn't in your resume is
  flagged in red before you copy anything.
- **Privacy.** Nothing is stored on the server. Only the Tailor, Outreach and Prep-extract tabs send text to Gemini.

## Run locally

```
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env        # add GEMINI_API_KEY (optional)
uvicorn app:app --reload    # http://127.0.0.1:8000
pytest -q                   # 23 tests
```

Deploys on Vercel as a Python function (`app.py`); set `GEMINI_API_KEY` in the project's environment variables.

## Files

| File | |
|---|---|
| `placementpilot/skills.py` | skill dictionary and extraction |
| `placementpilot/match.py` | JD split into required / preferred, fit score |
| `placementpilot/writer.py` | tailoring and outreach prompts, claim checker |
| `placementpilot/prep.py` | prep packs: curated + extracted |
| `placementpilot/planner.py` | day-by-day plan |
| `data/prep/*.json` | curated packs (sources inside each file) |
| `static/index.html` | the web app |

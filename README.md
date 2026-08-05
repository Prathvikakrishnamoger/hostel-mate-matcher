# 🏠 Hostel-mate Compatibility Matcher

A tool that matches students to compatible roommates based on lifestyle
preferences — instead of random hostel allotment.
### 🔗 Live demo: [hostel-mate-matcher.streamlit.app](<https://hostel-mate-matcher.streamlit.app/>) 

## Problem
Hostel/PG room allotment in most colleges is random or first-come-first-served.
This regularly pairs people with incompatible habits (different sleep
schedules, cleanliness standards, food preferences, noise tolerance), leading
to avoidable conflict. This app gives a data-driven alternative.

## How it works
1. **Hard constraints** (gender, hostel block, budget range) filter the
   candidate pool first — these are non-negotiables, matched exactly.
2. **Soft preferences** (sleep schedule, cleanliness, food habits, study
   style, noise tolerance, etc.) are encoded as numeric vectors.
3. Each student also rates **how much every factor matters to them**
   (1–5). The matcher averages both students' importance ratings per
   factor to build a **mutual weight vector**.
4. A **weighted similarity score** ranks the remaining candidates —
   factors both people care about count more than ones neither cares about.
5. Results include an **explainable breakdown** per factor and flag
   specific **friction points** (e.g. "sleep schedule differs and both
   marked it important") instead of just a black-box percentage.

## Tech stack
- **Python** — core logic
- **Streamlit** — UI/dashboard
- **SQLite** — profile storage
- **NumPy** — weighted similarity computation

## Running locally
```bash
pip install -r requirements.txt
python generate_data.py   # optional: pre-seed 36 synthetic profiles
streamlit run app.py
```
The app auto-seeds demo data on first run if the database is empty, so it
works immediately on a fresh deploy too.

## Project structure
```
app.py            Streamlit UI (3 tabs: add profile, find matches, directory)
db.py             SQLite schema + CRUD helpers
matching.py       Vectorization, hard-constraint filter, weighted similarity, explainability
generate_data.py  Synthetic demo data generator
requirements.txt  Dependencies
```

## Why weighted matching, not just cosine similarity
A plain similarity score treats every factor equally, which isn't how
compatibility actually works — two people who both don't care about
guest frequency shouldn't be penalized for disagreeing on it, but two
people who both care a lot about cleanliness should be rewarded heavily
for agreeing. Letting each student weight their own priorities, then
averaging the two weight vectors, makes the score personalized and
explainable rather than a black box.

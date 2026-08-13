# AI Procurement Risk Screening — Prototype

A working prototype of a two-tier system for screening AI/ML software purchases before a
government agency signs a contract for them: a rule-based hard gate for high-stakes categories,
an ML-assisted triage model for everything else, and a reviewer dashboard where a human always
makes the final call.

> **⚠️ This is a fictional portfolio / demonstration project.** It is inspired by a graduate
> capstone on AI procurement governance and is **not affiliated with, endorsed by, or built for
> the State of Alabama or the Alabama Office of Information Technology.** Real Alabama state
> agency names are used for realism; every request, vendor, incident, and score in this app is
> synthetic.

## Why this exists

Most AI governance conversations stay at the policy-memo level. This project tries to make one
specific design decision concrete enough to click through: **machine learning should triage,
not decide.** The app enforces that as code, not just a promise —

- A rule-based **Tier 0 gate** (no model involved, ever) automatically routes any request
  touching benefits eligibility, criminal justice, child welfare, biometric data, or health data
  to mandatory full human review. The scoring model is never even called for these.
- A **disclosure-first intake** applies to *every* request, not just ones someone already
  labeled "AI" — because vendors routinely embed AI into products without agencies realizing it,
  and a screening system that only activates on self-recognition can be silently bypassed by
  ignorance rather than malice.
- A **Tier 1 ML model** (RandomForest) scores everything else Low / Medium / High to order a
  small review team's queue. The score is advisory only — it never appears in the app as
  "approved" or "denied," and every request is visible and actionable by a human reviewer.

## Quickstart

```bash
git clone <your-repo-url>
cd ai-procurement-screening-tool
pip install -r requirements.txt
python train_model.py      # trains the demo model on synthetic data (~5 seconds)
streamlit run app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`). The app will
auto-train a model on first launch if you skip `train_model.py`, so `streamlit run app.py` alone
also works.

**Try this flow:** go to **Submit a Request** → answer "Not sure" to the disclosure question →
fill out the questionnaire with weak answers (no testing disclosed, sparse description, no
human-in-the-loop, statewide scope) → submit, and you'll get a High score with a plain-language
explanation. Then open **Reviewer Dashboard** to see it sitting at the top of the queue, and
approve, escalate, or request more info — nothing happens automatically.

## Deploying it live (free)

1. Push this repo to GitHub (public or private).
2. Go to [share.streamlit.io](https://streamlit.io/cloud), connect your GitHub account, and
   point it at `app.py` in this repo.
3. Streamlit Community Cloud builds and hosts it for free for public repos. The app sleeps after
   ~12 hours of no traffic and wakes on the next visit (a few seconds' delay) — expected behavior
   on the free tier, not a bug.

## Architecture

```
 Every purchase request
          │
          ▼
 Disclosure Gate (rule-based, mandatory on every request)
          │  AI disclosed / not sure
          ▼
 Tier 0 Hard Gate (rule-based, NO model) ──► benefits eligibility / criminal justice /
          │  not a Tier 0 category            child welfare / biometric / health data
          ▼                                   → ALWAYS full human review
 Tier 1 ML Triage (RandomForest, advisory only) → Low / Medium / High, orders the queue
          │
          ▼
 Human Reviewer (dashboard) → Approve / Escalate / Request More Info — always the final say
```

```
ai-procurement-screening-tool/
├── app.py                          # Home page
├── pages/
│   ├── 1_Submit_a_Request.py       # Disclosure gate → questionnaire → scoring
│   ├── 2_Reviewer_Dashboard.py     # Queue, filters, detail view, human decisions
│   └── 3_About_This_Tool.py        # Model card, methodology, limitations
├── src/
│   ├── constants.py                # Agencies, vendors, categories, Tier 0 trigger list
│   ├── data_generator.py           # Synthetic historical population for training
│   ├── scoring_model.py            # Tier 0 rule gate + Tier 1 model, trained/scored here
│   ├── storage.py                  # Flat-file (JSON) persistence for submitted requests
│   └── text_utils.py               # Lightweight vendor-documentation completeness heuristic
├── train_model.py                  # Standalone script to (re)train the model
├── requirements.txt
└── .streamlit/config.toml          # Theme
```

## Model card

- **Algorithm:** RandomForestClassifier (scikit-learn), 200 trees, max depth 8
- **Training data:** ~600 synthetic historical requests, generated from a hand-specified
  weighted risk formula (see `src/data_generator.py`) plus noise — not real procurement outcomes
- **Target:** Low / Medium / High risk tier
- **Held-out accuracy:** ~65–70% on a 3-class problem (random baseline: 33%)
- **What the model never sees:** Tier 0-eligible requests are excluded from training entirely,
  because in production the model is never called for them — training population matches
  serving population by design
- **Explainability:** a lightweight, dependency-free local factor list built from global feature
  importances, not SHAP/LIME. That trade-off is a deliberate cost/complexity call for a demo,
  documented (with the case for why a real deployment shouldn't make the same call) on the
  in-app About page.

Full methodology, feature importances chart, and a list of known limitations (cold-start problem,
no fairness testing performed, synthetic-data caveats) are on the **About This Tool** page inside
the running app — I wrote it there instead of only in this README so it travels with the tool
itself.

## Origin

This project extends a graduate capstone assignment: a data-driven policy intervention proposal
for Alabama's lack of a pre-purchase AI procurement review process, including an executive
briefing, a cross-functional colleague briefing, and a critical reflection on trade-offs, equity
concerns, and institutional capacity. This repo is the "what if we actually built it" follow-up —
turning the two-tier design from that proposal into working code so its trade-offs (thin training
data, vendor self-report reliability, the detection gap for embedded AI) are things you can click
through, not just read about.

## License

MIT — see [LICENSE](LICENSE).

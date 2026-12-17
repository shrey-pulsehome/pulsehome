# 💊 PulseHome - Many doctors. One medicine list. Ask in your language.

**BharatGen Embeddathon 2026 · Techfest, IIT Bombay · solo entry**
**The only AI model inside the product: BharatGen Param 2 Embedding.** No LLM, chatbot, other embedding model, re-ranker,
translation, OCR, speech or vision model. Nothing is generated: every answer shown is a line a doctor wrote.

> ⚠️ **Fictional data • Prototype • Not for clinical use.** Demo content and default warning lines were written by the team.

## The problem
An older adult in India often sees several doctors (cardiologist, diabetologist, GP) and each writes a separate prescription.
Nobody sees the full list, so two medicines for the same purpose - or the same active ingredient inside a combination - can be
prescribed by different doctors, written differently ("BP", "hypertension", "उच्च रक्तचाप"). At home the patient juggles several
papers, and the family does not know what was taken.

## What it does
| User | What they can do |
|---|---|
| 🩺 Doctor | Register a (synthetic) patient → patient code. Write a structured prescription (name, **explicit active ingredient(s)**, purpose, dose, morning/afternoon/evening/night, food rule, start date, days, optional supplied quantity, notes, follow-up, doctor-authored 🔴/🟡/🟢 lines). **🛡️ Check safety across doctors - review overlaps only** compares the draft with other doctors' active medicines. Each flag needs a recorded decision before the server will issue. Stop or revise own orders (history kept). Patient list sorted by open urgent reports → reports awaiting review → doses not confirmed today, with the reasons shown. Acknowledge alerts. |
| 👴 Patient | One **Today** list from all doctors (IST), large cards, "Mark taken" (recorded once, shows who/when). **Find an instruction** in any language → the exact doctor-written line with doctor and date, or "I couldn't find that…". **Report how you feel** → choose "only a question" or "send my concern" → confirm the suggested doctor-authored line → alerts. 🚨 manual urgent button (no AI). Family sharing (view / record / alerts) starts **off**. Printable **Take to my next doctor** page. |
| 👩 Family | Only what the patient allows, checked on every request: today's doses, 7-day recorded adherence with counts, alerts, mark doses if allowed. |

## Every Param 2 call (all through `embed()` in `brain.py`)
`POST https://api-3cf4b59f.bharatgen.com/v1/embeddings`, model `param2-embedding`, key from `BHARATGEN_API_KEY` (or `PARAM2_API_KEY`) on the server only.
`embed()` validates count, unique indices (re-orders by index), finite numbers, equal dimensions and non-zero norm; L2-normalises;
30 s timeout; retries 429/5xx twice; fails clearly on 401/403 or a missing key; logs only count, HTTP status and milliseconds.

| # | Function · trigger | Text sent (one batch) | Stored / output |
|---|---|---|---|
| A | `create_prescription()` · Issue | every purpose as `Medicine used for {purpose}` + every approved line (dose sentence, notes, follow-up, 🔴/🟡/🟢 lines) | vectors mapped by response index to `meds.emb` / `rx_lines.emb`; a revision makes a new prescription (old lines removed from search, history kept) |
| B | `check_overlaps()` · 🛡️ Check safety | new purposes (same `Medicine used for …` format both sides) + any old purpose missing a vector | cosine vs other doctors' active medicines and within the draft; flag if ≥ 0.86 ("Similar purpose - please review") |
| C | `answer()` · Find an instruction | the question, once | cosine vs current lines of **this patient's active** prescriptions; gates: best < 0.45 → not found; two different medicines within 0.02 → "which one?"; dose-change questions → refer to doctor |
| D | `submit_report()` → `analyse()` · Report | the report, once (cached for the follow-up step) | closest doctor-authored line; report text is saved **before** the call so nothing is lost if the API fails |
| E | `seed_demo()`, `evaluate.py` | as above | demo setup and evaluation |

**Not AI:** the shared-ingredient rule (normalised explicit ingredient names, never inferred from brand names), schedules,
dose recording, adherence, stock estimate, permissions, alerts, triage.

### Safety design
- A similarity score is not a probability and not evidence of a conflict; multiple treatments can be intentional. The app never stops, merges or changes treatment.
- No green "safe": "no overlap found" says it is not an interaction or safety check.
- Reports: a danger line within 0.08 of the best match wins; questions are never silently dismissed - the patient chooses; "doesn't match" goes to human review; two yellow reports in a row escalate.
- "Not confirmed" instead of "missed" (an absent tap is not proof). No catch-up dose advice.
- Emergency guidance on every patient/family screen: **call 112**. In-app alerts show "in doctor's inbox" until a doctor acknowledges.

## Evaluation
`python3 evaluate.py` → `evaluation/eval_results.md`. Small hand-written sets in English, Hindi, Marathi and Hinglish, compared
with keyword overlap on the same inputs. Raw retrieval (top-1) is reported separately from what the app shows (with gates).

Measured live on 17 Dec 2026 with this version (`python3 evaluate.py`, real Param 2 calls):

| Feature | Param 2 | Keyword baseline |
|---|---|---|
| Similar purpose (15 same-condition + 12 different pairs) | 15/15 caught, 1 false flag at 0.86 | 2/15 |
| Find an instruction, raw top-1 (15 questions) | 13/15 | 7/15 |
| Find an instruction, what the app shows (gates 0.45 / 0.02) | 11/15 correct, 1 wrong, 3 clarify/abstain | - |
| Unsupported questions that should be refused (3) | **only 1/3 refused** (2 got a wrong line) | - |
| Danger lines in reports (21 messages, 11 dangerous) | 11/11 caught, 0 false alarms on "fine", 90% exact colour | 27% caught |

Examples: "diabetes" vs "मधुमेह" 0.998 · "hypertension" vs "रक्तदाब" 0.948 · live app "BP" vs "hypertension" 0.871.
**Observed failures:** unsupported questions (e.g. about alcohol, or a medicine the patient does not have) still return the closest line in 2 of 3 cases - the 0.45 gate is too low and needs a held-out calibration; "raat wali goli kaunsi hai" (which is the night tablet) matched the follow-up line, not the night medicine;
"dawai ke baad chakkar aa raha hai" first matched "sleepy after medicines" until the danger margin was widened to 0.08;
a question typed in the report box raised a false red alarm - now the patient chooses "question" or "concern".
**Limits:** tiny, team-written test sets; thresholds were tuned on the same sets (no held-out split yet); not clinical validation;
no drug-interaction knowledge; brand ↔ generic names are not known.

## Run
```bash
pip install -r requirements.txt
export BHARATGEN_API_KEY=...            # never commit it (.env is git-ignored)
python3 brain.py seed                   # fictional demo data (backs up any existing pulsehome.db first)
streamlit run app.py --server.port 8501 # http://localhost:8501
python3 -m pytest -q tests              # 24 automated tests, 24 passed on netlab (network stubbed - not live evaluation)
python3 evaluate.py                     # live evaluation with the real model
```

## Demo route (synthetic)
1. Doctor `Dr. Demo Shah` → patient code from `brain.py seed` → draft **Demo C**, ingredient `Democarb`, for `उच्च रक्तचाप` → 🛡️ Check → "Similar purpose" vs Demo A (Dr. Demo Rao, *high blood pressure*) with **Why this match?**
2. Change to **Demo Combo** `Democillin + Demoazole` for `kidney care` → "Shared active ingredient: demoazole" (no AI).
3. Remove it, add **Demo B** for `blood sugar` → no flag → Issue.
4. Patient → Today list from both doctors → Mark taken → Find: `BP wali goli khane se pehle ya baad?` / `रक्तदाबाची गोळी कधी घ्यायची?` → exact English line.
5. Report `Dawai ke baad chakkar aa raha hai` → confirm "Dizziness, fainting or falling" → 🔴 → doctor inbox + family (if allowed) → doctor acknowledges.
6. Patient turns family sharing off → family screen is denied on its next action.

## Prototype shortcuts (not done)
Patient code is the only login (real: OTP/ABHA + PIN, clinician accounts, second-doctor linking with patient approval, CSRF/throttling -
Streamlit prototype); dose corrections; held-out evaluation split; SMS/WhatsApp; voice (another model - not allowed here); hosting.

## Files
`brain.py` (data, rules, every model call) · `app.py` (Streamlit UI) · `evaluate.py` → `evaluation/` · `tests/` · `extra/` (demo script, submission text) · `requirements.txt` · `.env.example` · `.gitignore`

## Credits
BharatGen Param 2 Embedding (event API). Streamlit, NumPy, pandas, requests, pytest. Code written with an AI coding assistant
(allowed: the rule covers what runs in the product).

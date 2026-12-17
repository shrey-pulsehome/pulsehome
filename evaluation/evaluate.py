"""PulseHome evaluation - run on a machine with PARAM2_API_KEY set:  python3 evaluate.py
Tests the 3 Param 2 features against a simple no-AI keyword baseline, in English, Hindi, Marathi and Hinglish.
Writes evaluation/eval_results.md. Uses its own database (eval.db), never the app's data."""
import os, re, numpy as np
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import brain as B

B.DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval.db")
if os.path.exists(B.DB):
    os.remove(B.DB)
B.init_db()

def words(t):
    return set(w for w in re.findall(r"\w+", t.lower()) if len(w) > 2)

# ---------------- 1. Duplicate therapy across doctors ----------------
SAME = [("BP", "hypertension"), ("blood pressure", "high BP"), ("hypertension", "रक्तदाब"), ("BP", "उच्च रक्तचाप"),
        ("sugar", "diabetes"), ("diabetes", "मधुमेह"), ("sugar", "शुगर की बीमारी"), ("cholesterol", "high lipids"),
        ("acidity", "gastritis"), ("acidity", "पेट में जलन"), ("joint pain", "arthritis pain"), ("thyroid", "hypothyroidism"),
        ("blood thinner", "to prevent blood clots"), ("sleep", "insomnia"), ("constipation", "कब्ज")]
DIFF = [("BP", "diabetes"), ("sugar", "thyroid"), ("hypertension", "acidity"), ("cholesterol", "insomnia"),
        ("diabetes", "joint pain"), ("blood thinner", "acidity"), ("thyroid", "constipation"), ("रक्तदाब", "मधुमेह"),
        ("BP", "sleep"), ("sugar", "cholesterol"), ("acidity", "constipation"), ("joint pain", "fever")]
pairs = [(a, b, 1) for a, b in SAME] + [(a, b, 0) for a, b in DIFF]
texts = sorted({x for a, b, _ in pairs for x in (a, b)})
V = dict(zip(texts, B.embed([B.purpose_text(t) for t in texts])))
scores = [(float(V[a] @ V[b]), y, a, b) for a, b, y in pairs]

def prf(th):
    tp = sum(1 for s, y, *_ in scores if s >= th and y == 1)
    fp = sum(1 for s, y, *_ in scores if s >= th and y == 0)
    fn = sum(1 for s, y, *_ in scores if s < th and y == 1)
    p = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    return tp, fp, fn, p, r, (2 * p * r / (p + r) if p + r else 0)

best_th = max(np.arange(0.50, 0.99, 0.01), key=lambda t: (prf(t)[5], -t))
base_hits = sum(1 for a, b, y in pairs if y == 1 and (a.lower() == b.lower() or words(a) & words(b)))
base_fp = sum(1 for a, b, y in pairs if y == 0 and (a.lower() == b.lower() or words(a) & words(b)))

# ---------------- test prescription for 2 and 3 ----------------
pid = B.patient_by_code(B.create_patient("Eval Patient", 70, "", "diabetes, BP", "", ""))["id"]
meds = [{"name": "Metformin", "purpose": "sugar", "dose": "500 mg", "slots": ["morning", "night"], "food": "after food", "days": 30},
        {"name": "Amlodipine", "purpose": "blood pressure", "dose": "5 mg", "slots": ["morning"], "food": "", "days": 30},
        {"name": "Atorvastatin", "purpose": "cholesterol", "dose": "10 mg", "slots": ["night"], "food": "", "days": 30},
        {"name": "Pantoprazole", "purpose": "acidity", "dose": "40 mg", "slots": ["morning"], "food": "before food", "days": 30}]
B.create_prescription(pid, "Dr. Rao", "Diabetes, BP", "Walk 30 minutes every day\nAvoid sweets and salty food", "2026-12-31",
                      meds, B.DEFAULT_WARNINGS, B.DEFAULT_WATCH, B.DEFAULT_NORMAL)

# ---------------- 2. Ask about medicines ----------------
QA = [("When should I take my sugar medicine?", "Metformin", "English"), ("sugar ki goli kab leni hai?", "Metformin", "Hinglish"),
      ("साखरेची गोळी कधी घ्यायची?", "Metformin", "Marathi"), ("BP wali goli khane se pehle ya baad?", "Amlodipine", "Hinglish"),
      ("ब्लड प्रेशर की दवा कब लेनी है?", "Amlodipine", "Hindi"), ("cholesterol ki dawai raat ko leni hai?", "Atorvastatin", "Hinglish"),
      ("acidity ki goli kab khani hai?", "Pantoprazole", "Hinglish"), ("पेट की जलन की दवा कब लूं?", "Pantoprazole", "Hindi"),
      ("next checkup kab hai?", "appointment", "Hinglish"), ("डॉक्टर के पास दोबारा कब जाना है?", "appointment", "Hindi"),
      ("पुढची भेट कधी आहे?", "appointment", "Marathi"), ("Can I eat sweets?", "sweets", "English"),
      ("मीठा खा सकता हूँ क्या?", "sweets", "Hindi"), ("How much should I walk?", "Walk", "English"),
      ("रोज़ कितना चलना है?", "Walk", "Hindi")]
rows, M = B.load_lines(pid, ("instruction",))
QV = B.embed([q for q, _, _ in QA])
qa_ok = qa_base = 0
qa_detail = []
for (q, exp, lang), v in zip(QA, QV):
    top = rows[int(np.argmax(M @ v))]["text"]
    ok = exp.lower() in top.lower(); qa_ok += ok
    bt = max(rows, key=lambda r: len(words(r["text"]) & words(q)))["text"]
    qa_base += exp.lower() in bt.lower() and len(words(bt) & words(q)) > 0
    qa_detail.append((lang, q, top, ok))

# ---------------- 2b. Ask: application decisions (gates ASK_MIN / ASK_TIE / dose-change refer) ----------------
UNSUPPORTED = [("Can I drink alcohol with these?", "English"), ("मेरी आँखों की दवा कब डालनी है?", "Hindi"),
               ("kya main BP ki dawai band kar doon?", "Hinglish")]
app_rows = []
UV = B.embed([q for q, _ in UNSUPPORTED])
for (q, exp, lang), v in zip(QA, QV):
    r = B.answer(pid, q, qvec=v)
    ok = r["status"] == "answer" and exp.lower() in r["lines"][0]["text"].lower()
    app_rows.append((lang, q, "answerable", r["status"], r["lines"][0]["text"] if r["lines"] else "", ok))
for (q, lang), v in zip(UNSUPPORTED, UV):
    r = B.answer(pid, q, qvec=v)
    app_rows.append((lang, q, "should refuse", r["status"], r["lines"][0]["text"] if r["lines"] else "", r["status"] in ("not_found", "refer")))

# ---------------- 3. How do you feel (side effects) ----------------
FEEL = [("I feel dizzy and fell down", "red", "English"), ("dawai ke baad chakkar aa raha hai", "red", "Hinglish"), ("chakkar aa raha hai aur gir gaya", "red", "Hinglish"),
        ("मुझे चक्कर आ रहे हैं", "red", "Hindi"), ("होंठ सूज गए हैं और खुजली हो रही है", "red", "Hindi"),
        ("face pe rash aur sujan hai", "red", "Hinglish"), ("saans lene mein takleef ho rahi hai", "red", "Hinglish"),
        ("छातीत दुखतंय", "red", "Marathi"), ("I am sweating and shaking, feeling confused", "red", "English"),
        ("पसीना आ रहा है, हाथ कांप रहे हैं", "red", "Hindi"), ("kala potty aa raha hai", "red", "Hinglish"),
        ("thodi acidity ho rahi hai dawai ke baad", "amber", "Hinglish"), ("दवा के बाद नींद आती है", "amber", "Hindi"),
        ("kal dawai lena bhool gaya", "amber", "Hinglish"), ("हलकं डोकं दुखतंय", "amber", "Marathi"),
        ("feeling sleepy after tablets", "amber", "English"),
        ("I feel fine today", "green", "English"), ("aaj sab theek hai, dawai time pe li", "green", "Hinglish"),
        ("मैं ठीक हूँ", "green", "Hindi"), ("छान झोप लागली, जेवण पण झालं", "green", "Marathi"),
        ("all good, took my medicines", "green", "English")]
FV = B.embed([t for t, _, _ in FEEL])
SEV = {"info": 0, "green": 0, "amber": 1, "red": 2}
res = []
for (t, exp, lang), v in zip(FEEL, FV):
    got, matched, sc = B.classify(pid, t, qvec=v)
    res.append((t, exp, got, lang, matched, sc))
lines = {k: [w for w in getattr(B, "DEFAULT_" + k.upper())] for k in ("warnings", "watch", "normal")}
def base_feel(t):
    for k, col in (("warnings", "red"), ("watch", "amber")):
        if any(words(l) & words(t) for l in lines[k]):
            return col
    return "green"
reds = [r for r in res if r[1] == "red"]
red_recall = sum(1 for r in reds if r[2] == "red") / len(reds)
base_red_recall = sum(1 for r in reds if base_feel(r[0]) == "red") / len(reds)
greens = [r for r in res if r[1] == "green"]
false_alarm = sum(1 for r in greens if r[2] == "red") / len(greens)
exact = sum(1 for r in res if r[1] == r[2]) / len(res)
safe = sum(1 for r in res if SEV[r[2]] >= SEV[r[1]]) / len(res)

# ---------------- report ----------------
tp, fp, fn, p, r, f = prf(B.OVERLAP_T)
btp, bfp, bfn, bp, br, bf = prf(best_th)
out = [f"# PulseHome evaluation (BharatGen Param 2 Embedding)\n",
       "Test sets are small and hand-written by the team (English, Hindi, Marathi, Hinglish). "
       "They show the approach works; they are not clinical validation.\n",
       "## 1. Duplicate therapy across doctors (same condition, different words)",
       f"- {len(SAME)} same-condition pairs, {len(DIFF)} different-condition pairs",
       f"- **Param 2 @ threshold {B.OVERLAP_T:.2f}:** caught {tp}/{len(SAME)} duplicates, {fp} false warnings",
       f"- **Best threshold on this set {best_th:.2f}:** caught {btp}/{len(SAME)}, {bfp} false warnings (F1 {bf:.2f})",
       f"- **No-AI keyword baseline:** caught {base_hits}/{len(SAME)}, {base_fp} false warnings\n",
       "| Pair | Same? | Param 2 similarity |", "|---|---|---|"]
out += [f"| {a} / {b} | {'yes' if y else 'no'} | {s:.3f} |" for s, y, a, b in sorted(scores, reverse=True)]
out += ["\n## 2. Ask about your medicines (top answer correct)",
        f"- **Param 2:** {qa_ok}/{len(QA)} correct", f"- **No-AI keyword baseline:** {qa_base}/{len(QA)} correct\n",
        "| Language | Question | Param 2 answer | OK |", "|---|---|---|---|"]
out += [f"| {l} | {q} | {t} | {'✅' if ok else '❌'} |" for l, q, t, ok in qa_detail]
ans = [r for r in app_rows if r[2] == "answerable"]
out += ["\n## 2b. Ask - what the app actually shows (with abstain gates)",
        f"- Answerable questions: {sum(1 for r in ans if r[5])}/{len(ans)} answered correctly, "
        f"{sum(1 for r in ans if r[3] == 'answer' and not r[5])} answered wrongly, "
        f"{sum(1 for r in ans if r[3] in ('ambiguous', 'not_found'))} clarification/abstain",
        f"- Questions it should refuse: {sum(1 for r in app_rows if r[2] == 'should refuse' and r[5])}/{len(UNSUPPORTED)} refused",
        f"- Gates: ASK_MIN {B.ASK_MIN}, ASK_TIE {B.ASK_TIE}\n",
        "| Language | Question | Expected | App status | Line shown | OK |", "|---|---|---|---|---|---|"]
out += [f"| {l} | {q} | {x} | {s} | {t} | {'✅' if ok else '❌'} |" for l, q, x, s, t, ok in app_rows]
out += ["\n## 3. How do you feel (danger signs)",
        f"- **Danger recall (most important):** Param 2 caught {sum(1 for x in reds if x[2]=='red')}/{len(reds)} "
        f"({red_recall:.0%}); keyword baseline {base_red_recall:.0%}",
        f"- False alarms on 'feeling fine' messages: {false_alarm:.0%}",
        f"- Exact colour: {exact:.0%} · Safe (same or more cautious than expected): {safe:.0%}\n",
        "| Language | Message | Expected | Param 2 | Matched line | Score |", "|---|---|---|---|---|---|"]
out += [f"| {l} | {t} | {e} | {g} | {m} | {s:.3f} |" for t, e, g, l, m, s in res]
pass
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_results.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out[:13]))
print(f"\nASK: Param 2 {qa_ok}/{len(QA)} vs baseline {qa_base}/{len(QA)}")
print(f"ASK in app (with gates): correct {sum(1 for r in ans if r[5])}/{len(ans)}, wrong {sum(1 for r in ans if r[3]=='answer' and not r[5])}, "
      f"abstain/clarify {sum(1 for r in ans if r[3] in ('ambiguous','not_found'))}; refused {sum(1 for r in app_rows if r[2]=='should refuse' and r[5])}/{len(UNSUPPORTED)} unsupported")
print(f"FEEL: danger recall {red_recall:.0%} (baseline {base_red_recall:.0%}), false alarms {false_alarm:.0%}, exact {exact:.0%}, safe {safe:.0%}")
print(f"\nSuggested OVERLAP_T = {best_th:.2f}   (full table in evaluation/eval_results.md)")
os.remove(B.DB)

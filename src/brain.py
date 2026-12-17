"""PulseHome brain - one medicine list across many doctors, for elderly patients in India.

AI BOUNDARY: the ONLY model used is BharatGen Param 2 Embedding, and every call goes through embed() below.
embed() is called by:
  A. create_prescription()  - issue: ONE batch with every medicine purpose ("Medicine used for {purpose}")
                              + every approved line (dose sentence, notes, follow-up, warnings)
  B. check_overlaps()       - review a draft: ONE batch with the new purposes (+ any old purpose missing a vector)
  C. answer()               - find an instruction: the patient's question, once
  D. analyse() / report()   - report a concern: the patient's report, once (cached for the follow-up step)
  E. seed_demo() / evaluate.py use the same function.
Everything else (schedule, doses, adherence, ingredient rule, permissions, alerts) is ordinary code.
Nothing is ever generated: every answer shown is a line a doctor wrote."""
import os, re, json, time, sqlite3, datetime, random, shutil
import requests, numpy as np

URL = "https://api-3cf4b59f.bharatgen.com/v1/embeddings"
MODEL = "param2-embedding"
DB = os.environ.get("PULSEHOME_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulsehome.db")

# Thresholds - trial values, measured by evaluate.py. A score is NOT a probability and NOT proof of anything.
OVERLAP_T = 0.86     # purpose cosine >= this -> "Similar purpose - please review"
MARGIN = 0.08        # report: a warning within this of the best match wins (err towards caution)
LOW_CONF = 0.30      # report: best match below this -> not sure
ASK_MIN = 0.45       # find instruction: best line below this -> "I couldn't find that"
ASK_TIE = 0.02       # find instruction: two different medicines this close -> ask which one

SLOTS = ["morning", "afternoon", "evening", "night"]
SLOT_TIME = {"morning": "08:00", "afternoon": "13:00", "evening": "18:00", "night": "21:00"}
GRACE_HOURS = 2      # after this a dose not marked is "not confirmed" (absence of a tap is not proof it was missed)
PALETTE = ["#00AEAA", "#F5A524", "#8B7CF6", "#FF6B9A", "#4CC9F0", "#90BE6D", "#F94144", "#F8961E"]
EMERGENCY = "For an emergency in India, call 112 now. Do not wait for the app. An in-app alert cannot guarantee a response."
NOT_FOUND = "I couldn't find that in your current prescription. Please check with your doctor or pharmacist."
BANNER = "Fictional data • Prototype • Not for clinical use"
# Pre-filled, editable doctor-authored lines (demo content written by the team - NOT medical advice).
DEFAULT_WARNINGS = ["Dizziness, fainting or falling", "Rash, itching or swelling of face, lips or tongue",
                    "Difficulty in breathing or chest pain", "Sweating, shaking and confusion (very low sugar)",
                    "Vomiting blood or black stools"]
DEFAULT_WATCH = ["Mild stomach upset or acidity after medicines", "Feeling sleepy or tired after medicines",
                 "Forgot to take medicines for a day", "Mild headache"]
DEFAULT_NORMAL = ["Feeling fine and taking medicines on time", "Slept well and ate normally"]

# ---------------------------------------------------------------- time (Asia/Kolkata)
try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo("Asia/Kolkata")
except Exception:                                   # pragma: no cover
    _TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_CLOCK = None                                        # tests can freeze the clock

def now():
    return _CLOCK if _CLOCK else datetime.datetime.now(_TZ).replace(tzinfo=None)

def today():
    return now().date().isoformat()

# ---------------------------------------------------------------- the ONLY model call
class EmbeddingError(Exception):
    pass

STATS = {"calls": 0, "texts": 0, "errors": 0, "ms": 0}
_QCACHE = {}

def _key():
    return os.environ.get("BHARATGEN_API_KEY") or os.environ.get("PARAM2_API_KEY") or ""

def embed(texts, retries=2, timeout=30):
    """BharatGen Param 2 Embedding. Returns L2-normalised vectors in input order. Raises EmbeddingError.
    Logs only counts, timing and status - never request bodies or the key."""
    texts = list(texts)
    if not texts:
        return np.zeros((0, 0), dtype=np.float32)
    key = _key()
    if not key:
        raise EmbeddingError("BharatGen API key is not set on the server (BHARATGEN_API_KEY).")
    last = "unknown error"
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            r = requests.post(URL, headers={"Authorization": f"Bearer {key}"},
                              json={"model": MODEL, "input": texts}, timeout=timeout)
        except (requests.Timeout, requests.ConnectionError) as e:
            last = f"network problem ({type(e).__name__})"
            time.sleep(1.5 * (attempt + 1)); continue
        ms = int((time.time() - t0) * 1000)
        print(f"[Param 2] {len(texts)} text(s) · HTTP {r.status_code} · {ms} ms", flush=True)
        if r.status_code in (401, 403):
            STATS["errors"] += 1
            raise EmbeddingError("BharatGen rejected the API key (authentication failed).")
        if r.status_code == 429 or r.status_code >= 500:
            last = f"HTTP {r.status_code}"
            time.sleep(1.5 * (attempt + 1)); continue
        if r.status_code != 200:
            STATS["errors"] += 1
            raise EmbeddingError(f"BharatGen returned HTTP {r.status_code}.")
        try:
            data = r.json()["data"]
        except Exception:
            STATS["errors"] += 1
            raise EmbeddingError("BharatGen response was not valid JSON.")
        if len(data) != len(texts):
            STATS["errors"] += 1
            raise EmbeddingError(f"BharatGen returned {len(data)} vectors for {len(texts)} texts.")
        if all("index" in d for d in data):
            idx = [d["index"] for d in data]
            if sorted(idx) != list(range(len(texts))):
                STATS["errors"] += 1
                raise EmbeddingError("BharatGen response indices are missing or duplicated.")
            data = sorted(data, key=lambda d: d["index"])
        try:
            v = np.array([d["embedding"] for d in data], dtype=np.float32)
        except Exception:
            STATS["errors"] += 1
            raise EmbeddingError("BharatGen vectors have inconsistent dimensions.")
        if v.ndim != 2 or not np.all(np.isfinite(v)):
            STATS["errors"] += 1
            raise EmbeddingError("BharatGen returned invalid numbers.")
        n = np.linalg.norm(v, axis=1, keepdims=True)
        if np.any(n == 0):
            STATS["errors"] += 1
            raise EmbeddingError("BharatGen returned a zero vector.")
        STATS["calls"] += 1; STATS["texts"] += len(texts); STATS["ms"] += ms
        return v / n
    STATS["errors"] += 1
    raise EmbeddingError(f"BharatGen is unavailable right now ({last}). Please try again.")

def embed_query(text):
    """One patient query, cached briefly so a follow-up step does not call the model twice."""
    if text not in _QCACHE:
        if len(_QCACHE) > 200:
            _QCACHE.clear()
        _QCACHE[text] = embed([text])[0]
    return _QCACHE[text]

# ---------------------------------------------------------------- database
def db():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    return c

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT, age INTEGER, phone TEXT,
  history TEXT, caregiver_name TEXT, caregiver_phone TEXT, family_access INTEGER DEFAULT 0, created_at TEXT);
CREATE TABLE IF NOT EXISTS prescriptions (id INTEGER PRIMARY KEY, patient_id INTEGER, doctor TEXT, diagnosis TEXT,
  notes TEXT, next_visit TEXT, active INTEGER DEFAULT 1, created_at TEXT);
CREATE TABLE IF NOT EXISTS meds (id INTEGER PRIMARY KEY, rx_id INTEGER, patient_id INTEGER, name TEXT, purpose TEXT,
  dose TEXT, slots TEXT, food TEXT, days INTEGER, start_date TEXT, colour TEXT, emb TEXT);
CREATE TABLE IF NOT EXISTS dose_log (id INTEGER PRIMARY KEY, med_id INTEGER, date TEXT, slot TEXT, by_whom TEXT, ts TEXT,
  UNIQUE(med_id, date, slot));
CREATE TABLE IF NOT EXISTS rx_lines (id INTEGER PRIMARY KEY, patient_id INTEGER, rx_id INTEGER, type TEXT, text TEXT, emb TEXT);
CREATE TABLE IF NOT EXISTS checkins (id INTEGER PRIMARY KEY, patient_id INTEGER, created_at TEXT, patient_text TEXT,
  colour TEXT, matched_line TEXT, score REAL, reason TEXT);
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, patient_id INTEGER, kind TEXT, sent_to TEXT, message TEXT,
  status TEXT DEFAULT 'unread', created_at TEXT, UNIQUE(patient_id, kind, message));
CREATE TABLE IF NOT EXISTS overlap_reviews (id INTEGER PRIMARY KEY, patient_id INTEGER, rx_id INTEGER, rule TEXT,
  new_med TEXT, old_med TEXT, old_doctor TEXT, score REAL, reason TEXT, doctor TEXT, created_at TEXT);
"""
MIGRATIONS = [  # non-destructive: only ADD COLUMN
    ("patients", "fam_view", "INTEGER DEFAULT 0"), ("patients", "fam_record", "INTEGER DEFAULT 0"),
    ("patients", "fam_alerts", "INTEGER DEFAULT 0"),
    ("prescriptions", "start_date", "TEXT"), ("prescriptions", "stopped_at", "TEXT"),
    ("meds", "ingredients", "TEXT"), ("meds", "quantity", "INTEGER"),
    ("rx_lines", "med_name", "TEXT"), ("rx_lines", "priority", "TEXT"),
    ("alerts", "ack_by", "TEXT"), ("alerts", "ack_at", "TEXT"),
]

def init_db():
    c = db()
    c.executescript(SCHEMA)
    for table, col, decl in MIGRATIONS:
        cols = [r["name"] for r in c.execute(f"PRAGMA table_info({table})")]
        if col not in cols:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
            if table == "patients" and col in ("fam_view", "fam_alerts"):   # carry over the old single switch
                c.execute(f"UPDATE patients SET {col}=family_access")
    c.commit(); c.close()

# ---------------------------------------------------------------- patients & permissions
def new_code(c):
    while True:
        code = "PH-%04d" % random.SystemRandom().randint(0, 9999)
        if not c.execute("SELECT 1 FROM patients WHERE code=?", (code,)).fetchone():
            return code

def create_patient(name, age, phone, history, caregiver_name, caregiver_phone):
    if not str(name).strip():
        raise ValueError("Patient name is required")
    c = db(); code = new_code(c)
    c.execute("INSERT INTO patients (code,name,age,phone,history,caregiver_name,caregiver_phone,created_at) VALUES (?,?,?,?,?,?,?,?)",
              (code, name.strip(), age, phone, history, caregiver_name, caregiver_phone, now().isoformat(timespec="seconds")))
    c.commit(); c.close()
    return code

def patient_by_code(code):
    c = db(); r = c.execute("SELECT * FROM patients WHERE code=?", (str(code).strip().upper(),)).fetchone(); c.close()
    return r

def patient(pid):
    c = db(); r = c.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone(); c.close()
    return r

def perms(pid):
    """Read fresh on every request, so a revocation applies to an already open family session at once."""
    p = patient(pid)
    return {"view": bool(p["fam_view"]), "record": bool(p["fam_view"] and p["fam_record"]),
            "alerts": bool(p["fam_view"] and p["fam_alerts"])} if p else {"view": False, "record": False, "alerts": False}

def set_perms(pid, view, record, alerts):
    c = db()
    c.execute("UPDATE patients SET fam_view=?, fam_record=?, fam_alerts=?, family_access=? WHERE id=?",
              (int(view), int(view and record), int(view and alerts), int(view), pid))
    c.commit(); c.close()

# ---------------------------------------------------------------- prescriptions
def norm_ings(s):
    """Explicit active ingredients only ('Demoazole 5 mg + Democillin'). Never inferred from brand names."""
    out = set()
    for part in re.split(r"[+,;/]|\band\b", str(s or "").lower()):
        part = re.sub(r"\d+(\.\d+)?\s*(mg|mcg|g|ml|iu|%)\b", "", part)
        part = re.sub(r"\s+", " ", part).strip(" .-")
        if part:
            out.add(part)
    return out

def purpose_text(purpose):
    return f"Medicine used for {purpose}"      # same symmetric format on both sides of the comparison

def med_sentence(m):
    w = [s for s in SLOTS if s in m["slots"]]
    when = "4 times a day" if len(w) == 4 else "in the " + (" and ".join(w) if len(w) < 3 else ", ".join(w[:-1]) + " and " + w[-1])
    s = f"Take {m['name']} {m['dose']} {when}"
    if m.get("food"):
        s += f", {m['food']}"
    if m.get("purpose"):
        s += f", for {m['purpose']}"
    return s + f", for {m['days']} days"

def validate(doctor, meds, start_date, next_visit):
    errs = []
    if not str(doctor).strip() or str(doctor).strip().lower() in ("dr.", "dr"):
        errs.append("Prescriber name is required.")
    if not meds:
        errs.append("Add at least one medicine.")
    for m in meds:
        n = m.get("name") or "(unnamed)"
        if not m.get("name"): errs.append("Every row needs a medicine name.")
        if not m.get("purpose"): errs.append(f"{n}: 'For' (purpose) is required - it is used for the safety review.")
        if not m.get("dose"): errs.append(f"{n}: dose is required.")
        if not m.get("slots"): errs.append(f"{n}: select at least one time.")
        if not (1 <= int(m.get("days") or 0) <= 365): errs.append(f"{n}: days must be 1-365.")
        q = m.get("quantity")
        if q is not None and int(q) < 0: errs.append(f"{n}: quantity cannot be negative.")
    if start_date and next_visit and next_visit < start_date:
        errs.append("Next visit cannot be before the start date.")
    if errs:
        raise ValueError(" ".join(errs))

def active_rxs(pid):
    c = db(); r = c.execute("SELECT * FROM prescriptions WHERE patient_id=? AND active=1 ORDER BY id DESC", (pid,)).fetchall(); c.close()
    return r

def rx_history(pid):
    c = db(); r = c.execute("SELECT * FROM prescriptions WHERE patient_id=? ORDER BY id DESC", (pid,)).fetchall(); c.close()
    return r

def rx_meds(rx_id):
    c = db(); r = c.execute("SELECT * FROM meds WHERE rx_id=?", (rx_id,)).fetchall(); c.close()
    return r

def active_meds(pid, exclude_doctor=None):
    c = db()
    rows = c.execute("SELECT m.*, p.doctor, p.created_at AS rx_date FROM meds m JOIN prescriptions p ON m.rx_id=p.id "
                     "WHERE m.patient_id=? AND p.active=1", (pid,)).fetchall()
    c.close()
    if exclude_doctor:
        rows = [r for r in rows if r["doctor"].strip().lower() != exclude_doctor.strip().lower()]
    return rows

def check_overlaps(pid, doctor, meds):
    """Review overlaps only. Two independent rules:
       1. shared explicit active ingredient (plain code, no AI)
       2. similar purpose across wording/languages (Param 2 cosine >= OVERLAP_T)
    Compares with active medicines from OTHER doctors and within the draft. Never blocks or changes treatment."""
    meds = [m for m in meds if m.get("name")]
    old = active_meds(pid, exclude_doctor=doctor)
    flags, unverified, err = [], [m["name"] for m in meds if not norm_ings(m.get("ingredients"))], ""
    others = [("old", o) for o in old]

    def add(rule, m, o, score, competitor=None):
        old_doc = o["doctor"] if isinstance(o, sqlite3.Row) else f"{doctor} (this draft)"
        sig = f"{rule}|{m['name']}|{o['name']}|{old_doc}".lower()
        if sig not in [f["sig"] for f in flags]:
            flags.append({"sig": sig, "rule": rule, "new": dict(name=m["name"], purpose=m.get("purpose"), ingredients=m.get("ingredients")),
                          "old": dict(name=o["name"], purpose=o["purpose"], ingredients=o["ingredients"] if "ingredients" in o.keys() else o.get("ingredients"),
                                      doctor=old_doc, date=(o["rx_date"][:10] if isinstance(o, sqlite3.Row) else "draft")),
                          "score": None if score is None else round(score, 3), "threshold": OVERLAP_T, "competitor": competitor})

    # rule 1: shared ingredient
    for i, m in enumerate(meds):
        mi = norm_ings(m.get("ingredients"))
        for o in old:
            shared = mi & norm_ings(o["ingredients"])
            if shared:
                add("Shared active ingredient: " + ", ".join(sorted(shared)), m, o, None)
        for m2 in meds[i + 1:]:
            shared = mi & norm_ings(m2.get("ingredients"))
            if shared:
                add("Shared active ingredient: " + ", ".join(sorted(shared)), m, m2, None)
    # rule 2: similar purpose (Param 2)
    semantic_ok = True
    try:
        need_old = [o for o in old if not o["emb"]]
        vecs = embed([purpose_text(m["purpose"]) for m in meds] + [purpose_text(o["purpose"] or o["name"]) for o in need_old]) if meds else []
        new_v = vecs[:len(meds)]
        old_v = {o["id"]: (np.array(json.loads(o["emb"]), dtype=np.float32) if o["emb"] else None) for o in old}
        for o, v in zip(need_old, vecs[len(meds):]):
            old_v[o["id"]] = v
        for i, m in enumerate(meds):
            cands = [(float(new_v[i] @ old_v[o["id"]]), o) for o in old] + \
                    [(float(new_v[i] @ new_v[j]), meds[j]) for j in range(len(meds)) if j != i]
            cands.sort(key=lambda x: -x[0])
            for k, (sc, o) in enumerate(cands):
                if sc >= OVERLAP_T:
                    if not isinstance(o, sqlite3.Row) and meds.index(o) < i:
                        continue                                  # within-draft pair already reported
                    comp = None
                    if len(cands) > 1:
                        alt = cands[1] if k == 0 else cands[0]
                        comp = f"{alt[1]['name']} ({alt[0]:.3f})"
                    add("Similar purpose - please review", m, o, sc, comp)
    except EmbeddingError as e:
        semantic_ok, err = False, str(e)
    return {"flags": flags, "unverified": unverified, "semantic_ok": semantic_ok, "error": err}

class ReviewRequired(Exception):
    def __init__(self, result):
        super().__init__("Every flag needs a decision before issuing.")
        self.result = result

def create_prescription(pid, doctor, diagnosis, notes, next_visit, meds, warnings, watch, normal,
                        decisions=None, start_date=None):
    """Server-side: validates, re-runs the overlap review and refuses to issue unless every current flag has a
    recorded reason and the semantic review completed. The same doctor's previous order is closed (history kept)."""
    start_date = start_date or today()
    validate(doctor, meds, start_date, next_visit)
    decisions = {k: v.strip() for k, v in (decisions or {}).items() if v and v.strip()}
    review = check_overlaps(pid, doctor, meds)
    if not review["semantic_ok"]:
        raise EmbeddingError("Not issued: the similar-purpose review could not run. " + review["error"])
    if any(f["sig"] not in decisions for f in review["flags"]):
        raise ReviewRequired(review)
    lines = [("instruction", med_sentence(m), m["name"], None) for m in meds]
    if next_visit:
        lines.append(("instruction", f"Next appointment with {doctor} on {next_visit}", None, None))
    lines += [("instruction", n.strip(), None, None) for n in (notes or "").splitlines() if n.strip()]
    lines += [("warning", w.strip(), None, "red") for w in warnings if w.strip()]
    lines += [("watch", w.strip(), None, "yellow") for w in watch if w.strip()]
    lines += [("normal", w.strip(), None, "green") for w in normal if w.strip()]
    vecs = embed([purpose_text(m["purpose"]) for m in meds] + [l[1] for l in lines])   # ONE batch; mapped by index
    c = db()
    try:
        c.execute("BEGIN IMMEDIATE")
        olds = [r["id"] for r in c.execute("SELECT id FROM prescriptions WHERE patient_id=? AND active=1 AND lower(trim(doctor))=?",
                                             (pid, doctor.strip().lower()))]
        for o in olds:
            c.execute("UPDATE prescriptions SET active=0, stopped_at=? WHERE id=?", (today(), o))
            c.execute("DELETE FROM rx_lines WHERE rx_id=?", (o,))      # search covers current orders only
        rx = c.execute("INSERT INTO prescriptions (patient_id,doctor,diagnosis,notes,next_visit,created_at,start_date) VALUES (?,?,?,?,?,?,?)",
                       (pid, doctor.strip(), diagnosis, notes, next_visit, now().isoformat(timespec="seconds"), start_date)).lastrowid
        n_old = c.execute("SELECT COUNT(*) FROM meds WHERE patient_id=?", (pid,)).fetchone()[0]
        for i, m in enumerate(meds):
            c.execute("INSERT INTO meds (rx_id,patient_id,name,purpose,dose,slots,food,days,start_date,colour,emb,ingredients,quantity) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (rx, pid, m["name"], m["purpose"], m["dose"], ",".join(m["slots"]), m.get("food") or "", int(m["days"]),
                       start_date, PALETTE[(n_old + i) % len(PALETTE)], json.dumps(vecs[i].tolist()),
                       m.get("ingredients") or "", m.get("quantity")))
        for (t, x, med, pr), v in zip(lines, vecs[len(meds):]):
            c.execute("INSERT INTO rx_lines (patient_id,rx_id,type,text,emb,med_name,priority) VALUES (?,?,?,?,?,?,?)",
                      (pid, rx, t, x, json.dumps(v.tolist()), med, pr))
        for f in review["flags"]:
            c.execute("INSERT INTO overlap_reviews (patient_id,rx_id,rule,new_med,old_med,old_doctor,score,reason,doctor,created_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?)", (pid, rx, f["rule"], f["new"]["name"], f["old"]["name"], f["old"]["doctor"],
                                                      f["score"], decisions[f["sig"]], doctor.strip(), now().isoformat(timespec="seconds")))
        c.commit()
    except Exception:
        c.rollback(); raise
    finally:
        c.close()
    return rx

def stop_prescription(rx_id, doctor):
    """Only the issuing clinician can stop their own order. History is kept; future slots end today."""
    c = db()
    rx = c.execute("SELECT * FROM prescriptions WHERE id=?", (rx_id,)).fetchone()
    if not rx or rx["doctor"].strip().lower() != str(doctor).strip().lower() or not rx["active"]:
        c.close(); return False
    c.execute("UPDATE prescriptions SET active=0, stopped_at=? WHERE id=?", (today(), rx_id))
    c.execute("DELETE FROM rx_lines WHERE rx_id=?", (rx_id,))
    c.commit(); c.close()
    return True

def reviews(pid):
    c = db(); r = c.execute("SELECT * FROM overlap_reviews WHERE patient_id=? ORDER BY id DESC", (pid,)).fetchall(); c.close()
    return r

# ---------------------------------------------------------------- schedule, doses, adherence (no AI)
def end_date(m):
    return datetime.date.fromisoformat(m["start_date"]) + datetime.timedelta(days=int(m["days"]) - 1)   # inclusive

def days_left(m):
    d = now().date()
    if d > end_date(m):
        return 0
    return (end_date(m) - max(d, datetime.date.fromisoformat(m["start_date"]))).days + 1

def dose_record(med_id, date, slot):
    c = db(); t = c.execute("SELECT * FROM dose_log WHERE med_id=? AND date=? AND slot=?", (med_id, date, slot)).fetchone(); c.close()
    return t

def slot_status(m, date, slot):
    t = dose_record(m["id"], date, slot)
    if t:
        return "taken", t
    due = datetime.datetime.fromisoformat(f"{date}T{SLOT_TIME[slot]}")
    if now() > due + datetime.timedelta(hours=GRACE_HOURS):
        return "unconfirmed", None          # not marked - NOT proof the dose was missed
    return ("due" if now() >= due else "upcoming"), None

def mark_taken(med_id, slot, by_whom, date=None):
    """Exactly once per (medicine, local date, slot): enforced by a UNIQUE key inside a transaction.
    Returns True if recorded now, False if it was already recorded."""
    c = db()
    try:
        cur = c.execute("INSERT OR IGNORE INTO dose_log (med_id,date,slot,by_whom,ts) VALUES (?,?,?,?,?)",
                        (med_id, date or today(), slot, by_whom, now().isoformat(timespec="seconds")))
        c.commit()
        return cur.rowcount == 1
    finally:
        c.close()

def today_schedule(pid):
    out = {s: [] for s in SLOTS}
    d = now().date()
    for m in active_meds(pid):
        if not (datetime.date.fromisoformat(m["start_date"]) <= d <= end_date(m)):
            continue
        for s in m["slots"].split(","):
            if s in out:
                st, rec = slot_status(m, today(), s)
                out[s].append((m, st, rec))
    return out

def next_due(pid):
    for s in SLOTS:
        for m, st, _ in today_schedule(pid)[s]:
            if st in ("due", "upcoming"):
                return s, m, st
    return None

def adherence(pid, days=7):
    """Recorded adherence: unique taken doses / scheduled doses already due, in the last `days` days.
    Future slots and slots outside the course are excluded. Returns (pct or None, taken, due)."""
    total = taken = 0
    d0 = now().date() - datetime.timedelta(days=days - 1)
    for m in active_meds(pid):
        start, end = datetime.date.fromisoformat(m["start_date"]), end_date(m)
        d = max(start, d0)
        while d <= min(end, now().date()):
            for s in m["slots"].split(","):
                due = datetime.datetime.fromisoformat(f"{d.isoformat()}T{SLOT_TIME[s]}")
                if due <= now():
                    total += 1
                    taken += dose_record(m["id"], d.isoformat(), s) is not None
            d += datetime.timedelta(days=1)
    return (round(100 * taken / total, 1) if total else None), taken, total

def stock_estimate(m):
    """Only from a known supplied quantity and recorded doses. None if supply unknown."""
    if m["quantity"] in (None, ""):
        return None
    c = db(); used = c.execute("SELECT COUNT(*) FROM dose_log WHERE med_id=?", (m["id"],)).fetchone()[0]; c.close()
    per_day = len(m["slots"].split(","))
    left = max(0, int(m["quantity"]) - used)
    return left, left // per_day if per_day else None

# ---------------------------------------------------------------- alerts
def add_alert(pid, kind, sent_to, message):
    c = db()
    c.execute("INSERT OR IGNORE INTO alerts (patient_id,kind,sent_to,message,created_at) VALUES (?,?,?,?,?)",
              (pid, kind, sent_to, message, now().isoformat(timespec="seconds")))
    c.commit(); c.close()

def recipients(pid, colour):
    fam = perms(pid)["alerts"]
    if colour == "red":
        return "doctor + family" if fam else "doctor"
    return "family + doctor review" if fam else "doctor review"

def refresh_alerts(pid):
    """Idempotent: 'not confirmed' doses and low known stock."""
    fam = perms(pid)["alerts"]
    for s, items in today_schedule(pid).items():
        for m, st, _ in items:
            if st == "unconfirmed":
                add_alert(pid, "unconfirmed", "family" if fam else "patient",
                          f"Not marked taken: {m['name']} {m['dose']} ({s}, {today()})")
    for m in active_meds(pid):
        est = stock_estimate(m)
        if est and est[1] is not None and est[1] <= 3:
            add_alert(pid, "refill", "family" if fam else "patient", f"Estimated stock low: {m['name']} - about {est[1]} day(s) left")

def alerts(pid, for_family=False):
    c = db(); r = c.execute("SELECT * FROM alerts WHERE patient_id=? ORDER BY id DESC", (pid,)).fetchall(); c.close()
    if for_family:
        r = [a for a in r if "family" in a["sent_to"]]
    return r

def ack_alert(alert_id, doctor):
    c = db()
    c.execute("UPDATE alerts SET status='acknowledged', ack_by=?, ack_at=? WHERE id=? AND status!='acknowledged'",
              (doctor, now().isoformat(timespec="seconds"), alert_id))
    c.commit(); c.close()

# ---------------------------------------------------------------- C. find an instruction
DOSE_CHANGE = re.compile(r"double|skip|extra dose|two tablets|stop (the|my)|band kar|chhod|zyada|kam kar|dose (badha|ghata|change)"
                         r"|बंद कर|छोड़|ज़्यादा|डबल|बंद कर", re.I)

def load_lines(pid, types):
    c = db()
    q = ("SELECT l.*, p.doctor, p.created_at AS rx_date FROM rx_lines l JOIN prescriptions p ON l.rx_id=p.id "
         "WHERE l.patient_id=? AND p.active=1 AND l.type IN (%s)" % ",".join("?" * len(types)))
    rows = c.execute(q, (pid, *types)).fetchall(); c.close()
    if not rows:
        return rows, None
    return rows, np.array([json.loads(r["emb"]) for r in rows], dtype=np.float32)

def answer(pid, question, qvec=None):
    """status: answer | ambiguous | not_found | refer. Lines are returned verbatim, never generated."""
    if DOSE_CHANGE.search(question):
        return {"status": "refer", "message": "Changing, skipping or doubling a dose must be decided by your doctor. "
                                              "Please check with your doctor or pharmacist.", "lines": []}
    rows, M = load_lines(pid, ("instruction",))
    if M is None:
        return {"status": "not_found", "message": NOT_FOUND, "lines": []}
    sims = M @ (embed_query(question) if qvec is None else qvec)
    order = list(np.argsort(-sims))
    lines = [dict(text=rows[i]["text"], doctor=rows[i]["doctor"], date=rows[i]["rx_date"][:10], med=rows[i]["med_name"],
                  score=round(float(sims[i]), 3)) for i in order[:3]]
    top = float(sims[order[0]]); second = float(sims[order[1]]) if len(order) > 1 else -1
    if top < ASK_MIN:
        return {"status": "not_found", "message": NOT_FOUND, "lines": lines, "top": top, "second": second}
    if len(order) > 1 and top - second < ASK_TIE and rows[order[0]]["med_name"] != rows[order[1]]["med_name"]:
        return {"status": "ambiguous", "message": "Two lines match almost equally. Which medicine do you mean?",
                "lines": lines[:2], "top": top, "second": second}
    return {"status": "answer", "message": "", "lines": lines[:1], "top": top, "second": second}

# ---------------------------------------------------------------- D. report a concern
QUESTION = re.compile(r"\?|\b(kab|kya|kaun|kaunsi|kaunse|kitna|kitni|kitne|kaise|kahan|when|what|which|how|can i|should i|do i)\b"
                      r"|कब|क्या|कौन|कितन|कैसे|कधी|काय|कोणत|किती|कसे", re.I)
LEVEL = {"warning": "red", "watch": "amber", "normal": "green"}

def analyse(pid, text, qvec=None, ignore_instructions=False):
    """Pure decision support, nothing saved. Returns the closest doctor-authored lines and a suggested level."""
    q = embed_query(text) if qvec is None else qvec
    types = ("normal", "watch", "warning") if ignore_instructions else ("normal", "watch", "warning", "instruction")
    rows, M = load_lines(pid, types)
    if M is None or not any(r["type"] != "instruction" for r in rows):
        return {"level": "review", "line": "No doctor-authored warning lines yet", "score": 0.0, "question_like": False, "scores": {}}
    seen, keep = set(), []
    for i, r in enumerate(rows):
        if (r["type"], r["text"]) not in seen:
            seen.add((r["type"], r["text"])); keep.append(i)
    rows, M = [rows[i] for i in keep], M[keep]
    sims = M @ q
    best = {}
    for i, r in enumerate(rows):
        if r["type"] not in best or sims[i] > sims[best[r["type"]]]:
            best[r["type"]] = i
    top_i = int(np.argmax(sims)); top = float(sims[top_i])
    sc = {t: round(float(sims[i]), 3) for t, i in best.items()}
    question_like = (not ignore_instructions) and (rows[top_i]["type"] == "instruction" or bool(QUESTION.search(text)))
    if "warning" in best and sims[best["warning"]] >= top - MARGIN:
        level = "red"; i = best["warning"]
    elif "watch" in best and sims[best["watch"]] >= top - MARGIN:
        level = "amber"; i = best["watch"]
    elif "normal" in best and top >= LOW_CONF and rows[top_i]["type"] in ("normal", "instruction"):
        level = "green"; i = best["normal"]
    else:
        level = "review"; i = top_i
    out = {"level": level, "line": rows[i]["text"], "score": round(float(sims[i]), 3), "question_like": question_like,
           "scores": sc, "top_type": rows[top_i]["type"], "top_line": rows[top_i]["text"], "top": round(top, 3)}
    if "instruction" in best:
        out["instruction"] = rows[best["instruction"]]["text"]
    return out

def classify(pid, text, qvec=None):
    """For evaluate.py: the concern path decision -> (colour, matched_line, score)."""
    a = analyse(pid, text, qvec=qvec, ignore_instructions=True)
    return ({"review": "amber"}.get(a["level"], a["level"]), a["line"], a["score"])

def save_report(pid, text, colour, matched="", score=None, reason=""):
    c = db()
    rid = c.execute("INSERT INTO checkins (patient_id,created_at,patient_text,colour,matched_line,score,reason) VALUES (?,?,?,?,?,?,?)",
                    (pid, now().isoformat(timespec="seconds"), text, colour, matched, score, reason)).lastrowid
    c.commit(); c.close()
    return rid

def update_report(rid, colour, matched, score, reason):
    c = db(); c.execute("UPDATE checkins SET colour=?, matched_line=?, score=?, reason=? WHERE id=?",
                        (colour, matched, score, reason, rid)); c.commit(); c.close()

def submit_report(pid, text):
    """Step 1. The report text + timestamp are saved FIRST, so nothing is lost if BharatGen is down."""
    rid = save_report(pid, text, "pending", "", None, "awaiting analysis")
    try:
        a = analyse(pid, text)
    except EmbeddingError as e:
        update_report(rid, "review", "", None, "Could not analyse (BharatGen unavailable) - saved for doctor review")
        add_alert(pid, "review", recipients(pid, "amber"), f"Report needs human review (analysis unavailable): \"{text}\"")
        return {"id": rid, "step": "saved_unanalysed", "error": str(e)}
    if a["question_like"]:
        update_report(rid, "pending", a.get("instruction", ""), a["score"], "patient choosing: question or concern")
        return {"id": rid, "step": "choose", "analysis": a}
    return {"id": rid, "step": "confirm", "analysis": a}

def as_question(pid, rid, text):
    """Patient confirmed it was only a question: answered from the prescription, recorded, no symptom alarm."""
    update_report(rid, "question", "", None, "patient said: only a question")
    return answer(pid, text)

def as_concern(pid, rid, text):
    a = analyse(pid, text, ignore_instructions=True)
    update_report(rid, "pending", a["line"], a["score"], "awaiting patient confirmation")
    return a

def confirm_report(pid, rid, text, analysis, confirmed):
    """confirmed=True: patient confirms the suggested doctor-authored line. False: 'something else / not sure'."""
    if confirmed and analysis["level"] in ("red", "amber", "green"):
        colour, line = analysis["level"], analysis["line"]
        reason = "patient confirmed the doctor-authored line"
    else:
        colour, line, reason = "review", analysis.get("line", ""), "patient said this does not match - needs human review"
    c = db(); prev = c.execute("SELECT colour FROM checkins WHERE patient_id=? AND id<? AND colour IN ('red','amber','green','review') "
                               "ORDER BY id DESC LIMIT 1", (pid, rid)).fetchone(); c.close()
    if colour == "amber" and prev and prev["colour"] == "amber":
        colour, reason = "red", reason + "; 2 yellow reports in a row - escalated"
    update_report(rid, colour, line, analysis.get("score"), reason)
    if colour == "red":
        add_alert(pid, "red", recipients(pid, "red"), f"URGENT: \"{text}\" -> {line}")
    elif colour in ("amber", "review"):
        add_alert(pid, colour, recipients(pid, "amber"), f"{'YELLOW' if colour == 'amber' else 'REVIEW'}: \"{text}\" -> {line}")
    return colour

def urgent(pid, by_whom):
    """Manual urgent route - works without the model."""
    rid = save_report(pid, f"Manual urgent help request ({by_whom})", "red", "", None, "manual urgent button")
    add_alert(pid, "red", recipients(pid, "red"), f"URGENT: manual help request by {by_whom} at {now():%H:%M}")
    return rid

def latest_colour(pid):
    c = db(); r = c.execute("SELECT colour FROM checkins WHERE patient_id=? AND colour IN ('red','amber','green','review') "
                            "ORDER BY id DESC LIMIT 1", (pid,)).fetchone(); c.close()
    return {"review": "amber"}.get(r["colour"], r["colour"]) if r else None

def reports(pid, n=10):
    c = db(); r = c.execute("SELECT * FROM checkins WHERE patient_id=? ORDER BY id DESC LIMIT ?", (pid, n)).fetchall(); c.close()
    return r

# ---------------------------------------------------------------- doctor triage
def triage(pid):
    al = alerts(pid)
    open_red = sum(1 for a in al if a["kind"] == "red" and a["status"] != "acknowledged")
    open_rev = sum(1 for a in al if a["kind"] in ("amber", "review") and a["status"] != "acknowledged")
    unconf = sum(1 for items in today_schedule(pid).values() for _, s, _ in items if s == "unconfirmed")
    reasons = []
    if open_red: reasons.append(f"{open_red} urgent report(s) not acknowledged")
    if open_rev: reasons.append(f"{open_rev} report(s) awaiting review")
    if unconf: reasons.append(f"{unconf} dose(s) today not confirmed")
    return (open_red, open_rev, unconf), reasons

# ---------------------------------------------------------------- synthetic demo
def seed_demo():
    """Fictional data only. Backs up any existing DB first (never deletes it)."""
    if os.path.exists(DB):
        shutil.move(DB, DB + now().strftime(".bak-%Y%m%d-%H%M%S"))
    init_db()
    d0 = today()
    p1 = patient_by_code(create_patient("Demo Patient (Kamla)", 72, "", "fictional: diabetes, high BP", "Demo Caregiver (Ravi)", ""))
    p2 = patient_by_code(create_patient("Demo Other Patient", 65, "", "fictional", "", ""))
    warn = ["Dizziness, fainting or falling", "Rash, itching or swelling of face, lips or tongue",
            "Difficulty in breathing or chest pain"]
    a = [{"name": "Demo A", "ingredients": "Demoazole", "purpose": "high blood pressure", "dose": "5 mg",
          "slots": ["morning"], "food": "after breakfast", "days": 30, "quantity": 30}]
    create_prescription(p1["id"], "Dr. Demo Rao", "fictional: high BP", "", "", a, warn, ["Mild headache"], ["Feeling fine"], start_date=d0)
    create_prescription(p2["id"], "Dr. Demo Rao", "fictional: high BP", "", "", a, warn, [], [], start_date=d0)
    set_perms(p1["id"], True, True, True)
    return p1["code"], p2["code"]

if __name__ == "__main__":
    import sys
    init_db()
    if len(sys.argv) > 1 and sys.argv[1] == "seed":
        c1, c2 = seed_demo()
        print(f"Synthetic demo ready. Patient code {c1} (shared with caregiver), unrelated patient {c2}.")
    else:
        print("DB ready (" + DB + ")")

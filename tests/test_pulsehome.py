"""Automated tests. Network is stubbed here (allowed in tests only - these are NOT the live evaluation;
see evaluate.py for real Param 2 numbers). Run:  python3 -m pytest -q tests"""
import os, sys, re, json, threading, datetime, hashlib
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import brain as B

CONCEPTS = [r"pressure|\bbp\b|hypertension|रक्तचाप|रक्तदाब", r"sugar|diabetes|मधुमेह|शुगर", r"dizz|chakkar|चक्कर",
            r"lips|होंठ|swelling of face", r"visit|appointment|checkup|भेट", r"breath|saans|सांस"]

def fake_embed(texts, **kw):
    out = []
    for t in texts:
        v = np.zeros(64, dtype=np.float32)
        for i, pat in enumerate(CONCEPTS):
            if re.search(pat, t, re.I):
                v[i] = 1.0
        h = np.frombuffer(hashlib.sha256(t.encode()).digest() * 2, dtype=np.uint8)[:58].astype(np.float32) / 255.0
        v[6:] = h * (0.05 if v[:6].any() else 1.0)
        out.append(v / np.linalg.norm(v))
    return np.array(out)

@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(B, "embed", fake_embed)
    B._QCACHE.clear()
    B._CLOCK = datetime.datetime(2026, 12, 17, 19, 0)     # fixed clock, IST
    B.init_db()
    yield
    B._CLOCK = None

def med(name, purpose, ings="", slots=("morning",), days=30, qty=None):
    return {"name": name, "purpose": purpose, "ingredients": ings, "dose": "1 tab", "slots": list(slots),
            "food": "after food", "days": days, "quantity": qty}

def new_patient():
    return B.patient_by_code(B.create_patient("Test Patient", 70, "", "", "Test Carer", ""))["id"]

def issue(pid, doctor, meds, decisions=None, **kw):
    return B.create_prescription(pid, doctor, "dx", "", "2026-12-31", meds, ["Dizziness, fainting or falling",
                                 "Rash, itching or swelling of face, lips or tongue"], ["Mild headache"], ["Feeling fine"],
                                 decisions=decisions, **kw)

# ------------------------------------------------------------------ doses & adherence
def test_dose_recorded_exactly_once_under_concurrency():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    m = B.active_meds(pid)[0]
    res = []
    ts = [threading.Thread(target=lambda w=w: res.append(B.mark_taken(m["id"], "morning", w))) for w in ("patient", "family")]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert sorted(res) == [False, True]
    c = B.db(); n = c.execute("SELECT COUNT(*) FROM dose_log").fetchone()[0]; c.close()
    assert n == 1

def test_adherence_two_of_three_and_zero_denominator():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "Demoazole", slots=("morning", "afternoon", "evening"))])
    m = B.active_meds(pid)[0]
    B.mark_taken(m["id"], "morning", "patient"); B.mark_taken(m["id"], "afternoon", "patient")
    assert B.adherence(pid, 7) == (66.7, 2, 3)
    B._CLOCK = datetime.datetime(2026, 12, 17, 7, 0)
    assert B.adherence(pid, 7) == (None, 0, 0)

def test_unmarked_dose_is_unconfirmed_not_missed():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "x", slots=("morning", "night"))])
    sch = B.today_schedule(pid)
    assert sch["morning"][0][1] == "unconfirmed" and sch["night"][0][1] == "upcoming"

def test_inclusive_end_date_and_midnight():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "x", days=1)])
    m = B.active_meds(pid)[0]
    assert str(B.end_date(m)) == "2026-12-17" and B.days_left(m) == 1
    B._CLOCK = datetime.datetime(2026, 12, 18, 0, 0, 1)
    assert B.days_left(m) == 0 and all(not v for v in B.today_schedule(pid).values())

def test_stock_only_from_known_supply():
    pid = new_patient()
    issue(pid, "Dr A", [med("Known", "bp", "x", slots=("morning", "night"), qty=10)])
    issue(pid, "Dr B", [med("Unknown", "sugar", "y")])
    k = [m for m in B.active_meds(pid) if m["name"] == "Known"][0]
    u = [m for m in B.active_meds(pid) if m["name"] == "Unknown"][0]
    B.mark_taken(k["id"], "morning", "patient")
    assert B.stock_estimate(k) == (9, 4) and B.stock_estimate(u) is None

# ------------------------------------------------------------------ overlap review
def test_cross_language_similar_purpose_flagged():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    r = B.check_overlaps(pid, "Dr B", [med("Demo C", "उच्च रक्तचाप", "Democarb")])
    assert r["semantic_ok"] and [f["rule"] for f in r["flags"]] == ["Similar purpose - please review"]
    assert r["flags"][0]["old"]["doctor"] == "Dr A" and r["flags"][0]["score"] >= B.OVERLAP_T

def test_shared_ingredient_in_combination_flagged_even_for_different_purpose():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole 5 mg")])
    r = B.check_overlaps(pid, "Dr B", [med("Demo Combo", "kidney care", "Democillin + DEMOAZOLE  10mg")])
    assert any(f["rule"].startswith("Shared active ingredient: demoazole") for f in r["flags"])

def test_unrelated_condition_not_flagged_and_unknown_ingredient_unverified():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    r = B.check_overlaps(pid, "Dr B", [med("Demo B", "blood sugar", "")])
    assert r["flags"] == [] and r["unverified"] == ["Demo B"]

def test_issue_requires_a_decision_per_flag_and_records_it():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    draft = [med("Demo C", "hypertension", "Democarb")]
    with pytest.raises(B.ReviewRequired) as e:
        issue(pid, "Dr B", draft)
    sig = e.value.result["flags"][0]["sig"]
    issue(pid, "Dr B", draft, decisions={sig: "Intentional add-on, BP uncontrolled"})
    rv = B.reviews(pid)
    assert len(rv) == 1 and rv[0]["doctor"] == "Dr B" and "Intentional" in rv[0]["reason"]

def test_stale_decision_does_not_cover_a_changed_draft():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    with pytest.raises(B.ReviewRequired):
        issue(pid, "Dr B", [med("Demo X", "BP", "Demoazole")], decisions={"old|sig": "ok"})

def test_same_doctor_revision_keeps_history_other_doctor_unchanged():
    pid = new_patient()
    issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    issue(pid, "Dr B", [med("Demo B", "blood sugar", "Demoformin")])
    issue(pid, "dr a ", [med("Demo A", "high blood pressure", "Demoazole")])   # revision by same doctor
    assert sorted(m["name"] for m in B.active_meds(pid)) == ["Demo A", "Demo B"]
    assert len(B.rx_history(pid)) == 3 and len(B.active_rxs(pid)) == 2

def test_only_issuing_doctor_can_stop():
    pid = new_patient(); rx = issue(pid, "Dr A", [med("Demo A", "bp", "x")])
    assert B.stop_prescription(rx, "Dr B") is False
    assert B.stop_prescription(rx, "Dr A") is True and B.active_meds(pid) == []

def test_validation_rejects_missing_fields_and_impossible_dates():
    pid = new_patient()
    with pytest.raises(ValueError):
        issue(pid, "Dr A", [med("Demo A", "", "x")])
    with pytest.raises(ValueError):
        B.create_prescription(pid, "Dr A", "", "", "2026-12-01", [med("Demo A", "bp", "x")], [], [], [], start_date="2026-12-17")

def test_semantic_review_failure_blocks_issue_but_ingredient_rule_still_works(monkeypatch):
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "Demoazole")])
    def down(texts, **kw): raise B.EmbeddingError("BharatGen is unavailable right now")
    monkeypatch.setattr(B, "embed", down)
    r = B.check_overlaps(pid, "Dr B", [med("Demo Z", "pain", "Demoazole")])
    assert not r["semantic_ok"] and r["flags"] and r["flags"][0]["rule"].startswith("Shared")
    with pytest.raises(B.EmbeddingError):
        issue(pid, "Dr B", [med("Demo Z", "pain", "Demoazole")])

# ------------------------------------------------------------------ find an instruction
def test_answer_quotes_the_exact_line_and_refuses_otherwise():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "Demoazole")])
    r = B.answer(pid, "BP wali goli kab leni hai?")
    assert r["status"] == "answer" and r["lines"][0]["text"].startswith("Take Demo A 1 tab in the morning")
    assert B.answer(pid, "kya main dawai band kar doon?")["status"] == "refer"
    assert B.answer(pid, "zzzz qqqq")["status"] == "not_found"

def test_other_patient_lines_never_returned():
    p1, p2 = new_patient(), new_patient()
    issue(p1, "Dr A", [med("Secret Med", "high blood pressure", "x")])
    issue(p2, "Dr A", [med("Other Med", "blood sugar", "y")])
    r = B.answer(p2, "BP ki goli?")
    assert all("Secret" not in l["text"] for l in r["lines"])

def test_stopped_order_not_searchable():
    pid = new_patient(); rx = issue(pid, "Dr A", [med("Demo A", "high blood pressure", "x")])
    B.stop_prescription(rx, "Dr A")
    assert B.answer(pid, "BP ki goli?")["status"] == "not_found"

# ------------------------------------------------------------------ report a concern
def test_report_saved_even_when_api_down(monkeypatch):
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "x")])
    def down(texts, **kw): raise B.EmbeddingError("timeout")
    monkeypatch.setattr(B, "embed", down)
    r = B.submit_report(pid, "chakkar aa raha hai")
    assert r["step"] == "saved_unanalysed"
    assert B.reports(pid)[0]["patient_text"] == "chakkar aa raha hai" and B.alerts(pid)[0]["kind"] == "review"

def test_question_in_report_box_asks_and_confirmed_question_does_not_alarm():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "high blood pressure", "x")])
    r = B.submit_report(pid, "next appointment kab hai?")
    assert r["step"] == "choose"
    B.as_question(pid, r["id"], "next appointment kab hai?")
    assert not [a for a in B.alerts(pid) if a["kind"] == "red"]

def test_confirmed_red_alerts_doctor_and_family_only_with_consent():
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "x")])
    r = B.submit_report(pid, "chakkar aa raha hai")
    assert r["step"] == "confirm" and r["analysis"]["level"] == "red"
    B.confirm_report(pid, r["id"], "chakkar aa raha hai", r["analysis"], True)
    assert B.alerts(pid)[0]["sent_to"] == "doctor"                    # sharing starts OFF
    B.set_perms(pid, True, False, True)
    r2 = B.submit_report(pid, "होंठ सूज गए हैं")
    B.confirm_report(pid, r2["id"], "होंठ सूज गए हैं", r2["analysis"], True)
    assert B.alerts(pid)[0]["sent_to"] == "doctor + family"
    assert len(B.alerts(pid, for_family=True)) == 1

def test_not_matching_goes_to_human_review_and_manual_urgent_needs_no_model(monkeypatch):
    pid = new_patient(); issue(pid, "Dr A", [med("Demo A", "bp", "x")])
    r = B.submit_report(pid, "chakkar aa raha hai")
    assert B.confirm_report(pid, r["id"], "chakkar aa raha hai", r["analysis"], False) == "review"
    def down(texts, **kw): raise B.EmbeddingError("down")
    monkeypatch.setattr(B, "embed", down)
    B.urgent(pid, "patient")
    assert B.alerts(pid)[0]["kind"] == "red"

def test_acknowledge_and_duplicate_alert_prevention():
    pid = new_patient()
    B.add_alert(pid, "red", "doctor", "URGENT: x"); B.add_alert(pid, "red", "doctor", "URGENT: x")
    al = B.alerts(pid); assert len(al) == 1
    B.ack_alert(al[0]["id"], "Dr A")
    assert B.alerts(pid)[0]["status"] == "acknowledged" and B.alerts(pid)[0]["ack_by"] == "Dr A"

def test_permission_revocation_applies_immediately():
    pid = new_patient()
    assert B.perms(pid) == {"view": False, "record": False, "alerts": False}
    B.set_perms(pid, True, True, True); assert B.perms(pid)["record"]
    B.set_perms(pid, False, True, True); assert B.perms(pid) == {"view": False, "record": False, "alerts": False}

# ------------------------------------------------------------------ the real embed() client (HTTP stubbed)
class Resp:
    def __init__(self, code, data=None): self.status_code, self._d = code, data
    def json(self): return self._d

def test_embed_validation(monkeypatch, capsys):
    src = sys.modules["brain"]   # the fixture stubbed B.embed; B_real_embed() loads the real client
    good = {"data": [{"index": 1, "embedding": [0, 2]}, {"index": 0, "embedding": [3, 0]}]}
    seq = iter([Resp(200, good), Resp(200, {"data": [{"embedding": [1, 0]}]}), Resp(401), Resp(200, {"data": [{"embedding": [0, 0]}]}),
                Resp(503), Resp(503), Resp(503), Resp(200, {"data": [{"index": 0, "embedding": [1, 0]}, {"index": 0, "embedding": [1, 0]}]})])
    monkeypatch.setattr(src.requests, "post", lambda *a, **k: next(seq))
    monkeypatch.setattr(src.time, "sleep", lambda s: None)
    monkeypatch.setenv("BHARATGEN_API_KEY", "test-key-not-real")
    f = B_real_embed()
    v = f(["a", "b"]); assert np.allclose(v, [[1, 0], [0, 1]])            # out-of-order indices fixed
    with pytest.raises(B.EmbeddingError, match="1 vectors for 2"): f(["a", "b"])
    with pytest.raises(B.EmbeddingError, match="authentication"): f(["a"])
    with pytest.raises(B.EmbeddingError, match="zero vector"): f(["a"])
    with pytest.raises(B.EmbeddingError, match="unavailable"): f(["a"])
    with pytest.raises(B.EmbeddingError, match="indices"): f(["a", "b"])
    monkeypatch.delenv("BHARATGEN_API_KEY"); monkeypatch.delenv("PARAM2_API_KEY", raising=False)
    with pytest.raises(B.EmbeddingError, match="not set"): f(["a"])
    assert "test-key-not-real" not in capsys.readouterr().out

def B_real_embed():
    import importlib.util
    spec = importlib.util.spec_from_file_location("brain_real", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "brain.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.requests, mod.time = B.requests, B.time
    mod.EmbeddingError = B.EmbeddingError
    return mod.embed

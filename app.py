import html, hashlib, json, datetime, math
import pandas as pd, streamlit as st
import brain as B

st.set_page_config(page_title="PulseHome", page_icon="💊", layout="wide")
B.init_db()
E = html.escape
COL = {"green": "#00AEAA", "amber": "#F5A524", "red": "#FF4D4F", "review": "#F5A524", "question": "#4CC9F0",
       "pending": "#888", None: "#555"}
TXT = {"red": "🔴 Urgent", "amber": "🟡 Watch", "green": "🟢 Recorded", "review": "🟡 Needs review",
       "question": "💬 Question", "pending": "⏳ Pending", None: "⚪ No reports"}
ICON = {"morning": "☀️ Morning", "afternoon": "🌤️ Afternoon", "evening": "🌇 Evening", "night": "🌙 Night"}
STATUS = {"taken": ("✅ Taken", "#00AEAA"), "due": ("⏰ Due now", "#F5A524"),
          "unconfirmed": ("⚠️ Not confirmed", "#FF4D4F"), "upcoming": ("🕒 Later today", "#777")}

st.markdown("""<style>
html,body,.stApp{background:#131313;color:#E3E3E3;font-size:20px}
[data-testid="stSidebar"]{background:#0b0b0b}
h1,h2,h3,h4,p,label,li{color:#E3E3E3 !important}
.card{background:#1b1b1b;border:1px solid #2a2a2a;border-radius:16px;padding:14px 18px;margin:8px 0}
.med{border-left:10px solid}
.big{font-size:24px;font-weight:800} .huge{font-size:32px;font-weight:800}
.code{font-size:44px;font-weight:800;color:#00AEAA;letter-spacing:4px}
.muted{color:#a8a8a8;font-size:17px}
.badge{display:inline-block;padding:3px 12px;border-radius:20px;font-weight:700;font-size:17px;color:#131313}
.banner{background:#3a2f00;color:#ffd666;border-radius:10px;padding:6px 12px;font-weight:700;font-size:16px;display:inline-block}
.sos{background:#3b1416;border:1px solid #FF4D4F;border-radius:12px;padding:10px 14px;font-size:18px}
@keyframes draw{from{stroke-dashoffset:1400}to{stroke-dashoffset:0}}
.ecg path{stroke-dasharray:1400;animation:draw linear infinite}
.stButton>button,.stFormSubmitButton>button{background:#00AEAA;color:#131313;border:0;border-radius:12px;font-weight:800;
  font-size:19px;padding:10px 20px;min-height:48px}
.stButton>button:focus,.stFormSubmitButton>button:focus{outline:3px solid #ffd666}
textarea,input{background:#1b1b1b !important;color:#E3E3E3 !important;font-size:19px !important}
table{width:100%;border-collapse:collapse} td,th{padding:6px;border-bottom:1px solid #2a2a2a;text-align:left;vertical-align:top}
@media print{.stApp{background:#fff !important;color:#000 !important} .card{border:1px solid #999}}
</style>""", unsafe_allow_html=True)

def show(h):
    st.markdown(h, unsafe_allow_html=True)

def pulse(colour):
    c = COL.get(colour, "#555"); s = {"green": "3s", "amber": "1.6s", "red": "0.8s"}.get(colour, "4s")
    d = "M0,50"
    for x in (80, 280, 480):
        d += f" L{x},50 L{x+12},30 L{x+22},70 L{x+32},6 L{x+44},94 L{x+56},50"
    show(f'<svg class="ecg" viewBox="0 0 600 100" width="100%" height="50" preserveAspectRatio="none" aria-hidden="true">'
         f'<path d="{d} L600,50" fill="none" stroke="{c}" stroke-width="2.5" style="animation-duration:{s}"/></svg>')

def sos():
    show(f"<div class='sos'>🚑 <b>{E(B.EMERGENCY)}</b></div>")

def rx_card(rx, doctor_view=False, key=""):
    rows = ""
    for m in B.rx_meds(rx["id"]):
        marks = " ".join(ICON[s].split()[0] if s in m["slots"] else "·" for s in B.SLOTS)
        stock = B.stock_estimate(m) if rx["active"] else None
        stock_t = f"<br><span class='muted'>est. {stock[1]} day(s) of stock</span>" if stock else ""
        rows += (f"<tr><td><span style='color:{m['colour']}'>●</span> <b>{E(m['name'])}</b><br>"
                 f"<span class='muted'>{E(m['ingredients'] or 'ingredient not given')} · for {E(m['purpose'] or '?')}</span></td>"
                 f"<td>{E(m['dose'])}</td><td style='font-size:21px'>{marks}</td><td>{E(m['food'] or '')}</td>"
                 f"<td>{m['days']} days<br><span class='muted'>{m['start_date']} → {B.end_date(m)}</span>{stock_t}</td></tr>")
    state = "Active" if rx["active"] else f"Ended {rx['stopped_at'] or ''}"
    show(f"<div class='card'><div class='big'>📄 {E(rx['doctor'])}</div>"
         f"<div class='muted'>Issued {rx['created_at'][:10]} · {E(rx['diagnosis'] or '')} · <b>{state}</b></div>"
         f"<table><tr><th>Medicine</th><th>Dose</th><th>☀️ 🌤️ 🌇 🌙</th><th>Food</th><th>Course</th></tr>{rows}</table>"
         + (f"<p>📝 {E(rx['notes']).replace(chr(10), '<br>')}</p>" if rx["notes"] else "")
         + (f"<p>📅 Next visit: <b>{E(rx['next_visit'])}</b> (separate from course end)</p>" if rx["next_visit"] else "") + "</div>")
    if doctor_view and rx["active"] and doc_name() and doc_name().lower() == rx["doctor"].strip().lower():
        if st.button("Stop this prescription (history is kept)", key=f"stop{key}{rx['id']}"):
            B.stop_prescription(rx["id"], doc_name()); st.rerun()

def schedule(p, who, key, can_record=True):
    sch = B.today_schedule(p["id"])
    if not any(sch.values()):
        st.info("No medicines scheduled today.")
        return
    for slot in B.SLOTS:
        if not sch[slot]:
            continue
        st.markdown(f"### {ICON[slot]} <span class='muted'>({B.SLOT_TIME[slot]})</span>", unsafe_allow_html=True)
        for m, stt, rec in sch[slot]:
            label, bc = STATUS[stt]
            who_t = f" · recorded by {E(rec['by_whom'])} at {rec['ts'][11:16]}" if rec else ""
            a, b = st.columns([5, 1.5])
            a.markdown(f"<div class='card med' style='border-left-color:{m['colour']}'><span class='big'>{E(m['name'])}</span> "
                       f"&nbsp;<span class='badge' style='background:{bc}'>{label}</span><br>"
                       f"{E(m['dose'])} · {E(m['food'] or '')} · <span class='muted'>for {E(m['purpose'] or '')} · {E(m['doctor'])}"
                       f"{who_t}</span></div>", unsafe_allow_html=True)
            if stt != "taken" and can_record and b.button("Mark taken", key=f"{key}_{m['id']}_{slot}"):
                if not B.mark_taken(m["id"], slot, who):
                    st.info("Already recorded.")
                st.rerun()

def code_login(label, key):
    code = st.text_input(label, key=key, placeholder="PH-1234")
    p = B.patient_by_code(code) if code.strip() else None
    if code.strip() and not p:
        st.error("Code not found")
    return p

def alert_cards(items, doctor=False, key=""):
    if not items:
        st.caption("No alerts")
    for a in items[:20]:
        c = COL["red"] if a["kind"] == "red" else COL["amber"]
        st_t = f"Acknowledged by {E(a['ack_by'])} at {a['ack_at'][11:16]}" if a["status"] == "acknowledged" else "In doctor's inbox - not yet acknowledged" \
            if "doctor" in a["sent_to"] else "Shown in app"
        show(f"<div class='card' style='border-color:{c}'>{E(a['message'])}<div class='muted'>"
             f"{a['created_at'][5:16].replace('T', ' ')} · to {E(a['sent_to'])} · {st_t}</div></div>")
        if doctor and a["status"] != "acknowledged" and "doctor" in a["sent_to"] and doc_name():
            if st.button("Acknowledge", key=f"ack{key}{a['id']}"):
                B.ack_alert(a["id"], doc_name()); st.rerun()

def doc_name():
    return st.session_state.get("docname", "").strip()

def clean(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    s = str(v).strip()
    return "" if s in ("None", "nan") else s

def parse_meds(df):
    meds = []
    for _, r in df.iterrows():
        name = clean(r["Medicine"])
        if not name:
            continue
        q = clean(r.get("Qty"))
        meds.append({"name": name, "ingredients": clean(r["Active ingredient(s)"]), "purpose": clean(r["For"]),
                     "dose": clean(r["Dose"]), "slots": [s for s in B.SLOTS if bool(r[s.title()])],
                     "food": clean(r["Food"]), "days": int(float(clean(r["Days"]) or 0)),
                     "quantity": int(float(q)) if q else None})
    return meds

def print_view(p):
    rxs = B.active_rxs(p["id"])
    rows = ""
    for rx in rxs:
        for m in B.rx_meds(rx["id"]):
            rows += (f"<tr><td>{E(rx['doctor'])}</td><td><b>{E(m['name'])}</b> ({E(m['ingredients'] or 'ingredient not given')})</td>"
                     f"<td>{E(m['purpose'] or '')}</td><td>{E(m['dose'])} · {E(m['slots'].replace(',', ', '))} · {E(m['food'] or '')}</td>"
                     f"<td>until {B.end_date(m)}</td></tr>")
    ended = [h for h in B.rx_history(p["id"]) if not h["active"]]
    revs = B.reviews(p["id"])
    show(f"<div class='card'><span class='banner'>{B.BANNER}</span><h3>Take to my next doctor - {E(p['name'])}, {p['age']}</h3>"
         f"<p class='muted'>Printed {B.now():%d %b %Y %H:%M} IST · conditions (as told): {E(p['history'] or '-')}</p>"
         f"<table><tr><th>Doctor</th><th>Medicine</th><th>For</th><th>How</th><th>Course</th></tr>{rows}</table>"
         + "<p><b>Changes:</b> " + (", ".join(f"{E(h['doctor'])} order of {h['created_at'][:10]} ended {h['stopped_at'] or ''}" for h in ended) or "none") + "</p>"
         + "<p><b>Overlap reviews:</b> " + ("; ".join(f"{E(r['new_med'])} vs {E(r['old_med'])} ({E(r['rule'])}) - {E(r['doctor'])}: \"{E(r['reason'])}\"" for r in revs) or "none") + "</p>"
         + "<p><b>Follow-ups:</b> " + (", ".join(f"{E(rx['doctor'])}: {E(rx['next_visit'])}" for rx in rxs if rx["next_visit"]) or "none") + "</p></div>")
    st.caption("Use your browser's Print (Ctrl+P) to print this page.")

# ======================================================================= layout
show(f"<h1 style='margin-bottom:0'>💊 PulseHome</h1><p class='muted' style='margin:0'>Many doctors. One medicine list. Ask in your language. "
     f"AI: BharatGen Param 2 Embedding only.</p><span class='banner'>{B.BANNER}</span>")
role = st.sidebar.radio("I am", ["👴 Patient", "👩 Family", "🩺 Doctor"])
st.sidebar.caption("Prototype: patient code as login, synthetic data only. Real version needs OTP/ABHA login, PIN and clinician accounts.")
top = st.empty()
pulse_colour = None

# ======================================================================= PATIENT
if role == "👴 Patient":
    p = code_login("Enter your PulseHome code", "pcode")
    if p:
        B.refresh_alerts(p["id"])
        pulse_colour = B.latest_colour(p["id"])
        show(f"<div class='huge'>🙏 Namaste {E(p['name'])}</div><div class='muted'>{B.now():%A, %d %B %Y · %H:%M} IST</div>")
        nd = B.next_due(p["id"])
        if nd:
            show(f"<div class='card'>Next: <b>{E(nd[1]['name'])} {E(nd[1]['dose'])}</b> · {ICON[nd[0]]} ({B.SLOT_TIME[nd[0]]}) · {STATUS[nd[2]][0]}</div>")
        st.header("Today's medicines")
        schedule(p, "patient", "p")

        st.header("🔎 Find an instruction")
        st.caption("Ask in any language. Examples: 'BP wali goli khane se pehle ya baad?' · 'रक्तदाबाची गोळी कधी घ्यायची?' · 'When is my next visit?'")
        with st.form("ask"):
            q = st.text_input("Your question", key="askq")
            go = st.form_submit_button("Find in my prescription")
        if go and q.strip():
            try:
                r = B.answer(p["id"], q.strip())
                if r["status"] == "answer":
                    l = r["lines"][0]
                    show(f"<div class='card' style='border-color:#00AEAA'><div class='big'>“{E(l['text'])}”</div>"
                         f"<div class='muted'>Written by {E(l['doctor'])} · {l['date']} · exact line from your prescription</div></div>")
                elif r["status"] == "ambiguous":
                    st.warning(r["message"])
                    for l in r["lines"]:
                        show(f"<div class='card'>“{E(l['text'])}”<div class='muted'>{E(l['doctor'])} · {l['date']}</div></div>")
                else:
                    st.warning(r["message"])
                with st.expander("View original prescriptions"):
                    for rx in B.active_rxs(p["id"]):
                        rx_card(rx)
            except B.EmbeddingError as e:
                st.error(f"Search is unavailable right now: {e} You can still read your prescriptions below.")

        st.header("🩺 Report how you feel")
        st.caption("Tell us in your own words, any language. Your doctor's own warning lines are used - nothing is made up.")
        rep = st.session_state.get("rep")
        with st.form("report", clear_on_submit=True):
            t = st.text_area("What is happening?", height=90)
            send = st.form_submit_button("Send")
        if send and t.strip():
            r = B.submit_report(p["id"], t.strip())
            st.session_state["rep"] = rep = {**r, "text": t.strip()}
        if rep and rep.get("pid", p["id"]) == p["id"]:
            rep["pid"] = p["id"]
            show(f"<div class='card'>Your message: <b>“{E(rep['text'])}”</b> <span class='muted'>(saved)</span></div>")
            if rep["step"] == "saved_unanalysed":
                st.warning(f"Saved for your doctor to review. Automatic check unavailable: {rep['error']}")
            elif rep["step"] == "choose":
                st.info("Is this a question about your medicines, or are you reporting how you feel?")
                a, b = st.columns(2)
                if a.button("I only meant to ask a question"):
                    res = B.as_question(p["id"], rep["id"], rep["text"])
                    st.session_state["rep"] = {**rep, "step": "answered", "answer": res}; st.rerun()
                if b.button("Send my concern"):
                    an = B.as_concern(p["id"], rep["id"], rep["text"])
                    st.session_state["rep"] = {**rep, "step": "confirm", "analysis": an}; st.rerun()
            elif rep["step"] == "confirm":
                an = rep["analysis"]
                show(f"<div class='card'>Closest line your doctor wrote: <b>“{E(an['line'])}”</b>"
                     f"<div class='muted'>{TXT.get(an['level'], '')} · similarity {an['score']}</div></div>")
                st.write("Is this what you have?")
                a, b = st.columns(2)
                if a.button("Yes, that's it"):
                    col = B.confirm_report(p["id"], rep["id"], rep["text"], an, True)
                    st.session_state["rep"] = {**rep, "step": "done", "colour": col}; st.rerun()
                if b.button("No / something else / not sure"):
                    col = B.confirm_report(p["id"], rep["id"], rep["text"], an, False)
                    st.session_state["rep"] = {**rep, "step": "done", "colour": col}; st.rerun()
            elif rep["step"] == "answered":
                res = rep["answer"]
                if res["status"] == "answer":
                    l = res["lines"][0]
                    show(f"<div class='card'>💬 “{E(l['text'])}”<div class='muted'>{E(l['doctor'])} · {l['date']}</div></div>")
                else:
                    st.warning(res["message"])
            elif rep["step"] == "done":
                c = rep["colour"]
                msg = {"red": "Your doctor has been alerted" + (" and your family" if B.perms(p["id"])["alerts"] else "") + ".",
                       "amber": "Recorded for review" + (" and your family has been informed" if B.perms(p["id"])["alerts"] else "") + ".",
                       "review": "Recorded for your doctor to review.", "green": "Recorded."}[c]
                show(f"<div class='card' style='border-color:{COL[c]}'><span class='big' style='color:{COL[c]}'>{TXT[c]}</span> - {msg}</div>")
                pulse_colour = B.latest_colour(p["id"])
        sos()
        if st.button("🚨 I need urgent help (alerts my doctor now)"):
            B.urgent(p["id"], "patient"); st.error("Your doctor has been alerted in the app. " + B.EMERGENCY)

        st.header("👪 Sharing with family")
        pm = B.perms(p["id"])
        v = st.toggle(f"Family ({p['caregiver_name'] or 'caregiver'}) can see my medicines", value=pm["view"])
        rcd = st.toggle("…and can mark doses as taken", value=pm["record"], disabled=not v)
        al = st.toggle("…and gets my alerts", value=pm["alerts"], disabled=not v)
        if (v, rcd and v, al and v) != (pm["view"], pm["record"], pm["alerts"]):
            B.set_perms(p["id"], v, rcd, al); st.rerun()

        rxs = B.active_rxs(p["id"])
        if rxs:
            with st.expander(f"📄 My prescriptions ({len(rxs)} doctor(s))"):
                for rx in rxs:
                    rx_card(rx)
        hist = [h for h in B.rx_history(p["id"]) if not h["active"]]
        if hist:
            with st.expander(f"🗂️ Old prescriptions ({len(hist)})"):
                for h in hist:
                    rx_card(h)
        with st.expander("🖨️ Take to my next doctor"):
            print_view(p)

# ======================================================================= FAMILY
elif role == "👩 Family":
    p = code_login("Enter your family member's PulseHome code", "fcode")
    if p:
        pm = B.perms(p["id"])                       # checked fresh on every request
        if not pm["view"]:
            st.error(f"{p['name']} has not shared their medicines with family (or has turned sharing off).")
        else:
            B.refresh_alerts(p["id"])
            pct, tk, tot = B.adherence(p["id"], 7)
            a, b = st.columns(2)
            a.metric("Patient", f"{p['name']}, {p['age']}")
            b.metric("Recorded doses, last 7 days", f"{pct}%" if pct is not None else "No doses due",
                     f"{tk} of {tot} due doses marked taken" if tot else None)
            st.caption("Recorded adherence = doses marked taken ÷ doses already due. A dose not marked is not proof it was missed.")
            st.header("Today's medicines")
            if not pm["record"]:
                st.caption("View only - the patient has not allowed family to mark doses.")
            schedule(p, "family", "f", can_record=pm["record"])
            if pm["alerts"]:
                st.header("🔔 Alerts")
                alert_cards(B.alerts(p["id"], for_family=True))
            else:
                st.caption("Alerts are not shared with family.")
            sos()
            if st.button("🚨 Urgent help needed (alerts the doctor)"):
                B.urgent(p["id"], "family"); st.error("The doctor has been alerted in the app. " + B.EMERGENCY)
            pulse_colour = B.latest_colour(p["id"])

# ======================================================================= DOCTOR
else:
    st.sidebar.text_input("Your name (prescriber)", key="docname", placeholder="Dr. Demo Rao")
    if not doc_name():
        st.warning("Enter your name in the sidebar first - it is recorded on prescriptions, reviews and acknowledgements.")
    t1, t2, t3 = st.tabs(["📋 Patients", "📝 Write prescription", "➕ New patient"])
    with t3:
        with st.form("newp", clear_on_submit=True):
            a, b = st.columns(2)
            name = a.text_input("Patient name * (synthetic only)"); age = b.number_input("Age", 1, 120, 68)
            hist = a.text_input("Known conditions"); cg = b.text_input("Family / caregiver name")
            if st.form_submit_button("Register patient"):
                try:
                    code = B.create_patient(name, int(age), "", hist, cg, "")
                    st.success("Registered. Give this code to the patient. Family sharing starts OFF - the patient turns it on.")
                    show(f"<div class='code'>{code}</div>")
                except ValueError as e:
                    st.error(str(e))
    with t2:
        p = code_login("Patient code", "dcode")
        if p:
            show(f"<div class='card'><b>{E(p['name'])}</b>, {p['age']} · {E(p['history'] or 'no known conditions')}</div>")
            st.markdown("**Current medicines from all doctors**")
            for rx in B.active_rxs(p["id"]):
                rx_card(rx, doctor_view=True, key="w")
            empty = pd.DataFrame([{"Medicine": "", "Active ingredient(s)": "", "For": "", "Dose": "", "Morning": False,
                                   "Afternoon": False, "Evening": False, "Night": False, "Food": "after food", "Days": 7, "Qty": None}])
            with st.form("rx"):
                a, b, c = st.columns(3)
                diag = a.text_input("Diagnosis")
                sd = b.date_input("Start date", B.now().date())
                nv = c.date_input("Next visit", B.now().date() + datetime.timedelta(days=14))
                st.markdown("**Medicines** (add rows with ➕; press Enter after typing in a cell)")
                ed = st.data_editor(empty, num_rows="dynamic", use_container_width=True, key="meds",
                                    column_config={"Food": st.column_config.SelectboxColumn(options=["after food", "before food", "with food", ""]),
                                                   "Days": st.column_config.NumberColumn(min_value=1, max_value=365),
                                                   "Qty": st.column_config.NumberColumn("Supplied qty (optional)", min_value=0)})
                notes = st.text_area("Other instructions (one per line)", placeholder="Walk 30 minutes daily")
                warn = st.text_area("🔴 Call doctor immediately if (one per line)", "\n".join(B.DEFAULT_WARNINGS))
                with st.expander("🟡 Watch / 🟢 normal lines (optional)"):
                    watch = st.text_area("🟡 Watch", "\n".join(B.DEFAULT_WATCH))
                    normal = st.text_area("🟢 Normal", "\n".join(B.DEFAULT_NORMAL))
                x, y = st.columns(2)
                check = x.form_submit_button("🛡️ Check safety across doctors", help="Review overlaps only")
                issue = y.form_submit_button("Issue prescription")
            meds = parse_meds(ed)
            payload = hashlib.sha256(json.dumps([p["id"], doc_name(), meds, str(sd), str(nv), diag, notes], sort_keys=True).encode()).hexdigest()
            if check or issue:
                try:
                    B.validate(doc_name(), meds, str(sd), str(nv))
                    st.session_state["review"] = {"payload": payload, "result": B.check_overlaps(p["id"], doc_name(), meds)}
                except ValueError as e:
                    st.error(str(e)); st.session_state.pop("review", None)
            rv = st.session_state.get("review")
            if rv and rv["payload"] != payload:
                st.warning("The draft changed since the last check - run 🛡️ Check safety again.")
            elif rv:
                res = rv["result"]
                st.subheader("🛡️ Overlap review (review overlaps only - not an interaction or safety check)")
                if not res["semantic_ok"]:
                    st.error(f"Similar-purpose review incomplete: {res['error']} The prescription stays a draft - retry.")
                if res["unverified"]:
                    st.caption("Ingredient not given (unverified) for: " + ", ".join(res["unverified"]))
                if res["semantic_ok"] and not res["flags"]:
                    st.info(f"No shared ingredient and no similar purpose above the trial threshold {B.OVERLAP_T}. "
                            "This does not mean the combination is safe.")
                for f in res["flags"]:
                    show(f"<div class='card' style='border-color:#F5A524'><b>⚠️ {E(f['rule'])}</b>"
                         f"<table><tr><th></th><th>Existing</th><th>Proposed</th></tr>"
                         f"<tr><td>Medicine</td><td>{E(f['old']['name'])}</td><td>{E(f['new']['name'])}</td></tr>"
                         f"<tr><td>Ingredient(s)</td><td>{E(f['old']['ingredients'] or 'not given')}</td><td>{E(f['new']['ingredients'] or 'not given')}</td></tr>"
                         f"<tr><td>Purpose (as written)</td><td>{E(f['old']['purpose'] or '')}</td><td>{E(f['new']['purpose'] or '')}</td></tr>"
                         f"<tr><td>Prescriber · date</td><td>{E(f['old']['doctor'])} · {f['old']['date']}</td><td>{E(doc_name())} · draft</td></tr></table></div>")
                    with st.expander("Why this match?"):
                        if f["score"] is None:
                            st.write(f"Rule: same explicit active ingredient (plain text comparison, no AI). Multiple treatments can be intentional.")
                        else:
                            st.write(f"Rule: similar purpose. Compared “Medicine used for {f['new']['purpose']}” with "
                                     f"“Medicine used for {f['old']['purpose']}” using Param 2 Embedding. Cosine score {f['score']} "
                                     f"≥ trial threshold {f['threshold']}. Next closest candidate: {f['competitor'] or 'none'}. "
                                     "A score is not a probability and not proof of a conflict.")
                    st.text_input("Decision: reason to continue (or edit/remove the medicine and check again)", key=f"dec_{f['sig']}")
            if issue:
                if st.session_state.get("last_issued") == payload:
                    st.info("This prescription was already issued.")
                elif not rv or rv["payload"] != payload:
                    st.error("Run 🛡️ Check safety across doctors on this exact draft first.")
                else:
                    decisions = {f["sig"]: st.session_state.get(f"dec_{f['sig']}", "") for f in rv["result"]["flags"]}
                    try:
                        with st.spinner("Issuing and indexing the prescription with BharatGen Param 2..."):
                            B.create_prescription(p["id"], doc_name(), diag, notes, str(nv), meds, warn.splitlines(),
                                                  watch.splitlines(), normal.splitlines(), decisions=decisions, start_date=str(sd))
                        st.session_state["last_issued"] = payload
                        st.session_state.pop("review", None)
                        st.success(f"Issued. It is now in {p['name']}'s app. Decisions were recorded with your name and time.")
                    except B.ReviewRequired as e:
                        st.session_state["review"] = {"payload": payload, "result": e.result}
                        st.error("Not issued: record a reason for every flag (or edit the draft), then issue again.")
                    except ValueError as e:
                        st.error(str(e))
                    except B.EmbeddingError as e:
                        st.error(f"{e} The draft is kept - try again.")
    with t1:
        c = B.db(); pts = c.execute("SELECT * FROM patients ORDER BY id DESC").fetchall(); c.close()
        info = []
        for p in pts:
            B.refresh_alerts(p["id"])
            tri, reasons = B.triage(p["id"])
            info.append((tri, reasons, p))
        info.sort(key=lambda x: (-x[0][0], -x[0][1], -x[0][2]))
        a, b, c2 = st.columns(3)
        a.metric("Patients", len(info))
        b.metric("Urgent reports open", sum(x[0][0] for x in info))
        c2.metric("Reports awaiting review", sum(x[0][1] for x in info))
        st.caption("Sorted by: open urgent reports, then reports awaiting review, then doses not confirmed today.")
        for tri, reasons, p in info:
            pct, tk, tot = B.adherence(p["id"], 7)
            title = (f"{TXT[B.latest_colour(p['id'])]} · {p['name']}, {p['age']} ({p['code']}) · "
                     + ("; ".join(reasons) if reasons else "nothing open"))
            with st.expander(title):
                st.write(f"Recorded adherence, last 7 days: " + (f"{pct}% ({tk} of {tot} due doses)" if tot else "No doses due"))
                for rx in B.active_rxs(p["id"]):
                    rx_card(rx, doctor_view=True, key="d")
                st.markdown("**Reports from patient**")
                for r in B.reports(p["id"]):
                    show(f"<div class='muted'>{r['created_at'][5:16].replace('T', ' ')} · {TXT.get(r['colour'], r['colour'])} · "
                         f"“{E(r['patient_text'])}” → {E(r['matched_line'] or '-')} <i>({E(r['reason'] or '')})</i></div>")
                st.markdown("**Alerts**")
                alert_cards(B.alerts(p["id"]), doctor=True, key=f"p{p['id']}")
                revs = B.reviews(p["id"])
                if revs:
                    st.markdown("**Overlap decisions**")
                    for r in revs:
                        show(f"<div class='muted'>{r['created_at'][:16].replace('T', ' ')} · {E(r['doctor'])}: {E(r['new_med'])} vs "
                             f"{E(r['old_med'])} ({E(r['old_doctor'])}) · {E(r['rule'])} · reason: “{E(r['reason'])}”</div>")
                old = [h for h in B.rx_history(p["id"]) if not h["active"]]
                if old:
                    st.markdown(f"**Prescription history ({len(old)})**")
                    for h in old:
                        rx_card(h)

with top:
    pulse(pulse_colour)

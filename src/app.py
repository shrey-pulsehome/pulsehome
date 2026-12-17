import html, hashlib, json, datetime, math
import pandas as pd, streamlit as st
import streamlit.components.v1 as components
import brain as B
from hero import HERO_HTML

st.set_page_config(page_title="PulseHome", page_icon="💊", layout="wide")
B.init_db()
E = html.escape

# ----------------------------------------------------------------- design system
NAVY, BLUE, PINK, BG = "#0B1F3A", "#1E5EFF", "#E8457C", "#EEF5FF"
COL = {"green": "#12B76A", "amber": "#F79009", "red": "#D92D20", "review": "#F79009", "question": BLUE,
       "pending": "#98A2B3", None: "#98A2B3"}
TXT = {"red": "🔴 Urgent", "amber": "🟡 Watch", "green": "🟢 Recorded", "review": "🟡 Needs review",
       "question": "💬 Question", "pending": "⏳ Pending", None: "⚪ No reports"}
ICON = {"morning": "☀️ Morning", "afternoon": "🌤️ Afternoon", "evening": "🌇 Evening", "night": "🌙 Night"}
STATUS = {"taken": ("✅ Taken", "#12B76A"), "due": ("⏰ Due now", "#F79009"),
          "unconfirmed": ("⚠️ Not confirmed", "#D92D20"), "upcoming": ("🕒 Later today", "#667085")}

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,.stApp,[class*="css"]{{font-family:'Inter',system-ui,sans-serif}}
.stApp{{background:{BG};color:{NAVY}}}
[data-testid="stHeader"]{{background:transparent}}
.block-container{{max-width:1240px;padding-top:1.2rem}}
[data-testid="stSidebar"]{{background:#fff;border-right:1px solid #DCE6F5}}
h1,h2,h3,h4{{color:{NAVY} !important;font-weight:800 !important;letter-spacing:-.02em}}
p,li,label,span,div{{color:{NAVY}}}
.stButton>button,.stFormSubmitButton>button{{background:{BLUE};color:#fff !important;border:0;border-radius:12px;
  font-weight:700;font-size:17px;padding:10px 20px;min-height:48px;box-shadow:0 4px 12px rgba(30,94,255,.18)}}
.stButton>button p,.stFormSubmitButton>button p{{color:#fff !important}}
button[kind="primary"],button[kind="primaryFormSubmit"]{{background:{PINK} !important;box-shadow:0 6px 16px rgba(232,69,124,.28) !important}}
.stButton>button:hover,.stFormSubmitButton>button:hover{{filter:brightness(1.06)}}
.stButton>button:focus-visible,.stFormSubmitButton>button:focus-visible{{outline:3px solid #FFB020;outline-offset:2px}}
[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{{background:#fff !important;border-radius:12px !important;
  border:1.5px solid #C9D8F0 !important}}
input,textarea{{font-size:18px !important;color:{NAVY} !important}}
[data-testid="stExpander"] details{{background:#fff;border:1px solid #DCE6F5;border-radius:16px}}
[data-testid="stForm"]{{background:#fff;border:1px solid #DCE6F5;border-radius:18px;padding:18px}}
[data-testid="stMetric"]{{background:#fff;border:1px solid #DCE6F5;border-radius:16px;padding:14px 16px}}
[data-baseweb="tab"]{{font-size:17px;font-weight:700}}
.card{{background:#fff;border:1px solid #DCE6F5;border-radius:18px;padding:16px 20px;margin:10px 0;box-shadow:0 2px 10px rgba(11,31,58,.04)}}
.med{{border-left:8px solid}}
.big{{font-size:22px;font-weight:800}} .huge{{font-size:34px;font-weight:800;letter-spacing:-.02em}}
.muted{{color:#5B6B82 !important;font-size:16px}}
.pill{{display:inline-block;padding:4px 12px;border-radius:999px;font-weight:700;font-size:15px;color:#fff !important}}
.chip{{display:inline-block;padding:4px 12px;border-radius:999px;background:#E6EEFF;color:{BLUE} !important;font-weight:600;font-size:14px;margin:2px 4px 2px 0}}
.banner{{display:inline-block;background:#FFF4E5;color:#9A5B00 !important;border:1px solid #FFD8A8;border-radius:999px;padding:4px 14px;font-weight:700;font-size:14px}}
.sos{{background:#FEF3F2;border:1.5px solid #FDA29B;border-radius:16px;padding:12px 16px;font-size:17px}}
.code{{font-size:44px;font-weight:800;color:{BLUE} !important;letter-spacing:4px}}
.topbar{{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:6px}}
.brand{{font-size:26px;font-weight:800;color:{NAVY} !important}} .brand b{{color:{BLUE} !important}}
table{{width:100%;border-collapse:collapse}} td,th{{padding:8px 6px;border-bottom:1px solid #E7EEF8;text-align:left;vertical-align:top;font-size:16px}}
th{{color:#5B6B82 !important;font-weight:700}}
/* landing */
.hero{{display:grid;grid-template-columns:1.05fr .95fr;gap:36px;align-items:center;padding:28px 8px 10px}}
.eyebrow{{display:inline-block;background:#E6EEFF;color:{BLUE} !important;font-weight:700;border-radius:999px;padding:6px 14px;font-size:14px}}
.h1{{font-size:54px;line-height:1.05;font-weight:800;letter-spacing:-.03em;margin:16px 0}} .h1 .hl{{color:{BLUE} !important}}
.lead{{font-size:20px;color:#33445C !important;line-height:1.5}}
.device{{background:#fff;border-radius:28px;box-shadow:0 24px 60px rgba(11,31,58,.16);padding:18px;border:1px solid #DCE6F5;position:relative}}
.device .row{{display:flex;justify-content:space-between;align-items:center;border:1px solid #E7EEF8;border-radius:14px;padding:10px 12px;margin:8px 0}}
.flag{{background:#FFF1F5;border:1.5px solid #F7B6CB;border-radius:14px;padding:10px 12px;margin-top:10px}}
.float{{position:absolute;right:-14px;bottom:-22px;background:{NAVY};color:#fff !important;border-radius:16px;padding:10px 14px;font-size:14px;box-shadow:0 12px 30px rgba(11,31,58,.25)}}
.float *{{color:#fff !important}}
.wave{{display:block;width:100%;height:70px;margin-top:20px}}
.band{{background:#fff;border-radius:28px;padding:26px;margin-top:-6px}}
.grid3{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}
.step{{background:{BG};border-radius:18px;padding:18px}} .num{{display:inline-flex;width:34px;height:34px;border-radius:50%;background:{BLUE};color:#fff !important;align-items:center;justify-content:center;font-weight:800}}
.stat{{font-size:34px;font-weight:800;color:{BLUE} !important}}
/* patient */
.phero{{display:grid;grid-template-columns:1.3fr auto 1.1fr;gap:22px;align-items:center;background:linear-gradient(120deg,#fff 0%,#E8F0FF 100%);
  border:1px solid #DCE6F5;border-radius:26px;padding:22px 26px;margin:6px 0 12px}}
.pgreet .sub{{margin-top:8px;font-size:16px}}
.pnext{{background:{NAVY};border-radius:20px;padding:16px 18px}} .pnext *{{color:#fff !important}}
.pnext .nlabel{{font-size:12px;font-weight:800;letter-spacing:.08em;color:#9CC0FF !important}}
.pnext .nname{{font-size:26px;font-weight:800;margin:4px 0}} .pnext .nname span{{font-size:18px;color:#9CC0FF !important}}
.pnext .nmeta{{font-size:15px;opacity:.9}}
.docrow{{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0 0 8px}}
.drlabel{{font-weight:800;color:#5B6B82 !important;font-size:14px;letter-spacing:.04em;text-transform:uppercase}}
.dchip{{display:flex;gap:10px;align-items:center;background:#fff;border:1px solid #DCE6F5;border-radius:999px;padding:6px 16px 6px 6px}}
.av{{display:inline-flex;width:38px;height:38px;border-radius:50%;background:{BLUE};color:#fff !important;align-items:center;justify-content:center;font-weight:800}}
.joined{{color:{BLUE} !important;font-weight:800}}
.strip{{background:#fff;border:1px solid #DCE6F5;border-radius:20px;margin:8px 0 14px;padding:0 40px}}
.strip .inner{{position:relative;height:120px}}
.strip .line{{position:absolute;left:0;right:0;top:76px;height:6px;border-radius:6px;background:#E3ECFA}}
.strip .fill{{position:absolute;left:0;top:76px;height:6px;border-radius:6px;background:linear-gradient(90deg,#9CC0FF,{BLUE})}}
.strip .tk{{position:absolute;top:88px;transform:translateX(-50%);font-size:13px;text-align:center;white-space:nowrap}}
.strip .tk b{{display:block;color:#5B6B82 !important;font-size:12px}}
.strip .mk{{position:absolute;transform:translate(-50%,58px)}}
.strip .mk span{{display:inline-block;color:#fff !important;font-size:12px;font-weight:700;border-radius:999px;padding:3px 10px;white-space:nowrap;box-shadow:0 4px 10px rgba(11,31,58,.15)}}
.strip .now{{position:absolute;top:14px;height:72px;width:2px;background:{PINK}}}
.strip .now span{{position:absolute;top:-2px;left:6px;font-size:12px;font-weight:800;color:{PINK} !important;white-space:nowrap}}
.slothead{{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:800;margin:16px 0 2px}}
.slotico{{font-size:24px}} .slottime{{font-size:14px;color:#5B6B82 !important;background:#E6EEFF;border-radius:999px;padding:2px 10px}}
.capsule{{display:flex;align-items:center;gap:14px;background:#fff;border:1px solid #DCE6F5;border-radius:999px;padding:10px 16px 10px 10px;margin:6px 0;
  box-shadow:0 2px 10px rgba(11,31,58,.04)}}
.capsule.done{{background:#F3FBF6;border-color:#B7E6CB}}
.pillico{{width:46px;height:46px;border-radius:50%;background:#EEF3FB;display:flex;align-items:center;justify-content:center;flex:none}}
.pillico i{{display:block;width:26px;height:12px;border-radius:999px;background:linear-gradient(90deg,var(--c) 50%,#fff 50%);border:2px solid var(--c);transform:rotate(-35deg)}}
.cbody{{flex:1;min-width:0}} .cname{{font-size:20px;font-weight:800;white-space:nowrap}} .cdose{{font-size:16px;color:#5B6B82 !important;font-weight:600}}
.cmeta{{font-size:14px;color:#5B6B82 !important}} .cmeta .doc{{color:{BLUE} !important;font-weight:700}}
.cstat{{border:1.5px solid;border-radius:999px;padding:4px 12px;font-weight:800;font-size:14px;white-space:nowrap;background:#fff}}
@media (max-width:900px){{.phero{{grid-template-columns:1fr}} .strip{{display:none}}}}
@media (max-width:900px){{.hero{{grid-template-columns:1fr}} .h1{{font-size:38px}} .grid3{{grid-template-columns:1fr}} .float{{position:static;margin-top:10px}}}}
@media print{{.stApp{{background:#fff !important}} [data-testid="stSidebar"]{{display:none}}}}
</style>""", unsafe_allow_html=True)

def show(h):
    st.markdown(h, unsafe_allow_html=True)

def sos():
    show(f"<div class='sos'>🚑 <b>{E(B.EMERGENCY)}</b></div>")

def topbar(subtitle=""):
    show(f"<div class='topbar'><div class='brand'>💊 Pulse<b>Home</b> <span class='muted' style='font-size:15px;font-weight:600'>{E(subtitle)}</span></div>"
         f"<span class='banner'>⚠️ {B.BANNER}</span></div>")

def rx_card(rx, doctor_view=False, key=""):
    rows = ""
    for m in B.rx_meds(rx["id"]):
        marks = " ".join(ICON[s].split()[0] if s in m["slots"] else "·" for s in B.SLOTS)
        stock = B.stock_estimate(m) if rx["active"] else None
        stock_t = f"<br><span class='muted'>est. {stock[1]} day(s) of stock</span>" if stock else ""
        rows += (f"<tr><td><span style='color:{m['colour']}'>●</span> <b>{E(m['name'])}</b><br>"
                 f"<span class='muted'>{E(m['ingredients'] or 'ingredient not given')} · for {E(m['purpose'] or '?')}</span></td>"
                 f"<td>{E(m['dose'])}</td><td style='font-size:20px'>{marks}</td><td>{E(m['food'] or '')}</td>"
                 f"<td>{m['days']} days<br><span class='muted'>{m['start_date']} → {B.end_date(m)}</span>{stock_t}</td></tr>")
    state = "<span class='pill' style='background:#12B76A'>Active</span>" if rx["active"] else \
        f"<span class='pill' style='background:#98A2B3'>Ended {rx['stopped_at'] or ''}</span>"
    show(f"<div class='card'><div class='big'>📄 {E(rx['doctor'])} &nbsp;{state}</div>"
         f"<div class='muted'>Issued {rx['created_at'][:10]} · {E(rx['diagnosis'] or '')}</div>"
         f"<table><tr><th>Medicine</th><th>Dose</th><th>☀️ 🌤️ 🌇 🌙</th><th>Food</th><th>Course</th></tr>{rows}</table>"
         + (f"<p>📝 {E(rx['notes']).replace(chr(10), '<br>')}</p>" if rx["notes"] else "")
         + (f"<p>📅 Next visit: <b>{E(rx['next_visit'])}</b> <span class='muted'>(separate from course end)</span></p>" if rx["next_visit"] else "") + "</div>")
    if doctor_view and rx["active"] and doc_name() and doc_name().lower() == rx["doctor"].strip().lower():
        if st.button("Stop this prescription (history is kept)", key=f"stop{key}{rx['id']}"):
            B.stop_prescription(rx["id"], doc_name()); st.rerun()

def schedule(p, who, key, can_record=True):
    sch = B.today_schedule(p["id"])
    if not any(sch.values()):
        show("<div class='card'>No medicines scheduled today.</div>")
        return
    for slot in B.SLOTS:
        if not sch[slot]:
            continue
        show(f"<div class='slothead'><span class='slotico'>{ICON[slot].split()[0]}</span>{ICON[slot].split()[1]}"
             f"<span class='slottime'>{B.SLOT_TIME[slot]}</span></div>")
        for m, stt, rec in sch[slot]:
            label, bc = STATUS[stt]
            who_t = f"recorded by {E(rec['by_whom'])} at {rec['ts'][11:16]}" if rec else f"for {E(m['purpose'] or '')}"
            a, b = st.columns([4, 1.3])
            a.markdown(f"<div class='capsule {'done' if stt == 'taken' else ''}'><div class='pillico' style='--c:{m['colour']}'><i></i></div>"
                       f"<div class='cbody'><div class='cname'>{E(m['name'])} <span class='cdose'>{E(m['dose'])}</span></div>"
                       f"<div class='cmeta'>{E(m['food'] or '')} · <span class='doc'>{E(m['doctor'])}</span> · {who_t}</div></div>"
                       f"<span class='cstat' style='color:{bc} !important;border-color:{bc}'>{label}</span></div>", unsafe_allow_html=True)
            if stt != "taken" and can_record and b.button("Mark taken", key=f"{key}_{m['id']}_{slot}", use_container_width=True):
                if not B.mark_taken(m["id"], slot, who):
                    st.info("Already recorded.")
                st.rerun()

def day_strip(p):
    """Real data: today's doses placed on a 6:00-23:00 line with a 'now' marker."""
    sch = B.today_schedule(p["id"])
    def x(hhmm):
        h, mi = map(int, hhmm.split(":")); return max(0, min(100, (h + mi / 60 - 6) / 17 * 100))
    marks = ""
    for slot in B.SLOTS:
        for i, (m, stt, rec) in enumerate(sch[slot]):
            col = {"taken": "#12B76A", "due": "#F79009", "unconfirmed": "#D92D20", "upcoming": "#1E5EFF"}[stt]
            marks += (f"<div class='mk' style='left:{x(B.SLOT_TIME[slot])}%;top:{-6 - i * 30}px'>"
                      f"<span style='background:{col}'>{E(m['name'])}</span></div>")
    ticks = "".join(f"<div class='tk' style='left:{x(B.SLOT_TIME[s])}%'>{ICON[s].split()[0]}<b>{B.SLOT_TIME[s]}</b></div>" for s in B.SLOTS)
    nowx = x(B.now().strftime("%H:%M"))
    show(f"<div class='strip'><div class='inner'><div class='line'></div><div class='fill' style='width:{nowx}%'></div>{ticks}{marks}"
         f"<div class='now' style='left:{nowx}%'><span>Now {B.now():%H:%M}</span></div></div></div>")

def code_login(label, key):
    code = st.text_input(label, key=key, placeholder="PH-1234")
    p = B.patient_by_code(code) if code.strip() else None
    if code.strip() and not p:
        st.error("Code not found")
    return p

def alert_cards(items, doctor=False, key=""):
    if not items:
        show("<div class='muted'>No alerts</div>")
    for a in items[:20]:
        c = COL["red"] if a["kind"] == "red" else COL["amber"]
        st_t = f"Acknowledged by {E(a['ack_by'])} at {a['ack_at'][11:16]}" if a["status"] == "acknowledged" else \
            ("In doctor's inbox - not yet acknowledged" if "doctor" in a["sent_to"] else "Shown in app")
        show(f"<div class='card' style='border-left:6px solid {c}'>{E(a['message'])}<div class='muted'>"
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

def go(role):
    st.session_state["role"] = role

# ======================================================================= navigation
ROLES = ["🏠 Home", "👴 Patient", "👩 Family", "🩺 Doctor"]
st.sidebar.markdown("<div class='brand'>💊 Pulse<b>Home</b></div><div class='muted'>Many doctors. One medicine list.<br>Ask in your language.</div>",
                    unsafe_allow_html=True)
role = st.sidebar.radio("Go to", ROLES, key="role")
st.sidebar.caption("Prototype: patient code as login, synthetic data only. A real version needs OTP/ABHA login, PIN and clinician accounts.")

# ======================================================================= HOME (landing)
if role == "🏠 Home":
    topbar()
    show("""<style>
@keyframes fadeUp{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
.in1{animation:fadeUp .8s cubic-bezier(.2,.8,.2,1) both}.in2{animation:fadeUp .8s .15s cubic-bezier(.2,.8,.2,1) both}
.in3{animation:fadeUp .8s .3s cubic-bezier(.2,.8,.2,1) both}
.hl2{background:linear-gradient(90deg,#1E5EFF,#4C8DFF);-webkit-background-clip:text;background-clip:text;color:transparent !important}
.story{display:grid;grid-template-columns:.9fr 1.1fr;gap:40px;align-items:start;background:#fff;border-radius:32px;padding:40px;margin-top:-4px}
.story h2{font-size:40px;line-height:1.1;margin:0}
.tl{position:relative;padding-left:44px}
.tl:before{content:"";position:absolute;left:16px;top:6px;bottom:6px;width:3px;border-radius:3px;
  background:linear-gradient(#1E5EFF,#E8457C);transform-origin:top;animation:grow 1.4s ease-out both}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
.tl .it{position:relative;margin:0 0 26px}
.tl .it:before{content:"";position:absolute;left:-37px;top:4px;width:14px;height:14px;border-radius:50%;background:#fff;
  border:3px solid #1E5EFF;box-shadow:0 0 0 0 rgba(30,94,255,.4);animation:node 2.4s ease-out infinite}
.tl .it:nth-child(2):before{animation-delay:.6s}.tl .it:nth-child(3):before{animation-delay:1.2s}.tl .it:nth-child(4):before{animation-delay:1.8s;border-color:#E8457C}
@keyframes node{0%{box-shadow:0 0 0 0 rgba(30,94,255,.45)}80%,100%{box-shadow:0 0 0 12px rgba(30,94,255,0)}}
.tl h4{margin:0 0 4px;font-size:20px}
.figs{display:flex;flex-wrap:wrap;gap:0;margin-top:26px;border-top:1px solid #DCE6F5}
.fig{flex:1 1 220px;padding:22px 22px 6px 0}
.fig .n{font-size:56px;font-weight:800;letter-spacing:-.03em;color:#1E5EFF !important;line-height:1}
.fig .n small{font-size:20px;color:#5B6B82 !important;font-weight:700}
@supports (animation-timeline: view()){
  .reveal{animation:fadeUp linear both;animation-timeline:view();animation-range:entry 0% entry 45%}}
@media (max-width:900px){.story{grid-template-columns:1fr;padding:24px}.story h2{font-size:30px}}
@media (prefers-reduced-motion: reduce){.in1,.in2,.in3,.reveal,.tl:before,.tl .it:before{animation:none !important}}
</style>""")
    left, right = st.columns([1, 1.05], gap="large")
    with left:
        show("<div style='padding-top:26px'><span class='eyebrow in1'>Many doctors. One medicine list. Ask in your language.</span>"
             "<div class='h1 in2'>Many doctors.<br><span class='hl2'>One connected medication record.</span></div>"
             "<p class='lead in3'>Bring prescriptions from different doctors together in one patient-controlled view. "
             "Understand potential overlaps and find your doctor's instructions in your language.</p></div>")
        a, b = st.columns(2)
        a.button("Open the patient app", type="primary", on_click=go, args=("👴 Patient",), use_container_width=True)
        b.button("I'm a doctor", on_click=go, args=("🩺 Doctor",), use_container_width=True)
        show("<div class='muted in3' style='margin-top:8px'>Powered only by BharatGen Param 2 Embedding · nothing is generated - "
             "every answer is a line a doctor wrote.</div>")
    with right:
        components.html(HERO_HTML, height=470)
    show("""<svg class='wave' viewBox='0 0 1200 70' preserveAspectRatio='none' aria-hidden='true'>
<path d='M0,40 C300,90 900,-10 1200,40 L1200,70 L0,70 Z' fill='#ffffff'/></svg>
<div class='story reveal'><div><span class='eyebrow'>How it works</span>
<h2 style='margin-top:14px'>Every doctor writes into <span class='hl2'>one list</span>.<br>Overlaps are reviewed before they reach the patient.</h2>
<p class='lead' style='margin-top:14px'>Older adults in India often see several doctors who never see each other's prescriptions. PulseHome is the shared record between them.</p></div>
<div class='tl'>
<div class='it'><h4>1 · Doctors issue structured prescriptions</h4><p class='muted'>Active ingredients, purpose, dose times, food rule and the doctor's own warning lines.</p></div>
<div class='it'><h4>2 · Review overlaps across doctors</h4><p class='muted'>A plain shared-ingredient rule plus Param 2 similarity of purposes - “high blood pressure” ≈ “उच्च रक्तचाप”. Each flag needs a recorded decision.</p></div>
<div class='it'><h4>3 · Patients ask in their language</h4><p class='muted'>“BP wali goli khane se pehle ya baad?” returns the doctor's exact line - never generated text.</p></div>
<div class='it'><h4>4 · Family sees only what the patient allows</h4><p class='muted'>Doses taken, 7-day recorded adherence and alerts - sharing starts off.</p></div>
</div></div>
<div class='reveal' style='padding:34px 8px 0'><span class='eyebrow'>Measured with the real model</span>
<p class='muted' style='margin-top:10px'>Team-written test sets in English, Hindi, Marathi and Hinglish · thresholds tuned on the same sets · not clinical validation.</p>
<div class='figs'>
<div class='fig'><div class='n'>15<small>/15</small></div><b>same-condition pairs flagged</b><p class='muted'>keyword matching 2/15 · 1 false flag in 12 unrelated pairs</p></div>
<div class='fig'><div class='n'>13<small>/15</small></div><b>questions → right doctor line</b><p class='muted'>keyword matching 7/15 · with safety gates: 11 answered, 3 clarified, 1 wrong</p></div>
<div class='fig'><div class='n'>11<small>/11</small></div><b>danger reports matched to a 🔴 line</b><p class='muted'>0 false alarms on “I'm fine” · keyword 27%</p></div>
<div class='fig'><div class='n'>1<small>/3</small></div><b>unsupported questions refused</b><p class='muted'>an honest failure we are still fixing</p></div>
</div></div>""")
    s = B.STATS
    show(f"<div class='card reveal' style='margin-top:18px'>🔌 <b>BharatGen Param 2 Embedding</b> is the only AI model in PulseHome. "
         f"This server: {s['calls']} calls · {s['texts']} texts · {s['errors']} errors since start. "
         f"<span class='muted'>The heartbeat line is a brand motif - PulseHome does not monitor heartbeats.</span></div>")

# ======================================================================= PATIENT
elif role == "👴 Patient":
    topbar("Patient")
    p = code_login("Enter your PulseHome code", "pcode")
    if p:
        B.refresh_alerts(p["id"])
        rxs = B.active_rxs(p["id"])
        nd = B.next_due(p["id"])
        pct, tk, tot = B.adherence(p["id"], 7)
        sch = B.today_schedule(p["id"])
        items = [s for v in sch.values() for s in v]
        done = sum(1 for _, s, _ in items if s == "taken"); total = len(items)
        frac = done / total if total else 0
        ring = (f"<svg viewBox='0 0 120 120' width='120' height='120'><circle cx='60' cy='60' r='50' fill='none' stroke='#E3ECFA' stroke-width='12'/>"
                f"<circle cx='60' cy='60' r='50' fill='none' stroke='#12B76A' stroke-width='12' stroke-linecap='round' "
                f"stroke-dasharray='{314 * frac:.0f} 314' transform='rotate(-90 60 60)'/>"
                f"<text x='60' y='58' text-anchor='middle' font-size='26' font-weight='800' fill='#0B1F3A'>{done}/{total}</text>"
                f"<text x='60' y='78' text-anchor='middle' font-size='11' fill='#5B6B82'>doses today</text></svg>")
        if nd:
            due = datetime.datetime.fromisoformat(f"{B.today()}T{B.SLOT_TIME[nd[0]]}")
            mins = int((due - B.now()).total_seconds() // 60)
            when = "now" if mins <= 0 else (f"in {mins // 60} h {mins % 60} min" if mins >= 60 else f"in {mins} min")
            nd_html = (f"<div class='nlabel'>NEXT DOSE · {when}</div><div class='nname'>{E(nd[1]['name'])} <span>{E(nd[1]['dose'])}</span></div>"
                       f"<div class='nmeta'>{ICON[nd[0]]} {B.SLOT_TIME[nd[0]]} · {E(nd[1]['food'] or '')} · {E(nd[1]['doctor'])}</div>")
        else:
            nd_html = "<div class='nlabel'>NEXT DOSE</div><div class='nname'>All done for today</div>"
        docs = {}
        for m in B.active_meds(p["id"]):
            docs.setdefault(m["doctor"], []).append(m["name"])
        def initials(d):
            w = [x for x in d.replace("Dr.", "").replace("Dr ", "").split() if x]
            return ("".join(x[0] for x in w)[:2] or "D").upper()
        dchips = "".join(f"<div class='dchip'><span class='av'>{E(initials(d))}</span>"
                         f"<div><b>{E(d)}</b><br><span class='muted'>{E(', '.join(ms))}</span></div></div>" for d, ms in docs.items())
        show(f"""<div class='phero'><div class='pgreet'><div class='huge'>🙏 Namaste {E(p['name'].title())}</div>
<div class='muted'>{B.now():%A, %d %B · %H:%M} IST</div>
<div class='sub'>Last 7 days: <b>{str(pct) + '%' if pct is not None else 'no doses due yet'}</b> of due doses marked taken</div></div>
<div class='pring'>{ring}</div><div class='pnext'>{nd_html}</div></div>
<div class='docrow'><span class='drlabel'>Your doctors</span>{dchips}<span class='joined'>→ one medicine list</span></div>""")
        day_strip(p)
        revs = B.reviews(p["id"])
        if revs:
            show(f"<div class='card' style='border-left:6px solid {PINK}'>🛡️ Your doctors reviewed <b>{len(revs)}</b> possible overlap(s) between "
                 f"prescriptions - latest: {E(revs[0]['new_med'])} vs {E(revs[0]['old_med'])} ({E(revs[0]['doctor'])}). "
                 f"<span class='muted'>Ask your doctor if you have questions.</span></div>")
        L, R = st.columns([1.4, 1], gap="large")
        with L:
            show("<h2 style='margin-bottom:0'>Today</h2>")
            schedule(p, "patient", "p")
            for m in B.active_meds(p["id"]):
                est = B.stock_estimate(m)
                if est and est[1] is not None and est[1] <= 3:
                    st.warning(f"🔔 {m['name']}: about {est[1]} day(s) of stock left (estimate from supplied quantity)")
        with R:
            st.header("🔎 Find an instruction")
            show("<div class='muted'>Any language - e.g. <i>BP wali goli khane se pehle ya baad?</i> · <i>रक्तदाबाची गोळी कधी घ्यायची?</i></div>")
            with st.form("ask"):
                q = st.text_input("Your question", key="askq")
                go_ask = st.form_submit_button("Find in my prescription", use_container_width=True)
            if go_ask and q.strip():
                try:
                    r = B.answer(p["id"], q.strip())
                    if r["status"] == "answer":
                        l = r["lines"][0]
                        show(f"<div class='card' style='border-left:6px solid {BLUE}'><div class='big'>“{E(l['text'])}”</div>"
                             f"<div class='muted'>Written by {E(l['doctor'])} · {l['date']} · exact line from your prescription</div></div>")
                    elif r["status"] == "ambiguous":
                        st.warning(r["message"])
                        for l in r["lines"]:
                            show(f"<div class='card'>“{E(l['text'])}”<div class='muted'>{E(l['doctor'])} · {l['date']}</div></div>")
                    else:
                        st.warning(r["message"])
                except B.EmbeddingError as e:
                    st.error(f"Search is unavailable right now: {e} You can still read your prescriptions below.")

            st.header("🩺 Report how you feel")
            show("<div class='muted'>Your own words, any language. Matched only to your doctor's warning lines.</div>")
            rep = st.session_state.get("rep")
            with st.form("report", clear_on_submit=True):
                t = st.text_area("What is happening?", height=90)
                send = st.form_submit_button("Send", use_container_width=True)
            if send and t.strip():
                r = B.submit_report(p["id"], t.strip())
                st.session_state["rep"] = rep = {**r, "text": t.strip(), "pid": p["id"]}
            if rep and rep.get("pid") == p["id"]:
                show(f"<div class='card'>Your message: <b>“{E(rep['text'])}”</b> <span class='muted'>(saved)</span></div>")
                if rep["step"] == "saved_unanalysed":
                    st.warning(f"Saved for your doctor to review. Automatic check unavailable: {rep['error']}")
                elif rep["step"] == "choose":
                    st.info("Is this a question about your medicines, or are you reporting how you feel?")
                    a, b = st.columns(2)
                    if a.button("I only meant to ask a question", use_container_width=True):
                        res = B.as_question(p["id"], rep["id"], rep["text"])
                        st.session_state["rep"] = {**rep, "step": "answered", "answer": res}; st.rerun()
                    if b.button("Send my concern", use_container_width=True):
                        an = B.as_concern(p["id"], rep["id"], rep["text"])
                        st.session_state["rep"] = {**rep, "step": "confirm", "analysis": an}; st.rerun()
                elif rep["step"] == "confirm":
                    an = rep["analysis"]
                    show(f"<div class='card' style='border-left:6px solid {COL.get(an['level'], BLUE)}'>Closest line your doctor wrote: "
                         f"<b>“{E(an['line'])}”</b><div class='muted'>{TXT.get(an['level'], '')} · similarity {an['score']}</div></div>")
                    st.write("Is this what you have?")
                    a, b = st.columns(2)
                    if a.button("Yes, that's it", use_container_width=True):
                        col = B.confirm_report(p["id"], rep["id"], rep["text"], an, True)
                        st.session_state["rep"] = {**rep, "step": "done", "colour": col}; st.rerun()
                    if b.button("No / not sure", use_container_width=True):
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
                    fam = B.perms(p["id"])["alerts"]
                    msg = {"red": "Your doctor has been alerted" + (" and your family" if fam else "") + ".",
                           "amber": "Recorded for review" + (" and your family has been informed" if fam else "") + ".",
                           "review": "Recorded for your doctor to review.", "green": "Recorded."}[c]
                    show(f"<div class='card' style='border-left:6px solid {COL[c]}'><span class='big'>{TXT[c]}</span> - {msg}</div>")
            sos()
            if st.button("🚨 I need urgent help (alerts my doctor now)", type="primary", use_container_width=True):
                B.urgent(p["id"], "patient"); st.error("Your doctor has been alerted in the app. " + B.EMERGENCY)

        st.header("👪 Sharing with family")
        pm = B.perms(p["id"])
        v = st.toggle(f"Family ({p['caregiver_name'] or 'caregiver'}) can see my medicines", value=pm["view"])
        rcd = st.toggle("…and can mark doses as taken", value=pm["record"], disabled=not v)
        al = st.toggle("…and gets my alerts", value=pm["alerts"], disabled=not v)
        if (v, rcd and v, al and v) != (pm["view"], pm["record"], pm["alerts"]):
            B.set_perms(p["id"], v, rcd, al); st.rerun()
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
    topbar("Family")
    p = code_login("Enter your family member's PulseHome code", "fcode")
    if p:
        pm = B.perms(p["id"])                       # checked fresh on every request
        if not pm["view"]:
            st.error(f"{p['name']} has not shared their medicines with family (or has turned sharing off).")
        else:
            B.refresh_alerts(p["id"])
            pct, tk, tot = B.adherence(p["id"], 7)
            a, b, c = st.columns(3)
            a.metric("Patient", f"{p['name']}, {p['age']}")
            b.metric("Recorded doses, last 7 days", f"{pct}%" if pct is not None else "No doses due",
                     f"{tk} of {tot} due doses marked taken" if tot else None)
            c.metric("Sharing", "View" + (" · record" if pm["record"] else "") + (" · alerts" if pm["alerts"] else ""))
            st.caption("Recorded adherence = doses marked taken ÷ doses already due. A dose not marked is not proof it was missed.")
            L, R = st.columns([1.15, 1], gap="large")
            with L:
                st.header("Today's medicines")
                if not pm["record"]:
                    st.caption("View only - the patient has not allowed family to mark doses.")
                schedule(p, "family", "f", can_record=pm["record"])
            with R:
                st.header("🔔 Alerts")
                if pm["alerts"]:
                    alert_cards(B.alerts(p["id"], for_family=True))
                else:
                    show("<div class='card muted'>Alerts are not shared with family.</div>")
                sos()
                if st.button("🚨 Urgent help needed (alerts the doctor)", type="primary", use_container_width=True):
                    B.urgent(p["id"], "family"); st.error("The doctor has been alerted in the app. " + B.EMERGENCY)

# ======================================================================= DOCTOR
else:
    topbar("Clinician workspace")
    st.sidebar.text_input("Your name (prescriber)", key="docname", placeholder="Dr. Demo Shah")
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
            show(f"<div class='card' style='background:linear-gradient(135deg,#fff,#E6EEFF)'><div class='big'>{E(p['name'])}, {p['age']}</div>"
                 f"<div class='muted'>{E(p['history'] or 'no known conditions')} · {len(B.active_rxs(p['id']))} active prescription(s)</div></div>")
            with st.expander("Current medicines from all doctors", expanded=True):
                for rx in B.active_rxs(p["id"]):
                    rx_card(rx, doctor_view=True, key="w")
            empty = pd.DataFrame([{"Medicine": "", "Active ingredient(s)": "", "For": "", "Dose": "", "Morning": False,
                                   "Afternoon": False, "Evening": False, "Night": False, "Food": "after food", "Days": 7, "Qty": None}])
            with st.form("rx"):
                st.subheader("New prescription")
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
                check = x.form_submit_button("🛡️ Check safety across doctors", help="Review overlaps only", type="primary",
                                             use_container_width=True)
                issue = y.form_submit_button("Issue prescription", use_container_width=True)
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
                st.subheader("🛡️ Overlap review - review overlaps only, not an interaction or safety check")
                if not res["semantic_ok"]:
                    st.error(f"Similar-purpose review incomplete: {res['error']} The prescription stays a draft - retry.")
                if res["unverified"]:
                    st.caption("Ingredient not given (unverified) for: " + ", ".join(res["unverified"]))
                if res["semantic_ok"] and not res["flags"]:
                    st.info(f"No shared ingredient and no similar purpose above the trial threshold {B.OVERLAP_T}. "
                            "This does not mean the combination is safe.")
                for f in res["flags"]:
                    show(f"<div class='card' style='border-left:6px solid {PINK}'><b>⚠️ {E(f['rule'])}</b>"
                         f"<table><tr><th></th><th>Existing</th><th>Proposed</th></tr>"
                         f"<tr><td>Medicine</td><td>{E(f['old']['name'])}</td><td>{E(f['new']['name'])}</td></tr>"
                         f"<tr><td>Ingredient(s)</td><td>{E(f['old']['ingredients'] or 'not given')}</td><td>{E(f['new']['ingredients'] or 'not given')}</td></tr>"
                         f"<tr><td>Purpose (as written)</td><td>{E(f['old']['purpose'] or '')}</td><td>{E(f['new']['purpose'] or '')}</td></tr>"
                         f"<tr><td>Prescriber · date</td><td>{E(f['old']['doctor'])} · {f['old']['date']}</td><td>{E(doc_name())} · draft</td></tr></table></div>")
                    with st.expander("Why this match?"):
                        if f["score"] is None:
                            st.write("Rule: same explicit active ingredient (plain text comparison, no AI). Multiple treatments can be intentional.")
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
                st.write("Recorded adherence, last 7 days: " + (f"{pct}% ({tk} of {tot} due doses)" if tot else "No doses due"))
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
                    st.markdown("**Overlap decisions (audit)**")
                    for r in revs:
                        show(f"<div class='muted'>{r['created_at'][:16].replace('T', ' ')} · {E(r['doctor'])}: {E(r['new_med'])} vs "
                             f"{E(r['old_med'])} ({E(r['old_doctor'])}) · {E(r['rule'])} · reason: “{E(r['reason'])}”</div>")
                old = [h for h in B.rx_history(p["id"]) if not h["active"]]
                if old:
                    st.markdown(f"**Prescription history ({len(old)})**")
                    for h in old:
                        rx_card(h)

# ---- BharatGen Param 2 usage panel (counts from embed() in this server process) ----
s = B.STATS
st.sidebar.markdown("---")
st.sidebar.markdown(f"**🔌 BharatGen Param 2 usage**  \n{s['calls']} calls · {s['texts']} texts embedded  \n"
                    f"avg {s['ms'] // max(1, s['calls'])} ms per call · {s['errors']} errors  \n_since this server started_")

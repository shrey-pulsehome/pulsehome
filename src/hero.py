"""Animated landing-page hero for PulseHome (pure SVG + CSS, no JavaScript, no libraries).
Rendered with streamlit.components.v1.html in a fixed-height frame, so it never shifts the layout.
The ECG line is a decorative brand motif only - PulseHome does not monitor heartbeats."""

HERO_HTML = r"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--navy:#0B1F3A;--blue:#1E5EFF;--pink:#E8457C;--bg:#EEF5FF;--muted:#5B6B82}
html,body{margin:0;background:transparent;font-family:Inter,system-ui,sans-serif;overflow:hidden}
svg{width:100%;height:auto;display:block}
text{font-family:Inter,system-ui,sans-serif}
/* background blobs drift slowly */
.blob{animation:drift 14s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
.blob.b2{animation-duration:18s;animation-delay:-6s}
@keyframes drift{from{transform:translate(0,0) scale(1)}to{transform:translate(18px,-14px) scale(1.06)}}
/* whole illustration floats gently */
.float{animation:float 7s ease-in-out infinite}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
/* doctor nodes: pop in, then pulse rings */
.doc{opacity:0;animation:pop .6s cubic-bezier(.2,.9,.3,1.3) forwards}
.doc.d2{animation-delay:.25s}.doc.d3{animation-delay:.5s}
@keyframes pop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:scale(1)}}
.doc{transform-box:fill-box;transform-origin:center}
.ring{fill:none;stroke:var(--blue);stroke-width:2;opacity:.0;animation:ring 2.4s ease-out infinite;transform-box:fill-box;transform-origin:center}
.ring.r2{animation-delay:.8s}.ring.r3{animation-delay:1.6s}
@keyframes ring{0%{opacity:.55;transform:scale(1)}100%{opacity:0;transform:scale(1.9)}}
/* connectors: first drawn, then information keeps flowing (moving dashes + travelling dots) */
.wire{fill:none;stroke:#BFD3FF;stroke-width:3;stroke-linecap:round;stroke-dasharray:400;stroke-dashoffset:400;animation:draw 1.2s ease-out .7s forwards}
.flow{fill:none;stroke:var(--blue);stroke-width:3;stroke-linecap:round;stroke-dasharray:8 16;opacity:0;animation:flow 1.1s linear infinite, appear .4s ease 1.6s forwards}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes flow{to{stroke-dashoffset:-24}}
@keyframes appear{to{opacity:1}}
.dot{fill:var(--blue)}
/* the unified record card + rows appear in sequence */
.card{opacity:0;animation:rise .7s ease-out 1.4s forwards}
.row{opacity:0;animation:rise .5s ease-out forwards}
.row.a{animation-delay:1.9s}.row.b{animation-delay:2.15s}.row.c{animation-delay:2.4s}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
/* step chain: overlap -> doctor review -> patient understands, lit one after another, looping */
.step{opacity:.35;animation:light 9s ease-in-out infinite}
.step.s1{animation-delay:3s}.step.s2{animation-delay:4.5s}.step.s3{animation-delay:6s}
@keyframes light{0%,4%{opacity:.35}10%,55%{opacity:1}65%,100%{opacity:.35}}
.chain{fill:none;stroke:#F7B6CB;stroke-width:3;stroke-dasharray:6 10;animation:flow 1s linear infinite}
.badge-pulse{animation:bp 1.8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes bp{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
/* ECG brand line: faint base + a bright travelling pulse */
.ecg-base{fill:none;stroke:#C9D8F0;stroke-width:2.5}
.ecg-pulse{fill:none;stroke:var(--pink);stroke-width:3.5;stroke-linecap:round;stroke-dasharray:90 1400;stroke-dashoffset:90;animation:pulse 3.2s cubic-bezier(.6,.1,.4,.9) infinite;filter:drop-shadow(0 0 4px rgba(232,69,124,.6))}
@keyframes pulse{from{stroke-dashoffset:90}to{stroke-dashoffset:-1400}}
@media (prefers-reduced-motion: reduce){*{animation:none !important}.doc,.card,.row,.flow{opacity:1}.wire{stroke-dashoffset:0}.step{opacity:1}}
</style></head><body>
<svg viewBox="0 0 620 470" fill="#0B1F3A" role="img" aria-label="Prescriptions from several doctors flow into one patient medicine list; a possible overlap is flagged for doctor review; the patient finds the instruction in their language.">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#1E5EFF"/></marker>
    <marker id="arrowp" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M0,0 L10,5 L0,10 z" fill="#E8457C"/></marker>
    <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#0B1F3A" flood-opacity=".12"/></filter>
    <path id="p1" d="M118,78 C190,78 190,170 262,170"/>
    <path id="p2" d="M118,200 C180,200 200,200 262,200"/>
    <path id="p3" d="M118,322 C190,322 190,230 262,230"/>
  </defs>
  <circle class="blob" cx="470" cy="120" r="120" fill="#DCE8FF"/>
  <circle class="blob b2" cx="150" cy="380" r="95" fill="#FCE4EE"/>
  <g class="float">
    <!-- doctors -->
    <g class="doc d1"><circle class="ring" cx="78" cy="78" r="34"/><circle cx="78" cy="78" r="34" fill="#fff" filter="url(#sh)"/>
      <text x="78" y="74" text-anchor="middle" font-size="15" font-weight="800">Dr A</text><text x="78" y="92" text-anchor="middle" font-size="11" fill="#5B6B82">heart</text></g>
    <g class="doc d2"><circle class="ring r2" cx="78" cy="200" r="34"/><circle cx="78" cy="200" r="34" fill="#fff" filter="url(#sh)"/>
      <text x="78" y="196" text-anchor="middle" font-size="15" font-weight="800">Dr B</text><text x="78" y="214" text-anchor="middle" font-size="11" fill="#5B6B82">sugar</text></g>
    <g class="doc d3"><circle class="ring r3" cx="78" cy="322" r="34"/><circle cx="78" cy="322" r="34" fill="#fff" filter="url(#sh)"/>
      <text x="78" y="318" text-anchor="middle" font-size="15" font-weight="800">Dr C</text><text x="78" y="336" text-anchor="middle" font-size="11" fill="#5B6B82">joints</text></g>
    <!-- connectors: drawn, then flowing, with dots travelling towards the record -->
    <use href="#p1" class="wire"/><use href="#p2" class="wire"/><use href="#p3" class="wire"/>
    <use href="#p1" class="flow" marker-end="url(#arrow)"/><use href="#p2" class="flow" marker-end="url(#arrow)"/><use href="#p3" class="flow" marker-end="url(#arrow)"/>
    <circle class="dot" r="5"><animateMotion dur="2.2s" repeatCount="indefinite" begin="1.6s"><mpath href="#p1"/></animateMotion></circle>
    <circle class="dot" r="5"><animateMotion dur="2.2s" repeatCount="indefinite" begin="2.1s"><mpath href="#p2"/></animateMotion></circle>
    <circle class="dot" r="5"><animateMotion dur="2.2s" repeatCount="indefinite" begin="2.6s"><mpath href="#p3"/></animateMotion></circle>
    <!-- unified record -->
    <g class="card"><rect x="268" y="110" width="232" height="190" rx="22" fill="#fff" filter="url(#sh)"/>
      <text x="290" y="142" font-size="12" font-weight="700" fill="#1E5EFF">ONE MEDICINE LIST</text>
      <text x="290" y="164" font-size="17" font-weight="800">Kamla, 72 · 3 doctors</text>
      <g class="row a"><rect x="288" y="178" width="192" height="32" rx="10" fill="#F3F7FF"/><rect x="288" y="178" width="6" height="32" rx="3" fill="#1E5EFF"/>
        <text x="302" y="199" font-size="13" font-weight="700">Demo A · BP · morning</text></g>
      <g class="row b"><rect x="288" y="216" width="192" height="32" rx="10" fill="#F3F7FF"/><rect x="288" y="216" width="6" height="32" rx="3" fill="#12B76A"/>
        <text x="302" y="237" font-size="13" font-weight="700">Demo B · sugar · night</text></g>
      <g class="row c"><rect x="288" y="254" width="192" height="32" rx="10" fill="#F3F7FF"/><rect x="288" y="254" width="6" height="32" rx="3" fill="#F79009"/>
        <text x="302" y="275" font-size="13" font-weight="700">Demo D · joints · evening</text></g>
    </g>
    <!-- chain: record -> overlap -> doctor review -> patient understands -->
    <path class="chain" d="M384,300 C384,330 384,330 384,346" marker-end="url(#arrowp)"/>
    <g class="step s1"><g class="badge-pulse"><rect x="292" y="350" width="184" height="34" rx="17" fill="#FFF1F5" stroke="#E8457C" stroke-width="1.5"/>
      <text x="384" y="372" text-anchor="middle" font-size="13" font-weight="800" fill="#B4235A">⚠ Possible overlap</text></g></g>
    <path class="chain" d="M476,367 C515,367 525,367 540,330" marker-end="url(#arrowp)"/>
    <g class="step s2"><rect x="505" y="270" width="104" height="54" rx="14" fill="#fff" filter="url(#sh)"/>
      <text x="557" y="292" text-anchor="middle" font-size="12" font-weight="800">Doctor</text><text x="557" y="309" text-anchor="middle" font-size="12" font-weight="800" fill="#12B76A">reviews ✓</text></g>
    <path class="chain" d="M557,270 C578,225 578,160 560,120" marker-end="url(#arrowp)"/>
    <g class="step s3"><rect x="470" y="40" width="146" height="74" rx="16" fill="#0B1F3A"/>
      <text x="543" y="64" text-anchor="middle" font-size="11.5" font-weight="600" fill="#fff">“BP wali goli kab?”</text>
      <text x="543" y="84" text-anchor="middle" font-size="11.5" font-weight="800" fill="#9CC0FF">→ “Demo A, morning,</text>
      <text x="543" y="100" text-anchor="middle" font-size="11.5" font-weight="800" fill="#9CC0FF">after breakfast”</text></g>
  </g>
  <!-- ECG brand motif (decorative) -->
  <path class="ecg-base" d="M0,440 L170,440 L186,420 L200,456 L216,404 L232,450 L246,440 L620,440"/>
  <path class="ecg-pulse" d="M0,440 L170,440 L186,420 L200,456 L216,404 L232,450 L246,440 L620,440"/>
</svg></body></html>"""

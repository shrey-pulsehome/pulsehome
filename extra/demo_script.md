# 90-second demo script (fictional data)

**0:00 Problem (15 s)** - "Kamla, 72, sees two doctors. Each writes a separate prescription. Nobody sees both. PulseHome gives her one medicine list, and lets the second doctor spot an overlap - even when it is written in another language."

**0:15 Doctor 2 (30 s)** - Dr. Demo Shah drafts *Demo C for उच्च रक्तचाप*. Click **🛡️ Check safety across doctors**.
"Param 2 Embedding matched 'उच्च रक्तचाप' with Dr. Rao's 'high blood pressure' - score shown here, threshold 0.86. It's a review flag, not a verdict." Open **Why this match?**
Then a combination containing Demoazole: "This one is caught by a plain ingredient rule - no AI needed." Remove it, add Demo B for blood sugar, issue.

**0:45 Patient (25 s)** - One Today list from both doctors, big cards, Mark taken (shows who and when).
Ask: *"BP wali goli khane se pehle ya baad?"* → "the exact English line Dr. Rao wrote - nothing generated."
Report: *"Dawai ke baad chakkar aa raha hai"* → confirm "Dizziness, fainting or falling" → 🔴, doctor inbox, family alerted because Kamla allowed it.

**1:10 Proof (20 s)** - Terminal shows each `[Param 2]` call; evaluation table: keyword matching caught 2/15 same-condition pairs, Param 2 15/15; one failure we found and show.
"Many doctors. One medicine list. Ask in your language."

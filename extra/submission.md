# Submission text (short)

**PulseHome - Many doctors. One medicine list. Ask in your language.**

Older adults in India often see several doctors who each write separate prescriptions; nobody sees the full list, and the same
purpose or ingredient can be prescribed twice, described in different words or languages. PulseHome gives the patient one
medicine list across doctors. Before issuing, a doctor runs "Check safety across doctors": a plain shared-ingredient rule plus
BharatGen Param 2 Embedding similarity between medicine purposes (e.g. "उच्च रक्तचाप" vs "high blood pressure"), with a recorded
decision for every flag. Patients and family (with consent) see one daily schedule, mark doses once, find the exact doctor-written
instruction by asking in Hindi, Marathi, Hinglish or English, and report symptoms that are matched to the doctor's own warning lines.

Param 2 Embedding is the only AI model; nothing is generated. Team-written test sets (EN/HI/MR/Hinglish): similar-purpose 15/15 vs
2/15 for keyword matching; instruction search top-1 13/15 vs 7/15; danger lines 11/11 caught, 0 false alarms (tiny sets, thresholds
tuned on them, not clinical validation; failures documented). Next: held-out evaluation, real logins (OTP/ABHA), pharmacist review,
ABDM record import, voice in Indian languages.

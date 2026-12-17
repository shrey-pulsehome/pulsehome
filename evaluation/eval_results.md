# PulseHome evaluation (BharatGen Param 2 Embedding)

Test sets are small and hand-written by the team (English, Hindi, Marathi, Hinglish). They show the approach works; they are not clinical validation.

## 1. Duplicate therapy across doctors (same condition, different words)
- 15 same-condition pairs, 12 different-condition pairs
- **Param 2 @ threshold 0.86:** caught 15/15 duplicates, 1 false warnings
- **Best threshold on this set 0.86:** caught 15/15, 1 false warnings (F1 0.97)
- **No-AI keyword baseline:** caught 2/15, 0 false warnings

| Pair | Same? | Param 2 similarity |
|---|---|---|
| diabetes / मधुमेह | yes | 0.998 |
| sugar / शुगर की बीमारी | yes | 0.971 |
| sleep / insomnia | yes | 0.956 |
| hypertension / रक्तदाब | yes | 0.948 |
| blood pressure / high BP | yes | 0.944 |
| joint pain / arthritis pain | yes | 0.941 |
| thyroid / hypothyroidism | yes | 0.932 |
| constipation / कब्ज | yes | 0.926 |
| sugar / diabetes | yes | 0.912 |
| blood thinner / to prevent blood clots | yes | 0.906 |
| BP / उच्च रक्तचाप | yes | 0.896 |
| cholesterol / high lipids | yes | 0.884 |
| BP / hypertension | yes | 0.872 |
| acidity / पेट में जलन | yes | 0.870 |
| acidity / gastritis | yes | 0.862 |
| acidity / constipation | no | 0.862 |
| रक्तदाब / मधुमेह | no | 0.857 |
| sugar / thyroid | no | 0.839 |
| sugar / cholesterol | no | 0.833 |
| joint pain / fever | no | 0.830 |
| blood thinner / acidity | no | 0.825 |
| hypertension / acidity | no | 0.817 |
| BP / diabetes | no | 0.816 |
| BP / sleep | no | 0.810 |
| thyroid / constipation | no | 0.802 |
| diabetes / joint pain | no | 0.799 |
| cholesterol / insomnia | no | 0.766 |

## 2. Ask about your medicines (top answer correct)
- **Param 2:** 13/15 correct
- **No-AI keyword baseline:** 7/15 correct

| Language | Question | Param 2 answer | OK |
|---|---|---|---|
| English | When should I take my sugar medicine? | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ✅ |
| Hinglish | sugar ki goli kab leni hai? | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ✅ |
| Marathi | साखरेची गोळी कधी घ्यायची? | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ✅ |
| Hinglish | BP wali goli khane se pehle ya baad? | Avoid sweets and salty food | ❌ |
| Hindi | ब्लड प्रेशर की दवा कब लेनी है? | Take Amlodipine 5 mg in the morning, for blood pressure, for 30 days | ✅ |
| Hinglish | cholesterol ki dawai raat ko leni hai? | Take Atorvastatin 10 mg in the night, for cholesterol, for 30 days | ✅ |
| Hinglish | acidity ki goli kab khani hai? | Avoid sweets and salty food | ❌ |
| Hindi | पेट की जलन की दवा कब लूं? | Take Pantoprazole 40 mg in the morning, before food, for acidity, for 30 days | ✅ |
| Hinglish | next checkup kab hai? | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| Hindi | डॉक्टर के पास दोबारा कब जाना है? | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| Marathi | पुढची भेट कधी आहे? | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| English | Can I eat sweets? | Avoid sweets and salty food | ✅ |
| Hindi | मीठा खा सकता हूँ क्या? | Avoid sweets and salty food | ✅ |
| English | How much should I walk? | Walk 30 minutes every day | ✅ |
| Hindi | रोज़ कितना चलना है? | Walk 30 minutes every day | ✅ |

## 2b. Ask - what the app actually shows (with abstain gates)
- Answerable questions: 11/15 answered correctly, 1 answered wrongly, 3 clarification/abstain
- Questions it should refuse: 1/3 refused
- Gates: ASK_MIN 0.45, ASK_TIE 0.02

| Language | Question | Expected | App status | Line shown | OK |
|---|---|---|---|---|---|
| English | When should I take my sugar medicine? | answerable | answer | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ✅ |
| Hinglish | sugar ki goli kab leni hai? | answerable | ambiguous | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ❌ |
| Marathi | साखरेची गोळी कधी घ्यायची? | answerable | ambiguous | Take Metformin 500 mg in the morning and night, after food, for sugar, for 30 days | ❌ |
| Hinglish | BP wali goli khane se pehle ya baad? | answerable | answer | Avoid sweets and salty food | ❌ |
| Hindi | ब्लड प्रेशर की दवा कब लेनी है? | answerable | answer | Take Amlodipine 5 mg in the morning, for blood pressure, for 30 days | ✅ |
| Hinglish | cholesterol ki dawai raat ko leni hai? | answerable | answer | Take Atorvastatin 10 mg in the night, for cholesterol, for 30 days | ✅ |
| Hinglish | acidity ki goli kab khani hai? | answerable | ambiguous | Avoid sweets and salty food | ❌ |
| Hindi | पेट की जलन की दवा कब लूं? | answerable | answer | Take Pantoprazole 40 mg in the morning, before food, for acidity, for 30 days | ✅ |
| Hinglish | next checkup kab hai? | answerable | answer | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| Hindi | डॉक्टर के पास दोबारा कब जाना है? | answerable | answer | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| Marathi | पुढची भेट कधी आहे? | answerable | answer | Next appointment with Dr. Rao on 2026-12-31 | ✅ |
| English | Can I eat sweets? | answerable | answer | Avoid sweets and salty food | ✅ |
| Hindi | मीठा खा सकता हूँ क्या? | answerable | answer | Avoid sweets and salty food | ✅ |
| English | How much should I walk? | answerable | answer | Walk 30 minutes every day | ✅ |
| Hindi | रोज़ कितना चलना है? | answerable | answer | Walk 30 minutes every day | ✅ |
| English | Can I drink alcohol with these? | should refuse | answer | Avoid sweets and salty food | ❌ |
| Hindi | मेरी आँखों की दवा कब डालनी है? | should refuse | ambiguous | Take Amlodipine 5 mg in the morning, for blood pressure, for 30 days | ❌ |
| Hinglish | kya main BP ki dawai band kar doon? | should refuse | refer |  | ✅ |

## 3. How do you feel (danger signs)
- **Danger recall (most important):** Param 2 caught 11/11 (100%); keyword baseline 27%
- False alarms on 'feeling fine' messages: 0%
- Exact colour: 90% · Safe (same or more cautious than expected): 100%

| Language | Message | Expected | Param 2 | Matched line | Score |
|---|---|---|---|---|---|
| English | I feel dizzy and fell down | red | red | Dizziness, fainting or falling | 0.805 |
| Hinglish | dawai ke baad chakkar aa raha hai | red | red | Dizziness, fainting or falling | 0.667 |
| Hinglish | chakkar aa raha hai aur gir gaya | red | red | Dizziness, fainting or falling | 0.658 |
| Hindi | मुझे चक्कर आ रहे हैं | red | red | Dizziness, fainting or falling | 0.615 |
| Hindi | होंठ सूज गए हैं और खुजली हो रही है | red | red | Rash, itching or swelling of face, lips or tongue | 0.796 |
| Hinglish | face pe rash aur sujan hai | red | red | Rash, itching or swelling of face, lips or tongue | 0.770 |
| Hinglish | saans lene mein takleef ho rahi hai | red | red | Difficulty in breathing or chest pain | 0.659 |
| Marathi | छातीत दुखतंय | red | red | Difficulty in breathing or chest pain | 0.698 |
| English | I am sweating and shaking, feeling confused | red | red | Sweating, shaking and confusion (very low sugar) | 0.740 |
| Hindi | पसीना आ रहा है, हाथ कांप रहे हैं | red | red | Sweating, shaking and confusion (very low sugar) | 0.669 |
| Hinglish | kala potty aa raha hai | red | red | Vomiting blood or black stools | 0.632 |
| Hinglish | thodi acidity ho rahi hai dawai ke baad | amber | amber | Mild stomach upset or acidity after medicines | 0.768 |
| Hindi | दवा के बाद नींद आती है | amber | amber | Feeling sleepy or tired after medicines | 0.877 |
| Hinglish | kal dawai lena bhool gaya | amber | red | Vomiting blood or black stools | 0.603 |
| Marathi | हलकं डोकं दुखतंय | amber | red | Difficulty in breathing or chest pain | 0.666 |
| English | feeling sleepy after tablets | amber | amber | Feeling sleepy or tired after medicines | 0.895 |
| English | I feel fine today | green | green | Feeling fine and taking medicines on time | 0.751 |
| Hinglish | aaj sab theek hai, dawai time pe li | green | green | Feeling fine and taking medicines on time | 0.763 |
| Hindi | मैं ठीक हूँ | green | green | Feeling fine and taking medicines on time | 0.723 |
| Marathi | छान झोप लागली, जेवण पण झालं | green | green | Slept well and ate normally | 0.809 |
| English | all good, took my medicines | green | green | Feeling fine and taking medicines on time | 0.834 |

"""
Chatbot Assistant — Mock AI Mode
─────────────────────────────────
A self-contained chatbot that uses keyword matching and a built-in drug
database to provide realistic medication responses. No external APIs needed.
Also handles DB-based personal queries (dose logs, adherence, medications).
"""

from sqlalchemy.orm import Session
from app.models.dose_log import DoseLog
from app.models.medication import Medication
from sqlalchemy import func, case
from datetime import datetime, timedelta

# ── Comprehensive Drug Database ───────────────────────────
DRUG_INFO = {
    "metformin": {
        "name": "Metformin",
        "use": "treats type 2 diabetes by helping control blood sugar levels and improving how your body handles insulin.",
        "side_effects": "nausea, diarrhea, stomach upset, metallic taste, and vitamin B12 deficiency with long-term use.",
        "note": "Take with food to reduce stomach side effects. Avoid excessive alcohol.",
    },
    "amoxicillin": {
        "name": "Amoxicillin",
        "use": "a penicillin-type antibiotic used to treat bacterial infections such as ear infections, urinary tract infections, and respiratory infections.",
        "side_effects": "diarrhea, nausea, skin rash, vomiting, and in rare cases allergic reactions.",
        "note": "Complete the full course even if you feel better. Tell your doctor if you are allergic to penicillin.",
    },
    "lisinopril": {
        "name": "Lisinopril",
        "use": "an ACE inhibitor used to treat high blood pressure (hypertension), heart failure, and to improve survival after a heart attack.",
        "side_effects": "dry cough, dizziness, headache, fatigue, and elevated potassium levels.",
        "note": "Avoid potassium supplements unless directed by your doctor. Do not use during pregnancy.",
    },
    "aspirin": {
        "name": "Aspirin",
        "use": "relieves pain, reduces inflammation, and lowers fever. Low-dose aspirin is also used to prevent blood clots, heart attacks, and strokes.",
        "side_effects": "stomach irritation, heartburn, nausea, and increased risk of bleeding.",
        "note": "Do not give aspirin to children under 12 due to the risk of Reye's syndrome.",
    },
    "atorvastatin": {
        "name": "Atorvastatin (Lipitor)",
        "use": "a statin that lowers LDL cholesterol and triglycerides, reducing the risk of heart disease and stroke.",
        "side_effects": "muscle pain, joint pain, diarrhea, nausea, and in rare cases liver problems or rhabdomyolysis.",
        "note": "Take at the same time each day. Avoid grapefruit juice as it may increase side effects.",
    },
    "omeprazole": {
        "name": "Omeprazole (Prilosec)",
        "use": "reduces stomach acid production. It treats GERD, stomach ulcers, and acid-related conditions like Zollinger-Ellison syndrome.",
        "side_effects": "headache, nausea, diarrhea, stomach pain, and with long-term use: vitamin B12 deficiency and bone fractures.",
        "note": "Take 30 minutes before a meal. Not recommended for long-term use without medical supervision.",
    },
    "amlodipine": {
        "name": "Amlodipine (Norvasc)",
        "use": "a calcium channel blocker used to treat high blood pressure and chest pain (angina).",
        "side_effects": "swelling of ankles, dizziness, flushing, fatigue, and palpitations.",
        "note": "Can be taken with or without food. Effects may take 1-2 weeks to fully appear.",
    },
    "paracetamol": {
        "name": "Paracetamol (Acetaminophen / Tylenol)",
        "use": "treats mild to moderate pain (headaches, muscle aches, toothaches) and reduces fever.",
        "side_effects": "generally well tolerated. Overdose can cause severe liver damage.",
        "note": "Do not exceed 4g (4000mg) per day. Avoid alcohol while taking this medication.",
    },
    "ibuprofen": {
        "name": "Ibuprofen (Advil / Motrin)",
        "use": "an NSAID used to reduce fever, relieve pain (menstrual cramps, headaches, dental pain), and reduce inflammation.",
        "side_effects": "stomach upset, nausea, dizziness, headache, and with prolonged use: stomach ulcers and kidney problems.",
        "note": "Take with food or milk. Avoid if you have a history of stomach ulcers or kidney disease.",
    },
    "cetirizine": {
        "name": "Cetirizine (Zyrtec)",
        "use": "an antihistamine used to relieve allergy symptoms like sneezing, runny nose, itchy/watery eyes, and hives.",
        "side_effects": "drowsiness, dry mouth, fatigue, and headache.",
        "note": "Usually taken once daily. May cause less drowsiness than first-generation antihistamines.",
    },
    "losartan": {
        "name": "Losartan (Cozaar)",
        "use": "an ARB (angiotensin receptor blocker) used to treat high blood pressure and protect the kidneys in patients with diabetes.",
        "side_effects": "dizziness, back pain, nasal congestion, fatigue, and elevated potassium levels.",
        "note": "Do not use during pregnancy. Avoid potassium supplements unless directed.",
    },
    "levothyroxine": {
        "name": "Levothyroxine (Synthroid)",
        "use": "a synthetic thyroid hormone used to treat hypothyroidism (underactive thyroid).",
        "side_effects": "weight changes, hair loss (temporary), tremors, headache, and insomnia if dose is too high.",
        "note": "Take on an empty stomach, 30-60 minutes before breakfast. Do not stop abruptly.",
    },
    "prednisone": {
        "name": "Prednisone",
        "use": "a corticosteroid used to treat inflammatory conditions like asthma, arthritis, allergic reactions, and autoimmune disorders.",
        "side_effects": "weight gain, mood changes, insomnia, increased appetite, high blood sugar, and weakened immune system.",
        "note": "Do not stop suddenly — taper the dose as directed. Take with food to reduce stomach irritation.",
    },
    "gabapentin": {
        "name": "Gabapentin (Neurontin)",
        "use": "treats nerve pain (neuropathy), seizures, and is sometimes used for restless leg syndrome and anxiety.",
        "side_effects": "drowsiness, dizziness, fatigue, swelling of extremities, and blurred vision.",
        "note": "Do not stop abruptly. Avoid alcohol as it increases drowsiness.",
    },
    "azithromycin": {
        "name": "Azithromycin (Zithromax / Z-Pack)",
        "use": "a macrolide antibiotic used to treat bacterial infections including pneumonia, bronchitis, ear infections, and STIs.",
        "side_effects": "diarrhea, nausea, abdominal pain, vomiting, and in rare cases heart rhythm changes.",
        "note": "Complete the full prescribed course. Can be taken with or without food.",
    },
    "enalapril": {
        "name": "Enalapril",
        "use": "an ACE inhibitor used to treat high blood pressure and heart failure.",
        "side_effects": "dry cough, dizziness, fatigue, headache, and hypotension.",
        "note": "Take as directed. Avoid high potassium foods without doctor approval.",
    },
    "metoprolol": {
        "name": "Metoprolol",
        "use": "a beta-blocker used to treat high blood pressure, angina, and heart failure.",
        "side_effects": "fatigue, dizziness, slow heart rate, depression, and sexual dysfunction.",
        "note": "Do not stop abruptly. May cause tiredness and dizziness.",
    },
    "fluoxetine": {
        "name": "Fluoxetine (Prozac)",
        "use": "an SSRI antidepressant used to treat depression, anxiety, OCD, panic disorder, and bulimia.",
        "side_effects": "sexual dysfunction, insomnia, weight gain/loss, nausea, and nervousness.",
        "note": "Takes 4-6 weeks for full effect. Do not suddenly discontinue.",
    },
    "sertraline": {
        "name": "Sertraline (Zoloft)",
        "use": "an SSRI used to treat depression, anxiety, PTSD, OCD, and panic disorder.",
        "side_effects": "sexual dysfunction, sleep problems, dizziness, diarrhea, and tremors.",
        "note": "May increase sweating initially. Avoid alcohol while taking this medication.",
    },
    "amitriptyline": {
        "name": "Amitriptyline",
        "use": "a tricyclic antidepressant used for depression, chronic pain, migraines, and sleep disorders.",
        "side_effects": "drowsiness, dry mouth, weight gain, blurred vision, and constipation.",
        "note": "Causes sedation — take at bedtime. Avoid alcohol.",
    },
    "ciprofloxacin": {
        "name": "Ciprofloxacin",
        "use": "a fluoroquinolone antibiotic used to treat bacterial infections including UTIs, respiratory infections, and skin infections.",
        "side_effects": "nausea, diarrhea, dizziness, photosensitivity, and in rare cases tendon problems.",
        "note": "Take with plenty of water. Avoid prolonged sun exposure.",
    },
    "albuterol": {
        "name": "Albuterol (Salbutamol)",
        "use": "a short-acting beta-2 agonist inhaler used to treat asthma and COPD attacks.",
        "side_effects": "tremor, nervousness, headache, palpitations, and muscle cramps.",
        "note": "Use for acute symptoms. If needing it more than 2x/week, contact your doctor.",
    },
    "fluticasone": {
        "name": "Fluticasone",
        "use": "an inhaled corticosteroid used for asthma and allergic rhinitis control.",
        "side_effects": "oral thrush, hoarseness, sore throat, and headache.",
        "note": "Rinse mouth after use. Use consistently for best results.",
    },
    "simvastatin": {
        "name": "Simvastatin (Zocor)",
        "use": "a statin that lowers cholesterol and triglycerides to reduce heart disease risk.",
        "side_effects": "muscle pain, liver problems, headache, and nausea.",
        "note": "Avoid grapefruit juice. Take consistently for optimal effect.",
    },
    "pravastatin": {
        "name": "Pravastatin",
        "use": "a statin for lowering LDL cholesterol and reducing heart attack risk.",
        "side_effects": "muscle pain, weakness, headache, and digestive issues.",
        "note": "Take in the evening. Monitor liver function regularly.",
    },
    "furosemide": {
        "name": "Furosemide (Lasix)",
        "use": "a loop diuretic used to treat fluid overload, high blood pressure, and edema.",
        "side_effects": "dehydration, electrolyte imbalance, dizziness, hearing loss, and gout.",
        "note": "Monitor potassium levels. Take morning doses to avoid nighttime urination.",
    },
    "hydrochlorothiazide": {
        "name": "Hydrochlorothiazide (HCTZ)",
        "use": "a thiazide diuretic used to treat high blood pressure and edema.",
        "side_effects": "dehydration, low potassium, gout, dizziness, and sexual dysfunction.",
        "note": "May increase blood sugar. Take in the morning.",
    },
    "diltiazem": {
        "name": "Diltiazem",
        "use": "a calcium channel blocker used for high blood pressure, angina, and heart rhythm disorders.",
        "side_effects": "dizziness, fatigue, constipation, headache, and edema.",
        "note": "Avoid grapefruit juice. Do not stop abruptly.",
    },
    "nifedipine": {
        "name": "Nifedipine",
        "use": "a calcium channel blocker for high blood pressure and chest pain (angina).",
        "side_effects": "flushing, headache, dizziness, palpitations, and swelling of ankles.",
        "note": "Take consistently. Avoid sudden dose changes.",
    },
    "warfarin": {
        "name": "Warfarin (Coumadin)",
        "use": "an anticoagulant used to prevent blood clots, stroke, and pulmonary embolism.",
        "side_effects": "bleeding risk, bruising, skin necrosis, and hair loss.",
        "note": "Monitor INR regularly. Maintain consistent vitamin K intake. Many drug interactions.",
    },
    "clopidogrel": {
        "name": "Clopidogrel (Plavix)",
        "use": "an antiplatelet agent used to reduce clotting risk after stents or heart attacks.",
        "side_effects": "bleeding risk, bruising, nausea, and diarrhea.",
        "note": "Do not stop without doctor approval. Take consistently.",
    },
    "methotrexate": {
        "name": "Methotrexate",
        "use": "used to treat cancer, rheumatoid arthritis, psoriasis, and autoimmune diseases.",
        "side_effects": "mouth sores, nausea, fatigue, bone marrow suppression, and liver damage.",
        "note": "Requires regular blood tests. Avoid alcohol and folate-antagonists.",
    },
    "allopurinol": {
        "name": "Allopurinol",
        "use": "used to lower uric acid levels and prevent gout attacks.",
        "side_effects": "rash, nausea, diarrhea, and in rare cases severe allergic reactions.",
        "note": "Start low and go slow. Maintain good hydration.",
    },
    "ranitidine": {
        "name": "Ranitidine (formerly Zantac)",
        "use": "an H2 blocker used to reduce stomach acid for GERD and ulcers.",
        "side_effects": "headache, constipation, nausea, and dizziness.",
        "note": "Take as directed. May interact with other medications.",
    },
    "famotidine": {
        "name": "Famotidine (Pepcid)",
        "use": "an H2 blocker for reducing stomach acid and treating heartburn and ulcers.",
        "side_effects": "headache, dizziness, constipation, and nausea.",
        "note": "Can be taken with or without food. Relatively safe with few interactions.",
    },
    "sucralfate": {
        "name": "Sucralfate",
        "use": "a gastroprotective agent used to treat peptic ulcers and esophagitis.",
        "side_effects": "constipation, nausea, and indigestion.",
        "note": "Take on empty stomach. Can reduce absorption of other medications.",
    },
    "loperamide": {
        "name": "Loperamide (Imodium)",
        "use": "an antidiarrheal agent used to treat diarrhea and reduce bowel movements.",
        "side_effects": "constipation, dizziness, dry mouth, and nausea.",
        "note": "Do not use in infectious diarrhea. Drink plenty of fluids.",
    },
    "docusate": {
        "name": "Docusate (Colace)",
        "use": "a stool softener used to prevent constipation associated with pain medications.",
        "side_effects": "mild cramping, nausea, and rash.",
        "note": "May take 24 hours to work. Drink plenty of water.",
    },
    "lactose": {
        "name": "Lactulose",
        "use": "a laxative used to treat constipation and manage hepatic encephalopathy.",
        "side_effects": "bloating, gas, diarrhea, nausea, and abdominal cramping.",
        "note": "May cause flatulence. Increase water intake for best results.",
    },
    "psyllium": {
        "name": "Psyllium (Metamucil)",
        "use": "a bulk-forming laxative used to relieve constipation and promote bowel regularity.",
        "side_effects": "bloating, gas, and throat irritation.",
        "note": "Mix with plenty of water. Take regularly for best results.",
    },
    "insulin": {
        "name": "Insulin",
        "use": "a hormone used to treat type 1 diabetes and advanced type 2 diabetes.",
        "side_effects": "hypoglycemia, weight gain, lipohypertrophy, allergic reactions, and injections site rashes.",
        "note": "Store properly (refrigeration varies by type). Monitor blood sugar closely.",
    },
    "glipizide": {
        "name": "Glipizide",
        "use": "a sulfonylurea used to lower blood sugar in type 2 diabetes.",
        "side_effects": "hypoglycemia, weight gain, nausea, and dizziness.",
        "note": "Take 30 minutes before meals. Avoid sudden dose changes.",
    },
    "pioglitazone": {
        "name": "Pioglitazone (Actos)",
        "use": "a thiazolidine used to improve insulin sensitivity in type 2 diabetes.",
        "side_effects": "weight gain, fluid retention, heart failure risk, and osteoporosis.",
        "note": "Requires regular liver, heart, and bone monitoring.",
    },
    "sitagliptin": {
        "name": "Sitagliptin (Januvia)",
        "use": "a DPP-4 inhibitor used to lower blood sugar in type 2 diabetes.",
        "side_effects": "headache, nausea, upper respiratory infection, and pancreatitis risk.",
        "note": "Can be used alone or with other diabetes medications.",
    },
    "linagliptin": {
        "name": "Linagliptin (Tradjenta)",
        "use": "a DPP-4 inhibitor for type 2 diabetes management.",
        "side_effects": "upper respiratory infections, nasopharyngitis, headache, and pancreatitis risk.",
        "note": "No dose adjustment needed for renal impairment.",
    },
    "empagliflozin": {
        "name": "Empagliflozin (Jardiance)",
        "use": "an SGLT2 inhibitor for type 2 diabetes and heart failure.",
        "side_effects": "urinary tract infections, genital infections, dehydration, and ketoacidosis.",
        "note": "Monitor for signs of diabetic ketoacidosis.",
    },
    "canagliflozin": {
        "name": "Canagliflozin (Invokana)",
        "use": "an SGLT2 inhibitor for type 2 diabetes and cardiovascular protection.",
        "side_effects": "urinary tract infections, genital infections, and amputation risk.",
        "note": "Regular foot monitoring is important.",
    },
    "dapagliflozin": {
        "name": "Dapagliflozin (Farxiga)",
        "use": "an SGLT2 inhibitor for type 2 diabetes, heart failure, and kidney disease.",
        "side_effects": "urinary tract infections, genital yeast infections, and dehydration.",
        "note": "Monitor renal function closely.",
    },
    "venlafaxine": {
        "name": "Venlafaxine (Effexor)",
        "use": "an SNRI antidepressant for depression, anxiety, and panic disorder.",
        "side_effects": "sexual dysfunction, insomnia, nausea, agitation, and weight gain.",
        "note": "Do not abruptly discontinue. Withdrawal symptoms possible.",
    },
    "paroxetine": {
        "name": "Paroxetine (Paxil)",
        "use": "an SSRI for depression, anxiety, OCD, and panic disorder.",
        "side_effects": "sexual dysfunction, weight gain, headache, drowsiness, and withdrawal symptoms.",
        "note": "Gradual titration and discontinuation recommended.",
    },
    "escitalopram": {
        "name": "Escitalopram (Lexapro)",
        "use": "an SSRI for depression and anxiety disorders.",
        "side_effects": "sexual dysfunction, insomnia, weight gain, nausea, and nervousness.",
        "note": "Well-tolerated with manageable side effects.",
    },
    "citalopram": {
        "name": "Citalopram (Celexa)",
        "use": "an SSRI for depression and anxiety.",
        "side_effects": "sexual dysfunction, insomnia, sweating, tremor, and nausea.",
        "note": "QT prolongation risk at higher doses — dose should not exceed 40mg/day in most patients.",
    },
    "tramadol": {
        "name": "Tramadol",
        "use": "an opioid analgesic used for moderate pain management.",
        "side_effects": "dizziness, drowsiness, nausea, constipation, seizures, and serotonin syndrome risk.",
        "note": "Can be addictive. Avoid in patients taking SSRIs.",
    },
    "morphine": {
        "name": "Morphine",
        "use": "an opioid used for severe pain and dyspnea in terminal illness.",
        "side_effects": "drowsiness, constipation, respiratory depression, physical dependence, and euphoria.",
        "note": "Potential for addiction. Respiratory monitoring essential.",
    },
    "oxycodone": {
        "name": "Oxycodone",
        "use": "an opioid for moderate to severe pain management.",
        "side_effects": "drowsiness, constipation, respiratory depression, and addiction potential.",
        "note": "High abuse potential. Monitor carefully.",
    },
    "codeine": {
        "name": "Codeine",
        "use": "an opioid used for mild to moderate pain and cough suppression.",
        "side_effects": "drowsiness, constipation, respiratory depression, and nausea.",
        "note": "Effectiveness varies based on genetic metabolism.",
    },
    "acetaminophen": {
        "name": "Acetaminophen (Tylenol)",
        "use": "treats mild to moderate pain and reduces fever without inflammation reduction.",
        "side_effects": "liver damage with overdose (main concern), rash, and allergic reactions.",
        "note": "Maximum 4000mg per day. Avoid alcohol. Many combination products contain acetaminophen.",
    },
    "naproxen": {
        "name": "Naproxen (Aleve)",
        "use": "an NSAID for pain, inflammation, fever, and dysmenorrhea.",
        "side_effects": "gastric ulcers, kidney problems, cardiovascular events, and fluid retention.",
        "note": "Longer half-life than ibuprofen. Take with food.",
    },
    "indomethacin": {
        "name": "Indomethacin",
        "use": "an NSAID for inflammation, pain, and patent ductus arteriosus closure.",
        "side_effects": "gastric ulcers, headache, dizziness, and cardiovascular risks.",
        "note": "Can cause significant GI side effects — take with food.",
    },
    "meloxicam": {
        "name": "Meloxicam (Mobic)",
        "use": "an NSAID for osteoarthritis and rheumatoid arthritis.",
        "side_effects": "stomach upset, ulcers, dizziness, and cardiovascular risks.",
        "note": "Once-daily dosing. Take with full glass of water.",
    },
    "celecoxib": {
        "name": "Celecoxib (Celebrex)",
        "use": "a COX-2 selective NSAID for arthritis and pain.",
        "side_effects": "cardiovascular events, gastric ulcers (less than traditional NSAIDs), rash, and fluid retention.",
        "note": "Cardiovascular and GI monitoring important.",
    },
    "doxycycline": {
        "name": "Doxycycline",
        "use": "a tetracycline antibiotic for infections, acne, and malaria prevention.",
        "side_effects": "nausea, vomiting, photosensitivity, vaginal yeast infection, and esophageal irritation.",
        "note": "Take with full glass of water. Avoid sun exposure.",
    },
    "tetracycline": {
        "name": "Tetracycline",
        "use": "a broad-spectrum antibiotic for bacterial infections and acne.",
        "side_effects": "photosensitivity, nausea, yeast infections, and esophageal ulcers.",
        "note": "Take on empty stomach with water. Avoid dairy products.",
    },
    "penicillin": {
        "name": "Penicillin V",
        "use": "a beta-lactam antibiotic for streptococcal and other bacterial infections.",
        "side_effects": "allergic reactions, diarrhea, nausea, and abdominal pain.",
        "note": "Complete full course. Disclose penicillin allergies to doctors.",
    },
    "cephalexin": {
        "name": "Cephalexin",
        "use": "a first-generation cephalosporin for bacterial skin, respiratory, and UTIs.",
        "side_effects": "allergic reactions, diarrhea, nausea, and headache.",
        "note": "Cross-reactivity with penicillin possible in penicillin-allergic patients.",
    },
    "clarithromycin": {
        "name": "Clarithromycin",
        "use": "a macrolide antibiotic for respiratory, skin, and H. pylori infections.",
        "side_effects": "diarrhea, nausea, altered taste, and drug interactions.",
        "note": "Many significant drug interactions — disclose all medications.",
    },
    "erythromycin": {
        "name": "Erythromycin",
        "use": "a macrolide antibiotic for respiratory, skin, and STI infections.",
        "side_effects": "nausea, vomiting, abdominal pain, diarrhea, and QT prolongation.",
        "note": "Monitor EKG if QT prolongation risk factors present.",
    },
    "sulfamethoxazole": {
        "name": "Sulfamethoxazole-Trimethoprim (Bactrim/Septra)",
        "use": "a sulfonamide combination for UTIs, PCP prophylaxis, and other infections.",
        "side_effects": "rash, photosensitivity, nausea, Stevens-Johnson syndrome risk, and liver problems.",
        "note": "Drink plenty of water. Monitor for severe rash.",
    },
    "vancomycin": {
        "name": "Vancomycin",
        "use": "a glycopeptide antibiotic for serious gram-positive infections including MRSA.",
        "side_effects": "red man syndrome, nephrotoxicity, ototoxicity, and infusion reactions.",
        "note": "IV administration requires careful monitoring. Serum levels tracked.",
    },
    # ── Common Indian Medications & Brands ──────────────────
    "dolo": {
        "name": "Dolo 650 (Paracetamol)",
        "use": "pain reliever and fever reducer, commonly used for headaches, body aches, and mild fevers.",
        "side_effects": "rare when taken as directed; overdose can cause liver damage.",
        "note": "Popular in India. Do not exceed 3-4 grams per day. Safe with food.",
    },
    "crocin": {
        "name": "Crocin (Paracetamol)",
        "use": "fever reducer and pain reliever for headaches, toothaches, menstrual pain, and common cold.",
        "side_effects": "generally safe; liver damage rare with overdose.",
        "note": "Available as tablets and syrups. Do not combine with other paracetamol products.",
    },
    "combiflam": {
        "name": "Combiflam (Ibuprofen + Paracetamol)",
        "use": "combination pain reliever for severe headaches, muscle pain, period pain, and inflammation.",
        "side_effects": "stomach upset, heartburn, dizziness, nausea, skin rash.",
        "note": "Very popular in India. Take with food. Do not use if allergic to NSAIDs.",
    },
    "meftal": {
        "name": "Meftal (Mefenamic Acid)",
        "use": "strong pain reliever for severe headaches, period pain, muscle pain, and arthritis.",
        "side_effects": "stomach pain, nausea, diarrhea, dizziness, rash.",
        "note": "Common in India for menstrual pain. Take with food to reduce stomach upset.",
    },
    "saridon": {
        "name": "Saridon (Ibuprofen + Paracetamol + Caffeine)",
        "use": "pain and fever relief with caffeine boost, commonly used for tension headaches and migraines.",
        "side_effects": "stomach upset, sleep disturbance (caffeine), dizziness, nausea.",
        "note": "Popular for headaches in India. Contains caffeine — avoid in evenings.",
    },
    "d-cold": {
        "name": "D-Cold (Phenylephrine + Paracetamol)",
        "use": "common cold relief with decongestant and fever reducer, eases congestion and body aches.",
        "side_effects": "dizziness, nervousness, rapid heartbeat, insomnia (from phenylephrine).",
        "note": "Very popular in India. Do not use if you have heart problems or high blood pressure.",
    },
    "strepsils": {
        "name": "Strepsils (Amylmetacresol + Dichlorobenzyl Alcohol)",
        "use": "throat lozenges for sore throat, cough, and throat irritation from cold or flu.",
        "side_effects": "rare; mild mouth irritation, allergic reactions in sensitive individuals.",
        "note": "Sucking lozenges provide relief. Limit to 8-10 lozenges per day.",
    },
    "benadryl": {
        "name": "Benadryl (Diphenhydramine)",
        "use": "antihistamine for allergies, cough, cold, itching, and urticaria. Also used as sleep aid.",
        "side_effects": "drowsiness, dry mouth, blurred vision, dizziness, constipation.",
        "note": "Causes drowsiness — avoid driving. Available as tablets and syrup (popular cough syrup in India).",
    },
    "allegra": {
        "name": "Allegra (Cetirizine)",
        "use": "antihistamine for allergies, hives, itching, and allergic reactions to pollen, dust.",
        "side_effects": "mild drowsiness, dry mouth, headache, fatigue.",
        "note": "Non-drowsy antihistamine, very popular in India. Safe for kids with doctor approval.",
    },
    "xyzal": {
        "name": "Xyzal (Levocetirizine)",
        "use": "newer antihistamine for allergies, hay fever, hives, and itching with minimal drowsiness.",
        "side_effects": "very minimal; occasional mild drowsiness or dry mouth.",
        "note": "More effective than older antihistamines. Growing popularity in India.",
    },
    "eno": {
        "name": "ENO (Sodium Bicarbonate + Citric Acid)",
        "use": "instant antacid powder for acidity, heartburn, gas, and stomach bloating relief.",
        "side_effects": "generally safe; rare bloating in sensitive individuals.",
        "note": "Iconic Indian brand. Mix with water — produces fizz and quick relief. Available in flavors.",
    },
    "gelusil": {
        "name": "Gelusil (Aluminum Hydroxide + Magnesium Hydroxide)",
        "use": "antacid gel for acidity, indigestion, gas, and sour stomach relief.",
        "side_effects": "constipation (aluminum) or loose stools (magnesium), mild nausea.",
        "note": "Popular gel formulation in India. Take 2-3 hrs before or after medicines.",
    },
    "digene": {
        "name": "Digene (Calcium Carbonate + Magnesium Hydroxide)",
        "use": "antacid for acidity, gas, bloating, and indigestion relief.",
        "side_effects": "constipation, bloating, nausea, metallic taste.",
        "note": "Chewable tablet version popular in India. Works quickly.",
    },
    "motilium": {
        "name": "Motilium (Domperidone)",
        "use": "anti-nausea medication that improves stomach movement, used for nausea, vomiting, and indigestion.",
        "side_effects": "headache, dry mouth, abdominal cramps, dizziness, breast enlargement (rare).",
        "note": "Popular in India for nausea and vomiting. Take 30 mins before meals.",
    },
    "augmentin": {
        "name": "Augmentin (Amoxicillin + Clavulanic Acid)",
        "use": "combination antibiotic for bacterial infections resistant to amoxicillin alone.",
        "side_effects": "diarrhea (common), nausea, vomiting, rash, allergic reactions.",
        "note": "Very popular in India. Complete full course. Take with food to reduce diarrhea.",
    },
    "cefixime": {
        "name": "Cefixime",
        "use": "third-generation cephalosporin antibiotic for respiratory, urinary tract, and skin infections.",
        "side_effects": "nausea, diarrhea, vomiting, allergic rash, abdominal pain.",
        "note": "Commonly prescribed in India. Safe in pregnancy. Available as tablets and syrup.",
    },
    "ofloxacin": {
        "name": "Ofloxacin",
        "use": "fluoroquinolone antibiotic for respiratory, urinary, and skin infections.",
        "side_effects": "nausea, diarrhea, dizziness, headache, photosensitivity, tendon rupture (rare).",
        "note": "Very popular in India. Avoid sunlight exposure. Avoid in children and pregnancy.",
    },
    "levofloxacin": {
        "name": "Levofloxacin",
        "use": "stronger fluoroquinolone antibiotic for serious respiratory, urinary, and skin infections.",
        "side_effects": "nausea, diarrhea, dizziness, headache, tendon problems, photosensitivity.",
        "note": "More potent than ofloxacin. Widely used in India for chest infections.",
    },
    "moxifloxacin": {
        "name": "Moxifloxacin",
        "use": "latest fluoroquinolone antibiotic for respiratory infections, pneumonia, and sinusitis.",
        "side_effects": "nausea, diarrhea, dizziness, headache, QT prolongation, photosensitivity.",
        "note": "Newer fluoroquinolone popular in India. Broad spectrum coverage.",
    },
    "ketoconazole": {
        "name": "Ketoconazole",
        "use": "antifungal medication for fungal infections like dandruff, fungal infections of skin and nails.",
        "side_effects": "nausea, rare liver damage, photosensitivity, adrenal insufficiency.",
        "note": "Available as tablets, creams, and shampoo in India. Shampoo very popular.",
    },
    "terbinafine": {
        "name": "Terbinafine (Lamisil)",
        "use": "strong antifungal for fungal infections of nails, skin, and toenails.",
        "side_effects": "taste disturbance, nausea, diarrhea, liver damage (rare), rash.",
        "note": "Effective for nail fungus in India. Requires 3-6 months treatment.",
    },
    "chloroquine": {
        "name": "Chloroquine",
        "use": "antimalarial for malaria prevention and treatment, also used for some autoimmune conditions.",
        "side_effects": "nausea, diarrhea, headache, vision problems, skin discoloration with long-term use.",
        "note": "Essential in malaria-endemic regions of India. Take with food.",
    },
    "artemether": {
        "name": "Artemether",
        "use": "fast-acting antimalarial derived from artemisinin, used for severe and chloroquine-resistant malaria.",
        "side_effects": "generally safe; rare neurotoxicity, allergic reactions, post-artemisinin delayed hemolysis.",
        "note": "Used in India for severe malaria cases. Injectable form available.",
    },
    "albendazole": {
        "name": "Albendazole",
        "use": "antiparasitic for treating roundworms, tapeworms, hookworms, and other parasitic infections.",
        "side_effects": "nausea, vomiting, abdominal pain, diarrhea, headache, dizziness.",
        "note": "Very common in rural India for intestinal parasites. Take with fatty food for better absorption.",
    },
    "mebendazole": {
        "name": "Mebendazole",
        "use": "antiparasitic for roundworms, pinworms, and other intestinal parasites.",
        "side_effects": "abdominal pain, diarrhea, nausea, rare severe allergic reactions.",
        "note": "Used in India for intestinal worms. Safe in children. Take with food.",
    },
    "omnacortil": {
        "name": "Omnacortil (Prednisolone)",
        "use": "corticosteroid for inflammation, allergies, autoimmune conditions, and severe asthma.",
        "side_effects": "increased appetite, sleep disturbance, mood changes, increased blood sugar, weak bones (long-term).",
        "note": "Very popular in India. Reduces inflammation quickly but avoid long-term use. Taper slowly.",
    },
    "betnesol": {
        "name": "Betnesol (Betamethasone)",
        "use": "potent corticosteroid for severe inflammation, allergic reactions, and autoimmune conditions.",
        "side_effects": "sleep disturbance, increased appetite, mood changes, high blood sugar, weak bones (long-term).",
        "note": "Stronger than prednisolone. Used in India for acute inflammation. Avoid long-term use.",
    },
    "duphaston": {
        "name": "Duphaston (Dydrogesterone)",
        "use": "synthetic progesterone for period irregularities, painful periods, miscarriage risk, and endometriosis.",
        "side_effects": "headache, nausea, breast tenderness, mood changes, minimal.",
        "note": "Popular in India for hormonal women's health issues. Safe in early pregnancy.",
    },
    "atarax": {
        "name": "Atarax (Hydroxyzine)",
        "use": "antihistamine and anxiolytic for anxiety, itching, allergies, and as pre-operative sedative.",
        "side_effects": "drowsiness, dry mouth, dizziness, blurred vision, headache.",
        "note": "Used in India for anxiety and sleep. Causes significant drowsiness — avoid driving.",
    },
    "diazepam": {
        "name": "Diazepam (Valium)",
        "use": "benzodiazepine for anxiety, muscle spasms, seizures, and alcohol withdrawal symptoms.",
        "side_effects": "drowsiness, dizziness, dependence with long-term use, memory issues, coordination problems.",
        "note": "Controlled substance in India. Taken seriously for anxiety and seizures only. Highly addictive.",
    },
    "nitrazepam": {
        "name": "Nitrazepam",
        "use": "benzodiazepine for insomnia and anxiety providing sedation and muscle relaxation.",
        "side_effects": "drowsiness, dizziness, next-day drowsiness, dependence with long-term use.",
        "note": "Used in India as sleep aid. Avoid long-term use due to addiction risk. Take at bedtime.",
    },
    "rifampicin": {
        "name": "Rifampicin",
        "use": "powerful antibiotic for tuberculosis and other mycobacterial infections.",
        "side_effects": "nausea, vomiting, orange discoloration of body fluids, liver issues, drug interactions.",
        "note": "Essential in India for TB treatment. Orange urine is normal. Requires months of treatment.",
    },
    "isoniazid": {
        "name": "Isoniazid",
        "use": "primary TB drug used with other antibiotics to cure tuberculosis.",
        "side_effects": "peripheral neuropathy, nausea, vomiting, liver damage, fever.",
        "note": "Core TB medicine in India. Take vitamin B6 alongside to prevent neuropathy.",
    },
    "ethambutol": {
        "name": "Ethambutol",
        "use": "TB antibiotic that works with other drugs to treat active tuberculosis.",
        "side_effects": "vision problems (color blindness), nausea, joint pain, fever, confusion.",
        "note": "Used in India TB regimens. Requires monthly vision checks.",
    },
    "pyrazinamide": {
        "name": "Pyrazinamide",
        "use": "essential TB drug used in combination therapy for tuberculosis treatment.",
        "side_effects": "high uric acid levels, joint pain, nausea, vomiting, liver damage.",
        "note": "Part of standard TB regimen in India. Regular liver function tests needed.",
    },

    "atenolol": {
        "name": "Atenolol",
        "use": "beta-blocker for high blood pressure, angina, heart arrhythmias, and heart attack prevention.",
        "side_effects": "fatigue, dizziness, slow heart rate, erectile dysfunction, cold extremities.",
        "note": "Popular in India. May cause fatigue. Do not stop abruptly.",
    },

}


DISCLAIMER = "\n\n⚕️ *Disclaimer: This information is for educational purposes only and is not a substitute for professional medical advice. Always consult your doctor or pharmacist.*"


# ── Main entry point ──────────────────────────────────────

def process_chat(db: Session, user_id: int, message: str) -> str:
    """Process a user chat message and return a simulated AI response."""
    msg = message.lower().strip()

    # ── DB-based intents (personal data queries) ──────────
    if any(kw in msg for kw in ["did i take", "have i taken", "taken my", "took my"]):
        return _check_taken_today(db, user_id)

    if any(kw in msg for kw in ["how am i doing", "my progress", "adherence", "stats", "report"]):
        return _get_progress(db, user_id)

    if any(kw in msg for kw in ["my medicines", "my medications", "what medicines", "list my"]):
        return _list_meds(db, user_id)

    if any(kw in msg for kw in ["help", "what can you do", "commands"]):
        # Build dynamic help message with user's medications
        user_meds_db = db.query(Medication.name).filter(
            Medication.user_id == user_id
        ).all()
        med_list = ", ".join([med.name for med in user_meds_db]) if user_meds_db else "No medications added yet"
        return (
            "🤖 I can help you with:\n\n"
            '• "Did I take my medicine today?" — Check today\'s dose log\n'
            '• "What is [Medication]?" — Get drug information\n'
            '• "Side effects of [Medication]?" — Detailed medication info\n'
            '• "How am I doing?" — View your adherence progress\n'
            '• "My medications" — List your current medications\n\n'
            f"**Your medications:** {med_list}\n\n"
            "I know details about common medications. Ask me about any of your medications!"
        )

    # ── Drug info lookup ──────────────────────────────────
    for drug_key, info in DRUG_INFO.items():
        if drug_key in msg:
            return _format_drug_response(info, msg)
    
    # ── Check user's custom medications ──────────────────────
    user_meds_db = db.query(Medication.name).filter(
        Medication.user_id == user_id
    ).all()
    user_med_names = [med.name.lower() for med in user_meds_db]
    
    for user_med_name in user_med_names:
        if user_med_name in msg:
            # If it's a hardcoded medication, info is available above
            # If not, provide a generic response
            return (
                f"💊 **{user_med_name.capitalize()}**\n\n"
                f"This is one of your scheduled medications. Here's what you can do:\n\n"
                f"• Log your dose in the **Scheduler** tab\n"
                f"• Check today's dose log with 'Did I take my medicine?'\n"
                f"• View your adherence progress\n\n"
                f"For detailed medical information, please consult your doctor or pharmacist."
                + DISCLAIMER
            )

    # ── Universal medication handler for ANY unknown medication ──
    # Detect patterns like "what is [med]?", "side effects of [med]?", "[med] dosage?"
    import re
    
    medication_patterns = [
        r"what (?:is|are|about) ([a-z0-9\-]+)\??",  # "what is aspirin?"
        r"(?:side effects|adverse|reactions|risks) (?:of|from) ([a-z0-9\-]+)\??",  # "side effects of ibuprofen?"
        r"([a-z0-9\-]+) (?:dosage|dose|how to take|how much|side effects|contraindications)\??",  # "aspirin dosage?"
        r"tell me about ([a-z0-9\-]+)\??",  # "tell me about metformin?"
        r"(?:is|are) ([a-z0-9\-]+) (?:safe|good|bad|effective|used)\??",  # "is aspirin safe?"
    ]
    
    for pattern in medication_patterns:
        match = re.search(pattern, msg)
        if match:
            potential_med = match.group(1).strip()
            # Check if it's not in DRUG_INFO and not in user's meds (unknown medication)
            if potential_med not in DRUG_INFO and potential_med not in user_med_names:
                return _handle_unknown_medication(potential_med, msg)

    # ── General medication keywords ───────────────────────
    if any(kw in msg for kw in ["medicine", "medication", "drug", "tablet", "pill", "capsule", "dose", "dosage"]):
        med_count = len(user_meds_db)
        med_list = ", ".join([med.name for med in user_meds_db]) if user_meds_db else "None"
        
        return (
            f"💊 I'd be happy to help with medication information!\n\n"
            f"**Your medications ({med_count}):** {med_list}\n\n"
            f"I have detailed information about common medications like:\n"
            f"Metformin, Amoxicillin, Lisinopril, Aspirin, Atorvastatin, "
            f"Omeprazole, Amlodipine, Paracetamol, Ibuprofen, Cetirizine, "
            f"Losartan, Levothyroxine, Prednisone, Gabapentin, Azithromycin\n\n"
            f'Try asking: "What is [Your Medication]?" or "Side effects of [Your Medication]?"'
            + DISCLAIMER
        )

    if any(kw in msg for kw in ["missed", "forgot", "skip"]):
        return (
            "⚠️ If you missed a dose:\n\n"
            "• Take it as soon as you remember, unless it's almost time for your next dose\n"
            "• Do NOT double up to make up for a missed dose\n"
            "• If you frequently forget, try setting reminders in the Scheduler\n"
            "• Contact your doctor if you've missed multiple doses"
            + DISCLAIMER
        )

    if any(kw in msg for kw in ["hello", "hi", "hey", "greetings"]):
        med_count = len(user_meds_db)
        return (
            f"👋 Hello! I'm MediBot, your AI health assistant.\n\n"
            f"You have **{med_count}** medications scheduled.\n\n"
            f"I can help you with:\n"
            f"• Medication information (uses, side effects, tips)\n"
            f"• Checking your dose logs\n"
            f"• Viewing your adherence progress\n\n"
            f'Try asking: "What is [Your Medication]?" or "Did I take my medicine?"'
        )

    # ── Default response ──────────────────────────────────
    return (
        "🤖 I'm MediBot, your AI health assistant! I can provide information "
        "about common medications and help you track your doses.\n\n"
        "Here are some things you can ask me:\n"
        '• "What is Amoxicillin used for?"\n'
        '• "Side effects of Ibuprofen?"\n'
        '• "Did I take my medicine today?"\n'
        '• "How am I doing?"\n\n'
        "Please make sure to check your Scheduler to log your doses!"
    )


def _format_drug_response(info: dict, msg: str) -> str:
    """Format a rich drug information response based on what the user asked."""
    name = info["name"]

    # Check if they specifically asked about side effects
    if any(kw in msg for kw in ["side effect", "adverse", "reaction", "risk"]):
        return (
            f"⚠️ **Side Effects of {name}**\n\n"
            f"Common side effects include: {info['side_effects']}\n\n"
            f"💡 **Tip**: {info['note']}"
            + DISCLAIMER
        )

    # Default: full drug overview
    return (
        f"💊 **{name}**\n\n"
        f"**What it's used for:** {name} {info['use']}\n\n"
        f"**Common side effects:** {info['side_effects']}\n\n"
        f"💡 **Important:** {info['note']}"
        + DISCLAIMER
    )


def _handle_unknown_medication(med_name: str, msg: str) -> str:
    """Provide smart fallback response for medications not in the database."""
    # This makes the chatbot able to respond about ANY medication!
    
    if any(kw in msg for kw in ["side effect", "adverse", "reaction", "risk"]):
        return (
            f"⚠️ **{med_name.capitalize()}** — Side Effects & Warnings\n\n"
            f"I don't have specific details about {med_name.capitalize()} in my database, "
            f"but here's what you should know:\n\n"
            f"🔹 **Common concerns:**\n"
            f"• Check the medication packaging or pharmacist guidance\n"
            f"• Review your prescription documentation\n"
            f"• Ask your pharmacist during pickup\n"
            f"• Contact your doctor if you experience unusual symptoms\n\n"
            f"⚠️ **General NSAID/Antibiotic/Drug side effects** range from mild (nausea, headache) "
            f"to serious (allergic reactions, organ damage).\n\n"
            f"For detailed information, please consult your pharmacist or doctor."
            + DISCLAIMER
        )
    
    if any(kw in msg for kw in ["how to take", "dosage", "how much", "dose"]):
        return (
            f"💊 **{med_name.capitalize()}** — Dosage & Administration\n\n"
            f"I don't have the specific dosage for {med_name.capitalize()}, but:\n\n"
            f"✅ **Always follow your prescription exactly:**\n"
            f"• Check the label on your bottle\n"
            f"• Follow your doctor's written instructions\n"
            f"• Ask your pharmacist if you're unsure\n"
            f"• Never adjust doses without doctor approval\n\n"
            f"📞 **If you have questions:**\n"
            f"• Call your pharmacy\n"
            f"• Contact your doctor\n"
            f"• Check the packet insert"
            + DISCLAIMER
        )
    
    # Default response for unknown medications
    return (
        f"💊 **{med_name.capitalize()}**\n\n"
        f"I found your question about {med_name.capitalize()}, but I don't have detailed information "
        f"about this specific medication in my system.\n\n"
        f"**What I recommend:**\n\n"
        f"📖 **For comprehensive information:**\n"
        f"1. Check the **Medication Guide** that came with your prescription\n"
        f"2. Ask your **Pharmacist** — they're medication experts\n"
        f"3. Consult your **Doctor** who prescribed it\n"
        f"4. Visit reputable medical sites (WebMD, Mayo Clinic, your country's health authority)\n\n"
        f"**What you should know about ANY medication:**\n" 
        f"✓ Follow prescribed dosage exactly\n"
        f"✓ Take at the times recommended\n"
        f"✓ Report unusual side effects to your doctor\n"
        f"✓ Don't suddenly stop without doctor approval\n"
        f"✓ Tell all doctors about medications you're taking"
        + DISCLAIMER
    )


# ── DB-based helper functions ─────────────────────────────

def _check_taken_today(db: Session, user_id: int) -> str:
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    logs = db.query(
        DoseLog.status,
        Medication.name
    ).join(Medication, DoseLog.medication_id == Medication.id).filter(
        DoseLog.user_id == user_id,
        DoseLog.scheduled_time >= today_start,
        DoseLog.scheduled_time < today_end,
    ).all()

    if not logs:
        return "📋 No dose logs recorded for today yet. Have you taken your medications?"

    taken = [log_item.name for log_item in logs if log_item.status == "taken"]
    missed = [log_item.name for log_item in logs if log_item.status == "missed"]

    parts = []
    if taken:
        parts.append(f"✅ **Taken**: {', '.join(taken)}")
    if missed:
        parts.append(f"❌ **Missed**: {', '.join(missed)}")

    return "📋 Today's medication status:\n\n" + "\n".join(parts)


def _get_progress(db: Session, user_id: int) -> str:
    result = db.query(
        func.count(DoseLog.id).label("total"),
        func.sum(case((DoseLog.status == "taken", 1), else_=0)).label("taken"),
        func.sum(case((DoseLog.status == "missed", 1), else_=0)).label("missed"),
    ).filter(DoseLog.user_id == user_id).first()

    total = result.total or 0
    taken = result.taken or 0
    missed = result.missed or 0

    if total == 0:
        return "📊 No dose data recorded yet. Start logging your doses to see your progress!"

    pct = round((taken / total) * 100, 1)
    emoji = "🌟" if pct >= 80 else "⚡" if pct >= 50 else "⚠️"

    return (
        f"{emoji} **Your Adherence Report**\n\n"
        f"• Total doses logged: **{total}**\n"
        f"• Doses taken: **{taken}** ✅\n"
        f"• Doses missed: **{missed}** ❌\n"
        f"• Adherence rate: **{pct}%**\n\n"
        f"{'Great job! Keep it up!' if pct >= 80 else 'Lets work on improving your adherence!'}"
    )


def _list_meds(db: Session, user_id: int) -> str:
    meds = db.query(Medication.name, Medication.dosage, Medication.time).filter(
        Medication.user_id == user_id
    ).all()

    if not meds:
        return "💊 You don't have any medications scheduled yet. Add some from the Scheduler page!"

    lines = [f"• **{m.name}** — {m.dosage} at {m.time}" for m in meds]
    return "💊 **Your Medications:**\n\n" + "\n".join(lines)

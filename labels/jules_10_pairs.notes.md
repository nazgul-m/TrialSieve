# Label sheet: how to fill it

AI labels for these 10 pairs are in `jules_10_pairs_ai.csv`: made by Claude (Opus 5.5) on Nov 29 at
Jules's request, not by hand, and every row says so in its `labeled_by` column. Report them apart from
the hand labels.

Fastest: `python -m trialsieve label --sheet labels/jules_10_pairs.csv` and open http://127.0.0.1:8010 (keys 1-4, select
words in the note to quote them; every label is saved to the CSV as you go). Or open
`jules_10_pairs.csv` in any spreadsheet. For every row, read the patient note below and fill:

- `label`: met, not_met, unknown or not_applicable (definitions and examples: `labels/README.md`).
  For an exclusion rule, met means the exclusion applies (the patient is out). Unknown only when
  nothing in the note bears on the rule, even by clear implication: a stated negative ("no other
  medical history"), a number or normal result, a history or medication list, a date, or the
  patient's plan answers a rule.
- `quote`: the exact words from the note you relied on (needed for met and not_met).
- `comment`: anything odd, such as a rule that was split badly.

The sheet leaves out the experts' verdict for each pair on purpose, so it cannot sway the labels.

# Patient notes

## trec-202128

The patient is a 60-year-old Spanish man presenting with shortness of breath about a day before. The symptoms began acutely and progressively worsened. He is a known case of COPD since 2 years ago. The spirometry revealed post-bronchodilator FEV1/FVC = 60% of predicted values. He smokes 20 cigarette per day. His past medical history is remarkable for BPH and he is using Flomax for that. His family history is positive for HTN in his brother. His medication includes Duo-Neb inhaled q4 hr PRN, Vit D3 1000 units per day and Flomax for his PBH. He is an obese man who is acutely ill but oriented and conscious. The vital signs are as bellow:
BP: 135/80
RR: 25/min
HR: 75 bpm
BMI: 40
O2sat: 90%

## trec-202129

The patient is a 24-year-old man who has had type 1 diabetes for 11 years. He presents to the emergency room with hyperglycemia and concern for possible diabetic ketoacidosis after not taking his insulin for 3 days. The patient reports that he is currently homeless and has lost his supply of insulin, syringes, glucometer, and glucose testing supplies. The patient states that at the time of his initial diagnosis with type 1 diabetes he was hospitalized with a glucose value >1000 mg/dL. At the time, he was experiencing polyuria, polydipsia, and polyphagia. He reports that he has been on insulin since the time of his diagnosis, and he has never been prescribed oral agents for diabetes management. Most recently, he has been using insulin glargine 55 units once daily, and insulin aspart sliding scale 3 times daily. The patient has had previous episodes of diabetic ketoacidosis, for which he was hospitalized. With this episode of hyperglycemia, he is not experiencing any nausea, vomiting, or abdominal discomfort, and he appears well. His lab studies showed:
A1c: 11.3%
Creatinine: 0.9 mg/dL with eGFR >60 mL/min
Aspartate aminotransferase (AST): 17 U/L
Alanine aminotransferase (ALT): 14 U/L
Beta-hydroxybutyrate: 0.1 mmol/L
Bicarbonate: 25 mEq/L
Anion Gap: 14 mEq/L

## trec-202132

A 17 year old boy  complains of vomiting, non-bloody diarrhea, abdominal pain, fever, chills and loss of appetite for the past 3 days. He ate a salad at a restaurant prior to his diarrhea onset. Physical exam was remarkable for pallor, jaundice, and diffuse abdominal tenderness. Lab results were as follows:
Hemoglobin: 9.7 g/dL
Platelet: 110,000 /cu.mm
Creatinine: 3.6 mg/dL
blood urea nitrogen (BUN): 73 mg/dL
direct bilirubin: 2.4 mg/dL
lactate dehydrogenase (LDH): 881 IU/L (normal: 110-265 IU/L)
Peripheral blood smear showed a moderate number of schistocytes and helmet cells.  Shiga-like toxin-producing E. coli (STEC) stx1/stx2 were found in stools. 
He has no other underlying disease and he is not on any medications.

## trec-202134

The patient is a 47-year-old Asian woman complaining of persistent feelings of sadness. She lost interest in activities she used to enjoy. She states that her mood is mostly depressed for the past 3 weeks. She also lost her appetite , which led to about 5kg weight loss. She complains of loss of energy and feelings of worthlessness nearly every day. She is not using any drugs and she does not smoke. She doesn't drink alcohol. She used to exercise every day for at least 30 min. But she doesn't have enough energy to do so for the past 3 weeks. She also has some digestive issues recently. She is married and has 4 children. She is menopausal. Her husband was recently diagnosed with colon cancer and he is starting his chemotherapy. There is nothing remarkable in her past medical history and her drug history is only positive for Vit D3 1000 units daily. Her family history is negative for any psychologic problems. Her HAM-D score is 20.

## trec-202136

The patient is a 32-year-old obese woman who came to the clinic with weight concerns. She is 165 cm tall and her weight is 113 kg.  She is complaining of sleep apnea, PCO and dissatisfaction with her body shape. She is a high-school teacher married for 5 years. She doesn't use any contraceptive methods for the past 4 months and she had no prior pregnancies. She doesn't smoke or use any drugs. She likes to try diets and exercise to lose weight. She completed the four square step test in 14 seconds. Her BP: 130/80, HR: 195/min and her BMI is: 41.54. Her labs:
FBS: 98 mg/dl
TG: 150 mg/dl
Cholesterol: 180 mg/dl
LDL: 90 mg/dl
HDL: 35 mg/dl
Her cardiac assessment is normal. Her joints and ROM are within  normal.

## trec-202144

The patient is a 14-year-old boy complaining of scoliosis and back pain. He has no other medical condition. He used to be able to play routine activities such as basketball and soccer, however, he recently has problem doing them. The pain is in his leg and back and aggravated by physical activities. He prefer lying down most of the time. He is not happy with his body gesture and complaints of shoulder imbalance and shifting his head to right. Patient is a well-dressed and well-nourished adolescent who is alert and cooperative. The left shoulder is slightly higher than the right shoulder. The scoliotic curve is measured as 45 degree. The patients is candidate for scoliosis surgery according to perioperative MEP monitoring

## trec-202147

A 62-year-old African-American man presented with left upper and lower extremity weakness, associated with dark visual spot in right eye, right facial numbness, facial drop and slurred speech. He denied dyspnea, headache, palpitations, chest pain, fever, dizziness, bowel or urinary incontinence, loss of consciousness. His medical history was significant for hypertension, hyperlipidemia and hypothyroidism. He smokes cigarette 1 pack per day for 40 years and alcohol consumption of 5 to 6 beers per week. He is not aware about his family history. He is using Levothyroxine, Atorvastatin and HTCZ. His vital signs were stable in the primary evaluation. Left-sided facial droop, dysarthria, and left-sided hemiplegia were seen in the physical exam. His National Institutes of Health Stroke Scale (NIHSS) score was calculated as 7. Initial CT angiogram of head and neck reported no acute intracranial findings. Intravenous recombinant tissue plasminogen activator (t-PA) was administered as well as high-dose statin therapy. The patient was admitted to the intensive care unit to be monitored for 24 hours. MRI of the head revealed an acute 1.7-cm infarct of the right periventricular white matter and posterior right basal ganglia.

## trec-202148

Fernandez is a 41 year man who is a professional soccer player. He came to the clinic with itchy foot. Physical exam revealed localized scaling and maceration between the third and fourth of his right toe. It became inflamed and sore, with mild fissuring. The dorsum and sole of the foot was unaffected. There is no pus or tearing in the affected area. He didn't use ant topical ointment on the lesion and has no positive history for any underlying disease such as DM. He smokes 15 cigarettes per day and drinks a beer per day. His family history is positive for hyperlipidemia in her mother and MI in her father. He is in relation with several partners and use condom during the intercourse. His physical exam and lab studies were normal otherwise. Tinea pedis infection confirmed as his diagnosis by the observation of segmented fungal hyphae during a microscopic KOH wet mount examination.

## trec-20215

74M hx of CAD s/p CABG, EF 60% prior CVA (no residual deficits), HTN, HL, DMII, Moderate to Severe PVD was referred to cardiology for evaluation of PVD, and on examination patient was found to have carotid bruits. Upon further review of symptoms the pt reports + Occasional dizziness, no prior syncope occasional HA, Denies CP/SOB. No sensory or motor defects. He recalls that he might have had a stroke 10-15 years ago without any residual deficit. Prior to CABG he only had diaphoresis.
Further review of systems is notable for absence of chest pain, dyspnea on exertion, paroxysmal nocturnal dyspnea, orthopnea, palpitations, syncope or presyncope. He underwent Carotid U/S that showed significant bilateral carotid stenosis, L>R. Angiography revealed an 80% stenosis of the R ICA and a 90% L ICA stenosis. Cerebral angiography further revealed patent right ACA and MCA and patent left ACA and left MCA.
Past Medical History:
CAD s/p CABG in [**2154**] ([**Hospital1 112**])
Prior CVA
Bilateral carotid artery disease
Anemia
PVD
Hypertension
Diabetes c/b retinopathy and peripheral neuropathy
Cataracts s/p surgery
Thyroid nodule
Colon polyps s/p resection
Intermittent Lower back pain
Proteinuria
s/p right elbow fracture as a child
Arthritis

## trec-202153

Patient is a 34-year-old woman from Jordan who comes to clinic with some general and non-specific bones and joints pain. She is married and has 3 children. Her past medical and drug history are unremarkable. Her BMI is 23, BP: 120/75, HR: 75/min. Her laboratory study is remarkable for Vit D: 14ng/ml and otherwise healthy. (Ca: 9.2mg/dl, Phosphorus: 3.2mg/dl, PTH: 28pg/ml)

# Trials

- NCT01023516: Efficacy and Safety of Twice Daily 60mg AZD9668 in COPD for 12 Weeks in Patients on Background Budesonide/Formoterol
- NCT00467246: Sub-Cutaneous Insulin in Hyperglycaemic Emergencies
- NCT00564525: Study of Medication for Functional Abdominal Pain in Children
- NCT04471818: Ketamine or Placebo in Patients With Major Depression and Advanced Cancer
- NCT00826774: Improving the Management of Obesity in Primary Care Practice (The Power-UP Trial)
- NCT01761305: Trial on Three Treatments for Scoliosis
- NCT04824911: Statin and Dual Antiplatelet Therapy to Prevent Early Neurological Deterioration in Branch Atheromatous Disease
- NCT01105013: Evaluate the Efficacy and Safety of Tolnaftate Cream in the Treatment of Patients With Fungal Infections
- NCT00883402: Carotid Endarterectomy Versus Carotid Artery Stenting in Asymptomatic Patients
- NCT00446329: Cinacalcet for Secondary Hyperparathyroidism in Patients Receiving Hemodialysis

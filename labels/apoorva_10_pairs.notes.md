# Label sheet: how to fill it

Fastest: `python -m trialsieve label --sheet labels/apoorva_10_pairs.csv` and open http://127.0.0.1:8010 (keys 1-4, select
words in the note to quote them; every label is saved to the CSV as you go). Or open
`apoorva_10_pairs.csv` in any spreadsheet. For every row, read the patient note below and fill:

- `label`: met, not_met, unknown or not_applicable (definitions and examples: `labels/README.md`).
  For an exclusion rule, met means the exclusion applies (the patient is out). Unknown only when
  nothing in the note bears on the rule, even by clear implication: a stated negative ("no other
  medical history"), a number or normal result, a history or medication list, a date, or the
  patient's plan answers a rule.
- `quote`: the exact words from the note you relied on (needed for met and not_met).
- `comment`: anything odd, such as a rule that was split badly.

The sheet leaves out the experts' verdict for each pair on purpose, so it cannot sway the labels.

Dec 9: to label your unknowns again with these definitions, run
`python -m trialsieve label --sheet labels/apoorva_10_pairs.csv --relabel`. It shows only the rules
marked unknown and saves to `labels/apoorva_10_pairs_relabel.csv`; this sheet does not change.

# Patient notes

## trec-202111

A 75 yo M w/ metastatic papillary thyroid cancer s/p XRT 19 sessions who presented with 2 days of worsening dysphagia for solids, poor oral intake, weight loss 20 pounds over last several weeks and some lethargy.
Papillary thyroid cancer dx w/ right neck mass
--s/p neck mass resection; unable to perform thyroidectomy
--high bleed risk, proximity to trachea and recurrent laryngeal nerve and large tumor size
--s/p XRT to neck 
--s/p RAI ablation
--Metastatic to lymph nodes and adrenal glands
* s/p hernia repair
* s/p tonsillectomy

## trec-202112

34 year old woman with Marfan's syndrome and known severe mitral valve prolapse with regurgitation, who was planned for a MV repair but was lost to follow-up. She remains symptomatic and is now prepared to undergo mitral valve repair/replacement surgery. EF of 65% on TTE. 
Past Medical History:
Marfans Syndrome
MVP with severe mitral regurgitation
Gastric reflux disease
History of gestational diabetes mellitus
Hypertension with pregnancy
Obesity
c-section x 2
laser eye surgery
cataract surgery
foot surgery (shorten bone length)

## trec-202115

70 year-old woman with a history of CAD recently noted abdominal mass who presents with fevers/rigors and bandemia. Over the last few weeks leading up to admission, she has been experiencing mid-abdominal pain, radiating to the left flank. It lasts throughout the day is not increased by eating though there is associated vomiting and is worsened with coughing. CT abdomen without contrast was then performed on [**4-20**] showing a large 9.5 x 7.5 x 6.0-cm heterogeneous left upper abdominal mass. Patient underwent a EUS with biopsy. The results of the biopsy were consistent with pancreatic adenocarcinoma at the head of pancreas. Splenic flecture/pancreatic tail mass was also seen on CT, likely diverticular abscess given the patients recent likely history of diverticulitis this was thought to be an infected fluid collection or abscess. She was treated with IV antibiotics (Zosyn, then ceftriaxone and flagyl) and will continue on them until seen by ID as an outpatient.
Past Medical History:
1. Coronary artery disease with history of angioplasty in [**State 108**] one year ago
2. Mitral valve prolapse
3. Atrial fibrillation
4. Hyperlipemia
5. Hypertension
6. Chronic kidney disease (SCr 2.1 in [**3-17**])
7. Hypothyroidism? (TSH 10 in [**3-17**])
8. Anemia (HCT 30.7 in [**3-17**])

## trec-202116

79 yo F with multifactorial chronic hypoxemia and dyspnea thought due to diastolic CHF, pulmonary hypertension thought secondary to a chronic ASD and COPD on 5L home oxygen admitted with complaints of worsening shortness of breath. Cardiology consult recommended a right heart cath for evaluation of response to sildenafil but the patient refused. Pulmonary consult recommended an empiric, compassionate sildenafil trial due to severe dyspneic symptomology preventing outpatient living, and the patient tolerated an inpatient trial without hypotension. Patient to f/u with pulmonology to start sildenifil chronically as outpatient as prior authorization is obtained.
Past Medical History:
- Atrial septal defect repair [**6-17**] complicated by sinus arrest with PPM placement.
- Diastolic CHF, estimated dry weight of 94kg
- Pulm HTN (RSVP 75 in [**11-24**]) thought secondary to longstanding ASD
- COPD on home O2 (5L NC) with baseline saturation high 80's to low 90's on this therapy.
- OSA, not CPAP compliant
- Mild mitral regurgitation
- Microcytic anemia
- Hypothyroidism
- S/p APPY, s/p CCY ('[**33**])
- Gallstone pancreatitis s/p ERCP, sphincterotomy
- Elevated alk phos secondary to amiodarone

## trec-202117

64yo woman with multiple myeloma, s/p allogeneic transplant with recurrent disease and with systemic amyloidosis (involvement of lungs, tongue, bladder, heart), on hemodialysis for ESRD who represents for malaise, weakness, and generalized body aching x 2 days. She was admitted last week with hypercalcemia and treated with pamidronate 30mg, calcitonin, and dialysis. Patient was Initially treated with melphalan and prednisone, followed by VAD regimen, and autologous stem cell transplant. With relapse of her myeloma, she received thalidomide velcade and thalidomide, which were eventually also held due to worsening edema and kidney function.

## trec-202120

A 35-year-old woman presents with history of acne and mild hirsutism. The primary evaluation revealed elevated testosterone levels. She recently noticed gradual enlargement of her hands and feet and recognized that her ring is getting small for her finger. There is some irregularity in her menstrual cycle as well as some nipple discharge. She also has positive history for snoring and headache. The physical examination revealed subtle facial features of acromegaly and prognathism. Visual fields are normal by confrontation. Hirsutism, soft tissue thickening and diaphoresis of the hands and feet are noted.  Laboratory evaluation in the fasting state reveals IGF-1 of 968 ng/mL and random GH of 19.7 ng/mL. MRI reveals a macroadenoma with no invasion. She is on stable doses of octreotide LAR since her diagnosis was confirmed. She is married and has 2 children. She is using IUD as her contraceptive method.

## trec-202121

The patient is a 57-year-old man with abdominal pain and vomiting. The pain started gradually about 20 hours ago in the epigastric and periumbilical regions, radiating to his back. He drinks around 60 units of alcohol per week and smokes 22 cigarettes per day. He is healthy with no history of allergies or using any medications. His family history is positive for type 2 diabetes (his father and sister). He lives alone and has no children. The abdomen is tender and soft. His bowel sounds are normal. His heart rate is 115/min and blood pressure 110/75 mmHg. The lab results are remarkable for leukocytosis (19.5), urea of 8.5, high CRP (145), high amylase (1200) and Glc level of 15. Cross-sectional imaging was negative for obstructive pancreatitis.

## trec-202122

The patient is a 31-year-old woman complaining of abdominal pain. The pain started last night as diffuse abdominal discomfort. She had poor appetite as well as malaise. The pain worsened in intensity and became sharp in the morning. The pain became localized to the right lower quadrant in the morning. The temperature is within the normal limits with normal vital signs. Focal tenderness and guarding were observed during palpation of the right lower quadrant. Palpation of the left lower quadrant causes pain on the right. Her lab work is remarkable for leukocytosis.
Computed Tomography of the abdomen with contrast shows the presence of a distended appendix with thickened appendiceal wall without perforation, abscess or gangrene.
She is a candidate for laparoscopic appendectomy under general anesthesia.

## trec-202125

The patient is a 42 year-old postmenopausal woman who had a screening sonogram which revealed an abnormality in the right breast. She had no palpable masses on breast exam. Core biopsy was done and revealed a 1.8 cm infiltrating ductal breast carcinoma in the left upper outer quadrant. Lumpectomy was done and the surgical margins were clear. The tumor was HER2-positive and ER/PR negative. Axillary sampling revealed 1 positive lymph node out of 12 sampled. CXR was unremarkable. She is using “well women” multivitamins daily and no other medication. She smokes frequently and consumes alcohol occasionally. She is in a relation with only one partner and has a history of 3 pregnancies and live births. She breastfed all three children.

# Trials

- NCT03813706: the Dissection of Lymph Node Posterior to Right Recurrent Laryngeal Nerve for Papillary Thyroid Carcinoma
- NCT01920698: Multicentre Study of Percutaneous Mitral Valve Repair MitraClip Device in Patients With Severe Secondary Mitral Regurgitation
- NCT01133535: Idiopathic Recurrent Acute Pancreatitis (IRAP)
- NCT00730067: Sildenafil for Chronic Obstructive Pulmonary Disease (COPD) Associated Pulmonary Hypertension
- NCT00367185: Treatment of Newly Diagnosed Elderly Patients With Multiple Myeloma
- NCT01114633: Obesity and Clinical Presentation of Hyperandrogenism
- NCT03028181: The Evaluation of Pro/Antioxidative Profile and Diagnostic Parameters in the Patients With Pancreatic Disease
- NCT04743323: A Case-CrossovEr Study deSign to Inform Tailored Interventions to Prevent Disease Progression in Acute Pancreatitis
- NCT04271826: Grey Zone Appendicitis: Role of Blood Test Biomarkers to Detect Early Appendicitis and to Decrease the Incidence of Negative Appendectomy
- NCT00001378: A Pilot Trial of Tamoxifen and 4-HPR (4-N-Hydroxyphenyl Retinamide) in Persons at High Risk for Developing Breast Cancer

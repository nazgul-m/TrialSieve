# Label sheet: how to fill it

Fastest: `python -m trialsieve label --sheet labels/nazgul_10_pairs.csv` and open http://127.0.0.1:8010 (keys 1-4, select
words in the note to quote them; every label is saved to the CSV as you go). Or open
`nazgul_10_pairs.csv` in any spreadsheet. For every row, read the patient note below and fill:

- `label`: met, not_met, unknown or not_applicable (definitions and examples: `labels/README.md`).
  For an exclusion rule, met means the exclusion applies (the patient is out). Unknown only when
  nothing in the note bears on the rule, even by clear implication: a stated negative ("no other
  medical history"), a number or normal result, a history or medication list, a date, or the
  patient's plan answers a rule.
- `quote`: the exact words from the note you relied on (needed for met and not_met).
- `comment`: anything odd, such as a rule that was split badly.

The sheet leaves out the experts' verdict for each pair on purpose, so it cannot sway the labels.

Dec 9: to label your unknowns again with these definitions, run
`python -m trialsieve label --sheet labels/nazgul_10_pairs.csv --relabel`. It shows only the rules
marked unknown and saves to `labels/nazgul_10_pairs_relabel.csv`; this sheet does not change.

# Patient notes

## trec-202155

A 22-year-old Caucasian man came to the Clinic with a history of tremors since a year ago. The tremor was first in his right hand while holding something. Later the tremor became continuous and extended to both hands and legs and even at rest. The Kayser-Fleischer' ring was detected in the ophthalmologic exam. The physical exam revealed jaundice, hepatosplenomegaly and hypotonia of the upper limbs. He had a constant smile on his face, however, he has aggressive behavior according to his parents' explanation. His laboratory study was significant for a low serum caeruloplasmin (0.05 g/l), and a raised 24 hour urine copper excretion (120 μg/24 h). Wilson disease was confirmed by high liver copper concentration (305 μg/g dry weight of liver).

## trec-20216

Patient is a 55yo woman with h/o ESRD on HD and peritoneal dialysis who presented with watery, non bloody diarrhea and weakness. She has a history of 2 prior C diff infections, the most recent just 1 month ago. Recent antibx use in the last month on prior admission. Was also txd for Cdiff at that time for 14 d. course with po vanco. Pt was initially admitted to the ICU and was septic on pressors (levophed) until the morning of [**8-26**] with leukocytosis but no fever. C diff assay positive on admission, and pt had leukocytosis consistent with C diff. Patient was placed on Vanco po, Flagyl IV and Flagyl po initially, and when patient improved she was transitioned to Vanco oral and Flagyl oral on [**8-29**]. Patient was treated with Vanco for an extended course of 6 weeks given her recurrent C diff. Pt was also encouraged to take probiotics and to bleach her home when she was discharged.

## trec-202160

The patient is a 63-year-old man presenting to the Emergency Department with a history of acute urinary retention in the past 2 days. Abdominopelvic CT scan revealed a large prostate and a bladder filled with urine. He is a candidate for urethral catheterization and TURP. Further evaluation revealed:
Post-void residual: 71 mL
Prostate volume (TRUS): 63 mL
Prostate-specific antigen (PSA) level: 3.5 ng/mL
His recent blood chemistry (3 days ago) was normal: 
Hgb: 13.6 g/dl
WBC: 133000 /mm3
Plt: 370000 /ml
PT: 12 second
PTT: 34 second
INR: 0.9
Creatinine: 0.5 mg/dl
BUN: 10 mg/dl
U/A:
Color: yellow
Appearance: cloudy
PH: 5.3
Specific gravity: 1.010
Glc: 100
Nitrite: negative
Ketone: none
Leukocyte esterase: negative
RBC: negative
WBC: 2 WBCs/hpf
U/C: negative

## trec-202164

The patient is a 55-year-old man diagnosed with HCV 2 years ago and the recent coinfection with HBV. His past medical history is non-significant. He is on IFN, RBV and direct antiviral drugs for the past 6 months. The patient takes no other medications. His medical records show previous positive HCV RNA tests and a positive enzyme immunoassay for anti-HCV-antibodies. The recent biopsy was negative for hepatocellular carcinoma and was only remarkable for chronic inflammation compatible with a chronic viral hepatitis. There is no evidence of alcoholic liver disease, bleeding from esophageal varices, hemochromatosis, autoimmune hepatitis, or metabolic liver disease. He is an alert male with no acute distress. His BP: 130/75, HR: 90/min and BMI: 27. His abdomen is soft with no ascites or tenderness. The lower extremities are normal with no edema.

## trec-202165

The patient is a 25-year-old man with type 1 diabetes confirmed with molecular analysis 7 years ago. He presents to the clinic with shortness of breath and fatigue during activities. He claims mild dyspnea after climbing 3 floors, no dyspnea at rest and no angina (New York Heart Association class 2). He is diagnosed with cardiomyopathy that will be treated with ACE inhibitors and Beta blockers. His takes 70/30 Insulin and vitamin D supplements. His past medical history is not significant for any other medical issues. His family history is positive for DM type 1 in his uncle and his grandfather. His lab study is as bellow:
FBS: 100 mg/dl
HbA1c: 6.5%
Cholesterol: 190 mg/dl
TG: 140 mg/dl
LDL: 125 mg/dl
HDL: 40 mg/dl

## trec-202166

A 16-year-old girl came to the clinic complaining of weight gain and abnormal menstrual cycles. Her BMI was 24, but she has gained 5 kg in the past few weeks. She gets tired more frequently and does not have energy to go dancing with her friends. Her lab results were remarkable for high TSH levels (15 mU/L) and low free T4 levels (0.18 ng/dl). Her anti-TPO levels were extremely high (136 IU/ml). She was diagnosed with Hashimoto disease. She does not smoke and she is not sexually active.

## trec-202172

The patient is a 16-year-old girl recently diagnosed with myasthenia gravis, class IIa. She complains of diplopia and weakness affecting in her upper extremities. She had a positive anti-AChR antibody test, and her single fiber electromyography (SFEMG) was positive. She is on acetylcholinesterase inhibitor treatment combined with immunosuppressants. But she still has some symptoms. She does not smoke or use illicit drugs. She is not sexually active, and her menses are regular. Her physical exam and lab studies are not remarkable for any other abnormalities.
BP: 110/75
Hgb: 11 g/dl
WBC: 8000 /mm3
Plt: 300000 /ml
Creatinine: 0.5 mg/dl
BUN: 10 mg/dl
Beta hcg: negative for pregnancy

## trec-202173

The patient is a 3-day-old female infant with jaundice that started one day ago. She was born at 34w of gestation and kept in an incubator due to her gestational age. Vital signs were reported as: axillary temperature: 36.3°C, heart rate: 154 beats/min, respiratory rate: 37 breaths/min, and blood pressure: 65/33 mm Hg. Her weight is 2.1 kg, length is 45 cm, and head circumference 32 cm. She presents with yellow sclera and icteric body. Her liver and spleen are normal to palpation.
Laboratory results are as follows: 
Serum total bilirubin: 21.02 mg/dL
Direct bilirubin of 2.04 mg/dL
AST: 37 U/L
ALT: 20 U/L
GGT: 745 U/L
Alkaline phosphatase: 531 U/L
Creatinine: 0.3 mg/dL
Urea: 29 mg/dL
Na: 147 mEq/L
K: 4.5 mEq/L
CRP: 3 mg/L
Complete blood cell count within the normal range.
She is diagnosed with neonatal jaundice that may require phototherapy.

## trec-202175

The patient is a 55-year-old man who was recently diagnosed with Parkinson's disease. He is complaining of slowness of movement and tremors. His disease is ranked as mild, Hoehn-Yahr Stage I. His past medical history is significant for hypertension and hypercholesterolemia. He lives with his wife.  They have three children.  He used to be active with gardening before his diagnosis. He complains of shaking and slow movement. He had difficulty entering through a door, as he was frozen and needed guidance to step in.  His handwriting is getting smaller. He is offered Levodopa and Trihexyphenidyl. He is an alert and cooperative man who does not have any signs of dementia. He does not smoke or use any illicit drugs.

## trec-20218

This is a 57-year-old gentleman with CLL and large cell transformation. He presented with his disease back in [**10/2119**] with an elevated white count and LDH. He was without any splenomegaly or any cytopenias at that time. He did have some bulky lymphadenopathy. He then completed four cycles of FCR therapy, which he completed back in 09/[**2119**]. He had an excellent response to therapy and was monitored off treatment for approximately two years. He then presented in [**7-/2122**] with a rising white count, approximately 50% lymphocytes, and a mildly elevated LDH. He also had some mild worsening palpable lymphadenopathy. He then received four cycles of PCR, but did not have much in the way of response and his treatment regimen was switched to R-CVP of which he received two cycles. He did again not have a significant response, though continued to have an excellent performance status, and he was ultimately switched to Campath therapy. He did have resolution of his lymphocytosis, and his white count has come down nicely, but did not have much in the way of response in terms of reducing his bulky lymphadenopathy. He then eventually had developed an enlarging left cervical node which was biopsied and was found to have Richter's transformation.

# Trials

- NCT04422431: Copper Concentration & Histopathologic Changes in Liver Biopsy in Participants With Wilson Disease Treated With ALXN1840
- NCT02589847: Microbiota Restoration Therapy for Recurrent Clostridium Difficile Infection
- NCT02006303: Prostatic Artery Embolization Versus 532 nm Green Light PVP for Catheterized Patients
- NCT02693847: Natural History of Liver Cirrhosis Diagnosed by Transient Elastography in HIV/HCV-coinfected Patients
- NCT03741972: Metabolic and Hemodynamic Effects of the Inhibitors of Type 2 Sodium Glucose Co-transporters (ISGLT2) in Diabetic Patients With Heart Failure
- NCT04249271: Antithyroidal Antibodies With or Without Subclinical Hypothyroidism During Pregnancy in Infertile Women
- NCT03059888: Trial of Orencia in Patients With Myasthenia Gravis
- NCT01169740: Transcutaneous Measurement of Jaundice in the Newborn
- NCT03703570: A Study of KW-6356 in Patients With Parkinson's Disease on Treatment With Levodopa-containing Preparations
- NCT03534323: Duvelisib and Venetoclax in Relapsed or Refractory CLL or SLL or RS

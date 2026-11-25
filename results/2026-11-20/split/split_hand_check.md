# Splitter hand check

Random samples with seeds 1 and 2 (10 trials each). For each trial: the text as judged in TREC 2021, then our rules.

## NCT00635271: Biomarkers in Exhaled Breath From Asthmatic Patients

Original inclusion:
```
inclusion criteria - ASTHMA: 

 Patients will be between 18 and 75 years of age, male or female, with a diagnosis of asthma for at least one year. 

 Oxygen saturation on room air greater than or equal to 92 percent.
```
Original exclusion:
```
- ASTHMA: 

 Diagnosis of a pulmonary disorder other than asthma (for example: chronic bronchitis, emphysema, cystic fibrosis, bronchiectasis, sarcoidosis, HIV-related lymphocytic airway inflammation). 

 Cigarette smoking within the past 3 months or a prior history of greater than 10 cumulative pack-years. 

 History of coronary artery disease. 

 inclusion criteria HEALTHY VOLUNTEERS: 

 Research volunteers will be between 18 and 75 years of age, male or female. 

 Oxygen saturation on room air greater than or equal to 92 percent.
```
Rules:

- `inc-1` [(ASTHMA)] Patients will be between 18 and 75 years of age, male or female, with a diagnosis of asthma for at least one year.
- `inc-2` [(ASTHMA)] Oxygen saturation on room air greater than or equal to 92 percent.
- `exc-1` [ASTHMA:] Diagnosis of a pulmonary disorder other than asthma (for example: chronic bronchitis, emphysema, cystic fibrosis, bronchiectasis, sarcoidosis, HIV-related lymphocytic airway inflammation).
- `exc-2` Cigarette smoking within the past 3 months or a prior history of greater than 10 cumulative pack-years.
- `exc-3` History of coronary artery disease.
- `inc-3` [(HEALTHY VOLUNTEERS)] Research volunteers will be between 18 and 75 years of age, male or female.
- `inc-4` [(HEALTHY VOLUNTEERS)] Oxygen saturation on room air greater than or equal to 92 percent.

Check: OK / problems:

## NCT03300284: Decision Making and Psychological Outcomes in Low-Risk Papillary Thyroid Cancer

Original inclusion:
```
inclusion criteria: 

 Able to read, write, and communicate in English Patients who have been diagnosed with LR-PTC as described above 

 For Aim 1, adults with recently diagnosed LR-PTC who have not yet made a choice between surgery and AS 

 For Aim 2, adults with LR-PTC who made a decision about surgery or AS at least 3 months prior, but no more than 4 years prior to their routine follow-up visit at which they are being recruited for this study. 

 Active patients of MSK and participating institutions
```
Original exclusion:
```
: 

 Patients who have been diagnosed with a tumor greater than 2 cm 

 Patients with clinically suspicious lymphadenopathy in the neck 

 Patients with evidence of gross ETE after a biopsy of the papillary thyroid tumor
```
Rules:

- `inc-1` Able to read, write, and communicate in English Patients who have been diagnosed with LR-PTC as described above
- `inc-2` For Aim 1, adults with recently diagnosed LR-PTC who have not yet made a choice between surgery and AS
- `inc-3` For Aim 2, adults with LR-PTC who made a decision about surgery or AS at least 3 months prior, but no more than 4 years prior to their routine follow-up visit at which they are being recruited for this study.
- `inc-4` Active patients of MSK and participating institutions
- `exc-1` Patients who have been diagnosed with a tumor greater than 2 cm
- `exc-2` Patients with clinically suspicious lymphadenopathy in the neck
- `exc-3` Patients with evidence of gross ETE after a biopsy of the papillary thyroid tumor

Check: OK / problems:

## NCT04592601: The S.L.I.M.M.S. Procedure for Severe Clinical Obesity

Original inclusion:
```
inclusion criteria: 

 Be between 18 and 65 years of age 

 Have a body mass index of equal to or above 35 kgs per m2 

 Have identifiable obesity-related comorbidity; medical, physical or psycho-social 

 A history of attempts at weight reduction within the past five-year period 

 Ability to understand the non-surgical and surgical options for weight loss 

 Understand the behavioral changes needed to maximize surgical weight loss success 

 Agree to comply with recommended follow-up clinical assessments 

 Agree to comply with lifelong nutritional supplementation
```
Original exclusion:
```
: 

 Lack of ability to understand weight loss options and requirements for long-term success with surgery 

 Inability to understand and accept the risks and potential benefits 

 Inability to understand and agree to the compliance requirements of the study 

 Prior gastric surgery including all forms of bariatric surgical or endoscopic procedures 

 A history of previous abdominal surgery which precludes gastric bypass 

 Medical contra-indications to bariatric surgery 

 Dementia, active psychosis, unstable psychiatric disease 

 Concurrent experimental drug use 

 Pregnancy or intending to conceive within 12 months or current breast-feeding 

 Recreational drug use or excessive alcohol intake 

 Use of drugs known to affect body composition 

 Use of cytotoxic drugs
```
Rules:

- `inc-1` Be between 18 and 65 years of age
- `inc-2` Have a body mass index of equal to or above 35 kgs per m2
- `inc-3` Have identifiable obesity-related comorbidity; medical, physical or psycho-social
- `inc-4` A history of attempts at weight reduction within the past five-year period
- `inc-5` Ability to understand the non-surgical and surgical options for weight loss
- `inc-6` Understand the behavioral changes needed to maximize surgical weight loss success
- `inc-7` Agree to comply with recommended follow-up clinical assessments
- `inc-8` Agree to comply with lifelong nutritional supplementation
- `exc-1` Lack of ability to understand weight loss options and requirements for long-term success with surgery
- `exc-2` Inability to understand and accept the risks and potential benefits
- `exc-3` Inability to understand and agree to the compliance requirements of the study
- `exc-4` Prior gastric surgery including all forms of bariatric surgical or endoscopic procedures
- `exc-5` A history of previous abdominal surgery which precludes gastric bypass
- `exc-6` Medical contra-indications to bariatric surgery
- `exc-7` Dementia, active psychosis, unstable psychiatric disease
- `exc-8` Concurrent experimental drug use
- `exc-9` Pregnancy or intending to conceive within 12 months or current breast-feeding
- `exc-10` Recreational drug use or excessive alcohol intake
- `exc-11` Use of drugs known to affect body composition
- `exc-12` Use of cytotoxic drugs

Check: OK / problems:

## NCT00250861: Trial of Outpatient Immunotherapy With Rituximab and Aldesleukin (IL-2) vs. Rituximab Alone for Non-Hodgkin's Lymphoma

Original inclusion:
```
inclusion criteria: 

 A patient will be eligible for inclusion in this study if s/he meets all of the following criteria: 

 Has previously undergone BEAC or BEAM autologus SCT with PBSC rescue for any stage aggressive B-cell NHL, including transformed indolent NHL or mantle cell lymphoma according to REAL classification - only B-cell lymphomas are permitted. 

 ECOG performance status 0-1. 

 Previously histological documented CD20 +NHL. 

 Is greater than 18 years of age. 

 Is 30-100 days from autologous peripheral blood stem cell transplant. 

 Must meet laboratory values (see protocol for values): Absolute neutrophils, hemoglobin and platelets. 

 Has a negative serum pregnancy test within 7 days prior to trial registration (only for female patients of childbearing potential). 

 If fertile, patient (male or female) has agreed to use physician-approved method of birth control to avoid pregnancy for the duration of the study and for a period of 3 months thereafter. 

 Has signed a Patient Informed Consent Form. 

 Has signed a Patient Authorization Form (HIPAA).
```
Original exclusion:
```
: 

 Patients will be taken off treatment if any of the following occur: 

 ECOG PS >2. 

 A history of hypersensitivity to study drugs, or any component thereof, or anaphylactic history to murine protein. 

 Manifested cardiac complications during transplant, including arrthymias, congestive heart failure, angina, or myocardial infarct, or had a decreased LVEF to <45% prior to transplant 

 On systemic corticosteroids. 

 Diffusion capacity <60% (corrected) and has decreased 30% or more following transplant 

 Documented disease progression (See Section 10.1.6 for definition). 

 Active infection, and/or is known to be seropositive for hepatitis B, hepatitis C, or HIV 

 Pericardial effusion, pleural effusions, or ascites. 

 A history of very aggressive NHL, such as Burkitt's or atypical Burkitt's lymphoma 

 Receiving concurrent immunotherapy or rituximab therapy. 

 Previously received a solid organ transplant. 

 History of CNS involvement. 

 A serious uncontrolled intercurrent medical or psychiatric illness, including serious infection 

 A history of other malignancy within the last 5 years (except cured basal cell carcinoma of skin and carcinoma in situ of uterine cervix), which could affect the diagnosis or assessment of any of the study drugs. 

 A pregnant or nursing woman. 

 Unable to comply with requirements of study.
```
Rules:

- `inc-1` Has previously undergone BEAC or BEAM autologus SCT with PBSC rescue for any stage aggressive B-cell NHL, including transformed indolent NHL or mantle cell lymphoma according to REAL classification - only B-cell lymphomas are permitted.
- `inc-2` ECOG performance status 0-1.
- `inc-3` Previously histological documented CD20 +NHL.
- `inc-4` Is greater than 18 years of age.
- `inc-5` Is 30-100 days from autologous peripheral blood stem cell transplant.
- `inc-6` Must meet laboratory values (see protocol for values): Absolute neutrophils, hemoglobin and platelets.
- `inc-7` Has a negative serum pregnancy test within 7 days prior to trial registration (only for female patients of childbearing potential).
- `inc-8` If fertile, patient (male or female) has agreed to use physician-approved method of birth control to avoid pregnancy for the duration of the study and for a period of 3 months thereafter.
- `inc-9` Has signed a Patient Informed Consent Form.
- `inc-10` Has signed a Patient Authorization Form (HIPAA).
- `exc-1` [Patients will be taken off treatment if any of the following occur:] ECOG PS >2.
- `exc-2` A history of hypersensitivity to study drugs, or any component thereof, or anaphylactic history to murine protein.
- `exc-3` Manifested cardiac complications during transplant, including arrthymias, congestive heart failure, angina, or myocardial infarct, or had a decreased LVEF to <45% prior to transplant
- `exc-4` On systemic corticosteroids.
- `exc-5` Diffusion capacity <60% (corrected) and has decreased 30% or more following transplant
- `exc-6` Documented disease progression (See Section 10.1.6 for definition).
- `exc-7` Active infection, and/or is known to be seropositive for hepatitis B, hepatitis C, or HIV
- `exc-8` Pericardial effusion, pleural effusions, or ascites.
- `exc-9` A history of very aggressive NHL, such as Burkitt's or atypical Burkitt's lymphoma
- `exc-10` Receiving concurrent immunotherapy or rituximab therapy.
- `exc-11` Previously received a solid organ transplant.
- `exc-12` History of CNS involvement.
- `exc-13` A serious uncontrolled intercurrent medical or psychiatric illness, including serious infection
- `exc-14` A history of other malignancy within the last 5 years (except cured basal cell carcinoma of skin and carcinoma in situ of uterine cervix), which could affect the diagnosis or assessment of any of the study drugs.
- `exc-15` A pregnant or nursing woman.
- `exc-16` Unable to comply with requirements of study.

Check: OK / problems:

## NCT01368133: The Observational Study of Growth Hormone-secreting Pituitary Tumors

Original inclusion:
```
inclusion criteria: 

 Clinical diagnosis of acromegaly 

 > 18 years old
```
Original exclusion:
```

```
Rules:

- `inc-1` Clinical diagnosis of acromegaly
- `inc-2` > 18 years old

Check: OK / problems:

## NCT00542867: Pan-European Survey on the Under Treatment of Hypercholesterolemia

Original inclusion:
```
inclusion criteria: 

 Patients had to be on a lipid-lowering drug treatment for at least 3 months, with no dose change for a minimum of 6 weeks.
```
Original exclusion:
```

```
Rules:

- `inc-1` Patients had to be on a lipid-lowering drug treatment for at least 3 months, with no dose change for a minimum of 6 weeks.

Check: OK / problems:

## NCT02808013: Study to Evaluate Efficacy and Safety of NDS-446 in Men With Lower Urinary Tract Symptoms (LUTS)

Original inclusion:
```
inclusion criteria: 

 Men ≥45 years of age. 

 LUTS, based on IPSS total score ≥8 and <25 

 Peak urinary flow rate (Qmax) ≥4 and ≤15 mL/sec at screening 

 Post Void Residual (PVR) urine volume ≤ 200 mL at screening 

 PSA level at screening < 10 ng/mL. Subjects with a PSA > 4ng/mL and < 10 ng/mL are eligible only if prostate cancer has been ruled out 

 Subjects who understand and speak English 

 Able and willing to give informed consent and comply with all study protocol procedures (diaries and other study tools).
```
Original exclusion:
```
: 

 Not suitable for medical intervention (e.g., requiring TURP, etc.) 

 History of interstitial cystitis, bladder stones, urethral stricture, current prostatitis, acute urinary retention requiring catheterization in the last 3 months, or any other condition suspected to be the cause of LUTS other than BPH 

 Screening serum Creatinine (Cr) or liver function tests [ALT (SGPT), AST (SGOT)] > 3 times the upper limit of normal (ULN) confirmed on a second measurement. 

 Cancer of the prostate or bladder by history or current diagnosis. 

 Prostate nodule(s) on screening digital rectal exam (DRE). 

 Prior surgical procedure of the urinary tract such as TURP, laser prostatectomy, photovaporization of the prostate 

 No minimally invasive surgery to the prostate such as TUMT or TUNA within the last 6 months. 

 Active urinary tract infection. 

 Unstable or uncontrolled medical or psychiatric condition. 

 Abnormal screening labs > 2 times the upper limit of normal (ULN) [for all parameters other than those listed for
```
Rules:

- `inc-1` Men ≥45 years of age.
- `inc-2` LUTS, based on IPSS total score ≥8 and <25
- `inc-3` Peak urinary flow rate (Qmax) ≥4 and ≤15 mL/sec at screening
- `inc-4` Post Void Residual (PVR) urine volume ≤ 200 mL at screening
- `inc-5` PSA level at screening < 10 ng/mL. Subjects with a PSA > 4ng/mL and < 10 ng/mL are eligible only if prostate cancer has been ruled out
- `inc-6` Subjects who understand and speak English
- `inc-7` Able and willing to give informed consent and comply with all study protocol procedures (diaries and other study tools).
- `exc-1` Not suitable for medical intervention (e.g., requiring TURP, etc.)
- `exc-2` History of interstitial cystitis, bladder stones, urethral stricture, current prostatitis, acute urinary retention requiring catheterization in the last 3 months, or any other condition suspected to be the cause of LUTS other than BPH
- `exc-3` Screening serum Creatinine (Cr) or liver function tests [ALT (SGPT), AST (SGOT)] > 3 times the upper limit of normal (ULN) confirmed on a second measurement.
- `exc-4` Cancer of the prostate or bladder by history or current diagnosis.
- `exc-5` Prostate nodule(s) on screening digital rectal exam (DRE).
- `exc-6` Prior surgical procedure of the urinary tract such as TURP, laser prostatectomy, photovaporization of the prostate
- `exc-7` No minimally invasive surgery to the prostate such as TUMT or TUNA within the last 6 months.
- `exc-8` Active urinary tract infection.
- `exc-9` Unstable or uncontrolled medical or psychiatric condition.
- `exc-10` Abnormal screening labs > 2 times the upper limit of normal (ULN) [for all parameters other than those listed for

Check: OK / problems:

## NCT04573231: Evaluation of PSMA in HER2- AR+ Metastatic Breast Cancer

Original inclusion:
```
inclusion criteria: 

 Patients diagnosed with metastatic HER2-negative breast cancer AR expression of ≥ 10%
```
Original exclusion:
```
: 

 Other (non-breast) known active malignancy. Participants with previously treated cancers which are in remission or have no evidence of disease are eligible. 

 Unable to lie flat during or tolerate PET/CT 

 Participants with any medical condition or other circumstances that, in the opinion of the investigator, compromise the safety or compliance of the subject to produce reliable data or completing the study 

 Women of childbearing potential must not be pregnant or breast feeding (pregnancy test negative within 7 days prior to PET/CT
```
Rules:

- `inc-1` Patients diagnosed with metastatic HER2-negative breast cancer AR expression of ≥ 10%
- `exc-1` Other (non-breast) known active malignancy. Participants with previously treated cancers which are in remission or have no evidence of disease are eligible.
- `exc-2` Unable to lie flat during or tolerate PET/CT
- `exc-3` Participants with any medical condition or other circumstances that, in the opinion of the investigator, compromise the safety or compliance of the subject to produce reliable data or completing the study
- `exc-4` Women of childbearing potential must not be pregnant or breast feeding (pregnancy test negative within 7 days prior to PET/CT

Check: OK / problems:

## NCT02533687: Comparison of Different Energy Sources During TUR-P

Original inclusion:
```
inclusion criteria: 

 Having an indication due to BPH 

 Aged between 40 and 80 years old
```
Original exclusion:
```
: 

 Kidney failure due to BPH 

 Any kind of coagulopathy or use of anticoagulants in the preoperative period 

 History of any previous open or endoscopic prostate surgery
```
Rules:

- `inc-1` Having an indication due to BPH
- `inc-2` Aged between 40 and 80 years old
- `exc-1` Kidney failure due to BPH
- `exc-2` Any kind of coagulopathy or use of anticoagulants in the preoperative period
- `exc-3` History of any previous open or endoscopic prostate surgery

Check: OK / problems:

## NCT02679547: The Effect of Breastfeeding on the Development of Appendicitis in Adults

Original inclusion:
```
inclusion criteria: 

 Subjects has pathologically proven appendicitis for appendicitis group.
```
Original exclusion:
```
: 

 Subjects has American Society of Anesthesiologists Physical Status classification 4, 

 Subject has pregnancy, 

 Subject has malignity, 

 Subject has chronic illness, 

 Subjects who won't accept to join the study 

 Subjects who don't have family members
```
Rules:

- `inc-1` Subjects has pathologically proven appendicitis for appendicitis group.
- `exc-1` Subjects has American Society of Anesthesiologists Physical Status classification 4,
- `exc-2` Subject has pregnancy,
- `exc-3` Subject has malignity,
- `exc-4` Subject has chronic illness,
- `exc-5` Subjects who won't accept to join the study
- `exc-6` Subjects who don't have family members

Check: OK / problems:

## NCT00216775: Comparative Trial of Standard Versus Low-dose Peg-Interferon Plus Ribavirin in the Treatment of Chronic Hepatitis C

Original inclusion:
```
inclusion criteria: 

 Clinical diagnosis of Chronic Hepatitis C. Must be infected with genotype 1b viruses
```
Original exclusion:
```
: 

 Hemoglobin levels<8.5g/dL, 

 Platelet counts<50,000/mm3, 

 Total polymorphonuclear counts<1000/mm3 

 Pregnancy, 

 Renal dysfunction,
```
Rules:

- `inc-1` Clinical diagnosis of Chronic Hepatitis C. Must be infected with genotype 1b viruses
- `exc-1` Hemoglobin levels<8.5g/dL,
- `exc-2` Platelet counts<50,000/mm3,
- `exc-3` Total polymorphonuclear counts<1000/mm3
- `exc-4` Pregnancy,
- `exc-5` Renal dysfunction,

Check: OK / problems:

## NCT00406198: Impact of Continuous Venovenous Haemofiltration on Organ Failure During the Early Phase of Severe Sepsis

Original inclusion:
```
inclusion criteria: 

 clinically identified focus of infection associated with at least 2 SIRS criteria and one or more sepsis-induced organ failures within the 24 hours prior to inclusion, plus a SAPS II score between 35-63
```
Original exclusion:
```
: 

 Patients were excluded if pregnant, younger than 18 years, in a moribund state, in chronic renal failure, or receiving immunosuppressive therapy.
```
Rules:

- `inc-1` clinically identified focus of infection associated with at least 2 SIRS criteria and one or more sepsis-induced organ failures within the 24 hours prior to inclusion, plus a SAPS II score between 35-63
- `exc-1` Patients were excluded if pregnant, younger than 18 years, in a moribund state, in chronic renal failure, or receiving immunosuppressive therapy.

Check: OK / problems:

## NCT00367913: Clarithromycin v Ciprofloxacin Added to Rifampicin + Ethambutol, for Opportunist Mycobacterial Pulmonary Disease

Original inclusion:
```
inclusion criteria: 

 Patients with pulmonary disease due to M.avium intracellulare, M.malmoense or M.xenopi. Aged 16 or over. With clinical and/or radiological evidence of active infection and producing sputum positive on culture on at least 2 occasions.
```
Original exclusion:
```
: 

 Pregnant women and women of childbearing age not taking adequate contraceptive precautions. 

 Patients who have sputum currently positive on culture for M.tuberculosis or M.bovis. 

 Patients who have AIDS or who are known to be HIV positive
```
Rules:

- `inc-1` Patients with pulmonary disease due to M.avium intracellulare, M.malmoense or M.xenopi. Aged 16 or over. With clinical and/or radiological evidence of active infection and producing sputum positive on culture on at least 2 occasions.
- `exc-1` Pregnant women and women of childbearing age not taking adequate contraceptive precautions.
- `exc-2` Patients who have sputum currently positive on culture for M.tuberculosis or M.bovis.
- `exc-3` Patients who have AIDS or who are known to be HIV positive

Check: OK / problems:

## NCT01988376: Comparing the Rate of Insufficient Cells for Diagnosis Between Surepath® and Conventional Smear in Women After Radiation Therapy for Cervical Cancer

Original inclusion:
```
inclusion criteria: 

 All women who had received radiotherapy for cervical cancer in our outpatient clinics. 

 Prior to joining test subjects for 90 days or more earlier had received a complete pelvic radiation therapy, including treatment of the cervix or vagina. 

 Subjects with radiation therapy (including combined chemical and radiation therapy or postoperative adjuvant [chemical] radiation therapy) for their first treatment.
```
Original exclusion:
```
: 

 recurrence of cervical cancer 

 hormone treatment within 90 days 

 vaginal vault or cervix topical treatment within 90 days. 

 Subjects had or now have other malignancies
```
Rules:

- `inc-1` All women who had received radiotherapy for cervical cancer in our outpatient clinics.
- `inc-2` Prior to joining test subjects for 90 days or more earlier had received a complete pelvic radiation therapy, including treatment of the cervix or vagina.
- `inc-3` Subjects with radiation therapy (including combined chemical and radiation therapy or postoperative adjuvant [chemical] radiation therapy) for their first treatment.
- `exc-1` recurrence of cervical cancer
- `exc-2` hormone treatment within 90 days
- `exc-3` vaginal vault or cervix topical treatment within 90 days.
- `exc-4` Subjects had or now have other malignancies

Check: OK / problems:

## NCT00847431: Mapping Mood in the Subthalamic Nucleus in Parkinson's Disease (PD)

Original inclusion:
```
inclusion criteria for STN-DBS subjects: 

 Age 40 or older 

 DBS STN Surgery in past 2 to 36 months 

 Ability to tolerate turning off Stimulators 

 Ability to read and comprehend questions 

 English speaking
```
Original exclusion:
```
for STN-DBS subjects: 

 Other severe complications post surgery: stroke, seizure, major loss of consciousness, other brain trauma/surgery, or head injuries(i.e. near drowning), encephalitis, or hydrocephalus, blindness, deafness 

 Clinically determined Dementia ( Most recent MMSE score of >24) 

 inclusion criteria for Control subject: 

 Age 40 or older 

 Ability to read and comprehend questions 

 English speaking
```
Rules:

- `inc-1` [(for STN-DBS subjects)] Age 40 or older
- `inc-2` [(for STN-DBS subjects)] DBS STN Surgery in past 2 to 36 months
- `inc-3` [(for STN-DBS subjects)] Ability to tolerate turning off Stimulators
- `inc-4` [(for STN-DBS subjects)] Ability to read and comprehend questions
- `inc-5` [(for STN-DBS subjects)] English speaking
- `exc-1` [for STN-DBS subjects:] Other severe complications post surgery: stroke, seizure, major loss of consciousness, other brain trauma/surgery, or head injuries(i.e. near drowning), encephalitis, or hydrocephalus, blindness, deafness
- `exc-2` [for STN-DBS subjects:] Clinically determined Dementia ( Most recent MMSE score of >24)
- `inc-6` [(for Control subject)] Age 40 or older
- `inc-7` [(for Control subject)] Ability to read and comprehend questions
- `inc-8` [(for Control subject)] English speaking

Check: OK / problems:

## NCT04391673: Factors Affecting Outcome of Vestibular Rehabilitation

Original inclusion:
```
inclusion criteria: 

 are aged above 18 years old and are enrolled onto the vestibular rehabilitation programme due to chronic dizziness
```
Original exclusion:
```
: 

 Patients will be excluded if they have evidence of central nervous system disorders or cannot speak English.
```
Rules:

- `inc-1` are aged above 18 years old and are enrolled onto the vestibular rehabilitation programme due to chronic dizziness
- `exc-1` Patients will be excluded if they have evidence of central nervous system disorders or cannot speak English.

Check: OK / problems:

## NCT03952286: ED-Initiated School-based Asthma Medication Supervision

Original inclusion:
```
inclusion criteria: 

 Children 6-12 years of age; AND 

 Treated for an asthma exacerbation as determined clinically by the principal ED provider based on symptoms such as shortness-of-breath, cough, and wheezing; AND 

 Symptoms must improve following more than 1 dose of albuterol and more than 1 dose of systemic corticosteroids such that he/she can be safely discharged home; AND 

 Must have physician-diagnosed
```
Original exclusion:
```
: 

 Attends a non-participating school; OR 

 Attends a participating school less than 5x/week; OR 

 Enrolled in another research study; OR 

 Patients who are hospitalized; OR 

 The patient or their consenting parent/guardian does not speak English or Spanish; OR 

 ICU admissions for asthma in the past year; OR 

 History of more than 2 hospitalizations for asthma in past year; OR 

 History of more than 2 controller medications for asthma in the past 30 days; OR 

 Study medication represents a step-down in asthma therapy in the judgement of the ED physician; OR 

 Parent does not have a cell phone; OR 

 Parent cannot send and receive text messages.
```
Rules:

- `inc-1` Children 6-12 years of age; AND
- `inc-2` Treated for an asthma exacerbation as determined clinically by the principal ED provider based on symptoms such as shortness-of-breath, cough, and wheezing; AND
- `inc-3` Symptoms must improve following more than 1 dose of albuterol and more than 1 dose of systemic corticosteroids such that he/she can be safely discharged home; AND
- `inc-4` Must have physician-diagnosed
- `exc-1` Attends a non-participating school; OR
- `exc-2` Attends a participating school less than 5x/week; OR
- `exc-3` Enrolled in another research study; OR
- `exc-4` Patients who are hospitalized; OR
- `exc-5` The patient or their consenting parent/guardian does not speak English or Spanish; OR
- `exc-6` ICU admissions for asthma in the past year; OR
- `exc-7` History of more than 2 hospitalizations for asthma in past year; OR
- `exc-8` History of more than 2 controller medications for asthma in the past 30 days; OR
- `exc-9` Study medication represents a step-down in asthma therapy in the judgement of the ED physician; OR
- `exc-10` Parent does not have a cell phone; OR
- `exc-11` Parent cannot send and receive text messages.

Check: OK / problems:

## NCT01671397: Women's Health Project for Women Wanting to Lose Weight

Original inclusion:
```
inclusion criteria: 

 Any woman between the ages of 18 and 70 who is interested in counseling for weight loss 

 The body mass index (BMI) must be over 25 (overweight category) and below 40 (morbidly obese)
```
Original exclusion:
```
: 

 Women who cannot reasonably expect to commit the time needed for 6 visits, two lab draws, and completion of three one week sleep logs 

 Women who have had recent hospitalization or major surgery and cannot participate in a self directed exercise program 

 Women with significant cardiac or respiratory disease and cannot participate in a self directed exercise program
```
Rules:

- `inc-1` Any woman between the ages of 18 and 70 who is interested in counseling for weight loss
- `inc-2` The body mass index (BMI) must be over 25 (overweight category) and below 40 (morbidly obese)
- `exc-1` Women who cannot reasonably expect to commit the time needed for 6 visits, two lab draws, and completion of three one week sleep logs
- `exc-2` Women who have had recent hospitalization or major surgery and cannot participate in a self directed exercise program
- `exc-3` Women with significant cardiac or respiratory disease and cannot participate in a self directed exercise program

Check: OK / problems:

## NCT01348646: Adult Follow-up of Preventive Study With Brief Smoking Intervention for Adolescents

Original inclusion:
```
inclusion criteria: 

 Born on 1979. 

 Living in Vaasa, Pietarsaari, Kokkola or Seinäjoki at school age.
```
Original exclusion:
```
: 

 Other year of birth.
```
Rules:

- `inc-1` Born on 1979.
- `inc-2` Living in Vaasa, Pietarsaari, Kokkola or Seinäjoki at school age.
- `exc-1` Other year of birth.

Check: OK / problems:

## NCT03547050: Rolandic Epilepsy Genomewide Association International Study

Original inclusion:
```
inclusion criteria: 

 Diagnosis of Rolandic Epilepsy in accordance with the following international criteria: 

 Age of first afebrile seizure 3-12 years 

 Seizures comprising focal sensorimotor seizures affecting the vocal tract and face, with or without involvement of the arm 

 Predominant sleep-related seizures 

 EEG interictal centro-temporal spikes with normal background 

 Current age 6-25 years
```
Original exclusion:
```
: 

 No history of focal seizure 

 Normal EEG or abnormal background features on EEG 

 Known structural causes (stroke, tuberous sclerosis, infection, post-infectious or metabolic) 

 Primary diagnosis of autism or global learning disability 

 Focal central neurological deficit on clinical exam, 

 Unable to provide informed consent 

 Unable to provide blood sample
```
Rules:

- `inc-1` [Diagnosis of Rolandic Epilepsy in accordance with the following international criteria:] Age of first afebrile seizure 3-12 years
- `inc-2` Seizures comprising focal sensorimotor seizures affecting the vocal tract and face, with or without involvement of the arm
- `inc-3` Predominant sleep-related seizures
- `inc-4` EEG interictal centro-temporal spikes with normal background
- `inc-5` Current age 6-25 years
- `exc-1` No history of focal seizure
- `exc-2` Normal EEG or abnormal background features on EEG
- `exc-3` Known structural causes (stroke, tuberous sclerosis, infection, post-infectious or metabolic)
- `exc-4` Primary diagnosis of autism or global learning disability
- `exc-5` Focal central neurological deficit on clinical exam,
- `exc-6` Unable to provide informed consent
- `exc-7` Unable to provide blood sample

Check: OK / problems:


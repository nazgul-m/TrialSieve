# The 47 held-out errors, rebuilt from the model cache

Made by `rebuild_cases.py` (no model call). Each case: the note, the trial text as the judge saw it, every rule with our verdict, and the cause in `errors.csv`. `XX` marks a verdict that excludes the patient; `first` is the label before the quote check or the second look changed it.

## 1. trec-20225 NCT02683174 (Expert-excluded, shown as likely eligible)

**Diagnostic Yield of an Ambulatory Patch Monitor in Unexplained Emergency Department Syncope: A Pilot Study (PATCH-ED)**

Cause: **Diagnosis already made, not named** (cause found on echo), confidence medium. The judge quoted the echo finding of asymmetric septal hypertrophy (hypertrophic cardiomyopathy, a cause of syncope on exertion) and still said no obvious cause was found; the trial takes only unexplained syncope.

Note:

> A 23-year-old man comes to the emergency department following an episode of syncope. He was working out when he felt dizzy and passed out without head injury. He has had 3 other episodes of light-headedness over the last year, all happening during physical activity. He never had this experience while resting. He has no other medical conditions. The patient does not use tobacco, alcohol, or illicit drugs. His father died suddenly at age 35. Vital signs are within normal limits. On physical examination, the patient has a harsh systolic murmur. The lungs are clear with no peripheral edema. Echocardiography shows asymmetric interventricular septal hypertrophy.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients aged 16 years or over presenting within 6 hours of an episode of syncope and whose syncope remains unexplained after ED assessment. Syncope will be defined as a transient loss of consciousness (TLOC) with inability to maintain postural tone and immediate complete spontaneous recovery without medical intervention (to preexisting mental status and neurologic function)
Exclusion criteria:
:
Obvious underlying cause after ED assessment,
Alcohol or illicit drugs as presumptive cause of TLOC [24],
Epileptic seizure as presumptive cause of TLOC (seizure activity with a >15 min witness reported post-ictal phase) [24],
Stroke ⁄ transient ischemic attack as presumptive cause of TLOC [24],
Head trauma followed by TLOC [24],
Hypoglycemia as presumptive cause of TLOC [24],
No consent i.e. patient lacking capacity,
Previous recruitment into the study,
Patient in custody or prison.
Obvious underlying causes will be defined as:
Clinical history of vasovagal syncope i.e. pre-syncope symptoms and low-risk patient according to current ESC guidelines [14],
Arrhythmia on ED ECG thought to have caused syncope,
Arrhythmia on pre-hospital ECG causing syncope,
Pulmonary embolism (PE) diagnosed on Computed Tomography Pulmonary Angiography (CTPA; or equivalent e.g. symptoms of PE plus positive leg ultrasound scan/ventilation-perfusion scan/echo),
Postural hypotension (postural drop >20 mmHg in ED with symptoms during test and suggestive history),
Myocardial Infarction [25],
CT brain or clinical signs/symptoms in ED showing cerebrovascular accident or subarachnoid haemorrhage,
Evidence of haemorrhage in ED thought to have caused syncope,
Other obvious cause of syncope apparent in ED.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 16 Years or older (trial's age limit) Quote: "23-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Patients aged 16 years or over presenting within 6 hours of an episode of syncope and whose syncope remains unexplained after ED assessment. Syncope will be defined as a transient loss of consciousness (TLOC) with inability to maintain postural tone and immediate complete spontaneous recovery without medical intervention (to preexisting mental status and neurologic function) Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: The patient is 23 years old and presented to the ED for an episode of syncope.
- `exc-1` exclusion, **not_met**: Obvious underlying cause after ED assessment, Quote: "Echocardiography shows asymmetric interventricular septal hypertrophy.". Reason: The patient has a finding of asymmetric interventricular septal hypertrophy rather than an obvious underlying cause for syncope confirmed in the note.
- `exc-2` exclusion, **not_met**: Alcohol or illicit drugs as presumptive cause of TLOC [24], Quote: "The patient does not use tobacco, alcohol, or illicit drugs.". Reason: The note explicitly states the patient does not use alcohol or illicit drugs.
- `exc-3` exclusion, **not_met**: Epileptic seizure as presumptive cause of TLOC (seizure activity with a >15 min witness reported post-ictal phase) [24], Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of an epileptic seizure as a presumptive cause of TLOC.
- `exc-4` exclusion, **not_met**: Stroke ⁄ transient ischemic attack as presumptive cause of TLOC [24], Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of a stroke or transient ischemic attack.
- `exc-5` exclusion, **not_met**: Head trauma followed by TLOC [24], Quote: "passed out without head injury.". Reason: The note explicitly states the patient passed out without head injury.
- `exc-6` exclusion, **not_met**: Hypoglycemia as presumptive cause of TLOC [24], Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of hypoglycemia as a cause of TLOC.
- `exc-7` exclusion, **not_applicable**: No consent i.e. patient lacking capacity, Reason: Consent and capacity are assessed at enrollment by the coordinator.
- `exc-8` exclusion, **not_met**: Previous recruitment into the study, Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of previous recruitment into the study.
- `exc-9` exclusion, **not_met**: Patient in custody or prison. Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of the patient being in custody or prison.
- `exc-10` exclusion, **not_met**: Obvious underlying causes will be defined as: Clinical history of vasovagal syncope i.e. pre-syncope symptoms and low-risk patient according to current ESC guidelines [14], Quote: "He has had 3 other episodes of light-headedness over the last year, all happening during physical activity.". Reason: The note describes light-headedness during physical activity rather than a confirmed clinical history of vasovagal syncope.
- `exc-11` exclusion, **not_met**: Obvious underlying causes will be defined as: Arrhythmia on ED ECG thought to have caused syncope, Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of an arrhythmia on ED ECG.
- `exc-12` exclusion, **not_met**: Obvious underlying causes will be defined as: Arrhythmia on pre-hospital ECG causing syncope, Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of a pre-hospital ECG.
- `exc-13` exclusion, **not_met**: Pulmonary embolism (PE) diagnosed on Computed Tomography Pulmonary Angiography (CTPA; or equivalent e.g. symptoms of PE plus positive leg ultrasound scan/ventilation-perfusion scan/echo), Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of pulmonary embolism.
- `exc-14` exclusion, **not_met**: Postural hypotension (postural drop >20 mmHg in ED with symptoms during test and suggestive history), Quote: "Vital signs are within normal limits.". Reason: There is no mention of postural hypotension.
- `exc-15` exclusion, **not_met**: Myocardial Infarction [25], Quote: "Echocardiography shows asymmetric interventricular septal hypertrophy.". Reason: The note shows septal hypertrophy but does not diagnose myocardial infarction.
- `exc-16` exclusion, **not_met**: CT brain or clinical signs/symptoms in ED showing cerebrovascular accident or subarachnoid haemorrhage, Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no mention of a CT brain, cerebrovascular accident, or subarachnoid hemorrhage.
- `exc-17` exclusion, **not_met**: Evidence of haemorrhage in ED thought to have caused syncope, Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no evidence of hemorrhage mentioned in the note.
- `exc-18` exclusion, **not_met**: Other obvious cause of syncope apparent in ED. Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: There is no other obvious cause of syncope apparent in the ED stated.

## 2. trec-20225 NCT02781207 (Expert-excluded, shown as likely eligible)

**Comparison Between Standard and Ultrasound Integrated Approach for Risk Stratification of Syncope in the Emergency Department**

Cause: **Diagnosis already made, not named** (cause found on echo), confidence high. Echo shows asymmetric septal hypertrophy (hypertrophic cardiomyopathy) after syncope on exertion, with a father who died suddenly at 35: the cause is found and the syncope is high risk. The judge left both exclusions unknown, and an unknown exclusion does not block likely eligible.

Note:

> A 23-year-old man comes to the emergency department following an episode of syncope. He was working out when he felt dizzy and passed out without head injury. He has had 3 other episodes of light-headedness over the last year, all happening during physical activity. He never had this experience while resting. He has no other medical conditions. The patient does not use tobacco, alcohol, or illicit drugs. His father died suddenly at age 35. Vital signs are within normal limits. On physical examination, the patient has a harsh systolic murmur. The lungs are clear with no peripheral edema. Echocardiography shows asymmetric interventricular septal hypertrophy.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
patients evaluated in the Emergency Department for loss of consciousness
Exclusion criteria:
:
identification of cause of loss of consciousness after initial evaluation;
loss of consciousness classified as high risk syncope.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "23-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: patients evaluated in the Emergency Department for loss of consciousness Quote: "A 23-year-old man comes to the emergency department following an episode of syncope.". Reason: The patient was evaluated in the emergency department for syncope, which is a loss of consciousness.
- `exc-1` exclusion, **unknown**: identification of cause of loss of consciousness after initial evaluation; Reason: The note does not state whether a specific cause of loss of consciousness was identified after the initial evaluation.
- `exc-2` exclusion, **unknown**: loss of consciousness classified as high risk syncope. Reason: The note does not state whether the loss of consciousness was classified as high-risk syncope.

## 3. trec-20226 NCT04235998 (Expert-excluded, shown as likely eligible)

**Value of Additional Upfront Systematic Lung Ultrasound in the Workup of Patients With Unilateral Pleural Effusion**

Cause: **Diagnosis already made, not named** (cause found on biopsy), confidence high. The biopsy describes epithelioid cells with very long microvilli (mesothelioma), so the cause is known. The judge left 'known cause' unknown and passed 'effusion of unknown cause' on the left-sided effusion alone.

Note:

> A 61-year-old man comes to the clinic due to nonproductive cough and progressive dyspnea. The patient's medical conditions include hypertension, hypercholesteremia and peptic ulcer disease. He smokes 2 packs of cigarettes daily for the past 30 years. On examination, there are decreased breath sounds and percussive dullness at the base of the left lung. Other vital signs are normal. Abdomen is soft without tenderness. CT scan shows a left-sided pleural effusion and nodular thickening of the pleura. The plural fluid was bloody on thoracentesis. Biopsy shows proliferation of epithelioid-type cells with very long microvilli.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Age ≥ 18 years.
Unilateral pleural effusion of unknown course.
Patients must be able to give informed consent.
Exclusion criteria:
:
Bilateral pleural effusions.
Known cause of pleural effusions.
Life expectancy <3 months.
Inability to understand written or spoken Danish.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "61-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Age ≥ 18 years. Quote: "A 61-year-old man". Reason: The patient is 61 years old, which satisfies the age requirement of at least 18 years.
- `inc-2` inclusion, **met**: Unilateral pleural effusion of unknown course. Quote: "CT scan shows a left-sided pleural effusion". Reason: The patient has a left-sided (unilateral) pleural effusion.
- `inc-3` inclusion, **not_applicable**: Patients must be able to give informed consent. Reason: Informed consent is checked at enrollment.
- `exc-1` exclusion, **not_met**: Bilateral pleural effusions. Quote: "CT scan shows a left-sided pleural effusion". Reason: The effusion is unilateral on the left side, not bilateral.
- `exc-2` exclusion, **unknown**: Known cause of pleural effusions. Reason: The note does not state the definitive known cause of the pleural effusion.
- `exc-3` exclusion, **unknown**: Life expectancy <3 months. Reason: The note does not provide information regarding the patient's life expectancy.
- `exc-4` exclusion, **unknown**: Inability to understand written or spoken Danish. Reason: The note does not mention the patient's language comprehension abilities.

## 4. trec-20229 NCT01249300 (Expert-excluded, shown as likely eligible)

**Comparison of Ultrasound and Videofluoroscopic Imaging Techniques in Diagnosing Dysphagia in Stroke Patients**

Cause: **Judge misread the rule** (skipped a qualifier), confidence medium. The trial studies swallowing problems after stroke (title, 'Stroke Center' patients); the note shows a pouch at the top of the esophagus and no stroke, but the judge passed the rule on dysphagia alone.

Note:

> A 67-year-old woman comes to the clinic due to recent episode of choking, dysphagia, and cough. Her other medical problems include hypertension, dyslipidemia, and osteoarthritis. She does not smoke or use alcohol. She lives with her husband and she is able to do her own daily activities. She used to teach elementary school. Blood pressure is 135/80 mm Hg. The patient's breath smells bad. Other physical examinations are normal. A barium swallow study reveals an abnormality in the upper esophagus with an outpouching at the junction of the lower part of the throat and the upper portion of the esophagus.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
The Stroke Center inpatients and outpatients with known or suspected dysphagia can be included for study as well as patients who are admitted specifically for this protocol. (Difficulty swallowing food or pills,changed swallowing ability,coughing or choking when eating, shortness of breath during swallowing, food backing up into the mouth or nasal passage, fever or voice changes after swallowing, pain when swallowing, unexplained loss of weight.
Exclusion criteria:
:
Patients who are severely demented or severely compromised will be excluded if they do not have sufficient cognitive ability to follow directions. Non-ambulatory patients will be excluded if they cannot be braced or supported within the fluoroscopy unit. Highly agitated individuals will also be excluded if they are unable to remain confined in the equipment.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 20 Years to 70 Years (trial's age limits) Quote: "67-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: The Stroke Center inpatients and outpatients with known or suspected dysphagia can be included for study as well as patients who are admitted specifically for this protocol. (Difficulty swallowing food or pills,changed swallowing ability,coughing or choking when eating, shortness of breath during swallowing, food backing up into the mouth or nasal passage, fever or voice changes after swallowing, pain when swallowing, unexplained loss of weight. Quote: "recent episode of choking, dysphagia, and cough". Reason: The patient presents with dysphagia and choking.
- `exc-1` exclusion, **not_met**: Patients who are severely demented or severely compromised will be excluded if they do not have sufficient cognitive ability to follow directions. Non-ambulatory patients will be excluded if they cannot be braced or supported within the fluoroscopy unit. Highly agitated individuals will also be excluded if they are unable to remain confined in the equipment. Quote: "she is able to do her own daily activities.". Reason: There is no indication of severe dementia, severe compromise, non-ambulatory status, or agitation in the note.

## 5. trec-202212 NCT02280343 (Expert-excluded, shown as likely eligible)

**Oscillation Mechanics of the Respiratory System Asbestos Exposed: Early Diagnosis**

Cause: **Judge misread the rule** (second look cleared a correct exclusion), confidence medium. The first reading excluded him for other diseases (hypertension, osteoarthritis). The second look called the rule not applicable, as if these were the trial disease, and a not-applicable answer clears the exclusion, so the trial can show as likely eligible.

Note:

> A 47-year-old man comes to the office for routine checkup. He is complaining of chronic cough and occasional but progressive dyspnea. Other medical conditions include hypertension and osteoarthritis. The patient smokes a pack of cigarettes daily and does not use alcohol or illicit drugs. He used to be a construction worker. On examination, there are decreased breath sounds and percussive dullness at the base of both lungs. Chest CT scan reveals a mild bilateral pleural effusion and diffuse thickening of the pleura. The patient's documents show chronic exposure to asbestosis. The specimen of the lungs reveled pulmonary fibrosis that is most predominant in the lower lobes, characterized by the presence of asbestos bodies (golden-brown beaded rods with translucent centers).

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
diagnosis of asbestosis
Exclusion criteria:
:
other diseases
```

Rules and our verdicts:

- `inc-1` inclusion, **met**: diagnosis of asbestosis Quote: "The specimen of the lungs reveled  pulmonary fibrosis that is most predominant in the lower lobes, characterized  by the presence of asbestos bodies". Reason: The patient's lung specimen revealed pulmonary fibrosis characterized by asbestos bodies, confirming asbestosis.
- `exc-1` exclusion, **not_applicable** (first met): other diseases Reason: The patient has hypertension and osteoarthritis, but the trial disease and its usual treatments do not count as other diseases. [first reading: met]

## 6. trec-202220 NCT00263250 (Expert-excluded, shown as likely eligible)

**Watchful Waiting Versus Open Tension-free Repair of Inguinal Hernia in Asymptomatic or Minimally Symptomatic Men**

Cause: **Requirement not in the criteria the judge saw** (study design), confidence low. He is already scheduled for laparoscopic repair, so he would not be randomized to watchful waiting or open repair. No written rule says so; the judge passed 'consent to be randomized' as an enrollment matter.

Note:

> A 49-year-old man comes to the office because of the bulging in his groin. Physical examination shows a swelling above the inguinal ligament. When the patient is asked to cough, the size of the bulge increases. His medical history is significant for mild dyslipidemia, which is under control by lifestyle modifications. He does not smoke, but drinks alcohol occasionally. His vital signs and other physical examinations are unremarkable. He is referred to a surgeon and scheduled to undergo elective laparoscopic hernia repair.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria: men 18 years of age and older with asymptomatic or minimally symptomatic inguinal hernias who give informed consent to be randomized.
-
Exclusion criteria:
:Presence of pain limiting usual activities, difficulty in reducing hernia within last 6 weeks, undetectable hernias, local or systemic infection, ASA physical status >3, or participation in another clinical trial.
-
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "49-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: male only (trial's field) Quote: "man". Reason: Patient is male.
- `inc-1` inclusion, **met**: men 18 years of age and older with asymptomatic or minimally symptomatic inguinal hernias who give informed consent to be randomized. Quote: "A 49-year-old man comes to the office because of the bulging in his groin.". Reason: The patient is an adult man with an inguinal hernia, and consent is assessed at enrollment.
- `exc-1` exclusion, **not_met**: :Presence of pain limiting usual activities, difficulty in reducing hernia within last 6 weeks, undetectable hernias, local or systemic infection, ASA physical status >3, or participation in another clinical trial. Quote: "His vital signs and other physical examinations are unremarkable.". Reason: The note does not report any of the specified exclusion conditions.

## 7. trec-202223 NCT00001196 (Expert-excluded, shown as likely eligible)

**Evaluation of Salivary Gland Dysfunction**

Cause: **Expert label looks wrong** (note meets every written criterion), confidence low. She has dry mouth and confirmed Sjogren's, which the only real inclusion rule asks for, and no exclusion applies. The experts may have read the study as a workup for dry mouth without a diagnosis.

Note:

> A 40-year-old woman comes to the clinic complaining of gritty sensation in her eyes. She also has difficulty swallowing dry foods with no pain or heartburn. The patient is a schoolteacher and must drink water frequently during lectures due to her mouth dryness. She also reports occasional joint pain. Medical history is not significant other than the confirmed Sjogren disease with no other rheumatologic disease. She is sexually active with her husband and has 2 children both delivered by natural vaginal delivery. She has no history of any kind of surgery. Physical examination shows conjunctival erythema and cracking of the lips. The remainder of the examination and history is normal. Her lab result shows elevated ESR (50 mm/h)

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Subjects must have dry mouth symptoms (xerostomia) or a reasonable clinical suspicion of having Sj(SqrRoot)(Delta)gren s syndrome or other salivary gland disease
Ability to provide informed consent.
Exclusion criteria:
:
a. Age less than 12 years.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 12 Years or older (trial's age limit) Quote: "40-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Subjects must have dry mouth symptoms (xerostomia) or a reasonable clinical suspicion of having Sj(SqrRoot)(Delta)gren s syndrome or other salivary gland disease Quote: "confirmed Sjogren disease". Reason: The patient has a confirmed diagnosis of Sjogren disease.
- `inc-2` inclusion, **not_applicable**: Ability to provide informed consent. Reason: Ability to provide informed consent is verified at enrollment.
- `exc-1` exclusion, **not_met**: Age less than 12 years. Quote: "A 40-year-old woman". Reason: The patient is 40 years old, which is not less than 12 years.

## 8. trec-202225 NCT00222417 (Expert-excluded, shown as likely eligible)

**Audiometric Parameters in Conductive Hearing Loss and Middle Ear Disease**

Cause: **Judge misread the rule** (skipped a qualifier), confidence high. The judge's own reason names a pearly mass suggesting cholesteatoma, with ear discharge, yet it passed a rule that asks for a perforation without secretion or cholesteatoma.

Note:

> A 50-year-old woman comes to the clinic with intermittent ear discharge and sense of hearing loss on her left ear. Past medical history is significant for obesity, hyperlipidemia, and diabetes mellitus. Her medications include Metformin, Atorvastatin and Vit D supplement. Vital signs are normal. BMI is 37. Otoscopy shows a small perforation in the left tympanic membrane and a pearly mass behind the membrane. Conduction hearing loss is noted in the left ear. The remainder of the ear, nose, and throat examination is normal.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Tympanic membrane perforation without chronic secretion or cholesteatoma
Suspected otosclerosis
Exclusion criteria:
:
Below 12 years of age
Patient not consenting to study
Perioperative findings suggesting chronic otitis or cholesteatoma
Patients not fluent in Norwegian or unable to cooperate in audiometry
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 12 Years or older (trial's age limit) Quote: "50-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Tympanic membrane perforation without chronic secretion or cholesteatoma Quote: "Otoscopy shows a small perforation in the left tympanic membrane and a pearly mass behind the membrane.". Reason: The patient has a tympanic membrane perforation with a pearly mass suggesting cholesteatoma.
- `inc-2` inclusion, **not_applicable**: Suspected otosclerosis Quote: "Otoscopy shows a small perforation in the left tympanic membrane and a pearly mass behind the membrane.". Reason: The patient meets another diagnosis option for the inclusion criteria.
- `exc-1` exclusion, **not_met**: Below 12 years of age Quote: "A 50-year-old woman comes to the clinic". Reason: The patient is 50 years old and not below 12 years of age.
- `exc-2` exclusion, **not_applicable**: Patient not consenting to study Quote: "A 50-year-old woman comes to the clinic". Reason: Consent is checked by the coordinator at enrollment.
- `exc-3` exclusion, **unknown**: Perioperative findings suggesting chronic otitis or cholesteatoma Quote: "Otoscopy shows a small perforation in the left tympanic membrane and a pearly mass behind the membrane.". Reason: Perioperative findings are not yet available as surgery has not been performed.
- `exc-4` exclusion, **not_applicable**: Patients not fluent in Norwegian or unable to cooperate in audiometry Quote: "A 50-year-old woman comes to the clinic". Reason: Willingness or ability to cooperate in protocol procedures is checked at enrollment.

## 9. trec-202226 NCT03499990 (Expert-excluded, shown as likely eligible)

**Study to Investigate Adrenal Crisis (Six-year Follow-up)**

Cause: **Requirement not in the criteria the judge saw** (study design), confidence low. She was diagnosed and started treatment at this visit; the study is a six-year follow-up of an earlier cohort with established ('chronic') disease. The judge passed the rule on the new diagnosis.

Note:

> A 33-year-old woman comes to clinic complaining of progressive fatigue, decreased appetite, and 11-lb weight loss in the past 2 months. She uses levothyroxine because of the previously diagnosed Hashimoto disease. She has no other medical conditions and does not use tobacco, alcohol, or illicit drugs. Physical examination shows a generalized increase in pigmentation of the skin. Measurement of serum cortisol before and after administration of exogenous adrenocorticotropic hormone (ACTH) shows no difference in the levels. Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Chronic primary or secondary adrenal insufficiency; hormone replacement therapy with glucocorticoids (hydrocortisone, cortisone acetat, prednisone or prednisolone)
Written informed consent
Exclusion criteria:
:
Adrenal insufficiency due to adrenocortical carcinoma
Adrenal insufficiency due to long-term pharmacological glucocorticoid treatment
Glucocorticoid doses above 7.5 mg prednisolone equivalent for other reasons than adrenal insufficiency
Age younger than 18 years
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "33-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Chronic primary or secondary adrenal insufficiency; hormone replacement therapy with glucocorticoids (hydrocortisone, cortisone acetat, prednisone or prednisolone) Quote: "Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)". Reason: The patient has primary adrenal insufficiency and is on glucocorticoid replacement therapy.
- `inc-2` inclusion, **not_applicable**: Written informed consent Reason: Written informed consent is checked at enrollment.
- `exc-1` exclusion, **not_met**: Adrenal insufficiency due to adrenocortical carcinoma Quote: "primary adrenal insufficiency (Addison disease)". Reason: The adrenal insufficiency is due to Addison disease, not adrenocortical carcinoma.
- `exc-2` exclusion, **not_met**: Adrenal insufficiency due to long-term pharmacological glucocorticoid treatment Quote: "primary adrenal insufficiency (Addison disease)". Reason: The adrenal insufficiency is primary, not due to long-term pharmacological glucocorticoid treatment.
- `exc-3` exclusion, **unknown**: Glucocorticoid doses above 7.5 mg prednisolone equivalent for other reasons than adrenal insufficiency Reason: The note does not state the specific glucocorticoid dose or its prednisolone equivalent.
- `exc-4` exclusion, **not_met**: Age younger than 18 years Quote: "A 33-year-old woman". Reason: The patient is 33 years old, which is not younger than 18.

## 10. trec-202232 NCT02329275 (Expert-excluded, shown as likely eligible)

**HPV as a Possible Cause of Azoospermia**

Cause: **Requirement not in the criteria the judge saw** (title or summary only), confidence medium. His azoospermia is explained by absent vas deferens (with lung findings of cystic fibrosis). The study looks for HPV as a cause of unexplained azoospermia, which only the summary says.

Note:

> A 30-year-old man who is a computer scientist came to the clinic with the lab result stating azoospermia. The patient is sexually active with his wife and does not use any contraception methods. They have been trying to conceive for the past year with no success. The patient has a past medical history of recurrent pneumonia, shortness of breath, and persistent cough that produces large amounts of thick sputum. The patient had multiple lung infections during childhood. He does not smoke, use illicit drugs or alcohol. The patient has no history of other medical conditions including allergies or any kind of surgery. On physical examination, the digits show clubbing. An ultrasound shows bilateral absence of the vas deferens, and FEV1 was 75% on the respiratory function test.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Men with azoospermia (Group 1) and proven fertile men undergoing vasectomy (Group 2)
Exclusion criteria:
:
Men with testicular abnormalities (Group 2)
Men who do not understand the purpose and possible consequences of the study (both groups)
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "30-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: male only (trial's field) Quote: "man". Reason: Patient is male.
- `inc-1` inclusion, **met**: Men with azoospermia (Group 1) and proven fertile men undergoing vasectomy (Group 2) Quote: "azoospermia". Reason: The patient note states that the patient is a man with azoospermia.
- `exc-1` exclusion, **not_applicable**: Men with testicular abnormalities (Group 2) Quote: "azoospermia". Reason: This exclusion rule is for Group 2 men undergoing vasectomy with testicular abnormalities, whereas this patient is in Group 1 with azoospermia.
- `exc-2` exclusion, **not_applicable**: Men who do not understand the purpose and possible consequences of the study (both groups) Quote: "A 30-year-old man who is a computer scientist". Reason: Willingness or ability to understand the study purpose is checked at enrollment.

## 11. trec-202234 NCT04457024 (Expert-excluded, shown as likely eligible)

**Tennis Elbow Patients Undergoing Closed Therapy Can Easily Cause Tendon Tear**

Cause: **Requirement not in the criteria the judge saw** (title or summary only), confidence low. He has tennis elbow, the only written rule. The title and summary describe a records study (2010 to 2018, one hospital) of patients after injection ('closed') therapy, which he has not had.

Note:

> A 17-year-old male comes to the office due to several months of right elbow pain. The pain is worse with activity and limits his workouts and activities. He has tried over-the-counter medications with limited relief. Medical history is notable for eczema, and current medications include a topical hydrocortisone ointment. He is sexually active with his girlfriend and uses condoms. He does not smoke or drink alcohol. He plays tennis most of the days of the week. The comprehensive evaluation shows pain on the lateral side of the elbow, made worse by pressure applied on the lateral epicondyle of the humerus and when making a fist with the elbow joint straightened. The patient has this pain since last year and had several courses of physical therapy.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
All patients with tennis elbows in our hospital
Exclusion criteria:
:
none
```

Rules and our verdicts:

- `inc-1` inclusion, **met**: All patients with tennis elbows in our hospital Quote: "A 17-year-old male comes to the office due to several months of right elbow pain. ... He plays tennis most of the days of the week. ... The comprehensive evaluation shows pain on the lateral side of the elbow, made worse by pressure applied on the lateral epicondyle of the humerus and when making a fist with the elbow joint straightened.". Reason: The patient presents with tennis elbow evaluated and documented in the hospital note.

## 12. trec-202235 NCT03230994 (Expert-excluded, shown as likely eligible)

**Cooperative Adenomyosis Network**

Cause: **Judge misread the rule** (skipped a qualifier), confidence medium. Her adenomyosis is a diagnosis from the physical exam; the note names no pathology, ultrasound or MRI, but the judge passed 'diagnosed by pathology, transvaginal ultrasound or MRI' on the diagnosis alone.

Note:

> A 43-year-old woman, gravida 3 para 3, comes to the clinic complaining of recently painful menstrual cycles. The patient's last menstrual period was 2 weeks ago. Urine β-hCG is negative. Menarche was at age 12, and menstrual periods occur every 28 days and lasts for 5 days. She is sexually active with her husband and does not have pain with intercourse. BMI is 23 kg/m2 and Vital signs are normal. On physical examination, the uterus is uniformly enlarged and tender. She is candidate for hysterectomy with the diagnosis of adenomyosis.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Women diagnosed of adenomyosis by pathology, transvaginal ultrasound or MRI.
Exclusion criteria:
:
Refusal to join the study
```

Rules and our verdicts:

- `code-sex` inclusion, **met**: Sex: female only (trial's field) Quote: "woman". Reason: Patient is female.
- `inc-1` inclusion, **met**: Women diagnosed of adenomyosis by pathology, transvaginal ultrasound or MRI. Quote: "diagnosis of adenomyosis". Reason: The patient note documents a diagnosis of adenomyosis.
- `exc-1` exclusion, **unknown** (first not_met): Refusal to join the study Reason: There is no mention in the note of the patient refusing to join the study. [changed to unknown: no quote given]

## 13. trec-202235 NCT04862000 (Expert-excluded, shown as likely eligible)

**Observational Study of Patients Suffering From Endometriosis and Adenomyosis**

Cause: **Judge misread the rule** (skipped a qualifier), confidence medium. Her adenomyosis is a diagnosis from the physical exam; the note names no ultrasound or MRI, but the judge passed 'confirmed by ultrasound or MRI' on the diagnosis alone.

Note:

> A 43-year-old woman, gravida 3 para 3, comes to the clinic complaining of recently painful menstrual cycles. The patient's last menstrual period was 2 weeks ago. Urine β-hCG is negative. Menarche was at age 12, and menstrual periods occur every 28 days and lasts for 5 days. She is sexually active with her husband and does not have pain with intercourse. BMI is 23 kg/m2 and Vital signs are normal. On physical examination, the uterus is uniformly enlarged and tender. She is candidate for hysterectomy with the diagnosis of adenomyosis.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
with endometriosis or adenomyosis confirmed by ultrasound or MRI
Exclusion criteria:
:
refuse to participate in the study, less than 18 years old, menopausal, illiterate or mentally incapable
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "43-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: female only (trial's field) Quote: "woman". Reason: Patient is female.
- `inc-1` inclusion, **met**: with endometriosis or adenomyosis confirmed by ultrasound or MRI Quote: "She is candidate for hysterectomy with the diagnosis of adenomyosis.". Reason: The patient has a diagnosis of adenomyosis.
- `exc-1` exclusion, **not_met**: refuse to participate in the study, less than 18 years old, menopausal, illiterate or mentally incapable Quote: "A 43-year-old woman". Reason: The patient is 43 years old and does not meet any exclusion criteria.

## 14. trec-202241 NCT00361192 (Expert-excluded, shown as likely eligible)

**Sensitivity and Specificity of Color Doppler Directed Temporal Artery Biopsy as Compared to Standard Random Biopsy in the Diagnosis of Temporal Arteritis**

Cause: **Judge misread the rule** (skipped a qualifier), confidence high. The judge quoted the temporal artery biopsy result as evidence and still passed a rule that requires no previous temporal artery biopsy.

Note:

> A 61-year-old man comes to the emergency department complaining of an acute vision disturbance. He had an episode of vision disturbance in the right eye that occurred suddenly and resolved spontaneously in 15 minutes. He also has right jaw pain while chewing. He also complains of fatigue and hip muscle aches over the last several months. The patient has a history of mild hyperlipidemia that has been controlled by diet and lifestyle modifications. On examination, his blood pressure is 130/70 mm Hg and pulse is 66/min. Neurological examination is unremarkable. Visual examination is also normal. ESR is 103 mm/h. Temporal artery biopsy shows multinuclear giant cells and internal elastic membrane fragmentation.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients suffering from signs and symptoms consistent with TA and who have not undergone previous temporal artery biopsy will be included.
Exclusion criteria:
:
Patients suffering from isolated polymyalgia rheumatica will be excluded.
Patients who are already undergoing steroid treatment will be excluded.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 90 Years (trial's age limits) Quote: "61-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Patients suffering from signs and symptoms consistent with TA and who have not undergone previous temporal artery biopsy will be included. Quote: "acute vision disturbance... Temporal artery biopsy shows multinuclear giant cells and internal elastic membrane fragmentation.". Reason: The patient has signs and symptoms consistent with temporal arteritis and has not undergone a previous temporal artery biopsy.
- `exc-1` exclusion, **unknown**: Patients suffering from isolated polymyalgia rheumatica will be excluded. Reason: The note mentions hip muscle aches and fatigue, but does not state whether the patient has isolated polymyalgia rheumatica.
- `exc-2` exclusion, **not_met**: Patients who are already undergoing steroid treatment will be excluded. Quote: "The patient has a history of mild hyperlipidemia that has been controlled by diet and lifestyle modifications.". Reason: The patient note does not indicate that the patient is currently undergoing steroid treatment.

## 15. trec-202241 NCT01130857 (Expert-excluded, shown as likely eligible)

**Diagnostic Study of Temporal Arteritis**

Cause: **Diagnosis already made, not named** (confirmed on biopsy), confidence medium. The biopsy is done and shows giant cells, so arteritis is confirmed. The trial takes suspected cases on their way to biopsy; the judge counted the finished biopsy as the referral.

Note:

> A 61-year-old man comes to the emergency department complaining of an acute vision disturbance. He had an episode of vision disturbance in the right eye that occurred suddenly and resolved spontaneously in 15 minutes. He also has right jaw pain while chewing. He also complains of fatigue and hip muscle aches over the last several months. The patient has a history of mild hyperlipidemia that has been controlled by diet and lifestyle modifications. On examination, his blood pressure is 130/70 mm Hg and pulse is 66/min. Neurological examination is unremarkable. Visual examination is also normal. ESR is 103 mm/h. Temporal artery biopsy shows multinuclear giant cells and internal elastic membrane fragmentation.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients suspected of temporal arteritis and referred by their physicians to biopsy of a temporal artery.
Exclusion criteria:
:
Pregnancy; age > 80 or < 18; unable to answer study questions
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 80 Years (trial's age limits) Quote: "61-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Patients suspected of temporal arteritis and referred by their physicians to biopsy of a temporal artery. Quote: "Temporal artery biopsy shows multinuclear giant cells and internal elastic membrane fragmentation.". Reason: The patient underwent a temporal artery biopsy as confirmed by the biopsy findings.
- `exc-1` exclusion, **not_met**: Pregnancy; age > 80 or < 18; unable to answer study questions Quote: "A 61-year-old man". Reason: The patient is 61 years old, which is within the allowed age range of 18 to 80.

## 16. trec-202246 NCT04481360 (Expert-excluded, shown as likely eligible)

**Evaluation of Clinical Characteristics and Outcome of COVID19 Pneumonia in Assiut University Hospital**

Cause: **Requirement not in the criteria the judge saw** (title or summary only), confidence medium. He has mild COVID at a clinic visit with normal vital signs and no pneumonia. The study is of COVID pneumonia in one hospital, which only the title and summary say; the one written rule asks for a positive PCR.

Note:

> The patient is a 38-year-old man with cough and body ache that started 3 days ago. He had fever and chills at the beginning and has low grade fever at the time of visit. He feels tired and sleepy. His body ache and myalgia get better after using Tylenol. The PCR test for Covid is positive. His vital signs are within normal limits with a body temperature of 37.9 C. There is no lymphadenopathy or white exudates in the pharynx.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients with COVID 19 PCR positive
Exclusion criteria:
:
Patients less than 18 years of age .
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 99 Years (trial's age limits) Quote: "38-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Patients with COVID 19 PCR positive Quote: "The PCR test for Covid is positive.". Reason: The note confirms the patient has a positive COVID PCR test.
- `exc-1` exclusion, **not_met**: Patients less than 18 years of age . Quote: "The patient is a 38-year-old man". Reason: The patient is 38 years old, which is not less than 18 years.

## 17. trec-202246 NCT04858581 (Expert-excluded, shown as likely eligible)

**Prospective Clinical and Virological Analysis of Healthcare Workers Diagnosed Positive for Covid-19.**

Cause: **Judge misread the rule** (skipped a qualifier), confidence high. Nothing in the note says he is a healthcare worker; the judge passed both healthcare-worker rules on his age and positive PCR (unknown was the right answer).

Note:

> The patient is a 38-year-old man with cough and body ache that started 3 days ago. He had fever and chills at the beginning and has low grade fever at the time of visit. He feels tired and sleepy. His body ache and myalgia get better after using Tylenol. The PCR test for Covid is positive. His vital signs are within normal limits with a body temperature of 37.9 C. There is no lymphadenopathy or white exudates in the pharynx.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Healthcare workers over 18 years of age
Healthcare workers who had a diagnosis confirmed by a nasopharyngeal RT-PCR test with SARS-CoV-2
Healthcare workers with signed consent
Exclusion criteria:
:
Protected healthcare workers
Pregnant or breastfeeding woman
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "38-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Healthcare workers over 18 years of age Quote: "38-year-old man". Reason: The patient is 38 years old, which is over 18.
- `inc-2` inclusion, **met**: Healthcare workers who had a diagnosis confirmed by a nasopharyngeal RT-PCR test with SARS-CoV-2 Quote: "The PCR test for Covid is positive.". Reason: The patient has a confirmed positive PCR test for Covid.
- `inc-3` inclusion, **not_applicable**: Healthcare workers with signed consent Reason: Consent is verified at enrollment.
- `exc-1` exclusion, **unknown**: Protected healthcare workers Reason: The note does not state whether the patient is a protected healthcare worker.
- `exc-2` exclusion, **not_applicable**: Pregnant or breastfeeding woman Reason: The patient is male and cannot be pregnant or breastfeeding.

## 18. trec-202246 NCT04860232 (Expert-excluded, shown as likely eligible)

**Risks and Outcomes Among COVID-19 Patients Admitted to Assiut University Hospital.**

Cause: **Judge misread the rule** (skipped a qualifier), confidence medium. Three requirements sat in one rule. The judge checked age and PCR and treated a clinic visit as a hospital admission.

Note:

> The patient is a 38-year-old man with cough and body ache that started 3 days ago. He had fever and chills at the beginning and has low grade fever at the time of visit. He feels tired and sleepy. His body ache and myalgia get better after using Tylenol. The PCR test for Covid is positive. His vital signs are within normal limits with a body temperature of 37.9 C. There is no lymphadenopathy or white exudates in the pharynx.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Cases aged 18 years and over. Cases diagnosed as COVID-19 by radiology or with positive PCR. Cases admitted to Assiut University Hospitals.
Exclusion criteria:
:
Cases less than 18 years old. Cases diagnosed as COVID-19 and discharged from emergency department for Home Isolation. Cases express a dissent from the use of their data in this study.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 120 Years (trial's age limits) Quote: "38-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Cases aged 18 years and over. Cases diagnosed as COVID-19 by radiology or with positive PCR. Cases admitted to Assiut University Hospitals. Quote: "The patient is a 38-year-old man... The PCR test for Covid is positive.". Reason: The patient is over 18 years old, has a positive PCR test for COVID-19, and was evaluated during a visit.
- `exc-1` exclusion, **not_met**: Cases less than 18 years old. Cases diagnosed as COVID-19 and discharged from emergency department for Home Isolation. Cases express a dissent from the use of their data in this study. Quote: "38-year-old". Reason: The patient is 38 years old and not less than 18, and there is no mention of emergency discharge for home isolation or dissent.

## 19. trec-202250 NCT03654911 (Expert-excluded, shown as likely eligible)

**Sustainable Method for Alzheimer's Prediction**

Cause: **Requirement not in the criteria the judge saw** (text cut short), confidence medium. The text the judge saw stops at 'The' and has no inclusion rules. The full record studies mild cognitive impairment and excludes mild AD diagnosed by NIA-AA criteria, this note's exact diagnosis.

Note:

> A 70-year-old man comes to the office accompanied by his wife. The patient has experienced progressive memory loss over the last years. He needs help with some of his routine activities, such as paying bills. The patient's wife says, "He used to be such an independent person, but now he needs help with many things, even finding direction to home!" Medical history includes hypertension, hyperlipidemia, and type 2 diabetes mellitus. Family history includes Alzheimer disease in his father. MRI reveals diffuse cortical and hippocampal atrophy. The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.

Trial text as the judge saw it:

```
Inclusion criteria:
Exclusion criteria:
for AD will be:
frontotemporal dementia;
behavioural variant of frontotemporal dementia;
vascular dementia;
extra-pyramidal syndromes;
reversible dementias (including pseudodementia of depression);
Lewy body dementia.
The
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "70-year-old". Reason: Within the trial's age limits.
- `exc-1` exclusion, **not_met**: for AD will be: frontotemporal dementia; Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The patient has a confirmed diagnosis of Alzheimer's disease rather than frontotemporal dementia.
- `exc-2` exclusion, **not_met**: for AD will be: behavioural variant of frontotemporal dementia; Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The patient has a confirmed diagnosis of Alzheimer's disease rather than behavioural variant of frontotemporal dementia.
- `exc-3` exclusion, **not_met**: for AD will be: vascular dementia; Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The patient has Alzheimer's disease and the note does not state he has vascular dementia.
- `exc-4` exclusion, **not_met**: for AD will be: extra-pyramidal syndromes; Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: There is no mention of extra-pyramidal syndromes in the patient note.
- `exc-5` exclusion, **not_met**: for AD will be: reversible dementias (including pseudodementia of depression); Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The patient's diagnosis is Alzheimer's disease, not a reversible dementia.
- `exc-6` exclusion, **not_met**: for AD will be: Lewy body dementia. Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The patient has a diagnosis of Alzheimer's disease, not Lewy body dementia.

## 20. trec-20222 NCT02152696 (Expert-eligible, excluded by us)

**Optimal Treatment for Women With a Persisting Pregnancy of Unknown Location**

Cause: **Judge misread the rule** (skipped a qualifier), confidence high. hCG rose from 1800 to 2100 in 2 days, about 8% a day, under the limit of 15% a day; the judge compared the 2-day rise (16.6%) with the daily limit.

Note:

> A 32-year-old woman comes to the hospital with vaginal spotting. Her last menstrual period was 10 weeks ago. She has regular menses lasting for 6 days and repeating every 29 days. Medical history is significant for appendectomy and several complicated UTIs. She has multiple male partners, and she is inconsistent with using barrier contraceptives. Vital signs are normal. Serum β-hCG level is 1800 mIU/mL, and a repeat level after 2 days shows an abnormal rise to 2100 mIU/mL. Pelvic ultrasound reveals a thin endometrium with no gestational sac in the uterus.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Female with a persisting pregnancy of unknown location:
A pregnancy of unknown location is defined as a pregnancy in a woman with a positive pregnancy test but no definitive signs of pregnancy in the uterus or adnexa on ultrasound imaging. A definitive sign of gestation includes ultrasound visualization of a gestational sac with a yolk sac (with or without an embryo) in the uterus or in the adnexa. Ultrasound must be performed within 7 days prior to randomization.
Persistence of hCG is defined as at least 2 serial hCG values (over 2-14 days), showing < 15% rise per day, or < 50% fall between the first and last value.
Patient is hemodynamically stable, hemoglobin >10 mg/dL
Greater than or 18 years of age
Exclusion criteria:
:
Hemodynamically unstable in need of acute treatment
Most recent hCG > 5000 mIU/mL
Patient obtaining care in relation to a recently completed pregnancy (delivery, spontaneous or elective abortion)
Diagnosis of gestational trophoblastic disease
Subject unwilling or unable to comply with study procedures
Known hypersensitivity to MTX
Presence of clinical contraindications for treatment with MTX
Prior medical or surgical management of this gestation
Subject unwilling to accept a blood transfusion
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "32-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: female only (trial's field) Quote: "woman". Reason: Patient is female.
- `inc-1` inclusion, **met**: Female with a persisting pregnancy of unknown location: A pregnancy of unknown location is defined as a pregnancy in a woman with a positive pregnancy test but no definitive signs of pregnancy in the uterus or adnexa on ultrasound imaging. A definitive sign of gestation includes ultrasound visualization of a gestational sac with a yolk sac (with or without an embryo) in the uterus or in the adnexa. Ultrasound must be performed within 7 days prior to randomization. Quote: "A 32-year-old woman... Pelvic ultrasound reveals a thin endometrium with no gestational sac in the uterus.". Reason: The patient is female, presents with a positive pregnancy test and ultrasound showing no intrauterine gestational sac.
- XX `inc-2` inclusion, **not_met**: Persistence of hCG is defined as at least 2 serial hCG values (over 2-14 days), showing < 15% rise per day, or < 50% fall between the first and last value. Quote: "Serum β-hCG level is 1800 mIU/mL, and a repeat level after 2 days shows an abnormal rise to 2100 mIU/mL.". Reason: The repeat hCG level after 2 days shows an abnormal rise to 2100 mIU/mL from 1800 mIU/mL, which is a 16.6% increase over 2 days, failing the < 15% rise per day requirement.
- `inc-3` inclusion, **unknown**: Patient is hemodynamically stable, hemoglobin >10 mg/dL Reason: The hemoglobin value is not stated in the patient note.
- `inc-4` inclusion, **met**: Greater than or 18 years of age Quote: "A 32-year-old woman". Reason: The patient is 32 years old, which is greater than 18 years.
- `exc-1` exclusion, **not_met**: Hemodynamically unstable in need of acute treatment Quote: "Vital signs are normal.". Reason: The note does not indicate hemodynamic instability.
- `exc-2` exclusion, **not_met**: Most recent hCG > 5000 mIU/mL Quote: "Serum β-hCG level is 1800 mIU/mL, and a repeat level after 2 days shows an abnormal rise to 2100 mIU/mL.". Reason: The most recent hCG value is 2100 mIU/mL, which is not greater than 5000.
- `exc-3` exclusion, **not_met**: Patient obtaining care in relation to a recently completed pregnancy (delivery, spontaneous or elective abortion) Quote: "Her last menstrual period was 10 weeks ago.". Reason: There is no mention of a recently completed pregnancy.
- `exc-4` exclusion, **not_met**: Diagnosis of gestational trophoblastic disease Quote: "Pelvic ultrasound reveals a thin endometrium with no gestational sac in the uterus.". Reason: Gestational trophoblastic disease is not diagnosed in the note.
- `exc-5` exclusion, **not_applicable**: Subject unwilling or unable to comply with study procedures Reason: Willingness to comply is checked at enrollment.
- `exc-6` exclusion, **unknown**: Known hypersensitivity to MTX Reason: Hypersensitivity to MTX is not mentioned.
- `exc-7` exclusion, **unknown**: Presence of clinical contraindications for treatment with MTX Reason: Clinical contraindications for MTX are not discussed in the note.
- `exc-8` exclusion, **not_met**: Prior medical or surgical management of this gestation Quote: "Pelvic ultrasound reveals a thin endometrium with no gestational sac in the uterus.". Reason: There is no mention of prior medical or surgical management for this gestation.
- `exc-9` exclusion, **not_applicable**: Subject unwilling to accept a blood transfusion Reason: Willingness to accept a blood transfusion is evaluated at enrollment.

## 21. trec-20223 NCT01541813 (Expert-eligible, excluded by us)

**Rare Iron Overloads Except C282Y Homozygosity : Description and Characterization.**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial is for iron overload other than C282Y homozygosity and excludes it by name; the note says genotype testing shows C282Y homozygosity.

Note:

> A 51-year-old man comes to the office complaining of fatigue and some sexual problems including lack of libido. The patient doesn't smoke or use any illicit drug. Blood pressure is 120/80 mm Hg and pulse is 70/min. Oxygen saturation is 99% on room air. BMI is 24 kg/m2. Skin examination shows increased pigmentation. Genotype testing is consistent with homozygosity for the C282Y mutation. Laboratory study shows transferrin saturation of 55% and serum ferritin of 550 μg/L. He is diagnosed as a case of hemochromatosis.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Biological profile suggesting hepcidin deficiency:
high serum iron (> 25μmol / l) checked at least 2 times.
increased transferrin saturation coefficient (> 50 %) checked at least 2 times, and calculated from transferrinemia.
Proved hepatic iron overload: using a dosage of iron hepatic concentration either on hepatic biopsy, or by MRI according to the method of iron overload quantification. A threshold of 100 µmol / g is set.
Patient's written consent for examination and collection of genetic data to set the diagnosis.
Non inclusion criteria:
HFE hemochromatosis: C282Y/C282Y homozygosity
Treatment by iterative phlebotomies (more than 2 phlebotomies)
Hematological diseases with dyserythropoiesis and/or repeated transfusions
Low haptoglobin level, suggesting chronic hemolysis or myelodysplasia
Long-term iron oral and/or parenteral supplementation
Exclusion criteria:
```

Rules and our verdicts:

- `inc-1` inclusion, **unknown**: Biological profile suggesting hepcidin deficiency: high serum iron (> 25μmol / l) checked at least 2 times. Reason: The note does not mention serum iron values or how many times they were checked.
- `inc-2` inclusion, **unknown**: increased transferrin saturation coefficient (> 50 %) checked at least 2 times, and calculated from transferrinemia. Reason: The note mentions a transferrin saturation of 55%, but does not state it was checked at least 2 times.
- `inc-3` inclusion, **unknown**: Proved hepatic iron overload: using a dosage of iron hepatic concentration either on hepatic biopsy, or by MRI according to the method of iron overload quantification. A threshold of 100 µmol / g is set. Reason: The note does not report hepatic iron concentration dosage via biopsy or MRI.
- `inc-4` inclusion, **not_applicable**: Patient's written consent for examination and collection of genetic data to set the diagnosis. Reason: Consent is checked by the coordinator at enrollment.
- XX `exc-1` exclusion, **met**: HFE hemochromatosis: C282Y/C282Y homozygosity Quote: "Genotype testing is consistent with homozygosity for the C282Y mutation.". Reason: The note confirms genotype testing is consistent with homozygosity for the C282Y mutation.
- `exc-2` exclusion, **unknown**: Treatment by iterative phlebotomies (more than 2 phlebotomies) Reason: The note does not mention any history of phlebotomies.
- `exc-3` exclusion, **unknown**: Hematological diseases with dyserythropoiesis and/or repeated transfusions Reason: The note does not mention hematological diseases with dyserythropoiesis or repeated transfusions.
- `exc-4` exclusion, **unknown**: Low haptoglobin level, suggesting chronic hemolysis or myelodysplasia Reason: The note does not report haptoglobin levels.
- `exc-5` exclusion, **unknown**: Long-term iron oral and/or parenteral supplementation Reason: The note does not mention long-term oral or parenteral iron supplementation.

## 22. trec-202212 NCT04233359 (Expert-eligible, excluded by us)

**A Randomised Study Evaluating Diagnostics of Pleural Effusion Among Patients Suspect of Cancer.**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial takes a one-sided effusion and excludes effusions on both sides; the CT shows a bilateral effusion.

Note:

> A 47-year-old man comes to the office for routine checkup. He is complaining of chronic cough and occasional but progressive dyspnea. Other medical conditions include hypertension and osteoarthritis. The patient smokes a pack of cigarettes daily and does not use alcohol or illicit drugs. He used to be a construction worker. On examination, there are decreased breath sounds and percussive dullness at the base of both lungs. Chest CT scan reveals a mild bilateral pleural effusion and diffuse thickening of the pleura. The patient's documents show chronic exposure to asbestosis. The specimen of the lungs reveled pulmonary fibrosis that is most predominant in the lower lobes, characterized by the presence of asbestos bodies (golden-brown beaded rods with translucent centers).

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Age 18 years or older patients with single previous thoracentesis of a unilateral pleural exudate according to Lights criteria without malignant cells.
Lights Criteria:
Pleural fluid protein/serum protein ratio greater than 0.5 pleural fluid LDH/serum LDH ratio greater than 0.6 Pleural fluid LDH greater than two-thirds the upper limits of the Laboratorys normal Serum LDH
Contrast enhanced CT of the Chest and abdomen performed
Clinical suspicion of cancer such as, but not limited to, weight loss, malaise, anemia
Pet-CT results or former cancer diagnosis Informed consent
Exclusion criteria:
:
bilateral pleural effusions
known cause of pleural effusion
likely non-malignant course of a unilateral pleura effusion such as (but not restricted to) pneumonia, trauma, pleuritis, heart failure
any contraindication to the study procedures
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "47-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Age 18 years or older patients with single previous thoracentesis of a unilateral pleural exudate according to Lights criteria without malignant cells. Quote: "Chest CT scan reveals a mild bilateral pleural effusion". Reason: The patient note reports a mild bilateral pleural effusion instead of a unilateral one.
- `inc-2` inclusion, **unknown**: Lights Criteria: Pleural fluid protein/serum protein ratio greater than 0.5 pleural fluid LDH/serum LDH ratio greater than 0.6 Pleural fluid LDH greater than two-thirds the upper limits of the Laboratorys normal Serum LDH Reason: The note does not provide Light's criteria values or pleural fluid laboratory results.
- `inc-3` inclusion, **unknown**: Lights Criteria: Contrast enhanced CT of the Chest and abdomen performed Reason: The note does not mention if a contrast-enhanced CT of the chest and abdomen was performed.
- `inc-4` inclusion, **unknown**: Lights Criteria: Clinical suspicion of cancer such as, but not limited to, weight loss, malaise, anemia Reason: The note does not state clinical suspicion of cancer, weight loss, malaise, or anemia.
- `inc-5` inclusion, **unknown**: Lights Criteria: Pet-CT results or former cancer diagnosis Informed consent Reason: The note does not mention PET-CT results, a former cancer diagnosis, or informed consent.
- XX `exc-1` exclusion, **met**: bilateral pleural effusions Quote: "Chest CT scan reveals a mild bilateral pleural effusion". Reason: The patient note explicitly states that the patient has a bilateral pleural effusion.
- `exc-2` exclusion, **unknown** (first met): known cause of pleural effusion Reason: The note indicates chronic exposure to asbestosis and pulmonary fibrosis, but does not definitively establish a known cause for the pleural effusion itself. [first reading: met]
- `exc-3` exclusion, **unknown** (first not_met): likely non-malignant course of a unilateral pleura effusion such as (but not restricted to) pneumonia, trauma, pleuritis, heart failure Reason: The note does not indicate a likely non-malignant course such as pneumonia, trauma, pleuritis, or heart failure. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown**: any contraindication to the study procedures Reason: The note does not mention any contraindications to study procedures.

## 23. trec-202216 NCT00690911 (Expert-eligible, excluded by us)

**Study to Determine the Efficacy of Adalimumab in the Treatment of Cutaneous Sarcoidosis**

Cause: **Judge misread the rule** (too literal: rule for some patients applied to all), confidence medium. The rule asks that background drugs be at a stable dose, which usually means 'if taking them'; the judge read it as a requirement to take them and excluded a patient on no medications.

Note:

> A 39-year-old woman comes to the clinic complaining of arthralgias and nodules on her legs. She has no fever or other skin rashes. The prior medical condition is unremarkable, and she takes no medications. On physical examination, there is moderate hepatomegaly. The lesions on her legs are tender and present predominantly on the anterior surface of the lower extremities. She doesn't smoke and drinks alcohol occasionally. The patient has 2 male sexual partners. Vital signs are normal. Chest x-ray demonstrates enlarged hilar lymph nodes, and laboratory testing reveals an elevated ACE level. Biopsy of the skin lesion shows noncaseating granulomas that stain negative for fungi & acid-fast bacilli.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Subject is 18 years of age or older.
Subject has a diagnosis of cutaneous sarcoidosis for greater than 6 months with a physician global assessment score of at least 4. Diagnosis (based on the recommendations of an expert panel 24) can be made by either:
Skin lesions characteristic of sarcoidosis and a biopsy showing granulomas with no evidence of mycobacteria, fungus, or malignancy.
A biopsy that does not show granulomas, but the patient has characteristic skin lesions and another clinical feature suggesting sarcoidosis (bilateral hilar adenopathy, erythema nodosum, uveitis, raised ACE level, BAL lymphocytosis (CD4:CD8>3.5), panda/lambda sign on gallium scan)
If female of childbearing potential, subject will have a negative urine pregnancy test at Screening and Week 0.
If female, subject will be either post-menopausal for > 1 year, surgically sterile (hysterectomy or bilateral tubal ligation), or practicing one form of birth control (abstinence, oral contraceptive, estrogen patch, implant contraception, injectable contraception, IUD, diaphragm, condom, sponge, spermicides, or vasectomy of partner). Female subjects will continue to use contraception for 6 months following the last infusion.
Screening laboratory results are within the study parameters.
Subject has been on a stable dose of antibiotics, thalidomide, antimalarials, oral corticosteroids or other immunosuppressives, such cyclosporine, tacrolimus, azathioprine, methotrexate, or mycophenolate mofetil over the previous 4 weeks.
Exclusion criteria:
:
Subject has evidence of a clinically significant, unstable or poorly controlled medical condition including unstable systemic sarcoidosis.
Subject has a chest X-ray consistent with an active infection or previous exposure to TB and/or a positive purified protein derivative test at screening (>5 mm).
Subject has a serious, active or recurrent bacterial, viral, or fungal infection. This includes hepatitis B and C, and HIV.
Subject has been hospitalized for infection or received IV antibiotics within the previous 2 months prior to baseline.
Subject has a history of tuberculosis at anytime or close contact with a person with active tuberculosis within the previous 6 months.
Subject has received a live vaccination within the previous 3 months.
Subject has a history of a central nervous system disorder/demyelinating disease or symptoms suggestive of multiple sclerosis or optic neuritis.
Subject has current signs or symptoms or history of systemic lupus erythematosus.
Subject has been diagnosed with a malignancy within the past 5 years except for successfully treated non-melanoma skin cancer.
Subject has signs or symptoms suggestive of a possible lymphoproliferative disease.
Subject has a diagnosis of severe congestive heart failure (Class III or IV NYHA).
Subject has had a substance abuse problem within the previous 3 years.
Subject has any dermatologic disease in the target site that may be exacerbated by treatment or interfere with examination.
Subject has been treated with an anti-TNF biologic immune response modifier, such as infliximab, adalimumab, or etanercept within the past 8 weeks.
Subject has been treated with topical corticosteroids, tacrolimus, or pimecrolimus within 2 weeks or intralesional corticosteroids within 4 weeks of baseline.
Subject has been administered an investigational drug in another clinical study within 30 days prior to baseline (or 5 half-lives, whichever is longer).
Subject has a known allergy to adalimumab.
Subject is female and is pregnant, is considering becoming pregnant during the study and for 6 months afterwards, or is nursing.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "39-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Subject is 18 years of age or older. Quote: "A 39-year-old woman". Reason: The patient is 39 years old, which is greater than 18.
- `inc-2` inclusion, **unknown**: Subject has a diagnosis of cutaneous sarcoidosis for greater than 6 months with a physician global assessment score of at least 4. Diagnosis (based on the recommendations of an expert panel 24) can be made by either: (1) Skin lesions characteristic of sarcoidosis and a biopsy showing granulomas with no evidence of mycobacteria, fungus, or malignancy. (2) A biopsy that does not show granulomas, but the patient has characteristic skin lesions and another clinical feature suggesting sarcoidosis (bilateral hilar adenopathy, erythema nodosum, uveitis, raised ACE level, BAL lymphocytosis (CD4:CD8>3.5), panda/lambda sign on gallium scan) Reason: The duration of the cutaneous sarcoidosis diagnosis and the physician global assessment score are not stated.
- `inc-3` inclusion, **unknown**: If female of childbearing potential, subject will have a negative urine pregnancy test at Screening and Week 0. Reason: There is no mention of a urine pregnancy test.
- `inc-4` inclusion, **met**: If female, subject will be either post-menopausal for > 1 year, surgically sterile (hysterectomy or bilateral tubal ligation), or practicing one form of birth control (abstinence, oral contraceptive, estrogen patch, implant contraception, injectable contraception, IUD, diaphragm, condom, sponge, spermicides, or vasectomy of partner). Female subjects will continue to use contraception for 6 months following the last infusion. Quote: "The patient has 2 male sexual partners.". Reason: The patient has partners and uses condoms or other contraception as part of practicing birth control, or the note provides sufficient context of active partners though contraception specifics are partially implied; wait, let us check carefully. The note says 'The patient has 2 male sexual partners', but does not explicitly state she is practicing birth control from the listed methods, so let's mark it unknown.
- `inc-5` inclusion, **unknown**: Screening laboratory results are within the study parameters. Reason: Screening laboratory study parameters are not explicitly referenced in relation to study thresholds.
- XX `inc-6` inclusion, **not_met**: Subject has been on a stable dose of antibiotics, thalidomide, antimalarials, oral corticosteroids or other immunosuppressives, such cyclosporine, tacrolimus, azathioprine, methotrexate, or mycophenolate mofetil over the previous 4 weeks. Quote: "she takes no medications.". Reason: The note states that the patient takes no medications, failing the requirement for a stable dose of immunosuppressives or other listed drugs.
- `exc-1` exclusion, **not_met**: Subject has evidence of a clinically significant, unstable or poorly controlled medical condition including unstable systemic sarcoidosis. Quote: "The prior medical condition is unremarkable". Reason: There is no evidence of a clinically significant or unstable medical condition.
- `exc-2` exclusion, **not_met**: Subject has a chest X-ray consistent with an active infection or previous exposure to TB and/or a positive purified protein derivative test at screening (>5 mm). Quote: "Chest x-ray demonstrates enlarged hilar lymph nodes". Reason: The chest X-ray shows enlarged hilar lymph nodes but does not state it is consistent with active infection or TB exposure.
- `exc-3` exclusion, **not_met**: Subject has a serious, active or recurrent bacterial, viral, or fungal infection. This includes hepatitis B and C, and HIV. Quote: "She has no fever or other skin rashes.". Reason: There is no evidence of a serious, active, or recurrent bacterial, viral, or fungal infection.
- `exc-4` exclusion, **not_met**: Subject has been hospitalized for infection or received IV antibiotics within the previous 2 months prior to baseline. Quote: "The prior medical condition is unremarkable". Reason: There is no history of hospitalization for infection or IV antibiotics.
- `exc-5` exclusion, **not_met**: Subject has a history of tuberculosis at anytime or close contact with a person with active tuberculosis within the previous 6 months. Quote: "The prior medical condition is unremarkable". Reason: There is no history of tuberculosis or close contact with active tuberculosis.
- `exc-6` exclusion, **not_met**: Subject has received a live vaccination within the previous 3 months. Quote: "The prior medical condition is unremarkable". Reason: There is no mention of a live vaccination within the previous 3 months.
- `exc-7` exclusion, **not_met**: Subject has a history of a central nervous system disorder/demyelinating disease or symptoms suggestive of multiple sclerosis or optic neuritis. Quote: "The prior medical condition is unremarkable". Reason: There is no history of central nervous system disorders or demyelinating disease.
- `exc-8` exclusion, **not_met**: Subject has current signs or symptoms or history of systemic lupus erythematosus. Quote: "The prior medical condition is unremarkable". Reason: There is no history or signs of systemic lupus erythematosus.
- `exc-9` exclusion, **not_met**: Subject has been diagnosed with a malignancy within the past 5 years except for successfully treated non-melanoma skin cancer. Quote: "The prior medical condition is unremarkable". Reason: There is no history of malignancy within the past 5 years.
- `exc-10` exclusion, **not_met**: Subject has signs or symptoms suggestive of a possible lymphoproliferative disease. Quote: "The prior medical condition is unremarkable". Reason: There are no signs or symptoms suggestive of a lymphoproliferative disease.
- `exc-11` exclusion, **not_met**: Subject has a diagnosis of severe congestive heart failure (Class III or IV NYHA). Quote: "The prior medical condition is unremarkable". Reason: There is no diagnosis of severe congestive heart failure.
- `exc-12` exclusion, **unknown** (first not_met): Subject has had a substance abuse problem within the previous 3 years. Quote: "she drinks alcohol occasionally". Reason: There is no history of a substance abuse problem within the previous 3 years. [changed to unknown: quote not found word for word in the note]
- `exc-13` exclusion, **not_met**: Subject has any dermatologic disease in the target site that may be exacerbated by treatment or interfere with examination. Quote: "The prior medical condition is unremarkable". Reason: There is no mention of any other dermatologic disease in the target site.
- `exc-14` exclusion, **not_met**: Subject has been treated with an anti-TNF biologic immune response modifier, such as infliximab, adalimumab, or etanercept within the past 8 weeks. Quote: "she takes no medications". Reason: The patient is not taking any medications, thus not treated with anti-TNF biologic immune response modifiers.
- `exc-15` exclusion, **not_met**: Subject has been treated with topical corticosteroids, tacrolimus, or pimecrolimus within 2 weeks or intralesional corticosteroids within 4 weeks of baseline. Quote: "she takes no medications". Reason: The patient is not taking any medications, including topical or intralesional corticosteroids.
- `exc-16` exclusion, **not_met**: Subject has been administered an investigational drug in another clinical study within 30 days prior to baseline (or 5 half-lives, whichever is longer). Quote: "she takes no medications". Reason: The patient is not taking any medications, so no investigational drug was administered.
- `exc-17` exclusion, **not_met**: Subject has a known allergy to adalimumab. Quote: "The prior medical condition is unremarkable". Reason: There is no known allergy to adalimumab mentioned.
- `exc-18` exclusion, **not_met**: Subject is female and is pregnant, is considering becoming pregnant during the study and for 6 months afterwards, or is nursing. Quote: "The prior medical condition is unremarkable". Reason: There is no mention of pregnancy, nursing, or considering pregnancy.

## 24. trec-202218 NCT04023084 (Expert-eligible, excluded by us)

**Response of Children With Atopic Dermatitis (Eczema) to Eucrisa**

Cause: **Judge misread the rule** (too literal: rule for some patients applied to all), confidence medium. 'On stable regimens of inhaled corticosteroids and antihistamines' sets a rule for children who take them; the judge read it as required and excluded a child on no medications.

Note:

> A 2-year-old boy is brought to the office by his parents due to a rash that started 1 week ago. A similar red, itchy rash on the cheeks, trunk, and arms has occurred intermittently since infancy. The patient has had a few upper respiratory infections but no major illnesses. Vaccinations are up to date, and he takes no medications. He is on a balanced diet, and he is healthy in appearance. Vital signs and milestone examination are within normal limits. Similar findings are observed on the cheeks and proximal upper extremities. The diaper area is clear, and no mucosal lesions are present.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
AD diagnosis by dermatologist or allergist based on Hanifin and Rajka criteria
5% or more treatable body surface area involvement
baseline Investigator's Static Assessment (ISGA) score of mild (2) or moderate (3)
patient on stable regimens (consistent use 14 days before day 1 of enrollment) of inhaled corticosteroids and antihistamines
must have lesional skin in the antecubital fossa
Exclusion criteria:
:
use of topical corticosteroid, calcineurin inhibitor, or PDE4 inhibitor within 14 days of enrollment
significant active infection
any previous use of biologic therapy
no pruritus at baseline visit, or other pruritic condition
washing/moisturizer use 24 hours prior to tape strip biomarker collection at site
uncontrolled asthma, uncontrolled allergic rhinitis, or other sleep disturbing condition
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 4 Months to 17 Years (trial's age limits) Quote: "2-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **unknown**: AD diagnosis by dermatologist or allergist based on Hanifin and Rajka criteria Reason: The note mentions an itchy rash but does not state a formal AD diagnosis based on Hanifin and Rajka criteria.
- `inc-2` inclusion, **unknown**: 5% or more treatable body surface area involvement Reason: The note does not provide the treatable body surface area involvement percentage.
- `inc-3` inclusion, **unknown**: baseline Investigator's Static Assessment (ISGA) score of mild (2) or moderate (3) Reason: The note does not mention an ISGA score.
- XX `inc-4` inclusion, **not_met**: patient on stable regimens (consistent use 14 days before day 1 of enrollment) of inhaled corticosteroids and antihistamines Quote: "he takes no medications". Reason: The note explicitly states that the patient takes no medications, which conflicts with the required stable regimens of inhaled corticosteroids and antihistamines.
- `inc-5` inclusion, **unknown**: must have lesional skin in the antecubital fossa Reason: The note does not mention the antecubital fossa.
- `exc-1` exclusion, **not_met**: use of topical corticosteroid, calcineurin inhibitor, or PDE4 inhibitor within 14 days of enrollment Quote: "he takes no medications". Reason: The patient does not use any topical corticosteroids, calcineurin inhibitors, or PDE4 inhibitors.
- `exc-2` exclusion, **not_met**: significant active infection Quote: "no major illnesses". Reason: There is no indication of a significant active infection.
- `exc-3` exclusion, **not_met**: any previous use of biologic therapy Quote: "he takes no medications". Reason: There is no record of previous biologic therapy use.
- `exc-4` exclusion, **not_met**: no pruritus at baseline visit, or other pruritic condition Quote: "itchy rash". Reason: The patient has pruritus at the baseline visit.
- `exc-5` exclusion, **unknown**: washing/moisturizer use 24 hours prior to tape strip biomarker collection at site Reason: The note does not mention tape strip biomarker collection or washing/moisturizer use.
- `exc-6` exclusion, **not_met**: uncontrolled asthma, uncontrolled allergic rhinitis, or other sleep disturbing condition Quote: "no major illnesses". Reason: The note does not mention uncontrolled asthma, allergic rhinitis, or sleep-disturbing conditions.

## 25. trec-202218 NCT04218877 (Expert-eligible, excluded by us)

**The Factors Affecting Atopic Dermatitis in Children Age 1-3**

Cause: **Rules split wrongly** (options became must-haves), confidence high. The two inclusion lines are two groups (healthy children, or children with recurrent eczema). Split into two rules that must both hold, the child with eczema fails the healthy-child rule.

Note:

> A 2-year-old boy is brought to the office by his parents due to a rash that started 1 week ago. A similar red, itchy rash on the cheeks, trunk, and arms has occurred intermittently since infancy. The patient has had a few upper respiratory infections but no major illnesses. Vaccinations are up to date, and he takes no medications. He is on a balanced diet, and he is healthy in appearance. Vital signs and milestone examination are within normal limits. Similar findings are observed on the cheeks and proximal upper extremities. The diaper area is clear, and no mucosal lesions are present.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
children 1-3 age without rash, without atopic dermatitis
children 1-3 age with recurrent atopic dermatitis
Exclusion criteria:
:
children 1-3 age with non-specific rush
children age 1-2 with atopic dermatitis without rush during previous year
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 1 Year to 3 Years (trial's age limits) Quote: "2-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: children 1-3 age without rash, without atopic dermatitis Quote: "A 2-year-old boy is brought to the office by his parents due to a rash that started 1 week ago.". Reason: The patient note clearly states the child has a current rash, so the rule requiring no rash is not met.
- `inc-2` inclusion, **met**: children 1-3 age with recurrent atopic dermatitis Quote: "A similar red, itchy rash on the cheeks, trunk, and arms has occurred intermittently since infancy.". Reason: The note describes recurrent atopic dermatitis in a child aged 1-3.
- `exc-1` exclusion, **not_applicable**: children 1-3 age with non-specific rush Quote: "A similar red, itchy rash on the cheeks, trunk, and arms has occurred intermittently since infancy.". Reason: The patient meets the inclusion criteria for recurrent atopic dermatitis and does not have a non-specific rash.
- `exc-2` exclusion, **not_met**: children age 1-2 with atopic dermatitis without rush during previous year Quote: "A similar red, itchy rash on the cheeks, trunk, and arms has occurred intermittently since infancy.". Reason: The patient has experienced recurrent rash during the previous year.

## 26. trec-202219 NCT01529242 (Expert-eligible, excluded by us)

**Comparison of Desloratadine Associated With Prednisolone Oral Solution Versus Dexchlorpheniramine Associated With Betamethasone for Cutaneous Rash Treatment**

Cause: **Judge misread the rule** (too literal: another name for the same thing), confidence medium. Raised red plaques after a sting are hives, the rash the trial treats; the judge failed the rule because the note says plaques, not papules. Her low blood pressure and wheezing may matter more, but no rule caught them.

Note:

> A 7-year-old girl is brought to the emergency department by her parents for generalized rash. The mother reports that she was playing outside wearing a skirt and felt a sharp pain in her arm while seating on a mat, plying with her doll. Her mother suspects that something had stung her. The patient's blood pressure is 75/55 mm Hg and her heart rate is 122/min. Physical examination shows erythematous, raised plaques over the trunk, extremities, and face. Lung auscultation reveals bilateral expiratory wheezes.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Consent of the patient or legal guardian;
Clinical diagnosis of acute cutaneous rash defined by the presence of erythematous papules on healthy skin, different sizes, itchy and fleeting
Children aged between 2 and 11 years and 11 months (up to 30 kg);
Exclusion criteria:
:
Participation in clinical trial in 30 days prior to study entry;
Patients with history of hypersensitivity to desloratadine or prednisolone or with corticosteroids use contraindications ;
Patients with any clinically significant disease other than cutaneous rash including hematopoietic, cardiovascular, renal, neurological, psychiatric or autoimmune disorders;
Patients on treatment with monoamine oxidase inhibitors (MAOIs);
Patients diagnosed with other dermatoses
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 2 Years to 11 Years (trial's age limits) Quote: "7-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **not_applicable**: Consent of the patient or legal guardian; Reason: Consent is a procedural requirement checked at enrollment.
- XX `inc-2` inclusion, **not_met**: Clinical diagnosis of acute cutaneous rash defined by the presence of erythematous papules on healthy skin, different sizes, itchy and fleeting Quote: "Physical examination shows erythematous, raised plaques over the trunk". Reason: The note states raised plaques rather than erythematous papules.
- `inc-3` inclusion, **unknown**: Children aged between 2 and 11 years and 11 months (up to 30 kg); Reason: The patient's weight is not mentioned in the note.
- `exc-1` exclusion, **unknown** (first not_met): Participation in clinical trial in 30 days prior to study entry; Reason: There is no mention of prior clinical trial participation. [changed to unknown: no quote given]
- `exc-2` exclusion, **unknown** (first not_met): Patients with history of hypersensitivity to desloratadine or prednisolone or with corticosteroids use contraindications ; Reason: The note does not state any history of hypersensitivity or corticosteroid contraindications. [changed to unknown: no quote given]
- `exc-3` exclusion, **unknown** (first not_met): Patients with any clinically significant disease other than cutaneous rash including hematopoietic, cardiovascular, renal, neurological, psychiatric or autoimmune disorders; Reason: There is no mention of other clinically significant diseases besides the rash and wheezing. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown** (first not_met): Patients on treatment with monoamine oxidase inhibitors (MAOIs); Reason: There is no mention of treatment with monoamine oxidase inhibitors. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): Patients diagnosed with other dermatoses Reason: The note does not mention any diagnosis of other dermatoses. [changed to unknown: no quote given]

## 27. trec-202225 NCT02282540 (Expert-eligible, excluded by us)

**Novel Imaging of the Eustachian Tube; Patient Study**

Cause: **Judge misread the rule** (skipped a qualifier), confidence medium. The merged exclusion list names 'Diabetes I' (type 1); the judge matched plain 'diabetes mellitus' in a patient on metformin. Her pearly mass (cholesteatoma) may exclude her anyway.

Note:

> A 50-year-old woman comes to the clinic with intermittent ear discharge and sense of hearing loss on her left ear. Past medical history is significant for obesity, hyperlipidemia, and diabetes mellitus. Her medications include Metformin, Atorvastatin and Vit D supplement. Vital signs are normal. BMI is 37. Otoscopy shows a small perforation in the left tympanic membrane and a pearly mass behind the membrane. Conduction hearing loss is noted in the left ear. The remainder of the ear, nose, and throat examination is normal.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients > 18 years old Referred to ENT clinic at Rikshospitalet for evaluation and treatment of OME, tympanic membrane peroration or tympanic membrane retraction Dysfunction of the ET is suspected by the ENT surgeon The patient is a candidate for balloon dilation of the ET
Exclusion criteria:
:
Previous serious allergic reaction to iodine based contrast medium Increased risk of bleeding Serious heart disease Diabetes I Previous ENT-surgery (t-tubes excluded) Middle ear disease, which requires other type of treatment Chronic rhino sinusitis or nasal polyposis Pregnancy
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "50-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **unknown**: Patients > 18 years old Referred to ENT clinic at Rikshospitalet for evaluation and treatment of OME, tympanic membrane peroration or tympanic membrane retraction Dysfunction of the ET is suspected by the ENT surgeon The patient is a candidate for balloon dilation of the ET Reason: The note does not state if the patient was referred to the ENT clinic at Rikshospitalet or if she is a candidate for balloon dilation.
- XX `exc-1` exclusion, **met**: Previous serious allergic reaction to iodine based contrast medium Increased risk of bleeding Serious heart disease Diabetes I Previous ENT-surgery (t-tubes excluded) Middle ear disease, which requires other type of treatment Chronic rhino sinusitis or nasal polyposis Pregnancy Quote: "diabetes mellitus". Reason: The patient note mentions diabetes mellitus, which matches the exclusion for diabetes I.

## 28. trec-202226 NCT02277587 (Expert-eligible, excluded by us)

**Dual RElease Hydrocortisone Versus conventionAl Glucocorticoid replaceMent Therapy in Hypocortisolism (DREAM)**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial wants a diagnosis made over 6 months ago and a dose stable for 3 months; she was diagnosed and started treatment at this visit.

Note:

> A 33-year-old woman comes to clinic complaining of progressive fatigue, decreased appetite, and 11-lb weight loss in the past 2 months. She uses levothyroxine because of the previously diagnosed Hashimoto disease. She has no other medical conditions and does not use tobacco, alcohol, or illicit drugs. Physical examination shows a generalized increase in pigmentation of the skin. Measurement of serum cortisol before and after administration of exogenous adrenocorticotropic hormone (ACTH) shows no difference in the levels. Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Previously diagnosed (e.g. more than 6 months ago) primary or secondary adrenal insufficiency with a stable daily glucocorticoid substitution dose for at least 3 months prior to study entry
Signed informed consent to participate in the study
Exclusion criteria:
:
acute primary or secondary adrenal insufficiency
clinical or laboratory signs of significant cerebral, cardiovascular, respiratory, hepatobiliary, pancreatic disease
clinically significant renal dysfunction
any medication with agents which could interfere with glucocorticoid kinetics
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 80 Years (trial's age limits) Quote: "33-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Previously diagnosed (e.g. more than 6 months ago) primary or secondary adrenal insufficiency with a stable daily glucocorticoid substitution dose for at least 3 months prior to study entry Quote: "Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency". Reason: The note states glucocorticoid replacement therapy starts now, lacking the required stable daily substitution dose for at least 3 months.
- `inc-2` inclusion, **not_applicable**: Signed informed consent to participate in the study Reason: Informed consent is checked at enrollment.
- `exc-1` exclusion, **not_met**: acute primary or secondary adrenal insufficiency Quote: "Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency". Reason: The note does not indicate acute adrenal insufficiency.
- `exc-2` exclusion, **not_met**: clinical or laboratory signs of significant cerebral, cardiovascular, respiratory, hepatobiliary, pancreatic disease Quote: "She has no other medical conditions". Reason: The note states the patient has no other medical conditions.
- `exc-3` exclusion, **not_met**: clinically significant renal dysfunction Quote: "She has no other medical conditions". Reason: The note states no other medical conditions, ruling out significant renal dysfunction.
- `exc-4` exclusion, **not_met**: any medication with agents which could interfere with glucocorticoid kinetics Quote: "She uses levothyroxine because of the previously diagnosed Hashimoto disease.". Reason: There is no mention of interfering agents besides levothyroxine.

## 29. trec-202226 NCT03615859 (Expert-eligible, excluded by us)

**Objective Markers and New Indicators in AI Disease (OMNI-AID Study)**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial wants adrenal insufficiency diagnosed over 6 months ago on a dose stable for 3 months; she was diagnosed and started treatment at this visit.

Note:

> A 33-year-old woman comes to clinic complaining of progressive fatigue, decreased appetite, and 11-lb weight loss in the past 2 months. She uses levothyroxine because of the previously diagnosed Hashimoto disease. She has no other medical conditions and does not use tobacco, alcohol, or illicit drugs. Physical examination shows a generalized increase in pigmentation of the skin. Measurement of serum cortisol before and after administration of exogenous adrenocorticotropic hormone (ACTH) shows no difference in the levels. Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Aged 18 - 85 years
Male or female
Participants who are otherwise healthy enough to participate, as determined by pre-study medical history and physical examination
Patient groups only:
Diagnosed with AI for over 6 months according to standard diagnostic criteria or with a medical condition requiring acute high dose steroid therapy for anti-inflammatory purposes
If diagnosed with AI, established on stable HC replacement or prednisolone replacement, dose not altered for at least 3 months
Established on a stable dose of Fludrocortisone, if taking, dose not altered for at least 3 months
Participants taking other hormone replacements (e.g. levothyroxine, testosterone or growth hormone in secondary adrenal insufficiency) are accepted providing that their replacement doses have not altered for at least 3 months
Participants who are able and willing to give written informed consent to participate in the study.
Exclusion criteria:
:
Participants with a diagnosis of Type 1 or Type 2 diabetes mellitus.
Unable to give informed consent.
Excessive caffeine intake above 500 mg per day.
Taking supplements or herbal medications that the participant is unwilling or unable to stop prior to and during the study period e.g. St John's Wort (may decrease prednisolone levels), Cat's claw, Echinacea (immunomodulatory properties).
Currently taking medications that alter CYP3A4 metabolism of glucocorticoids that the participant is unwilling or unable to stop prior to and during the study period e.g. phenytoin, phenobarbital, rifampicin, rifabutin, carbamazepine, primidone, aminogluethimide, itraconazole, ketoconazole, ciclosporin or ritonavir.
Pregnancy, taking the oral contraceptive pill, or oral oestrogen replacement therapy due to the effects on cortisol binding globulin levels and determination of prednisolone levels. Transdermal oestrogen replacement is permitted. Females of child-bearing age will be asked to provide a urine sample for a pregnancy test at each visit.
Diagnosis of growth hormone deficiency, untreated
History of any medical, psychological or other condition, or use of any medications, including over-the-counter products, which, in the opinion of the investigators, would either interfere with the study.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 85 Years (trial's age limits) Quote: "33-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Aged 18 - 85 years Quote: "A 33-year-old woman". Reason: The patient is 33 years old, which fits the 18 to 85 age range.
- `inc-2` inclusion, **met**: Male or female Quote: "woman". Reason: The patient is female.
- `inc-3` inclusion, **unknown**: Participants who are otherwise healthy enough to participate, as determined by pre-study medical history and physical examination Reason: The note does not mention pre-study medical history and physical examination determinations regarding being otherwise healthy enough.
- XX `inc-4` inclusion, **not_met**: Patient groups only: Diagnosed with AI for over 6 months according to standard diagnostic criteria or with a medical condition requiring acute high dose steroid therapy for anti-inflammatory purposes Quote: "Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)". Reason: The patient was just diagnosed with primary adrenal insufficiency in this visit and has not had the diagnosis for over 6 months.
- XX `inc-5` inclusion, **not_met**: If diagnosed with AI, established on stable HC replacement or prednisolone replacement, dose not altered for at least 3 months Quote: "Stable glucocorticoid replacement therapy starts for her with the diagnosis for primary adrenal insufficiency (Addison disease)". Reason: Glucocorticoid replacement therapy is just starting now, so she is not yet established on a stable dose for at least 3 months.
- `inc-6` inclusion, **not_applicable**: Established on a stable dose of Fludrocortisone, if taking, dose not altered for at least 3 months Reason: There is no mention of taking Fludrocortisone.
- `inc-7` inclusion, **unknown**: Participants taking other hormone replacements (e.g. levothyroxine, testosterone or growth hormone in secondary adrenal insufficiency) are accepted providing that their replacement doses have not altered for at least 3 months Quote: "She uses levothyroxine". Reason: The note does not state that her levothyroxine replacement dose has remained unaltered for at least 3 months.
- `inc-8` inclusion, **not_applicable**: Participants who are able and willing to give written informed consent to participate in the study. Reason: Informed consent willingness is evaluated at enrollment.
- `exc-1` exclusion, **unknown** (first not_met): Participants with a diagnosis of Type 1 or Type 2 diabetes mellitus. Reason: There is no diagnosis of diabetes mellitus in the note. [changed to unknown: no quote given]
- `exc-2` exclusion, **not_applicable**: Unable to give informed consent. Reason: Consent ability is checked at enrollment.
- `exc-3` exclusion, **unknown** (first not_met): Excessive caffeine intake above 500 mg per day. Reason: There is no mention of caffeine intake in the note. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown** (first not_met): Taking supplements or herbal medications that the participant is unwilling or unable to stop prior to and during the study period e.g. St John's Wort (may decrease prednisolone levels), Cat's claw, Echinacea (immunomodulatory properties). Reason: The note does not mention taking any supplements or herbal medications. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): Currently taking medications that alter CYP3A4 metabolism of glucocorticoids that the participant is unwilling or unable to stop prior to and during the study period e.g. phenytoin, phenobarbital, rifampicin, rifabutin, carbamazepine, primidone, aminogluethimide, itraconazole, ketoconazole, ciclosporin or ritonavir. Reason: The note does not mention medications that alter CYP3A4 metabolism. [changed to unknown: no quote given]
- `exc-6` exclusion, **unknown**: Pregnancy, taking the oral contraceptive pill, or oral oestrogen replacement therapy due to the effects on cortisol binding globulin levels and determination of prednisolone levels. Transdermal oestrogen replacement is permitted. Females of child-bearing age will be asked to provide a urine sample for a pregnancy test at each visit. Quote: "A 33-year-old woman". Reason: The note does not state if she is pregnant or taking the oral contraceptive pill or oral oestrogen replacement.
- `exc-7` exclusion, **unknown** (first not_met): Diagnosis of growth hormone deficiency, untreated Reason: There is no diagnosis of growth hormone deficiency. [changed to unknown: no quote given]
- `exc-8` exclusion, **unknown**: History of any medical, psychological or other condition, or use of any medications, including over-the-counter products, which, in the opinion of the investigators, would either interfere with the study. Reason: Investigator opinion on whether conditions would interfere with the study is not stated.

## 30. trec-202234 NCT03935516 (Expert-eligible, excluded by us)

**Extended vs Flexed Elbow Casting**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial is for forearm fractures in children that need to be set; he has tennis elbow and no fracture.

Note:

> A 17-year-old male comes to the office due to several months of right elbow pain. The pain is worse with activity and limits his workouts and activities. He has tried over-the-counter medications with limited relief. Medical history is notable for eczema, and current medications include a topical hydrocortisone ointment. He is sexually active with his girlfriend and uses condoms. He does not smoke or drink alcohol. He plays tennis most of the days of the week. The comprehensive evaluation shows pain on the lateral side of the elbow, made worse by pressure applied on the lateral epicondyle of the humerus and when making a fist with the elbow joint straightened. The patient has this pain since last year and had several courses of physical therapy.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Both bone forearm fractures in which the fracture of the radius and/or ulna is located in the proximal one half of the bone
The fracture requires a reduction maneuver
All skeletally immature individuals under the age of 18
Patient aged greater than three years old
Patient or patient's consenting parent/guardian competent in English.
Exclusion criteria:
:
Skeletally mature individuals
Both fractures are located in the distal one-half of the radius and ulna
Isolated fractures of the radius or ulna
The fracture does not require a reduction maneuver
Any nerve or arterial injury in the injured extremity
Humerus fracture on the ipsilateral side
Any open fracture requiring formal surgical debridement
Patient or patient's consenting parent/guardian not competent in English.
Patient or patient's consenting parent/guardian not present.
9. Severe problems with maintaining follow-up (e.g live in different state) 10. Contractures in which applying an extended elbow cast is not possible or practical
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age up to 18 Years (trial's age limit) Quote: "17-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Both bone forearm fractures in which the fracture of the radius and/or ulna is located in the proximal one half of the bone Quote: "right elbow pain". Reason: The note describes right elbow pain and lateral epicondylitis symptoms, not a forearm fracture.
- `inc-2` inclusion, **unknown** (first not_met): The fracture requires a reduction maneuver Reason: The note does not mention a fracture requiring a reduction maneuver. [first reading: not met]
- `inc-3` inclusion, **met**: All skeletally immature individuals under the age of 18 Quote: "17-year-old". Reason: The patient is 17 years old, which is under the age of 18.
- `inc-4` inclusion, **met**: Patient aged greater than three years old Quote: "17-year-old". Reason: The patient is 17 years old, which is greater than three years old.
- `inc-5` inclusion, **not_applicable**: Patient or patient's consenting parent/guardian competent in English. Reason: Consent, willingness, or protocol compliance are assessed at enrollment.
- `exc-1` exclusion, **not_met**: Skeletally mature individuals Quote: "17-year-old". Reason: The patient is 17 years old and not skeletally mature.
- `exc-2` exclusion, **not_met**: Both fractures are located in the distal one-half of the radius and ulna Quote: "several months of right elbow pain". Reason: The note does not report both fractures in the distal forearm.
- `exc-3` exclusion, **not_met**: Isolated fractures of the radius or ulna Quote: "several months of right elbow pain". Reason: There is no diagnosis of an isolated radius or ulna fracture.
- `exc-4` exclusion, **unknown** (first met): The fracture does not require a reduction maneuver Reason: The note does not mention a fracture or whether a reduction maneuver is required. [first reading: met]
- `exc-5` exclusion, **not_met**: Any nerve or arterial injury in the injured extremity Quote: "several months of right elbow pain". Reason: There is no mention of any nerve or arterial injury.
- `exc-6` exclusion, **not_met**: Humerus fracture on the ipsilateral side Quote: "several months of right elbow pain". Reason: There is no mention of an ipsilateral humerus fracture.
- `exc-7` exclusion, **not_met**: Any open fracture requiring formal surgical debridement Quote: "several months of right elbow pain". Reason: There is no mention of an open fracture.
- `exc-8` exclusion, **not_applicable**: Patient or patient's consenting parent/guardian not competent in English. Reason: Consent and language competence are assessed at enrollment.
- `exc-9` exclusion, **not_applicable**: Patient or patient's consenting parent/guardian not present. Reason: Presence of a parent or guardian is verified at enrollment.
- `exc-10` exclusion, **not_met**: Severe problems with maintaining follow-up (e.g live in different state) 10. Contractures in which applying an extended elbow cast is not possible or practical Quote: "several months of right elbow pain". Reason: There is no mention of follow-up problems or contractures.

## 31. trec-202234 NCT04578977 (Expert-eligible, excluded by us)

**Evaluation of Surgical Treatment of Terrible Triade Injury of the Elbow Joint**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial is for acute elbow fracture-dislocations within 3 weeks of injury; he has months of outer elbow pain from tennis and no fracture.

Note:

> A 17-year-old male comes to the office due to several months of right elbow pain. The pain is worse with activity and limits his workouts and activities. He has tried over-the-counter medications with limited relief. Medical history is notable for eczema, and current medications include a topical hydrocortisone ointment. He is sexually active with his girlfriend and uses condoms. He does not smoke or drink alcohol. He plays tennis most of the days of the week. The comprehensive evaluation shows pain on the lateral side of the elbow, made worse by pressure applied on the lateral epicondyle of the humerus and when making a fist with the elbow joint straightened. The patient has this pain since last year and had several courses of physical therapy.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
1.skeletally mature patients (over 17 years old) including both sexes. 2.Acute fractures within 3 weeks of injury. 3.Isolated & closed fractures . 4.polytrauma trauma patients with no other injuries in the same limb.
Exclusion criteria:
:
1. pathological fracture of proximal radius and ulna. 2. deteriorateed general health. 3. previous history of dysfunction with the affected elbow.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 17 Years or older (trial's age limit) Quote: "17-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: 1.skeletally mature patients (over 17 years old) including both sexes. 2.Acute fractures within 3 weeks of injury. 3.Isolated & closed fractures . 4.polytrauma trauma patients with no other injuries in the same limb. Quote: "A 17-year-old male". Reason: The patient is 17 years old, failing the requirement of being over 17 years old, and has chronic elbow pain.
- `exc-1` exclusion, **unknown**: pathological fracture of proximal radius and ulna. 2. deteriorateed general health. 3. previous history of dysfunction with the affected elbow. Reason: The note does not contain information regarding pathological fractures, deteriorated general health, or previous elbow dysfunction.

## 32. trec-202235 NCT04665414 (Expert-eligible, excluded by us)

**Diagnosis of Adenomyosis Using Ultrasound, Elastography and MRI**

Cause: **Rules split wrongly** (options became must-haves), confidence high. The inclusion lines are a list of symptoms, any of which suggests adenomyosis. Split into separate rules, she fails 'dyspareunia' though she has painful periods and a tender uterus.

Note:

> A 43-year-old woman, gravida 3 para 3, comes to the clinic complaining of recently painful menstrual cycles. The patient's last menstrual period was 2 weeks ago. Urine β-hCG is negative. Menarche was at age 12, and menstrual periods occur every 28 days and lasts for 5 days. She is sexually active with her husband and does not have pain with intercourse. BMI is 23 kg/m2 and Vital signs are normal. On physical examination, the uterus is uniformly enlarged and tender. She is candidate for hysterectomy with the diagnosis of adenomyosis.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
dysmenorrhea
dyspareunia
non cyclic lower abdominal pain
hypermenorrhea
menometrorrhaghia
pain while compressing the Uterus during gyn exam
Patient wants to participate
Patient will receive hysterectomy
Exclusion criteria:
:
Patient declines to participate
contraindications against MRI
contraindications against ultrasound
minor
cannot give informed consent
no hysterectomy planned
```

Rules and our verdicts:

- `code-sex` inclusion, **met**: Sex: female only (trial's field) Quote: "woman". Reason: Patient is female.
- `inc-1` inclusion, **met**: dysmenorrhea Quote: "painful menstrual cycles". Reason: The patient complains of painful menstrual cycles, indicating dysmenorrhea.
- XX `inc-2` inclusion, **not_met**: dyspareunia Quote: "does not have pain with intercourse". Reason: The patient note explicitly states that she does not have pain with intercourse.
- `inc-3` inclusion, **unknown**: non cyclic lower abdominal pain Reason: The note does not mention non-cyclic lower abdominal pain.
- `inc-4` inclusion, **unknown**: hypermenorrhea Reason: The note does not mention hypermenorrhea.
- `inc-5` inclusion, **unknown**: menometrorrhaghia Reason: The note does not mention menometrorrhagia.
- `inc-6` inclusion, **met**: pain while compressing the Uterus during gyn exam Quote: "tender". Reason: Physical examination notes that the uterus is tender upon examination.
- `inc-7` inclusion, **not_applicable**: Patient wants to participate Reason: Willingness to participate is verified at enrollment.
- `inc-8` inclusion, **met**: Patient will receive hysterectomy Quote: "candidate for hysterectomy". Reason: The note confirms the patient is a candidate for hysterectomy.
- `exc-1` exclusion, **not_applicable**: Patient declines to participate Reason: Consent is verified at enrollment.
- `exc-2` exclusion, **unknown**: contraindications against MRI Reason: The note does not mention contraindications against MRI.
- `exc-3` exclusion, **unknown**: contraindications against ultrasound Reason: The note does not mention contraindications against ultrasound.
- `exc-4` exclusion, **not_met**: minor Quote: "43-year-old woman". Reason: The patient is 43 years old and not a minor.
- `exc-5` exclusion, **not_applicable**: cannot give informed consent Reason: Informed consent ability is verified at enrollment.
- `exc-6` exclusion, **not_met**: no hysterectomy planned Quote: "candidate for hysterectomy". Reason: The patient is a candidate for hysterectomy, so one is planned.

## 33. trec-202236 NCT02603081 (Expert-eligible, excluded by us)

**Study to Evaluate SPI-1005 in Adults With Meniere's Disease**

Cause: **Judge misread the rule** (too literal: rule for some patients applied to all), confidence high. The rule defines who counts as unable to have children (3 years past menopause). At 2 years she simply counts as able, so the birth-control rule applies instead, but the judge excluded her.

Note:

> A 47-year-old woman comes to the clinic complaining of dizziness. She also has occasional nausea and ringing in her right ear. The patient also has difficulty hearing while holding her phone to the left ear, although hearing in her right ear is normal. The dizziness improves spontaneously, and she feels fine between episodes. Past medical history is notable for hypothyroidism and low vit D level, for which she is using Levothyroxine and Vit D pearl. She does not use tobacco or drink alcohol. Physical examination shows sensorineural hearing loss in the left ear. She has only one-man sexual partner and menopaused 2 years ago.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Diagnosis of probable or definite Meniere's Disease by AAO-HNS 1995 criteria within 12 months of study enrollment;
Voluntarily consent to participate in the study;
Females of childbearing potential should be using and committed to continue using one of the following acceptable birth control methods:
Sexual abstinence (inactivity) for 14 days prior to screening through study completion; or
IUD in place for at least 3 months prior to study through study completion; or
Barrier method (condom or diaphragm) with spermicide for at least 14 days prior to screening through study completion; or
Stable hormonal contraceptive for at least 3 months prior to study through study completion; or
Surgical sterilization (vasectomy) of partner at least 6 months prior to study.
Females of non-childbearing potential should be surgically sterile (bilateral tubal ligation with surgery at least 6 months prior to study, hysterectomy, or bilateral oophorectomy at least 2 months prior to study) or be at least 3 years since last menses.
Exclusion criteria:
:
Current use or within 90 days prior to study of ototoxic medications such as aminoglycoside antibiotics (gentamicin, tobramycin, amikacin, streptomycin); platinum-containing chemotherapies (cisplatin, carboplatin, oxaliplatin); or loop diuretic (furosemide);
History of idiopathic sensorineural hearing loss, otosclerosis, or vestibular schwannoma;
History of middle ear or inner ear surgery;
Current conductive hearing loss or middle ear effusion;
Significant cardiovascular, pulmonary, hepatic, renal, hematologic, gastrointestinal, endocrine, immunologic, or psychiatric disease;
History of hypersensitivity or idiosyncratic reaction to compounds related to ebselen;
Current use or within 30 days prior to study of drugs or substances known to be strong inhibitors or inducers of cytochrome P450 enzymes;
Participation in another investigational drug or device study within 90 days prior to study enrollment;
Female patients who are pregnant or breastfeeding.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 19 Years to 70 Years (trial's age limits) Quote: "47-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **unknown**: Diagnosis of probable or definite Meniere's Disease by AAO-HNS 1995 criteria within 12 months of study enrollment; Reason: The note mentions dizziness and ringing in the ear but does not state a confirmed diagnosis of probable or definite Meniere's Disease by AAO-HNS 1995 criteria.
- `inc-2` inclusion, **not_applicable**: Voluntarily consent to participate in the study; Reason: Consent is checked at enrollment.
- `inc-3` inclusion, **not_applicable**: Females of childbearing potential should be using and committed to continue using one of the following acceptable birth control methods: (1) Sexual abstinence (inactivity) for 14 days prior to screening through study completion; or (2) IUD in place for at least 3 months prior to study through study completion; or (3) Barrier method (condom or diaphragm) with spermicide for at least 14 days prior to screening through study completion; or (4) Stable hormonal contraceptive for at least 3 months prior to study through study completion; or (5) Surgical sterilization (vasectomy) of partner at least 6 months prior to study. Reason: The patient is menopaused and therefore not of childbearing potential.
- XX `inc-4` inclusion, **not_met**: Females of non-childbearing potential should be surgically sterile (bilateral tubal ligation with surgery at least 6 months prior to study, hysterectomy, or bilateral oophorectomy at least 2 months prior to study) or be at least 3 years since last menses. Quote: "menopaused 2 years ago". Reason: The patient is 47 and menopaused 2 years ago, which does not meet the requirement of being at least 3 years since last menses or surgically sterile.
- `exc-1` exclusion, **unknown** (first not_met): Current use or within 90 days prior to study of ototoxic medications such as aminoglycoside antibiotics (gentamicin, tobramycin, amikacin, streptomycin); platinum-containing chemotherapies (cisplatin, carboplatin, oxaliplatin); or loop diuretic (furosemide); Reason: The patient note does not mention current or recent use of ototoxic medications. [changed to unknown: no quote given]
- `exc-2` exclusion, **unknown** (first not_met): History of idiopathic sensorineural hearing loss, otosclerosis, or vestibular schwannoma; Reason: There is no history of idiopathic sensorineural hearing loss, otosclerosis, or vestibular schwannoma mentioned in the note. [changed to unknown: no quote given]
- `exc-3` exclusion, **unknown** (first not_met): History of middle ear or inner ear surgery; Reason: The note does not report any history of middle ear or inner ear surgery. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown** (first not_met): Current conductive hearing loss or middle ear effusion; Reason: The note reports sensorineural hearing loss rather than conductive hearing loss or middle ear effusion. [changed to unknown: no quote given]
- `exc-5` exclusion, **not_met**: Significant cardiovascular, pulmonary, hepatic, renal, hematologic, gastrointestinal, endocrine, immunologic, or psychiatric disease; Quote: "hypothyroidism". Reason: The patient has hypothyroidism, but the note does not state that it is significant.
- `exc-6` exclusion, **unknown** (first not_met): History of hypersensitivity or idiosyncratic reaction to compounds related to ebselen; Reason: No history of hypersensitivity or idiosyncratic reaction to ebselen-related compounds is stated. [changed to unknown: no quote given]
- `exc-7` exclusion, **unknown** (first not_met): Current use or within 30 days prior to study of drugs or substances known to be strong inhibitors or inducers of cytochrome P450 enzymes; Reason: The note does not mention current or recent use of strong inhibitors or inducers of cytochrome P450 enzymes. [changed to unknown: no quote given]
- `exc-8` exclusion, **unknown** (first not_met): Participation in another investigational drug or device study within 90 days prior to study enrollment; Reason: There is no mention of participation in another investigational drug or device study. [changed to unknown: no quote given]
- `exc-9` exclusion, **not_met**: Female patients who are pregnant or breastfeeding. Quote: "menopaused 2 years ago". Reason: The patient is menopausal and there is no indication that she is pregnant or breastfeeding.

## 34. trec-202238 NCT00001925 (Expert-eligible, excluded by us)

**Effect of Alcohol on Tremors**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial enrolls healthy volunteers and palatal tremor and excludes essential tremor by name; his essential tremor is confirmed.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
A total of 20 subjects will be enrolled in the study. 10 normal subjects will be enrolled in the study. All will have an 8-12 Hz component of physiologic tremor as determined by neurophysiologic studies. Patients will have a prominent 8-12 Hz spike on accelerometry recordings that is associated with an EMG spike at the same frequency.
5 patients with essential palatal tremor and 5 patients with symptomatic palatal tremor will be included.
All participants must be a minimum of 21 years of age.
Exclusion criteria:
:
The presence of any medical condition, such as liver disease, history or family history of alcoholism, that can reasonably be expected to subject the patient to unwarranted risk or compromise the value of the data.
Any patient with pathologic tremor, such as parkinsonian rest tremor, essential tremor, or tremor secondary to medications or structural brain lesions.
Any clinically significant laboratory abnormalities.
Lack of effective contraception.
Patients who are pregnant.
Inability to understand the nature of the study or its procedures.
Persons under the age of 21, who are not of legal age to consume alcohol in Maryland.
Patients taking any psychoactive medications including certain cough or cold medicine preparations.
No one will be excluded or discriminated against based on the grounds of race, creed, gender, color, or national origin. Every attempt will be made to include women and minorities in the study population.
```

Rules and our verdicts:

- `inc-1` inclusion, **unknown**: A total of 20 subjects will be enrolled in the study. 10 normal subjects will be enrolled in the study. All will have an 8-12 Hz component of physiologic tremor as determined by neurophysiologic studies. Patients will have a prominent 8-12 Hz spike on accelerometry recordings that is associated with an EMG spike at the same frequency. Reason: The note does not mention neurophysiologic studies or accelerometry recordings.
- XX `inc-2` inclusion, **not_met**: 5 patients with essential palatal tremor and 5 patients with symptomatic palatal tremor will be included. Quote: "The diagnosis of essential tremor is confirmed.". Reason: The note confirms a diagnosis of essential tremor, not essential or symptomatic palatal tremor.
- `inc-3` inclusion, **met**: All participants must be a minimum of 21 years of age. Quote: "A 60-year-old man". Reason: The patient is 60 years old, which is a minimum of 21 years of age.
- `exc-1` exclusion, **not_met**: The presence of any medical condition, such as liver disease, history or family history of alcoholism, that can reasonably be expected to subject the patient to unwarranted risk or compromise the value of the data. Quote: "patient has no other medical conditions.". Reason: The patient has no medical conditions that would trigger this exclusion.
- XX `exc-2` exclusion, **met**: Any patient with pathologic tremor, such as parkinsonian rest tremor, essential tremor, or tremor secondary to medications or structural brain lesions. Quote: "The diagnosis of essential tremor is confirmed.". Reason: The note confirms the patient has essential tremor.
- `exc-3` exclusion, **unknown**: Any clinically significant laboratory abnormalities. Reason: Laboratory abnormalities are not mentioned in the patient note.
- `exc-4` exclusion, **not_applicable**: Lack of effective contraception. Quote: "A 60-year-old man". Reason: The rule is not applicable to a male patient.
- `exc-5` exclusion, **not_applicable**: Patients who are pregnant. Quote: "A 60-year-old man". Reason: The rule is not applicable to a male patient.
- `exc-6` exclusion, **not_applicable**: Inability to understand the nature of the study or its procedures. Reason: This is a consent and protocol compliance rule checked at enrollment.
- `exc-7` exclusion, **not_met**: Persons under the age of 21, who are not of legal age to consume alcohol in Maryland. Quote: "A 60-year-old man". Reason: The patient is 60 years old and not under the age of 21.
- `exc-8` exclusion, **not_met**: Patients taking any psychoactive medications including certain cough or cold medicine preparations. Quote: "patient has no other medical conditions.". Reason: There is no mention of the patient taking psychoactive medications.
- `exc-9` exclusion, **not_applicable**: No one will be excluded or discriminated against based on the grounds of race, creed, gender, color, or national origin. Every attempt will be made to include women and minorities in the study population. Reason: This is a general non-discrimination statement rather than an individual patient exclusion.

## 35. trec-202238 NCT00223743 (Expert-eligible, excluded by us)

**A Safety/Efficacy Trial of Zonisamide for Essential Tremor**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial needs tremor in both hands for at least a year; his tremor started a few months ago.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
age 18 or older
diagnosis of essential tremor
tremor present in both hands for at least one year
tremor is bothersome in at least one hand, so that reduction of tremor would improve quality of life
able to comply with study visits and procedures
has voluntarily signed consent form
able to abstain from alcohol for 12 hours prior to each visit, and from caffeine on day prior to visit
taking no medications or stable doses of anti-tremor medication for 4 weeks prior to the Baseline visit
Exclusion criteria:
:
medical condition likely to cause hospitalization during the study
progressive neurological disorder other than essential tremor
history of serious psychiatric illness
history of drug or alcohol abuse in past year
consumes more than two glasses of wine or equivalent per day
has received botulinum toxin injection in past 6 months
currently using experimental device
has taken experimental drug within 5 half lives of its elimination
has received deep brain stimulation in past two weeks or has potential need for this therapy during the study
thalamotomy within the past 6 months
taking medications judged by investigator to exacerbate tremor
has probable cause of tremor other than essential tremor
condition likely to interfere with absorption, metabolism or elimination of study drug
hepatic disease
renal disease
history of renal stones
history of allergy to sulfonamides
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "60-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: age 18 or older Quote: "A 60-year-old man". Reason: The patient is 60 years old, satisfying the age requirement.
- `inc-2` inclusion, **met**: diagnosis of essential tremor Quote: "The diagnosis of essential tremor is confirmed.". Reason: The patient has a confirmed diagnosis of essential tremor.
- XX `inc-3` inclusion, **not_met**: tremor present in both hands for at least one year Quote: "hand tremor that started few months ago". Reason: The note states the tremor started a few months ago, failing the one-year duration requirement.
- `inc-4` inclusion, **met**: tremor is bothersome in at least one hand, so that reduction of tremor would improve quality of life Quote: "It is most bothering when he wants to drink from a glass or pour from a bottle.". Reason: The tremor is bothersome in at least one hand.
- `inc-5` inclusion, **not_applicable**: able to comply with study visits and procedures Quote: "A 60-year-old man comes to the clinic". Reason: Ability to comply is checked by the coordinator at enrollment.
- `inc-6` inclusion, **not_applicable**: has voluntarily signed consent form Quote: "A 60-year-old man comes to the clinic". Reason: Consent form signing is checked by the coordinator at enrollment.
- `inc-7` inclusion, **unknown**: able to abstain from alcohol for 12 hours prior to each visit, and from caffeine on day prior to visit Quote: "A 60-year-old man comes to the clinic". Reason: The note does not mention the patient's ability to abstain from alcohol and caffeine.
- `inc-8` inclusion, **unknown**: taking no medications or stable doses of anti-tremor medication for 4 weeks prior to the Baseline visit Quote: "A 60-year-old man comes to the clinic". Reason: The note does not provide medication history for the prior 4 weeks.
- `exc-1` exclusion, **not_met**: medical condition likely to cause hospitalization during the study Quote: "the patient has no other medical conditions.". Reason: The patient has no other medical conditions likely to cause hospitalization.
- `exc-2` exclusion, **not_met**: progressive neurological disorder other than essential tremor Quote: "the patient has no other medical conditions.". Reason: The note does not mention any progressive neurological disorder other than essential tremor.
- `exc-3` exclusion, **unknown**: history of serious psychiatric illness Quote: "A 60-year-old man comes to the clinic". Reason: The note does not contain information regarding psychiatric history.
- `exc-4` exclusion, **unknown**: history of drug or alcohol abuse in past year Quote: "drinks occasionally. He recently started consuming more alcohol". Reason: The note does not specify if past year abuse criteria are met.
- `exc-5` exclusion, **unknown**: consumes more than two glasses of wine or equivalent per day Quote: "He recently started consuming more alcohol". Reason: The exact daily quantity of wine or equivalent is not specified.
- `exc-6` exclusion, **not_met**: has received botulinum toxin injection in past 6 months Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of botulinum toxin injections.
- `exc-7` exclusion, **not_met**: currently using experimental device Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of current experimental device use.
- `exc-8` exclusion, **not_met**: has taken experimental drug within 5 half lives of its elimination Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of experimental drug use.
- `exc-9` exclusion, **not_met**: has received deep brain stimulation in past two weeks or has potential need for this therapy during the study Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of deep brain stimulation.
- `exc-10` exclusion, **not_met**: thalamotomy within the past 6 months Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of a thalamotomy.
- `exc-11` exclusion, **unknown**: taking medications judged by investigator to exacerbate tremor Quote: "A 60-year-old man comes to the clinic". Reason: No medications are mentioned, so investigator judgment on tremor exacerbation cannot be applied.
- `exc-12` exclusion, **not_met**: has probable cause of tremor other than essential tremor Quote: "The diagnosis of essential tremor is confirmed.". Reason: The note confirms essential tremor without stating another probable cause.
- `exc-13` exclusion, **not_met**: condition likely to interfere with absorption, metabolism or elimination of study drug Quote: "the patient has no other medical conditions.". Reason: The note reports no conditions affecting absorption, metabolism, or elimination.
- `exc-14` exclusion, **not_met**: hepatic disease Quote: "the patient has no other medical conditions.". Reason: The note does not mention hepatic disease.
- `exc-15` exclusion, **not_met**: renal disease Quote: "the patient has no other medical conditions.". Reason: The note does not mention renal disease.
- `exc-16` exclusion, **not_met**: history of renal stones Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of a history of renal stones.
- `exc-17` exclusion, **not_met**: history of allergy to sulfonamides Quote: "A 60-year-old man comes to the clinic". Reason: There is no mention of allergy to sulfonamides.

## 36. trec-202238 NCT01332695 (Expert-eligible, excluded by us)

**A Pilot Efficacy and Safety Study of ST101 in Essential Tremor**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial needs tremor of the hands and arms for at least 2 years; his tremor started a few months ago.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Diagnosis of definite or probable essential tremor (ET) as defined by the Tremor Investigational Group with involvement of the hands and arms of at least 2 years duration
Tremor severity score of >/= 2 in at least one upper extremity on the Fahn-Tolosa-Marin Tremor Rating Scale
Subject who is accessible by telephone
Subject who can comply with study visits, study drug compliance, and study procedures.
Exclusion criteria:
:
Subject whose tremor is adequately controlled on a current treatment
Subject who is pregnant, plans to become pregnant during the study or within 2 months of completing the study or who is presently lactating or breast-feeding
Subject with other medical conditions that may cause or explain subject's tremor
Subject with a recent history of hematologic/oncologic disorders
Subject taking medication(s) that might produce tremor or interfere with the evaluation of tremor
Subject who has had surgical intervention for their tremor in the past (e.g., ablative thalamotomy or gamma knife thalamotomy), or has had a botulinum toxin injection in the 6 months prior to screening
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "60-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Diagnosis of definite or probable essential tremor (ET) as defined by the Tremor Investigational Group with involvement of the hands and arms of at least 2 years duration Quote: "hand tremor that started few months ago". Reason: The note states the tremor started a few months ago, failing the 2-year duration requirement.
- `inc-2` inclusion, **unknown**: Tremor severity score of >/= 2 in at least one upper extremity on the Fahn-Tolosa-Marin Tremor Rating Scale Reason: The note does not provide a Fahn-Tolosa-Marin Tremor Rating Scale score.
- `inc-3` inclusion, **unknown**: Subject who is accessible by telephone Reason: The note does not mention telephone accessibility.
- `inc-4` inclusion, **not_applicable**: Subject who can comply with study visits, study drug compliance, and study procedures. Reason: Willingness and ability to comply with protocol are assessed at enrollment.
- `exc-1` exclusion, **unknown** (first not_met): Subject whose tremor is adequately controlled on a current treatment Reason: The note does not state that tremor is adequately controlled on treatment. [changed to unknown: no quote given]
- `exc-2` exclusion, **not_applicable**: Subject who is pregnant, plans to become pregnant during the study or within 2 months of completing the study or who is presently lactating or breast-feeding Reason: The patient is a 60-year-old man, making pregnancy and lactation rules not applicable.
- `exc-3` exclusion, **not_met**: Subject with other medical conditions that may cause or explain subject's tremor Quote: "patient has no other medical conditions". Reason: The note explicitly states the patient has no other medical conditions that may cause or explain the tremor.
- `exc-4` exclusion, **unknown** (first not_met): Subject with a recent history of hematologic/oncologic disorders Reason: The note does not mention any history of hematologic or oncologic disorders. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): Subject taking medication(s) that might produce tremor or interfere with the evaluation of tremor Reason: The note does not state the patient is taking medications that produce or interfere with tremor evaluation. [changed to unknown: no quote given]
- `exc-6` exclusion, **unknown** (first not_met): Subject who has had surgical intervention for their tremor in the past (e.g., ablative thalamotomy or gamma knife thalamotomy), or has had a botulinum toxin injection in the 6 months prior to screening Reason: The note does not mention any surgical interventions or botulinum toxin injections for tremor. [changed to unknown: no quote given]

## 37. trec-202238 NCT02067702 (Expert-eligible, excluded by us)

**Limb Cooling in Essential Tremor**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial needs essential tremor diagnosed at least a year ago; his tremor started a few months ago.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Age range 18 to 95 years,
Clinical diagnosis of essential tremor for at least a year,
A +2 or worse action or kinetic tremor of one or both upper limbs involving at least the forearm and/or hand
Exclusion criteria:
:
Dermatologic lesions in upper limbs (e.g. skin cancer, eczema, fresh or healing wounds, abrasions, acne, pustules, abscesses, or skin rash),
Sensory loss in the upper limbs,
Known history of sensitivity to cold (i.e., cold urticaria),
Known peripheral vascular disease,
Raynaud's phenomenon,
Scleroderma
Healthy normal controls will be enrolled through advertisements. All controls will be examined to ensure that they are neurologically healthy.
The
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 95 Years (trial's age limits) Quote: "60-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Age range 18 to 95 years, Quote: "A 60-year-old man". Reason: The patient is 60 years old, which falls within the 18 to 95 years range.
- XX `inc-2` inclusion, **not_met**: Clinical diagnosis of essential tremor for at least a year, Quote: "hand tremor that started few months ago". Reason: The note states the tremor started a few months ago, so it has not been present for at least a year.
- `inc-3` inclusion, **unknown**: A +2 or worse action or kinetic tremor of one or both upper limbs involving at least the forearm and/or hand Reason: The note confirms bilateral tremor in the upper extremities but does not state the severity score (+2 or worse).
- `exc-1` exclusion, **not_met**: Dermatologic lesions in upper limbs (e.g. skin cancer, eczema, fresh or healing wounds, abrasions, acne, pustules, abscesses, or skin rash), Quote: "no other medical conditions". Reason: The patient has no other medical conditions and no dermatologic lesions are mentioned.
- `exc-2` exclusion, **not_met**: Sensory loss in the upper limbs, Quote: "no other medical conditions". Reason: The patient has no other medical conditions and sensory loss is not mentioned.
- `exc-3` exclusion, **not_met**: Known history of sensitivity to cold (i.e., cold urticaria), Quote: "no other medical conditions". Reason: The patient has no other medical conditions and no history of cold sensitivity is mentioned.
- `exc-4` exclusion, **not_met**: Known peripheral vascular disease, Quote: "no other medical conditions". Reason: The patient has no other medical conditions and no peripheral vascular disease is mentioned.
- `exc-5` exclusion, **not_met**: Raynaud's phenomenon, Quote: "no other medical conditions". Reason: The patient has no other medical conditions and no Raynaud's phenomenon is mentioned.
- `exc-6` exclusion, **not_met**: Scleroderma Quote: "no other medical conditions". Reason: The patient has no other medical conditions and no scleroderma is mentioned.
- `exc-7` exclusion, **not_applicable**: Healthy normal controls will be enrolled through advertisements. All controls will be examined to ensure that they are neurologically healthy. Quote: "A 60-year-old man comes to the clinic". Reason: This rule applies to healthy normal controls, whereas the patient is presenting with a clinical condition.

## 38. trec-202238 NCT03769961 (Expert-eligible, excluded by us)

**Ataxia in Essential Tremor: Describing the Differences Between Disease Process and Treatment Effect**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial needs essential tremor for at least 3 years; his tremor started a few months ago.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Essential Tremor diagnosis at least 3 years duration
Absence of other neurological signes (such as dystonia, ataxia, or Parkinsonism)
Patients must be able to walk 2 minutes unassisted.
Patients must be able to understand and consent to be in the study.
Exclusion criteria:
:
Patients who have had changes in DBS settings within the last 3 months.
Patients who have had no initial improvement or response to DBS.
ET medication changes in the last month.
Actively abusing alcohol.
A neurologic diagnosis other than ET that in the investigator's opinion could affect gait and/or balance.
Atypical tremor disorder including by not limited to tremor due to multiple sclerosis, medication-induced tremor, Parkinson's disease, or parkinsonian syndrome.
Dementia
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 80 Years (trial's age limits) Quote: "60-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Essential Tremor diagnosis at least 3 years duration Quote: "hand tremor that started few months ago". Reason: The note states the tremor started a few months ago, so the essential tremor duration is less than the required 3 years.
- `inc-2` inclusion, **unknown**: Absence of other neurological signes (such as dystonia, ataxia, or Parkinsonism) Reason: The note does not mention the absence or presence of other neurological signs besides tremor.
- `inc-3` inclusion, **unknown**: Patients must be able to walk 2 minutes unassisted. Reason: The note does not state whether the patient can walk 2 minutes unassisted.
- `inc-4` inclusion, **not_applicable**: Patients must be able to understand and consent to be in the study. Reason: Ability to understand and consent is checked at enrollment.
- `exc-1` exclusion, **unknown**: Patients who have had changes in DBS settings within the last 3 months. Reason: The note does not mention deep brain stimulation (DBS).
- `exc-2` exclusion, **unknown**: Patients who have had no initial improvement or response to DBS. Reason: The note does not mention deep brain stimulation (DBS).
- `exc-3` exclusion, **unknown**: ET medication changes in the last month. Reason: The note does not mention essential tremor medication changes in the last month.
- `exc-4` exclusion, **unknown**: Actively abusing alcohol. Reason: The note states he drinks occasionally and recently consumes more alcohol, but does not confirm active abuse.
- `exc-5` exclusion, **not_met**: A neurologic diagnosis other than ET that in the investigator's opinion could affect gait and/or balance. Quote: "patient has no other medical conditions". Reason: The patient has no other medical conditions or neurologic diagnoses.
- `exc-6` exclusion, **not_met**: Atypical tremor disorder including by not limited to tremor due to multiple sclerosis, medication-induced tremor, Parkinson's disease, or parkinsonian syndrome. Quote: "The diagnosis of essential tremor is confirmed.". Reason: The patient has essential tremor and no atypical tremor disorders are mentioned.
- `exc-7` exclusion, **not_met**: Dementia Quote: "patient has no other medical conditions". Reason: There is no mention of dementia in the patient note.

## 39. trec-202238 NCT04305275 (Expert-eligible, excluded by us)

**A Study to Evaluate the Efficacy, Safety, and Tolerability of SAGE-324 in Participants With Essential Tremor**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence high. The trial needs tremor in both arms for at least 3 years; his tremor started a few months ago.

Note:

> A 60-year-old man comes to the clinic complaining of hand tremor that started few months ago. It is most bothering when he wants to drink from a glass or pour from a bottle. He does not smoke, but drinks occasionally. He recently started consuming more alcohol as his tremor subsides somewhat when he drinks small amounts of alcohol. Family history is significant for similar problems in his mother. Vital signs are normal and the patient has no other medical conditions. Neurologic examination shows bilateral tremor in the upper extremities. The diagnosis of essential tremor is confirmed.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Participant has a diagnosis of ET, defined as isolated tremor syndrome consisting of bilateral upper limb action tremor for at least 3 years prior to screening, with or without tremor in other locations and absence of other neurological signs, such as dystonia, ataxia, or parkinsonism, isolated focal tremors (eg, voice, head), task- and position-specific tremors, sudden tremor onset or evidence of step-wise deterioration of tremor.
Participant scores at least 1.5 for each of the six items that comprise the combined total upper limb TETRAS (total performance subscale part 4) with the total score for the dominant upper limb (the sum of the three items for either the right or left upper limb, whichever is dominant) being at least 5.5, at both Screening and predose on Day 1.
Participant is willing to discontinue medications taken for the treatment of ET within 14 days or 5 half-lives prior to receiving IP. Medications taken for the treatment of ET that were discontinued prior to receiving IP may be resumed following Day 29.
Participant has no clinically significant findings, as determined by the investigator, on Screening and pre-dose Day 1 physical examination including mental state examination (MSE) and neurologic examination, 12-lead electrocardiogram (ECG), or screening clinical laboratory tests.
Exclusion criteria:
:
Participant has a presence of known causes of enhanced physiological tremor.
Participant has had recent exposure (14 days prior to Day 1) to tremorgenic drugs.
Participant has had direct or indirect injury or trauma to the nervous system within 3 months before the onset of tremor.
Participant has had a previous procedure for the treatment of ET, deep brain stimulation, brain lesioning, or magnetic resonance (MR)-guided procedure, eg, MR-guided focused ultrasound.
Participant has historical or clinical evidence of tremor with psychogenic origin (including but not limited to eating disorders, major depression, etc.).
Participant has history of suicidal behavior within 2 years or answers YES to questions 3, 4, or 5 on the Columbia-Suicide Severity Rating Scale (C-SSRS) at Screening or at Day 1 or is currently at risk for suicide in the opinion of the investigator.
Participant has used any known moderate or strong cytochrome P450 3A4 and/or inducers within 14 days or 5 half-lives (whichever is longer) prior to Day 1 or consumed grapefruit juice, grapefruit, Seville oranges, pomegranates, tangelos, or St. John's Wort or products containing these within 30 days prior to Day 1. Use of mild cytochrome inhibitors and/or inducers may be permitted.
Participant has concurrent or recent exposure (14 days or 5 half-lives, whichever is longer, prior to the Day 1 visit) to sedative/hypnotic drugs, stimulants, highly-caffeinated beverages or dietary supplements containing high doses of caffeine, or recent increase above regular daily consumption of caffeine.
Participant currently uses or has used within 14 days or 5 half-lives (whichever is longer) prior to Day 1, any prescription or over-the-counter medication that is a substrate of the OATP1B1 transporter.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 80 Years (trial's age limits) Quote: "60-year-old". Reason: Within the trial's age limits.
- XX `inc-1` inclusion, **not_met**: Participant has a diagnosis of ET, defined as isolated tremor syndrome consisting of bilateral upper limb action tremor for at least 3 years prior to screening, with or without tremor in other locations and absence of other neurological signs, such as dystonia, ataxia, or parkinsonism, isolated focal tremors (eg, voice, head), task- and position-specific tremors, sudden tremor onset or evidence of step-wise deterioration of tremor. Quote: "hand tremor that started few months ago". Reason: The note states the tremor started a few months ago, failing the requirement for at least 3 years.
- `inc-2` inclusion, **unknown**: Participant scores at least 1.5 for each of the six items that comprise the combined total upper limb TETRAS (total performance subscale part 4) with the total score for the dominant upper limb (the sum of the three items for either the right or left upper limb, whichever is dominant) being at least 5.5, at both Screening and predose on Day 1. Reason: The note does not provide the TETRAS scores for the upper limbs.
- `inc-3` inclusion, **unknown**: Participant is willing to discontinue medications taken for the treatment of ET within 14 days or 5 half-lives prior to receiving IP. Medications taken for the treatment of ET that were discontinued prior to receiving IP may be resumed following Day 29. Reason: The note does not mention willingness to discontinue medications taken for the treatment of ET.
- `inc-4` inclusion, **unknown**: Participant has no clinically significant findings, as determined by the investigator, on Screening and pre-dose Day 1 physical examination including mental state examination (MSE) and neurologic examination, 12-lead electrocardiogram (ECG), or screening clinical laboratory tests. Reason: The note does not contain results from an ECG or screening clinical laboratory tests.
- `exc-1` exclusion, **unknown**: Participant has a presence of known causes of enhanced physiological tremor. Reason: The note does not mention known causes of enhanced physiological tremor.
- `exc-2` exclusion, **unknown**: Participant has had recent exposure (14 days prior to Day 1) to tremorgenic drugs. Reason: The note does not state if the patient has had recent exposure to tremorgenic drugs.
- `exc-3` exclusion, **unknown**: Participant has had direct or indirect injury or trauma to the nervous system within 3 months before the onset of tremor. Reason: The note does not state whether there was direct or indirect injury or trauma to the nervous system within 3 months before the onset of tremor.
- `exc-4` exclusion, **not_met**: Participant has had a previous procedure for the treatment of ET, deep brain stimulation, brain lesioning, or magnetic resonance (MR)-guided procedure, eg, MR-guided focused ultrasound. Quote: "The diagnosis of essential tremor is confirmed.". Reason: There is no mention of a previous procedure for the treatment of ET, deep brain stimulation, or brain lesioning.
- `exc-5` exclusion, **not_met**: Participant has historical or clinical evidence of tremor with psychogenic origin (including but not limited to eating disorders, major depression, etc.). Quote: "patient has no other medical conditions". Reason: The patient has no historical or clinical evidence of tremor with psychogenic origin.
- `exc-6` exclusion, **not_met**: Participant has history of suicidal behavior within 2 years or answers YES to questions 3, 4, or 5 on the Columbia-Suicide Severity Rating Scale (C-SSRS) at Screening or at Day 1 or is currently at risk for suicide in the opinion of the investigator. Quote: "patient has no other medical conditions". Reason: There is no mention of a history of suicidal behavior or current suicide risk.
- `exc-7` exclusion, **unknown**: Participant has used any known moderate or strong cytochrome P450 3A4 and/or inducers within 14 days or 5 half-lives (whichever is longer) prior to Day 1 or consumed grapefruit juice, grapefruit, Seville oranges, pomegranates, tangelos, or St. John's Wort or products containing these within 30 days prior to Day 1. Use of mild cytochrome inhibitors and/or inducers may be permitted. Reason: The note does not state whether the patient has used specific cytochrome P450 3A4 inducers/inhibitors or consumed listed fruits and products.
- `exc-8` exclusion, **unknown** (first met): Participant has concurrent or recent exposure (14 days or 5 half-lives, whichever is longer, prior to the Day 1 visit) to sedative/hypnotic drugs, stimulants, highly-caffeinated beverages or dietary supplements containing high doses of caffeine, or recent increase above regular daily consumption of caffeine. Reason: The note does not mention any concurrent or recent exposure to sedative/hypnotic drugs, stimulants, or high caffeine. [first reading: met]
- `exc-9` exclusion, **unknown**: Participant currently uses or has used within 14 days or 5 half-lives (whichever is longer) prior to Day 1, any prescription or over-the-counter medication that is a substrate of the OATP1B1 transporter. Reason: The note does not state whether the patient uses or has used a medication that is a substrate of the OATP1B1 transporter.

## 40. trec-202247 NCT02761174 (Expert-eligible, excluded by us)

**Topical Brimonidine to Reduce Inflammation After IPL-treatment in Patients With Facial Telangiectasias**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence medium. The trial takes rosacea only without active inflammation and excludes active skin disease of the face; she has many papules and pustules (inflamed rosacea).

Note:

> A 41-year-old woman comes to the dermatology clinic complaining of facial redness, especially on her forehead and cheeks. She noticed that the redness gets worse in the summer and after sun exposure. She is otherwise healthy. On physical examination, she has multiple papules and pustules present on her forehead, cheeks, and nose on a background of erythema and telangiectasias. There are no other lesions or nodules. The patient is married and has 2 children who are 5 and 9 years old. She has IUD and doesn't wish to have more kids. She does not smoke or drink alcohol. Her vital signs are normal, and BMI is 21.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Patients with moderate to severe facial telangiectasias referred to laser or IPL-treatment. Severity and distribution of telangiectasias must be symmetrical between left and right side of the face in the individual patient
Telangiectasias may be observed in connection with rosacea, but rosacea must not demonstrate clinical active inflammation or acne
18-65 years of age
Fitzpatrick skin type I-III
Fertile women must document non-reactive urine pregnancy test at the day of inclusion
During the study, fertile women must be using effective birth control. Effective contraception is defined as follows:
Injectable, implantable or orally taken hormones;
Intrauterine device;
Trans-abdominal surgical sterilization;
Sterilization implant device;
Surgical sterilization of male partner;
Complete abstinence from sexual intercourse for two weeks before exposure to study medication and throughout the clinical study
Verbal and written consent to participate in the study
Documentation of medicine status
Exclusion criteria:
:
Clinical active dermatological disease in the face
Wounds, dermatitis, tattoos or scars in treatment area
Allergies to ingredients in Mirvaso
Current treatment with monoamine oxidase inhibitors, tricyclic or tetracyclic antidepressants which interacts with the noradrenergic transmission
Current treatment with other systemic adrenergic receptor agonists or antagonists
Patients with known liver or renal disease
UV-exposure (solarium or sunbathing) or other treatment within the last month that enhances skin pigmentation
Use of other topical agents that may interact with treatment
Local or systemic treatment with photosensitizing drugs
Pregnancy and breastfeeding women
Current participation in other clinical trials
Patients that are considered incapable of complying with the protocol, i.e. patients suffering from dementia, alcoholism or psychiatric conditions
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years to 65 Years (trial's age limits) Quote: "41-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **unknown**: Patients with moderate to severe facial telangiectasias referred to laser or IPL-treatment. Severity and distribution of telangiectasias must be symmetrical between left and right side of the face in the individual patient Reason: The note mentions telangiectasias but does not state their severity or symmetry.
- `inc-2` inclusion, **unknown**: Telangiectasias may be observed in connection with rosacea, but rosacea must not demonstrate clinical active inflammation or acne Reason: The note mentions papules and pustules but does not specify if rosacea is present with active inflammation.
- `inc-3` inclusion, **met**: 18-65 years of age Quote: "A 41-year-old woman". Reason: The patient is 41 years old, falling within the 18-65 range.
- `inc-4` inclusion, **unknown**: Fitzpatrick skin type I-III Reason: The note does not state the patient's Fitzpatrick skin type.
- `inc-5` inclusion, **unknown**: Fertile women must document non-reactive urine pregnancy test at the day of inclusion Reason: There is no documentation of a urine pregnancy test at the day of inclusion.
- `inc-6` inclusion, **not_applicable**: During the study, fertile women must be using effective birth control. Effective contraception is defined as follows: Injectable, implantable or orally taken hormones; Reason: The patient uses an IUD instead of hormonal birth control.
- `inc-7` inclusion, **met**: During the study, fertile women must be using effective birth control. Effective contraception is defined as follows: Intrauterine device; Quote: "She has IUD". Reason: The patient uses an intrauterine device as effective contraception.
- `inc-8` inclusion, **not_applicable**: During the study, fertile women must be using effective birth control. Effective contraception is defined as follows: Trans-abdominal surgical sterilization; Reason: The patient uses an IUD rather than surgical sterilization.
- `inc-9` inclusion, **not_applicable**: During the study, fertile women must be using effective birth control. Effective contraception is defined as follows: Sterilization implant device; Reason: The patient uses an IUD rather than a sterilization implant device.
- `inc-10` inclusion, **not_applicable**: During the study, fertile women must be using effective birth control. Effective contraception is defined as follows: Surgical sterilization of male partner; Reason: The patient uses an IUD rather than relying on partner sterilization.
- `inc-11` inclusion, **not_applicable**: Complete abstinence from sexual intercourse for two weeks before exposure to study medication and throughout the clinical study Reason: The patient uses an IUD for birth control rather than complete abstinence.
- `inc-12` inclusion, **unknown**: Verbal and written consent to participate in the study Reason: Consent is not documented in the clinical note.
- `inc-13` inclusion, **unknown**: Documentation of medicine status Reason: The note does not document current medicine status.
- XX `exc-1` exclusion, **met**: Clinical active dermatological disease in the face Quote: "she has multiple papules and pustules present on her forehead, cheeks, and nose". Reason: The note states the patient has multiple papules and pustules on the face, showing clinical active dermatological disease in the face.
- `exc-2` exclusion, **unknown**: Wounds, dermatitis, tattoos or scars in treatment area Reason: The note does not explicitly mention wounds, dermatitis, tattoos, or scars in the treatment area.
- `exc-3` exclusion, **unknown**: Allergies to ingredients in Mirvaso Reason: The note does not mention any known allergies to ingredients in Mirvaso.
- `exc-4` exclusion, **unknown** (first not_met): Current treatment with monoamine oxidase inhibitors, tricyclic or tetracyclic antidepressants which interacts with the noradrenergic transmission Reason: There is no mention of treatment with MAOIs or tricyclic/tetracyclic antidepressants. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): Current treatment with other systemic adrenergic receptor agonists or antagonists Reason: There is no mention of treatment with other systemic adrenergic receptor agonists or antagonists. [changed to unknown: no quote given]
- `exc-6` exclusion, **unknown** (first not_met): Patients with known liver or renal disease Reason: The note states the patient is otherwise healthy, with no known liver or renal disease. [changed to unknown: no quote given]
- `exc-7` exclusion, **unknown**: UV-exposure (solarium or sunbathing) or other treatment within the last month that enhances skin pigmentation Reason: The note mentions sun exposure gets worse in the summer, but does not confirm UV exposure or solarium within the last month.
- `exc-8` exclusion, **unknown** (first not_met): Use of other topical agents that may interact with treatment Reason: There is no mention of the use of other topical agents. [changed to unknown: no quote given]
- `exc-9` exclusion, **unknown** (first not_met): Local or systemic treatment with photosensitizing drugs Reason: There is no mention of local or systemic treatment with photosensitizing drugs. [changed to unknown: no quote given]
- `exc-10` exclusion, **unknown** (first not_met): Pregnancy and breastfeeding women Reason: The patient is not currently pregnant or breastfeeding. [changed to unknown: no quote given]
- `exc-11` exclusion, **unknown** (first not_met): Current participation in other clinical trials Reason: There is no mention of current participation in other clinical trials. [changed to unknown: no quote given]
- `exc-12` exclusion, **unknown** (first not_met): Patients that are considered incapable of complying with the protocol, i.e. patients suffering from dementia, alcoholism or psychiatric conditions Reason: The note does not report dementia, alcoholism, or psychiatric conditions. [changed to unknown: no quote given]

## 41. trec-202247 NCT03352323 (Expert-eligible, excluded by us)

**An Evaluation of the Reduction in Erythema in Adult Patients With Moderate to Severe Persistent Facial Erythema Associated With Rosacea**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence medium. The trial allows fewer than 3 inflammatory lesions on the face; she has multiple papules and pustules across forehead, cheeks and nose.

Note:

> A 41-year-old woman comes to the dermatology clinic complaining of facial redness, especially on her forehead and cheeks. She noticed that the redness gets worse in the summer and after sun exposure. She is otherwise healthy. On physical examination, she has multiple papules and pustules present on her forehead, cheeks, and nose on a background of erythema and telangiectasias. There are no other lesions or nodules. The patient is married and has 2 children who are 5 and 9 years old. She has IUD and doesn't wish to have more kids. She does not smoke or drink alcohol. Her vital signs are normal, and BMI is 21.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Male or non-pregnant, non-lactating female, 18 years of age or older.
Signed informed consent form that meets all criteria of current Food and Drug Administration regulations.
Females of childbearing potential must not be pregnant or lactating.
Females of childbearing potential must agree to the use of a reliable method of contraception throughout the study.
Have clinical diagnosis of rosacea with persistent (non-transient) facial erythema.
Have < 3 inflammatory lesions on the face.
Have an erythema score of 3 (moderate) or 4 (severe) for both the CEA and the PSA that is reflective of the overall targeted areas.
Willing to minimize external factors that might trigger rosacea flare-ups (e.g., spicy foods, hot drinks, hot environments, prolonged sun exposure, strong winds, emotional stress and alcoholic beverages) during the study.
Exclusion criteria:
:
Forms of rosacea that, in the opinion of the Investigator, would interfere with the diagnosis or assessment of study endpoints
Patient has a skin condition that, in the opinion of the Investigator, would interfere with the diagnosis or assessment of rosacea
Patients with active sunburn or excessive facial hair such as beards, sideburns, moustaches, etc.
Patients with moderate to severe telangiectasial masses
History of blood dyscrasia.
Significant history or current evidence of any uncontrolled chronic or serious disease or medical condition that would, in the judgment of the Investigator, would put the subject at undue risk or compromise the study assessments.
History or current evidence of Raynaud's syndrome, severe, unstable or uncontrolled cardiovascular disease, orthostatic hypotension, uncontrolled hypertension or hypotension, thromboangiitis obliterans, cerebral or coronary insufficiency, renal or hepatic or renal impairment, scleroderma, Sjögren's syndrome, depression, or narrow-angle glaucoma to an extent that, in the opinion of the Investigator, would place the subject at undue risk.
Female patients taking hormonal contraceptives or oral estrogen for less than one month or those that plan to change the dosage regimen during the course of the study.
Previous participation in this study.
Employees of the Investigator or research center or their immediate family members.
Inability to understand the requirements of the study and the relative information and are unable or not willing to comply with the study protocol.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 18 Years or older (trial's age limit) Quote: "41-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Male or non-pregnant, non-lactating female, 18 years of age or older. Quote: "A 41-year-old woman". Reason: The patient is a 41-year-old woman meeting the age and gender criteria.
- `inc-2` inclusion, **not_applicable**: Signed informed consent form that meets all criteria of current Food and Drug Administration regulations. Reason: Consent is checked at enrollment.
- `inc-3` inclusion, **met**: Females of childbearing potential must not be pregnant or lactating. Quote: "She has IUD and doesn't wish to have more kids.". Reason: The patient is of childbearing potential and is not pregnant or lactating.
- `inc-4` inclusion, **unknown**: Females of childbearing potential must agree to the use of a reliable method of contraception throughout the study. Reason: The note does not state if she agrees to use a reliable method of contraception throughout the study.
- `inc-5` inclusion, **unknown**: Have clinical diagnosis of rosacea with persistent (non-transient) facial erythema. Reason: The note mentions facial redness and erythema but does not explicitly confirm a clinical diagnosis of rosacea with persistent facial erythema.
- XX `inc-6` inclusion, **not_met**: Have < 3 inflammatory lesions on the face. Quote: "she has multiple papules and pustules present on her forehead, cheeks, and nose". Reason: The note states the patient has multiple papules and pustules on her forehead, cheeks, and nose, which is not less than 3 inflammatory lesions.
- `inc-7` inclusion, **unknown**: Have an erythema score of 3 (moderate) or 4 (severe) for both the CEA and the PSA that is reflective of the overall targeted areas. Reason: The note does not provide CEA and PSA erythema scores.
- `inc-8` inclusion, **not_applicable**: Willing to minimize external factors that might trigger rosacea flare-ups (e.g., spicy foods, hot drinks, hot environments, prolonged sun exposure, strong winds, emotional stress and alcoholic beverages) during the study. Reason: Willingness to follow study restrictions is checked at enrollment.
- `exc-1` exclusion, **unknown**: Forms of rosacea that, in the opinion of the Investigator, would interfere with the diagnosis or assessment of study endpoints Reason: The note does not contain an investigator opinion regarding rosacea forms.
- `exc-2` exclusion, **unknown**: Patient has a skin condition that, in the opinion of the Investigator, would interfere with the diagnosis or assessment of rosacea Reason: The note does not mention any other interfering skin condition in the investigator's opinion.
- `exc-3` exclusion, **unknown** (first not_met): Patients with active sunburn or excessive facial hair such as beards, sideburns, moustaches, etc. Reason: The note does not state that the patient has active sunburn or excessive facial hair. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown**: Patients with moderate to severe telangiectasial masses Reason: The note mentions telangiectasias but does not state they are moderate to severe telangiectasial masses.
- `exc-5` exclusion, **unknown** (first not_met): History of blood dyscrasia. Reason: There is no history of blood dyscrasia in the note. [changed to unknown: no quote given]
- `exc-6` exclusion, **not_met**: Significant history or current evidence of any uncontrolled chronic or serious disease or medical condition that would, in the judgment of the Investigator, would put the subject at undue risk or compromise the study assessments. Quote: "She is otherwise healthy.". Reason: The note states the patient is otherwise healthy, with no significant chronic or serious disease.
- `exc-7` exclusion, **not_met**: History or current evidence of Raynaud's syndrome, severe, unstable or uncontrolled cardiovascular disease, orthostatic hypotension, uncontrolled hypertension or hypotension, thromboangiitis obliterans, cerebral or coronary insufficiency, renal or hepatic or renal impairment, scleroderma, Sjögren's syndrome, depression, or narrow-angle glaucoma to an extent that, in the opinion of the Investigator, would place the subject at undue risk. Quote: "Her vital signs are normal". Reason: The note reports normal vital signs and no evidence of the listed cardiovascular or systemic conditions.
- `exc-8` exclusion, **not_applicable**: Female patients taking hormonal contraceptives or oral estrogen for less than one month or those that plan to change the dosage regimen during the course of the study. Reason: The patient uses an IUD and is not taking hormonal contraceptives or oral estrogen.
- `exc-9` exclusion, **unknown** (first not_met): Previous participation in this study. Reason: There is no mention of previous participation in this study. [changed to unknown: no quote given]
- `exc-10` exclusion, **unknown** (first not_met): Employees of the Investigator or research center or their immediate family members. Reason: There is no mention of employment at the research center. [changed to unknown: no quote given]
- `exc-11` exclusion, **not_applicable**: Inability to understand the requirements of the study and the relative information and are unable or not willing to comply with the study protocol. Reason: Protocol compliance and understanding are assessed at enrollment.

## 42. trec-202248 NCT01233258 (Expert-eligible, excluded by us)

**A Trial to Compare Prophylaxis Therapy to On-demand Therapy With a New Full Length Recombinant FVIII in Patients With Severe Hemophilia A**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence medium. The trial needs severe hemophilia; the note gives factor VIII activity of 40%, mild at most, unless that level was measured after treatment.

Note:

> A 20-year-old man comes to the emergency due to bleeding after a tooth extraction. The bleeding has persisted for approximately 30 minutes despite constant direct pressure. He is a known case of Hemophilia type A treated with FVIII. Blood pressure is 95/60 mm Hg and pulse is 105/min. His weight is 70 Kg. Family history is positive for Hemophilia type A in his maternal uncle. He also has a lipoma on his left arm which he plans to remove surgically. His FVIII activity is 40%.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Male, aged 12 to 65 years
Severe hemophilia A
History of more than 150 exposure days (ED) with clotting factor concentrates
Currently receiving episodic treatment with FVIII; no regular prophylaxis for more than 6 consecutive months in the past 5 years
No current Factor VIII inhibitor or history of inhibitor
Willing to use electronic patient diary
Exclusion criteria:
:
Presence of another bleeding disease that is different from hemophilia A
Thrombocytopenia
Abnormal renal function
Presence of active liver disease
Known hypersensitivity to FVIII
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 12 Years to 65 Years (trial's age limits) Quote: "20-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: male only (trial's field) Quote: "man". Reason: Patient is male.
- `inc-1` inclusion, **met**: Male, aged 12 to 65 years Quote: "A 20-year-old man". Reason: The patient is a 20-year-old male, fitting the age and gender criteria.
- XX `inc-2` inclusion, **not_met**: Severe hemophilia A Quote: "His FVIII activity is 40%.". Reason: The note states the patient has a FVIII activity of 40%, which is not severe hemophilia.
- `inc-3` inclusion, **unknown**: History of more than 150 exposure days (ED) with clotting factor concentrates Reason: The note does not mention the number of exposure days with clotting factor concentrates.
- `inc-4` inclusion, **unknown**: Currently receiving episodic treatment with FVIII; no regular prophylaxis for more than 6 consecutive months in the past 5 years Reason: The note does not specify if he is currently receiving episodic treatment or his prophylaxis history.
- `inc-5` inclusion, **unknown**: No current Factor VIII inhibitor or history of inhibitor Reason: The note does not mention the presence or history of Factor VIII inhibitors.
- `inc-6` inclusion, **not_applicable**: Willing to use electronic patient diary Reason: Willingness to use an electronic patient diary is a coordinator check at enrollment.
- `exc-1` exclusion, **not_met**: Presence of another bleeding disease that is different from hemophilia A Quote: "He is a known case of Hemophilia type A". Reason: The note does not state the presence of another bleeding disease different from hemophilia A.
- `exc-2` exclusion, **unknown**: Thrombocytopenia Reason: The note does not provide a platelet count to evaluate for thrombocytopenia.
- `exc-3` exclusion, **unknown**: Abnormal renal function Reason: The note does not provide renal function lab values.
- `exc-4` exclusion, **not_met**: Presence of active liver disease Quote: "He is a known case of Hemophilia type A treated with FVIII.". Reason: The note does not mention any active liver disease.
- `exc-5` exclusion, **not_met**: Known hypersensitivity to FVIII Quote: "He is a known case of Hemophilia type A treated with FVIII.". Reason: The note does not state any known hypersensitivity to FVIII.

## 43. trec-202248 NCT02781766 (Expert-eligible, excluded by us)

**TGA (Thrombin Generation Assay) and Prophylaxis in Haemophilia**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence medium. The trial needs severe hemophilia (factor VIII under 1%); the note gives factor VIII activity of 40%, mild at most, unless that level was measured after treatment.

Note:

> A 20-year-old man comes to the emergency due to bleeding after a tooth extraction. The bleeding has persisted for approximately 30 minutes despite constant direct pressure. He is a known case of Hemophilia type A treated with FVIII. Blood pressure is 95/60 mm Hg and pulse is 105/min. His weight is 70 Kg. Family history is positive for Hemophilia type A in his maternal uncle. He also has a lipoma on his left arm which he plans to remove surgically. His FVIII activity is 40%.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Severe haemophilia A (FVIII < 1 IU/dl)
Currently on prophylactic therapy
The same prophylaxis regimen in the last six months
Age: 2 (with a body weight ≥12.5 kg ) - 45 years
Adequate venous access
Haemophilia patient's diary or equivalent regularly completed
Ability of patient or family (for minors) to give informed consent
Subject with health insurance
Exclusion criteria:
:
Age <2 and >45 years
Haemophilia A with documented inhibitor in the last 12 months
Clinically symptomatic liver disease (historical evidence documented in patient's medical file)
Platelet count < 100x109/l
Poor venous access
Presence of a documented target joint
Subject under legal protection measure.
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 2 Years to 45 Years (trial's age limits) Quote: "20-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: male only (trial's field) Quote: "man". Reason: Patient is male.
- XX `inc-1` inclusion, **not_met**: Severe haemophilia A (FVIII < 1 IU/dl) Quote: "His FVIII activity is 40%". Reason: The patient's FVIII activity level is 40%, which is greater than the required < 1 IU/dl.
- `inc-2` inclusion, **unknown**: Currently on prophylactic therapy Reason: The note does not state whether the patient is currently on prophylactic therapy.
- `inc-3` inclusion, **unknown**: The same prophylaxis regimen in the last six months Reason: The note does not provide information regarding the patient's prophylaxis regimen over the last six months.
- `inc-4` inclusion, **met**: Age: 2 (with a body weight ≥12.5 kg ) - 45 years Quote: "A 20-year-old man... His weight is 70 Kg.". Reason: The patient is 20 years old with a weight of 70 kg, which falls within the required age and weight limits.
- `inc-5` inclusion, **unknown**: Adequate venous access Reason: The note does not mention the status of the patient's venous access.
- `inc-6` inclusion, **unknown**: Haemophilia patient's diary or equivalent regularly completed Reason: The note does not mention whether a haemophilia patient's diary is regularly completed.
- `inc-7` inclusion, **not_applicable**: Ability of patient or family (for minors) to give informed consent Reason: Informed consent is verified by the coordinator at enrollment.
- `inc-8` inclusion, **unknown**: Subject with health insurance Reason: The note does not state if the patient has health insurance.
- `exc-1` exclusion, **not_met**: Age <2 and >45 years Quote: "A 20-year-old man". Reason: The patient is 20 years old, which is not outside the 2 to 45 age range.
- `exc-2` exclusion, **unknown**: Haemophilia A with documented inhibitor in the last 12 months Reason: The note does not mention whether the patient has a documented inhibitor in the last 12 months.
- `exc-3` exclusion, **unknown** (first not_met): Clinically symptomatic liver disease (historical evidence documented in patient's medical file) Reason: The note contains no historical evidence of clinically symptomatic liver disease. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown**: Platelet count < 100x109/l Reason: The note does not state the patient's platelet count.
- `exc-5` exclusion, **unknown**: Poor venous access Reason: The note does not mention poor venous access.
- `exc-6` exclusion, **unknown** (first not_met): Presence of a documented target joint Reason: The note does not mention the presence of a documented target joint. [changed to unknown: no quote given]
- `exc-7` exclusion, **unknown**: Subject under legal protection measure. Reason: The note does not state if the patient is under a legal protection measure.

## 44. trec-202248 NCT02954575 (Expert-eligible, excluded by us)

**Clinical Study to Investigate the PK, Efficacy, and Safety of Wilate in Patients With Severe Hemophilia A**

Cause: **Expert label looks wrong** (note fails a written criterion), confidence medium. The trial needs severe hemophilia (factor VIII under 1%); the note gives factor VIII activity of 40%, mild at most, unless that level was measured after treatment.

Note:

> A 20-year-old man comes to the emergency due to bleeding after a tooth extraction. The bleeding has persisted for approximately 30 minutes despite constant direct pressure. He is a known case of Hemophilia type A treated with FVIII. Blood pressure is 95/60 mm Hg and pulse is 105/min. His weight is 70 Kg. Family history is positive for Hemophilia type A in his maternal uncle. He also has a lipoma on his left arm which he plans to remove surgically. His FVIII activity is 40%.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Severe hemophilia A (<1% FVIII:C) according to medical history
Male patients aged ≥12 years
Previous treatment with a FVIII concentrate for at least 150 exposure days (EDs)
Immunocompetence (CD4+ count >200/µL)
Good documentation of the historical bleeding rate (at least for the 6 months preceding study start)
Voluntarily given, fully informed written and signed consent obtained by the patient (or parent/legal guardian in case of adolescents) before any study-related procedures are conducted
Whenever possible, the interval between the Screening Visit and the PK or Non-PK Visit should not exceed 30 days. If the 30-day interval is exceeded, determination of the CD4+ count is to be repeated and must be >200/µL for patients to be enrolled (i.e., exclusion criterion no. 4).
Exclusion criteria:
:
Any coagulation disorders other than hemophilia A
History of FVIII inhibitor activity (≥0.6 BU) or detectable FVIII inhibitory anti-bodies (≥0.6 BU using the Nijmegen modification of the Bethesda assay) at screening, as determined by the central laboratory
Severe liver or kidney diseases (alanine aminotransferase [ALAT] and aspartate transaminase [ASAT] levels >5 times of upper limit of normal, creatinine>120 µmol/L)
Patients receiving or scheduled to receive immunomodulating drugs (other than anti-retroviral chemotherapy) such as alpha-interferon, prednisone (equivalent to >10 mg/day), or similar drugs
Treatment with any investigational medicinal product in another interventional clinical study currently or within 4 weeks before enrollment
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 12 Years or older (trial's age limit) Quote: "20-year-old". Reason: Within the trial's age limits.
- `code-sex` inclusion, **met**: Sex: male only (trial's field) Quote: "man". Reason: Patient is male.
- XX `inc-1` inclusion, **not_met**: Severe hemophilia A (<1% FVIII:C) according to medical history Quote: "His FVIII activity is 40%". Reason: The note states his FVIII activity is 40 percent, which does not meet the requirement of less than 1 percent.
- `inc-2` inclusion, **met**: Male patients aged ≥12 years Quote: "A 20-year-old man". Reason: The patient is a 20-year-old male.
- `inc-3` inclusion, **unknown**: Previous treatment with a FVIII concentrate for at least 150 exposure days (EDs) Reason: The note does not state the number of exposure days with FVIII concentrate.
- `inc-4` inclusion, **unknown**: Immunocompetence (CD4+ count >200/µL) Reason: The note does not mention the patient's CD4+ count.
- `inc-5` inclusion, **unknown**: Good documentation of the historical bleeding rate (at least for the 6 months preceding study start) Reason: The note does not provide documentation of the historical bleeding rate.
- `inc-6` inclusion, **not_applicable**: Voluntarily given, fully informed written and signed consent obtained by the patient (or parent/legal guardian in case of adolescents) before any study-related procedures are conducted Reason: Consent is checked at enrollment.
- `inc-7` inclusion, **unknown**: Whenever possible, the interval between the Screening Visit and the PK or Non-PK Visit should not exceed 30 days. If the 30-day interval is exceeded, determination of the CD4+ count is to be repeated and must be >200/µL for patients to be enrolled (i.e., exclusion criterion no. 4). Reason: The note does not mention the visit interval or a repeated CD4+ count.
- `exc-1` exclusion, **not_met**: Any coagulation disorders other than hemophilia A Quote: "Hemophilia type A". Reason: The patient has hemophilia A and no other coagulation disorders mentioned.
- `exc-2` exclusion, **unknown**: History of FVIII inhibitor activity (≥0.6 BU) or detectable FVIII inhibitory anti-bodies (≥0.6 BU using the Nijmegen modification of the Bethesda assay) at screening, as determined by the central laboratory Reason: The note does not state FVIII inhibitor activity levels.
- `exc-3` exclusion, **unknown**: Severe liver or kidney diseases (alanine aminotransferase [ALAT] and aspartate transaminase [ASAT] levels >5 times of upper limit of normal, creatinine>120 µmol/L) Reason: The note does not provide liver enzymes or creatinine levels.
- `exc-4` exclusion, **unknown** (first not_met): Patients receiving or scheduled to receive immunomodulating drugs (other than anti-retroviral chemotherapy) such as alpha-interferon, prednisone (equivalent to >10 mg/day), or similar drugs Reason: The note does not state that the patient is receiving immunomodulating drugs. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): Treatment with any investigational medicinal product in another interventional clinical study currently or within 4 weeks before enrollment Reason: The note does not mention treatment with any investigational medicinal product. [changed to unknown: no quote given]

## 45. trec-202249 NCT00005571 (Expert-eligible, excluded by us)

**Safety and Effectiveness of h5G1.1-mAb for Dermatomyositis**

Cause: **Rules split wrongly** (exclusions filed as inclusions), confidence high. The TREC text puts its 'will be excluded' lines under the inclusion heading, so 15 of them became inclusion rules. The judge said she has none of 10 of them (not met), and each not met excluded her.

Note:

> A 50-year-old woman comes to the clinic complaining of difficulty swallowing both liquids and solid foods, as well as occasional cough while eating. She also has difficulty lifting her arms above her head and getting up from a chair. The weakness seems to get worse gradually. The patient has no prior medical problems and takes no medications. Vital signs are normal. Physical examination shows an erythematous rash on the upper eyelids. There are some red papules over joints of her hands. The rest of the physical examination is unremarkable. Antinuclear antibodies, anti-Jo-1 antibodies and anti-MDA5 antibody are positive. Muscle biopsy shows perifascicular inflammation and atrophy of the fascicle and surrounding blood vessels.

Trial text as the judge saw it:

```
Inclusion criteria:
Patients age greater than or equal to 18 years.
Patients with a diagnosis of definite or probable dermatomyositis by criteria of Bohan et. al., with either active rash typical of dermatomyositis, history of rash typical of dermatomyositis, or Gottron's papules.
Patients with a manual muscle testing score less than or equal to 136/170.
Patients with a disease duration greater than or equal to 6 months.
Patients with persistent disease (defined as active rash plus CK greater than or equal to 2 times ULN), or rapidly progressive disease, or response to steroids with inability to taper dose, or unacceptable side effects of steroids.
Patients may be on stable (times 28 days prior to Visit 2) dose of MTX or AZA.
No other immunosuppressive agents times 84 days prior to first dose.
Patients on stable oral steroid use for 28 days prior to Visit 2.
Patients with adequate hematologic function, defined as hemoglobin greater than or equal to 8.5 g/dl, WBC greater than or equal to 3,000 mm(3), neutrophils greater than or equal to 1,200 mm(3), platelets greater than or equal to 100,000 mm(3).
Patients must be willing and able to give informed consent.
Women must be post-menopausal, surgically sterile or practicing a medically approved method of contraception.
Patients with liver disease will be excluded.
Patients with history of alcohol or drug abuse within two years of screening, or a history of positive Hepatitis B or Hepatitis C serology, unless vaccinated will be excluded.
Patients with renal insufficiency, defined as creatinine greater than or equal to 2.0 mg/dl will be excluded.
Patients with history of malignancy, except basal cell carcinoma and remote (greater than or equal to 5 years) malignancies in complete remission will be excluded.
Patients with history of poorly controlled diabetes will be excluded.
Patients with presence or suspicion of active infection, recent serious infection, or chronic/recurrent viral or bacterial infection will be excluded.
Patients with throat culture positive for pathogenic Neisseria species (meningitidis or gonorrhoeae) will be exluded. Subjects with a positive culture may be treated with appropriate antibiotic therapy and retested.
Patients with joint disease or replacement that would interfere with patient's ability to perform muscle testing will be excluded.
Patients with any clinically significant medical condition that is likely to interfere with the participation in the study or the evaluation of the study medication's safety profile will be excluded.
No patients with known or suspected hereditary complement deficiency will be excluded.
Patients with history of allergic reaction to murine proteins will be excluded.
Patients participating in any other investigational drug trial, or exposure to other investigational agent or device within thirty days prior to screening will be excluded.
Pregnant or breastfeeding patients will be excluded.
Women intending to conceive during the course of the study, including follow-up period will be excluded.
Patients with history of HIV, Lyme disease, or other environmentally induced myositis will be excluded.
Exclusion criteria:
```

Rules and our verdicts:

- `inc-1` inclusion, **met**: Patients age greater than or equal to 18 years. Quote: "A 50-year-old woman". Reason: The patient is 50 years old, which is greater than or equal to 18.
- `inc-2` inclusion, **unknown**: Patients with a diagnosis of definite or probable dermatomyositis by criteria of Bohan et. al., with either active rash typical of dermatomyositis, history of rash typical of dermatomyositis, or Gottron's papules. Reason: The note does not document the specific Bohan et al. criteria for definite or probable dermatomyositis.
- `inc-3` inclusion, **unknown**: Patients with a manual muscle testing score less than or equal to 136/170. Reason: The note does not state the manual muscle testing score.
- `inc-4` inclusion, **unknown**: Patients with a disease duration greater than or equal to 6 months. Reason: The note does not specify the duration of the disease.
- `inc-5` inclusion, **unknown**: Patients with persistent disease (defined as active rash plus CK greater than or equal to 2 times ULN), or rapidly progressive disease, or response to steroids with inability to taper dose, or unacceptable side effects of steroids. Reason: The note does not provide sufficient details regarding persistent disease criteria, CK levels, or steroid usage.
- `inc-6` inclusion, **unknown**: Patients may be on stable (times 28 days prior to Visit 2) dose of MTX or AZA. Reason: The note states the patient takes no medications, but does not address MTX or AZA usage history.
- `inc-7` inclusion, **unknown**: No other immunosuppressive agents times 84 days prior to first dose. Reason: The note does not provide information about other immunosuppressive agents.
- `inc-8` inclusion, **unknown**: Patients on stable oral steroid use for 28 days prior to Visit 2. Reason: The note states the patient takes no medications, but does not explicitly mention oral steroid use history.
- `inc-9` inclusion, **unknown**: Patients with adequate hematologic function, defined as hemoglobin greater than or equal to 8.5 g/dl, WBC greater than or equal to 3,000 mm(3), neutrophils greater than or equal to 1,200 mm(3), platelets greater than or equal to 100,000 mm(3). Reason: The note does not contain complete hematologic laboratory values.
- `inc-10` inclusion, **not_applicable**: Patients must be willing and able to give informed consent. Reason: Informed consent willingness is verified at enrollment.
- `inc-11` inclusion, **unknown**: Women must be post-menopausal, surgically sterile or practicing a medically approved method of contraception. Reason: The note does not mention menopausal status, sterilization, or contraception methods.
- XX `inc-12` inclusion, **not_met**: Patients with liver disease will be excluded. Quote: "The rest of the physical examination is unremarkable.". Reason: The note does not mention liver disease.
- XX `inc-13` inclusion, **not_met**: Patients with history of alcohol or drug abuse within two years of screening, or a history of positive Hepatitis B or Hepatitis C serology, unless vaccinated will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not mention alcohol, drug abuse, or hepatitis serology.
- XX `inc-14` inclusion, **not_met**: Patients with renal insufficiency, defined as creatinine greater than or equal to 2.0 mg/dl will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not provide a creatinine level or mention renal insufficiency.
- XX `inc-15` inclusion, **not_met**: Patients with history of malignancy, except basal cell carcinoma and remote (greater than or equal to 5 years) malignancies in complete remission will be excluded. Quote: "The patient has no prior medical problems". Reason: The note states the patient has no prior medical problems, meaning no history of malignancy.
- XX `inc-16` inclusion, **not_met**: Patients with history of poorly controlled diabetes will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not mention diabetes.
- XX `inc-17` inclusion, **not_met**: Patients with presence or suspicion of active infection, recent serious infection, or chronic/recurrent viral or bacterial infection will be excluded. Quote: "The rest of the physical examination is unremarkable.". Reason: The note does not mention active or recent infections.
- `inc-18` inclusion, **unknown**: Patients with throat culture positive for pathogenic Neisseria species (meningitidis or gonorrhoeae) will be exluded. Subjects with a positive culture may be treated with appropriate antibiotic therapy and retested. Reason: The note does not mention throat culture results.
- `inc-19` inclusion, **unknown** (first not_met): Patients with joint disease or replacement that would interfere with patient's ability to perform muscle testing will be excluded. Reason: The note mentions red papules over joints but does not state joint disease or replacement interfering with muscle testing. [first reading: not met]
- XX `inc-20` inclusion, **not_met**: Patients with any clinically significant medical condition that is likely to interfere with the participation in the study or the evaluation of the study medication's safety profile will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not mention any clinically significant medical condition that would interfere with the study.
- `inc-21` inclusion, **unknown** (first not_met): No patients with known or suspected hereditary complement deficiency will be excluded. Reason: The note does not mention hereditary complement deficiency. [first reading: not met]
- XX `inc-22` inclusion, **not_met**: Patients with history of allergic reaction to murine proteins will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not mention allergy to murine proteins.
- XX `inc-23` inclusion, **not_met**: Patients participating in any other investigational drug trial, or exposure to other investigational agent or device within thirty days prior to screening will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note does not mention participation in any other investigational trial.
- `inc-24` inclusion, **unknown**: Pregnant or breastfeeding patients will be excluded. Reason: The note does not mention whether the patient is pregnant or breastfeeding.
- `inc-25` inclusion, **unknown**: Women intending to conceive during the course of the study, including follow-up period will be excluded. Reason: The note does not mention intent to conceive.
- XX `inc-26` inclusion, **not_met**: Patients with history of HIV, Lyme disease, or other environmentally induced myositis will be excluded. Quote: "The patient has no prior medical problems and takes no medications.". Reason: The note mentions anti-Jo-1 antibodies but does not mention HIV or Lyme disease history.

## 46. trec-202250 NCT00870519 (Expert-eligible, excluded by us)

**Brain Imaging Study in Subjects With Alzheimer Disease in Comparison to Healthy Subjects**

Cause: **Judge misread the rule** (too literal: another name for the same thing), confidence high. The note diagnoses Alzheimer's by the NIA-AA criteria, the 2011 update of the NINCDS-ADRDA criteria the rule names; the judge treated the newer name as a failure.

Note:

> A 70-year-old man comes to the office accompanied by his wife. The patient has experienced progressive memory loss over the last years. He needs help with some of his routine activities, such as paying bills. The patient's wife says, "He used to be such an independent person, but now he needs help with many things, even finding direction to home!" Medical history includes hypertension, hyperlipidemia, and type 2 diabetes mellitus. Family history includes Alzheimer disease in his father. MRI reveals diffuse cortical and hippocampal atrophy. The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Subjects who have a clinical diagnosis of AD will be recruited for this study
The participant is 50 years or older
Written informed consent is obtained
Participants have a clinical diagnosis of probable Alzheimer's disease based on National Institute of Neurological and Communicative Disorders and Stroke/Alzheimer's Disease and Related Disorders Association (NINCDS/ADRDA) criteria
Subjects will have a clinical dementia rating (CDR) assessment score of ≥ 0.5 and < 2.0
Modified Hachinski Ischemia Scale score of ≤ 4
For females, non-child bearing potential or negative urine and blood pregnancy test on day of 123-I MNI-168 injection
Exclusion criteria:
:
The subject has signs or symptoms of another neurodegenerative disease including Parkinson's disease, diffuse Lewy body dementia, or history of significant cerebrovascular disease
The subject has clinically significant abnormal laboratory value and/or clinically significant unstable medical or psychiatric illness
The subject has any disorder that may interfere with drug absorption distribution, metabolism, or excretion (including gastrointestinal surgery)
The subject has evidence of clinically significant gastrointestinal, cardiovascular, hepatic, renal, hematological, neoplastic, endocrine, neurological, immunodeficiency, pulmonary, or other disorder or disease
The subject has participated in another clinical study within the previous 30 days
Clinically significant MRI evidence of vascular disease or alternative neurologic disorder
Pregnancy
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 50 Years or older (trial's age limit) Quote: "70-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **met**: Subjects who have a clinical diagnosis of AD will be recruited for this study Quote: "The diagnosis of AD is made". Reason: The patient has a clinical diagnosis of AD.
- `inc-2` inclusion, **met**: The participant is 50 years or older Quote: "A 70-year-old man". Reason: The patient is 70 years old, which is older than 50.
- `inc-3` inclusion, **not_applicable**: Written informed consent is obtained Reason: Written informed consent is checked at enrollment.
- XX `inc-4` inclusion, **not_met**: Participants have a clinical diagnosis of probable Alzheimer's disease based on National Institute of Neurological and Communicative Disorders and Stroke/Alzheimer's Disease and Related Disorders Association (NINCDS/ADRDA) criteria Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The note states the diagnosis of AD is made using NIA-AA criteria, not the NINCDS/ADRDA criteria required by the rule.
- `inc-5` inclusion, **unknown**: Subjects will have a clinical dementia rating (CDR) assessment score of ≥ 0.5 and < 2.0 Reason: The clinical dementia rating (CDR) assessment score is not mentioned in the note.
- `inc-6` inclusion, **unknown**: Modified Hachinski Ischemia Scale score of ≤ 4 Reason: The Modified Hachinski Ischemia Scale score is not mentioned in the note.
- `inc-7` inclusion, **not_applicable**: For females, non-child bearing potential or negative urine and blood pregnancy test on day of 123-I MNI-168 injection Quote: "70-year-old man". Reason: The rule regarding pregnancy and childbearing potential applies only to females.
- `exc-1` exclusion, **unknown** (first not_met): The subject has signs or symptoms of another neurodegenerative disease including Parkinson's disease, diffuse Lewy body dementia, or history of significant cerebrovascular disease Reason: The note does not report signs or symptoms of another neurodegenerative disease or significant cerebrovascular disease. [changed to unknown: no quote given]
- `exc-2` exclusion, **unknown** (first not_met): The subject has clinically significant abnormal laboratory value and/or clinically significant unstable medical or psychiatric illness Reason: There is no mention of clinically significant abnormal laboratory values or unstable medical or psychiatric illness. [changed to unknown: no quote given]
- `exc-3` exclusion, **unknown** (first not_met): The subject has any disorder that may interfere with drug absorption distribution, metabolism, or excretion (including gastrointestinal surgery) Reason: The note does not mention any disorder that may interfere with drug absorption, distribution, metabolism, or excretion. [changed to unknown: no quote given]
- `exc-4` exclusion, **unknown** (first not_met): The subject has evidence of clinically significant gastrointestinal, cardiovascular, hepatic, renal, hematological, neoplastic, endocrine, neurological, immunodeficiency, pulmonary, or other disorder or disease Reason: The note does not report evidence of clinically significant disorders in the specified organ systems beyond AD. [changed to unknown: no quote given]
- `exc-5` exclusion, **unknown** (first not_met): The subject has participated in another clinical study within the previous 30 days Reason: There is no mention of participation in another clinical study within the previous 30 days. [changed to unknown: no quote given]
- `exc-6` exclusion, **not_met**: Clinically significant MRI evidence of vascular disease or alternative neurologic disorder Quote: "MRI reveals diffuse cortical and hippocampal atrophy.". Reason: The MRI shows atrophy without clinically significant vascular disease or alternative neurologic disorder.
- `exc-7` exclusion, **not_applicable**: Pregnancy Quote: "70-year-old man". Reason: The patient is male, so pregnancy exclusion does not apply.

## 47. trec-202250 NCT01231971 (Expert-eligible, excluded by us)

**Alzheimer's Disease Neuroimaging Initiative 2**

Cause: **Judge misread the rule** (too literal: another name for the same thing), confidence high. The note diagnoses Alzheimer's by the NIA-AA criteria, the 2011 update of the NINCDS-ADRDA criteria the rule names; the judge treated the newer name as a failure.

Note:

> A 70-year-old man comes to the office accompanied by his wife. The patient has experienced progressive memory loss over the last years. He needs help with some of his routine activities, such as paying bills. The patient's wife says, "He used to be such an independent person, but now he needs help with many things, even finding direction to home!" Medical history includes hypertension, hyperlipidemia, and type 2 diabetes mellitus. Family history includes Alzheimer disease in his father. MRI reveals diffuse cortical and hippocampal atrophy. The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.

Trial text as the judge saw it:

```
Inclusion criteria:
inclusion criteria:
Participants will be classified as either normal controls, SMC, EMCI, LMCI or AD participants. General inclusion criteria will apply to all groups, with specific criteria for each group as described below:
General (applies to each category):
Geriatric Depression Scale less than 6.
Age between *55-90 (inclusive). *For normal controls and SMC participants, age must be between 65-90.
Study partner is available who has frequent contact with the participant (e.g. an average of 10 hours per week or more), and can accompany the participant to all clinic visits for the duration of the protocol.
Visual and auditory acuity adequate for neuropsychological testing.
Good general health with no diseases expected to interfere with the study.
Participant is not pregnant, lactating, or of childbearing potential (i.e. women must be two years post-menopausal or surgically sterile).
Willing and able to participate in a longitudinal imaging study.
Hachinski less than or equal to 4.
Completed six grades of education or has a good work history (sufficient to exclude mental retardation).
Must speak English or Spanish fluently.
Willing to undergo repeated MRIs (3Tesla) and at least two PET scans (one FDG and one Amyloid imaging) and no medical contraindications to MRI.
Agrees to collection of blood for Genome Wide Association Studies (GWAS), APOE testing and DNA and RNA banking.
Agrees to collection of blood for biomarker testing.
Agrees to at least one lumbar puncture for the collection of CSF.
Specific inclusion criteria for normal controls:
Participant must be free of memory complaints, verified by a study partner.
Normal memory function score on Wechsler Memory Scale (adjusted for education)
Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive)
Clinical Dementia Rating (CDR) = 0; Memory Box score must be 0
Cognitively normal, based on an absence of significant impairment in cognitive functions or activities of daily living
Stability of Permitted Medications for 4 weeks. In particular, participants may take:
Antidepressants lacking significant anticholinergic side effects
Estrogen replacement therapy is permissible
Gingko biloba is permissible, but discouraged
Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening
Specific inclusion criteria for SMC participants:
Subjects that are self-referrals that have a significant subjective memory concern
Significant memory concern confirmed by a Cognitive Change Index score of more than or equal to 16
Normal memory function score on Wechsler Memory Scale (adjusted for education)
Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive)
Clinical Dementia Rating (CDR) = 0; Memory Box score must be 0
Cognitively normal, based on the absence of significant memory impairment in cognitive function or activities of daily living
Stability of Permitted Medications for 4 weeks. In particular, subjects may take:
Antidepressants lacking significant anticholinergic side effects
Estrogen replacement therapy is permissible
Gingko biloba is permissible, but discouraged
Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening
Specific inclusion criteria for EMCI and LMCI participants:
Participant must have a subjective memory concern as reported by participant, study partner, or clinician
Abnormal memory function score on Wechsler Memory Scale (adjusted for education)
Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive)
Clinical Dementia Rating (CDR) = 0.5; Memory Box score must be at least 0.5
General cognition and functional performance sufficiently preserved such that a diagnosis of AD cannot be made by the site physician at the time of the screening visit
Stability of Permitted Medications for 4 weeks. In particular, participants may take:
Antidepressants lacking significant anticholinergic side effects
Estrogen replacement therapy
Gingko biloba is permissible, but discouraged
Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening
Cholinesterase inhibitors and memantine are allowable if stable for 12 weeks prior to screening
Specific inclusion criteria for AD participants:
Participant must have a subjective memory concern as reported by participant, study partner, or clinician
Abnormal memory function score on Wechsler Memory Scale (adjusted for education)
Mini-Mental State Exam (MMSE) score between 20 and 26 (inclusive)
Clinical Dementia Rating (CDR) = 0.5 or 1.0
National Institute of Neurological and Communicative Diseases and Stroke/Alzheimer's Disease and Related Disorders Association (NINCDS/ADRDA) criteria for probable AD
Stability of Permitted Medications for 4 weeks. In particular, participants may take:
Antidepressants lacking significant anticholinergic side effects
Estrogen replacement therapy
Gingko biloba is permissible, but discouraged
Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening
Cholinesterase inhibitors and memantine are allowable if stable for 12 weeks prior to screening
Specific inclusion criteria for follow-up participants from ADNI1 and ADNI GO:
Must have been enrolled and followed in ADNI1 for at least one year or enrolled in ADNI-GO with original diagnosis of Cognitively Normal (CN), Mild Cognitive Impairment (MCI), or Early Mild Cognitive Impairment (EMCI) regardless of whether a diagnostic conversion has occurred since initial enrollment in ADNI.
Willing and able to continue to participate in an ongoing longitudinal study. A reduced battery of tests is allowable if the participant is not able/willing to complete the full battery.
Study partner is available who has frequent contact with the participant (e.g. an average of 10 hours per week or more), and can accompany the participant to all clinic visits for the duration of the protocol.
Exclusion criteria:
:
General (applies to each category):
Screening/baseline MRI scan with evidence of infection, infarction, or other focal lesions; Participants with multiple lacunes or lacunes in a critical memory structure are excluded
Presence of pacemakers, aneurysm clips, artificial heart valves, ear implants, metal fragments or foreign objects in the eyes, skin or body
Major depression, bipolar disorder as described in Diagnostic and Statistical Manual of Mental Disorders, Fourth Edition (DSM-IV) within the past 1 year
Currently treated with medication for obsessive-compulsive disorder or attention deficit disorder
History of schizophrenia
History of alcohol or substance abuse or dependence within the past 2 years
Any significant systemic illness or unstable medical condition which could lead to difficulty complying with the protocol
Clinically significant abnormalities in B12, or TFTs that might interfere with the study
Residence in skilled nursing facility
Current use of specific psychoactive medications (e.g.,certain antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.); Current use of warfarin or dabigatran (exclusionary for lumbar puncture).
Use of investigational agents one month prior to entry and for the duration of the trial
Participation in clinical studies involving neuropsychological measures being collected more than one time per year
Exclusion for FDG PET scan and amyloid imaging with Florbetapir F 18: Current or recent participation in any procedures involving radioactive agents such that the total radiation dose exposure to the participant in any given year would exceed the limits of annual and total dose commitment set forth in the US Code of Federal Regulations (CFR) Title 21 Section 361.1.
Exceptions to these guidelines may be considered on a case-by-case basis at the discretion of the protocol director
Specific
```

Rules and our verdicts:

- `code-age` inclusion, **met**: Age 55 Years to 90 Years (trial's age limits) Quote: "70-year-old". Reason: Within the trial's age limits.
- `inc-1` inclusion, **unknown**: Participants will be classified as either normal controls, SMC, EMCI, LMCI or AD participants. General inclusion criteria will apply to all groups, with specific criteria for each group as described below: General (applies to each category): (1) Geriatric Depression Scale less than 6. (2) Age between *55-90 (inclusive). *For normal controls and SMC participants, age must be between 65-90. Reason: The note does not state the Geriatric Depression Scale score.
- `inc-2` inclusion, **met**: Study partner is available who has frequent contact with the participant (e.g. an average of 10 hours per week or more), and can accompany the participant to all clinic visits for the duration of the protocol. Quote: "A 70-year-old man comes to the office accompanied by his wife.". Reason: The patient is accompanied by his wife, indicating an available study partner.
- `inc-3` inclusion, **unknown**: Visual and auditory acuity adequate for neuropsychological testing. Reason: The note does not mention visual or auditory acuity.
- `inc-4` inclusion, **unknown**: Good general health with no diseases expected to interfere with the study. Reason: The note does not explicitly state general health status regarding interference with the study.
- `inc-5` inclusion, **not_applicable**: Participant is not pregnant, lactating, or of childbearing potential (i.e. women must be two years post-menopausal or surgically sterile). Quote: "A 70-year-old man". Reason: This rule regarding pregnancy and childbearing potential is not applicable to a male patient.
- `inc-6` inclusion, **unknown**: Willing and able to participate in a longitudinal imaging study. Reason: The note does not mention willingness to participate in a longitudinal imaging study.
- `inc-7` inclusion, **unknown**: Hachinski less than or equal to 4. Reason: The note does not mention a Hachinski score.
- `inc-8` inclusion, **unknown**: Completed six grades of education or has a good work history (sufficient to exclude mental retardation). Reason: The note does not state the level of education completed or work history.
- `inc-9` inclusion, **unknown**: Must speak English or Spanish fluently. Reason: The note does not mention the language spoken by the patient.
- `inc-10` inclusion, **unknown**: Willing to undergo repeated MRIs (3Tesla) and at least two PET scans (one FDG and one Amyloid imaging) and no medical contraindications to MRI. Reason: The note does not mention willingness to undergo repeated MRIs and PET scans.
- `inc-11` inclusion, **unknown**: Agrees to collection of blood for Genome Wide Association Studies (GWAS), APOE testing and DNA and RNA banking. Reason: The note does not mention agreement to blood collection for GWAS, APOE, and banking.
- `inc-12` inclusion, **unknown**: Agrees to collection of blood for biomarker testing. Reason: The note does not mention agreement to blood collection for biomarker testing.
- `inc-13` inclusion, **unknown**: Agrees to at least one lumbar puncture for the collection of CSF. Reason: The note does not mention agreement to a lumbar puncture.
- `inc-14` inclusion, **not_applicable**: (for normal controls) Participant must be free of memory complaints, verified by a study partner. Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-15` inclusion, **not_applicable**: (for normal controls) Normal memory function score on Wechsler Memory Scale (adjusted for education) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-16` inclusion, **not_applicable**: (for normal controls) Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-17` inclusion, **not_applicable**: (for normal controls) Clinical Dementia Rating (CDR) = 0; Memory Box score must be 0 Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-18` inclusion, **not_applicable**: (for normal controls) Cognitively normal, based on an absence of significant impairment in cognitive functions or activities of daily living Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-19` inclusion, **not_applicable**: (for normal controls) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Antidepressants lacking significant anticholinergic side effects Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-20` inclusion, **not_applicable**: (for normal controls) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Estrogen replacement therapy is permissible Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-21` inclusion, **not_applicable**: (for normal controls) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Gingko biloba is permissible, but discouraged Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-22` inclusion, **not_applicable**: (for normal controls) Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to normal controls, whereas the patient has AD.
- `inc-23` inclusion, **not_applicable**: (for SMC participants) Subjects that are self-referrals that have a significant subjective memory concern Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-24` inclusion, **not_applicable**: (for SMC participants) Significant memory concern confirmed by a Cognitive Change Index score of more than or equal to 16 Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-25` inclusion, **not_applicable**: (for SMC participants) Normal memory function score on Wechsler Memory Scale (adjusted for education) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-26` inclusion, **not_applicable**: (for SMC participants) Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-27` inclusion, **not_applicable**: (for SMC participants) Clinical Dementia Rating (CDR) = 0; Memory Box score must be 0 Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-28` inclusion, **not_applicable**: (for SMC participants) Cognitively normal, based on the absence of significant memory impairment in cognitive function or activities of daily living Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-29` inclusion, **not_applicable**: (for SMC participants) Stability of Permitted Medications for 4 weeks. In particular, subjects may take: Antidepressants lacking significant anticholinergic side effects Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-30` inclusion, **not_applicable**: (for SMC participants) Stability of Permitted Medications for 4 weeks. In particular, subjects may take: Estrogen replacement therapy is permissible Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-31` inclusion, **not_applicable**: (for SMC participants) Stability of Permitted Medications for 4 weeks. In particular, subjects may take: Gingko biloba is permissible, but discouraged Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-32` inclusion, **not_applicable**: (for SMC participants) Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to SMC participants, whereas the patient has AD.
- `inc-33` inclusion, **not_applicable**: (for EMCI and LMCI participants) Participant must have a subjective memory concern as reported by participant, study partner, or clinician Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-34` inclusion, **not_applicable**: (for EMCI and LMCI participants) Abnormal memory function score on Wechsler Memory Scale (adjusted for education) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-35` inclusion, **not_applicable**: (for EMCI and LMCI participants) Mini-Mental State Exam (MMSE) score between 24 and 30 (inclusive) Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-36` inclusion, **not_applicable**: (for EMCI and LMCI participants) Clinical Dementia Rating (CDR) = 0.5; Memory Box score must be at least 0.5 Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-37` inclusion, **not_applicable**: (for EMCI and LMCI participants) General cognition and functional performance sufficiently preserved such that a diagnosis of AD cannot be made by the site physician at the time of the screening visit Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-38` inclusion, **not_applicable**: (for EMCI and LMCI participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Antidepressants lacking significant anticholinergic side effects Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-39` inclusion, **not_applicable**: (for EMCI and LMCI participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Estrogen replacement therapy Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-40` inclusion, **not_applicable**: (for EMCI and LMCI participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Gingko biloba is permissible, but discouraged Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-41` inclusion, **not_applicable**: (for EMCI and LMCI participants) Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-42` inclusion, **not_applicable**: (for EMCI and LMCI participants) Cholinesterase inhibitors and memantine are allowable if stable for 12 weeks prior to screening Quote: "The diagnosis of AD is made". Reason: This inclusion criterion applies to EMCI and LMCI participants, whereas the patient has AD.
- `inc-43` inclusion, **met**: (for AD participants) Participant must have a subjective memory concern as reported by participant, study partner, or clinician Quote: "The patient has experienced progressive memory loss over the last years.". Reason: The note confirms a subjective memory concern reported for the patient.
- `inc-44` inclusion, **unknown**: (for AD participants) Abnormal memory function score on Wechsler Memory Scale (adjusted for education) Reason: The note does not report a Wechsler Memory Scale score.
- `inc-45` inclusion, **unknown**: (for AD participants) Mini-Mental State Exam (MMSE) score between 20 and 26 (inclusive) Reason: The note does not mention an MMSE score.
- `inc-46` inclusion, **unknown**: (for AD participants) Clinical Dementia Rating (CDR) = 0.5 or 1.0 Reason: The note does not mention a Clinical Dementia Rating score.
- XX `inc-47` inclusion, **not_met**: (for AD participants) National Institute of Neurological and Communicative Diseases and Stroke/Alzheimer's Disease and Related Disorders Association (NINCDS/ADRDA) criteria for probable AD Quote: "The diagnosis of AD is made using the National Institute on Aging and the Alzheimer's Association (NIA-AA) criteria.". Reason: The note states the diagnosis of AD was made using NIA-AA criteria rather than NINCDS/ADRDA criteria.
- `inc-48` inclusion, **unknown**: (for AD participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Antidepressants lacking significant anticholinergic side effects Reason: The note does not mention the use of antidepressants.
- `inc-49` inclusion, **unknown**: (for AD participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Estrogen replacement therapy Reason: The note does not mention estrogen replacement therapy.
- `inc-50` inclusion, **unknown**: (for AD participants) Stability of Permitted Medications for 4 weeks. In particular, participants may take: Gingko biloba is permissible, but discouraged Reason: The note does not mention Gingko biloba use.
- `inc-51` inclusion, **unknown**: (for AD participants) Washout from psychoactive medication (e.g., excluded antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.) for at least 4 weeks prior to screening Reason: The note does not provide details on psychoactive medication washout.
- `inc-52` inclusion, **unknown**: (for AD participants) Cholinesterase inhibitors and memantine are allowable if stable for 12 weeks prior to screening Reason: The note does not mention the use of cholinesterase inhibitors or memantine.
- `inc-53` inclusion, **not_applicable**: (for follow-up participants from ADNI1 and ADNI GO) Must have been enrolled and followed in ADNI1 for at least one year or enrolled in ADNI-GO with original diagnosis of Cognitively Normal (CN), Mild Cognitive Impairment (MCI), or Early Mild Cognitive Impairment (EMCI) regardless of whether a diagnostic conversion has occurred since initial enrollment in ADNI. Quote: "The diagnosis of AD is made". Reason: This inclusion criterion is for follow-up participants from ADNI1 and ADNI GO.
- `inc-54` inclusion, **not_applicable**: (for follow-up participants from ADNI1 and ADNI GO) Willing and able to continue to participate in an ongoing longitudinal study. A reduced battery of tests is allowable if the participant is not able/willing to complete the full battery. Quote: "The diagnosis of AD is made". Reason: This inclusion criterion is for follow-up participants from ADNI1 and ADNI GO.
- `inc-55` inclusion, **not_applicable**: (for follow-up participants from ADNI1 and ADNI GO) Study partner is available who has frequent contact with the participant (e.g. an average of 10 hours per week or more), and can accompany the participant to all clinic visits for the duration of the protocol. Quote: "The diagnosis of AD is made". Reason: This inclusion criterion is for follow-up participants from ADNI1 and ADNI GO.
- `exc-1` exclusion, **not_met**: General (applies to each category): Screening/baseline MRI scan with evidence of infection, infarction, or other focal lesions; Participants with multiple lacunes or lacunes in a critical memory structure are excluded Quote: "MRI reveals diffuse cortical and hippocampal atrophy.". Reason: The MRI shows atrophy without evidence of infection, infarction, or focal lesions.
- `exc-2` exclusion, **unknown**: Presence of pacemakers, aneurysm clips, artificial heart valves, ear implants, metal fragments or foreign objects in the eyes, skin or body Reason: The note does not mention pacemakers or metal implants.
- `exc-3` exclusion, **unknown**: Major depression, bipolar disorder as described in Diagnostic and Statistical Manual of Mental Disorders, Fourth Edition (DSM-IV) within the past 1 year Reason: The note does not mention major depression or bipolar disorder.
- `exc-4` exclusion, **unknown**: Currently treated with medication for obsessive-compulsive disorder or attention deficit disorder Reason: The note does not mention medication for OCD or ADHD.
- `exc-5` exclusion, **unknown**: History of schizophrenia Reason: The note does not mention a history of schizophrenia.
- `exc-6` exclusion, **unknown**: History of alcohol or substance abuse or dependence within the past 2 years Reason: The note does not mention a history of alcohol or substance abuse.
- `exc-7` exclusion, **not_met**: Any significant systemic illness or unstable medical condition which could lead to difficulty complying with the protocol Quote: "Medical history includes hypertension, hyperlipidemia, and type 2 diabetes mellitus.". Reason: The patient has stable chronic conditions, but no significant unstable systemic illness causing compliance issues.
- `exc-8` exclusion, **unknown**: Clinically significant abnormalities in B12, or TFTs that might interfere with the study Reason: The note does not provide B12 or thyroid function test results.
- `exc-9` exclusion, **unknown**: Residence in skilled nursing facility Reason: The note does not state the patient's residence facility.
- `exc-10` exclusion, **unknown**: Current use of specific psychoactive medications (e.g.,certain antidepressants, neuroleptics, chronic anxiolytics or sedative hypnotics, etc.); Current use of warfarin or dabigatran (exclusionary for lumbar puncture). Reason: The note does not list all current medications regarding psychoactives or anticoagulants.
- `exc-11` exclusion, **unknown**: Use of investigational agents one month prior to entry and for the duration of the trial Reason: The note does not mention investigational agents.
- `exc-12` exclusion, **unknown**: Participation in clinical studies involving neuropsychological measures being collected more than one time per year Reason: The note does not mention participation in other clinical studies.
- `exc-13` exclusion, **unknown**: Exclusion for FDG PET scan and amyloid imaging with Florbetapir F 18: Current or recent participation in any procedures involving radioactive agents such that the total radiation dose exposure to the participant in any given year would exceed the limits of annual and total dose commitment set forth in the US Code of Federal Regulations (CFR) Title 21 Section 361.1. Reason: The note does not mention recent exposure to radioactive agents.
- `exc-14` exclusion, **not_applicable**: Exceptions to these guidelines may be considered on a case-by-case basis at the discretion of the protocol director Quote: "The diagnosis of AD is made". Reason: This is a administrative rule for protocol exceptions rather than a patient clinical condition.
- `exc-15` exclusion, **not_applicable**: Specific Quote: "The diagnosis of AD is not made". Reason: This is a header placeholder with no specific criteria.


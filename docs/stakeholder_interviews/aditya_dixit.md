# TrialSieve — Stakeholder Interview Summary

**Date:** December 7, 2026  
**Interviewee:** Aditya Dixit, Data Scientist at Mount Sinai  
**Interviewer:** Nazgul Maksutkhan  
**Research area:** Clinical AI, prostate cancer screening and surveillance

## Objective

Get feedback on TrialSieve's usefulness, technical challenges, and potential adoption in healthcare.

## Key Findings

### Product Feedback

- Aditya found the idea promising and potentially useful.
- He recommended improving model performance before focusing on clinical workflow integration.
- He suggested two potential customer groups:
  - Hospitals looking to match patients with clinical trials.
  - Pharmaceutical companies looking to identify eligible participants for their trials.

### Ranking and Model Performance

- Explore cancer-specific models instead of using one model for all cancer types.
- Different cancer types may require different clinical variables for eligibility assessment.
- Cancer-specific models could also better fit hospital departments, which often conduct their own clinical studies.

### Data and Evaluation

- The limited dataset size is a concern.
- Explore additional public datasets for development and validation.
- Report sensitivity, PPV, NPV, and confusion matrix counts (TP, TN, FP, FN).
- Pay particular attention to missed eligible patients.

### Deployment Challenges

- Accessing patient data from electronic health records (EHRs) is a major challenge for deployment at scale.
- Patient data should be de-identified before being processed by AI models.
- Access to hospital data would likely require a formal research collaboration or data-sharing agreement.

## Next Steps

- Explore cancer-specific ranking strategies.
- Look for additional public datasets.
- Expand evaluation metrics.
- Improve model performance before considering clinical deployment.
- Explore pharmaceutical companies as potential customers.
- Interview clinical research coordinators to better understand screening workflows.

## Follow-up

Aditya offered further technical support and potential connections to Mount Sinai's AI department and Tisch Cancer Institute.

## Limitations

Aditya works on clinical AI models but is not directly involved in clinical trial screening or recruitment. His feedback reflects a clinical AI perspective rather than firsthand experience with clinical trial screening workflows.
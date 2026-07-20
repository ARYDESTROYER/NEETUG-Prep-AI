from __future__ import annotations

from .schema import (
    CognitiveLevel,
    EvidenceSpec,
    QuestionSpec,
    QuestionStyle,
    evidence,
    q,
    retarget_question,
)

EVIDENCE: tuple[EvidenceSpec, ...] = (
    evidence(
        "fm-postmortem-changes",
        "Evaluation of Postmortem Changes",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK554464/",
        "Early postmortem changes: algor mortis, livor mortis, rigor mortis, and limits of postmortem-interval estimation",
    ),
    evidence(
        "fm-carbon-monoxide",
        "Carbon Monoxide Toxicity",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK430740/",
        "Evaluation and treatment: co-oximetry, limitations of PaO2, and immediate high-concentration oxygen",
    ),
    evidence(
        "cm-diagnostic-accuracy",
        "Principles of Epidemiology, Lesson 5, Appendix A",
        "US Centers for Disease Control and Prevention",
        "https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson5/appendixa.html",
        "Two-by-two tables and calculation of sensitivity, specificity, positive predictive value, and negative predictive value",
    ),
    evidence(
        "cm-effect-measures",
        "Principles of Epidemiology, Lesson 3, Section 5",
        "US Centers for Disease Control and Prevention",
        "https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson3/section5.html",
        "Measures of association: risk ratio, odds ratio, and risk difference",
    ),
    evidence(
        "cm-study-design",
        "Principles of Epidemiology, Lesson 6, Section 2",
        "US Centers for Disease Control and Prevention",
        "https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson6/section2.html",
        "Analytic epidemiology in field investigations: retrospective cohort and case-control studies",
    ),
    evidence(
        "cm-screening-bias",
        "Assessment of Cancer Screening: A Primer",
        "NCBI Bookshelf / National Cancer Institute",
        "https://www.ncbi.nlm.nih.gov/books/NBK550219/",
        "Behind the scenes: lead time, length-weighted sampling, and overdiagnosis",
    ),
    evidence(
        "cm-secondary-attack-rate",
        "Principles of Epidemiology, Lesson 3, Section 2",
        "US Centers for Disease Control and Prevention",
        "https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson3/section2.html",
        "Secondary attack rate definition, denominator, and worked calculation",
    ),
    evidence(
        "cm-immunization-monitoring",
        "Inequality Monitoring in Immunization: A Step-by-Step Manual",
        "World Health Organization",
        "https://iris.who.int/bitstream/handle/10665/329535/9789241516532-eng.pdf",
        "Step 1: DTP1-DTP3 dropout and vaccination-coverage indicators",
    ),
    evidence(
        "med-acute-coronary-syndromes",
        "2023 ESC Guidelines for the Management of Acute Coronary Syndromes",
        "European Society of Cardiology",
        "https://www.escardio.org/guidelines/clinical-practice-guidelines/all-esc-practice-guidelines/acute-coronary-syndromes/",
        "Initial diagnosis, antithrombotic treatment, risk stratification, and reperfusion strategy",
    ),
    evidence(
        "med-adult-bradycardia",
        "Adult Bradycardia With a Pulse Algorithm",
        "American Heart Association",
        "https://www.heart.org/-/media/CPR-Files/CPR-Guidelines-Files/2025-Algorithms/Algorithm-ACLS-Bradycardia-250514.pdf",
        "Cardiopulmonary compromise, atropine, transcutaneous pacing, vasoactive infusions, and expert consultation",
    ),
    evidence(
        "med-septic-shock",
        "Surviving Sepsis Campaign: International Guidelines for Management of Sepsis and Septic Shock 2026",
        "Society of Critical Care Medicine",
        "https://sccm.org/clinical-resources/guidelines/guidelines/"
        "surviving-sepsis-campaign-international-guidelines-for-management-of-sepsis-and-septic-shock-2026",
        "Hemodynamic recommendations: individualized fluid resuscitation and norepinephrine as first-line "
        "vasopressor in septic shock",
    ),
    evidence(
        "med-adrenal-crisis",
        "Diagnosis and Treatment of Primary Adrenal Insufficiency",
        "Endocrine Society",
        "https://www.endocrine.org/clinical-practice-guidelines/primary-adrenal-insufficiency",
        "Recommendations 1.1-1.3 and 4.1: suspected adrenal crisis, parenteral hydrocortisone, and fluid resuscitation",
    ),
    evidence(
        "med-anaphylaxis",
        "Emergency Treatment of Anaphylactic Reactions: Guidelines for Healthcare Providers",
        "Resuscitation Council UK",
        "https://www.resus.org.uk/library/additional-guidance/guidance-anaphylaxis/emergency-treatment-anaphylactic-reactions",
        "Recognition and first-line intramuscular adrenaline with early crystalloid resuscitation",
    ),
    evidence(
        "med-dka",
        "Hyperglycemic Crises in Adults With Diabetes: A Consensus Report",
        "American Diabetes Association / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC11272983/",
        "Potassium replacement, insulin and dextrose sequencing, and biochemical resolution of diabetic ketoacidosis",
    ),
    evidence(
        "med-hyperkalaemia",
        "Clinical Practice Guideline: Treatment of Acute Hyperkalaemia in Adults",
        "UK Kidney Association",
        "https://guidelines.ukkidney.org/hyperkalaemia/",
        "Hospital management: cardiac protection, intracellular potassium shift, monitoring, and potassium removal",
    ),
    evidence(
        "med-tb-diagnosis",
        "WHO Consolidated Guidelines on Tuberculosis: Module 3—Diagnosis",
        "World Health Organization",
        "https://www.who.int/publications/i/item/9789240107984",
        "Initial low-complexity automated nucleic-acid amplification testing, including CSF Xpert MTB/RIF "
        "Ultra for tuberculous meningitis, and follow-on rifampicin-resistance testing",
    ),
    evidence(
        "med-acute-ischaemic-stroke",
        "2026 Guideline for the Early Management of Patients With Acute Ischemic Stroke",
        "American Heart Association / American Stroke Association",
        "https://www.stroke.org/en/professionals/stroke-resource-library/acute-ischemic-stroke-resources",
        "Eligibility for intravenous thrombolysis, imaging-selected treatment, and endovascular thrombectomy",
    ),
    evidence(
        "med-sbp",
        "Diagnosis, Evaluation and Management of Ascites, Spontaneous Bacterial Peritonitis and Hepatorenal Syndrome",
        "American Association for the Study of Liver Diseases",
        "https://www.aasld.org/practice-guidelines/diagnosis-evaluation-and-management-ascites-spontaneous-bacterial-peritonitis",
        "Practice guidance: diagnostic paracentesis, spontaneous bacterial peritonitis treatment, and recurrence prevention",
    ),
    evidence(
        "med-thyroid-storm",
        "2016 Guidelines for Diagnosis and Management of Hyperthyroidism and Other Causes of Thyrotoxicosis",
        "American Thyroid Association",
        "https://www.thyroid.org/guidelines-hyperthyroidism-thyrotoxicosis/",
        "Thyroid storm: multimodal treatment with beta blockade, thionamide, iodide, glucocorticoid, and supportive care",
    ),
    evidence(
        "ped-imci-dehydration",
        "Integrated Management of Childhood Illness: Chart Booklet",
        "World Health Organization",
        "https://cdn.who.int/media/docs/default-source/mca-documents/child/imci-integrated-management-of-childhood-illness/imci-in-service-training/imci-chart-booklet.pdf",
        "Diarrhoea classification and Plan C treatment for severe dehydration",
    ),
    evidence(
        "ped-neonatal-resuscitation",
        "2025 AHA/AAP Guidelines: Part 5—Neonatal Resuscitation",
        "American Heart Association / American Academy of Pediatrics",
        "https://cpr.heart.org/en/resuscitation-science/cpr-and-ecc-guidelines/neonatal-resuscitation",
        "Ventilation for apnea or persistent bradycardia and chest compressions after effective ventilation",
    ),
    evidence(
        "ped-imci-pneumonia",
        "Integrated Management of Childhood Illness: Chart Booklet",
        "World Health Organization",
        "https://cdn.who.int/media/docs/default-source/mca-documents/child/imci-integrated-management-of-childhood-illness/imci-in-service-training/imci-chart-booklet.pdf",
        "Cough or difficult breathing: danger signs, severe pneumonia classification, oxygen, and referral",
    ),
    evidence(
        "psych-depression-suicide-risk",
        "Depression in Adults: Treatment and Management",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/NG222/chapter/recommendations",
        "Recommendations 1.2.9-1.2.12 and 1.4.22: urgent referral, risk management, and early review",
    ),
    evidence(
        "psych-clozapine",
        "Psychosis and Schizophrenia in Adults: Prevention and Management",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/Guidance/CG178/chapter/recommendations",
        "Recommendation 1.5.7.2: clozapine after two adequate antipsychotic trials",
    ),
    evidence(
        "derm-leprosy",
        "Leprosy",
        "World Health Organization",
        "https://www.who.int/en/news-room/fact-sheets/detail/leprosy",
        "Diagnosis: three cardinal signs and peripheral-nerve involvement",
    ),
    evidence(
        "derm-scabies",
        "Scabies",
        "World Health Organization",
        "https://www.who.int/news-room/fact-sheets/detail/scabies",
        "Diagnosis, treatment, post-treatment itch, and simultaneous household treatment",
    ),
)


_BASE_QUESTIONS: tuple[QuestionSpec, ...] = (
    q(
        slug="mock-v1-059-postmortem-lividity-body-moved",
        subject="forensic-medicine",
        domain=("forensic-medicine-practice", "Forensic Medicine Practice"),
        topic=("postmortem-change-interpretation", "Postmortem Change Interpretation"),
        concept=("postmortem-interval-reasoning", "Postmortem Interval Reasoning"),
        objective="Integrate multiple postmortem findings to infer events and express time-since-death conclusions with appropriate uncertainty.",
        stem=(
            "A body is found supine at 06:00. Fixed violaceous lividity is most intense over the anterior chest and face, "
            "while the back is relatively pale. No pressure-producing object lies beneath the front of the body. Which "
            "interpretation best reconciles the scene and the postmortem finding?"
        ),
        options=(
            "The person died from positional asphyxia while supine",
            "The pattern proves death occurred exactly 12 hours earlier",
            "The body was probably prone while lividity developed and was moved after it became fixed",
            "The anterior discoloration is diagnostic of carbon monoxide poisoning",
        ),
        correct=2,
        explanation=(
            "Dependent lividity reflects gravitational pooling after circulation stops. In a supine body it should be "
            "posterior, so fixed anterior lividity indicates that the body was probably prone during development of "
            "lividity and was repositioned after fixation. Lividity supports reconstruction but neither identifies a "
            "specific cause of death nor gives an exact postmortem interval by itself."
        ),
        rationales=(
            "Positional asphyxia requires scene and autopsy evidence of respiratory compromise; the distribution of lividity alone does not establish it.",
            "Fixation varies with temperature, physiology, and other conditions, so no exact hour-of-death claim follows from this sign.",
            "This correctly links fixed dependent pooling in the former prone position with later movement into the observed supine position.",
            "Carbon monoxide may alter the colour of lividity, but an anterior distribution is governed by body position and is not diagnostic of the toxin.",
        ),
        evidence="fm-postmortem-changes",
        difficulty="0.61",
        seconds=80,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-060-postmortem-rigor-mechanism",
        subject="forensic-medicine",
        domain=("forensic-medicine-practice", "Forensic Medicine Practice"),
        topic=("postmortem-change-interpretation", "Postmortem Change Interpretation"),
        concept=("postmortem-interval-reasoning", "Postmortem Interval Reasoning"),
        objective="Integrate multiple postmortem findings to infer events and express time-since-death conclusions with appropriate uncertainty.",
        stem=(
            "During an autopsy, the examiner demonstrates generalized postmortem muscular stiffness without evidence "
            "of heat stiffening or cadaveric spasm. Which biochemical change most directly produces this finding?"
        ),
        options=(
            "Persistent calcium sequestration into the sarcoplasmic reticulum",
            "Proteolytic destruction of all actin filaments immediately after death",
            "Continued oxidative phosphorylation despite circulatory arrest",
            "ATP depletion preventing separation of actin-myosin cross-bridges",
        ),
        correct=3,
        explanation=(
            "Rigor mortis develops when ATP production stops and existing ATP is depleted. Calcium leaks into the "
            "sarcoplasm, actin-myosin cross-bridges form, and the lack of ATP prevents their detachment. Later, "
            "proteolysis breaks down contractile proteins and rigor resolves."
        ),
        rationales=(
            "Postmortem calcium is not efficiently resequestered; its cytosolic presence promotes contraction rather than relaxation.",
            "Proteolysis contributes to resolution of rigor, not its initial development, and it is not instantaneous.",
            "Oxidative phosphorylation fails after oxygen delivery and cellular respiration cease.",
            "Without ATP, myosin heads cannot detach from actin, producing the characteristic fixed stiffness of rigor mortis.",
        ),
        evidence="fm-postmortem-changes",
        difficulty="0.39",
        seconds=55,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="mock-v1-061-postmortem-interval-uncertainty",
        subject="forensic-medicine",
        domain=("forensic-medicine-practice", "Forensic Medicine Practice"),
        topic=("postmortem-change-interpretation", "Postmortem Change Interpretation"),
        concept=("postmortem-interval-reasoning", "Postmortem Interval Reasoning"),
        objective="Integrate multiple postmortem findings to infer events and express time-since-death conclusions with appropriate uncertainty.",
        stem=(
            "An unclothed body is recovered from a cool room. Core temperature, lividity, rigor, room temperature, "
            "body habitus, and scene history are available. What is the most defensible way to report the estimated "
            "time since death?"
        ),
        options=(
            "Synthesize all findings and report a qualified interval, documenting factors that could shift the estimate",
            "Use core temperature alone and report the result to the nearest minute",
            "Use rigor alone because its sequence is unaffected by environment",
            "Average three textbook time points and omit scene conditions from the report",
        ),
        correct=0,
        explanation=(
            "No single postmortem change acts as a precise clock. Cooling, lividity, and rigor are influenced by ambient "
            "temperature, clothing, body composition, illness, activity before death, and measurement conditions. A "
            "forensically responsible opinion integrates independent observations, provides a range, and makes the "
            "sources of uncertainty explicit."
        ),
        rationales=(
            "This integrates concordant and discordant evidence while communicating the unavoidable uncertainty in postmortem-interval estimation.",
            "Temperature models rely on assumptions and measurement conditions; false minute-level precision is not supportable.",
            "Onset and resolution of rigor vary with temperature, exertion, illness, and other factors.",
            "Textbook averages cannot replace case-specific observations, and omitting scene conditions conceals important limitations.",
        ),
        evidence="fm-postmortem-changes",
        difficulty="0.58",
        seconds=75,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-062-carbon-monoxide-normal-pao2",
        subject="forensic-medicine",
        domain=("forensic-toxicology", "Forensic Toxicology"),
        topic=("carbon-monoxide-poisoning", "Carbon Monoxide Poisoning"),
        concept=(
            "carbon-monoxide-recognition-management",
            "Carbon Monoxide Recognition and Immediate Management",
        ),
        objective="Recognize carbon monoxide poisoning despite misleading routine oxygen measurements and initiate confirmatory testing and oxygen therapy.",
        stem=(
            "Three family members develop headache, nausea, and confusion overnight while using a fuel-burning heater. "
            "One has an arterial PaO2 of 96 mmHg. Which test is most appropriate to confirm the suspected toxic exposure?"
        ),
        options=(
            "Standard pulse oximetry repeated after walking",
            "Blood co-oximetry for carboxyhemoglobin",
            "Serum methemoglobin measured by a routine chemistry analyser",
            "Venous lactate alone, with no haemoglobin-species measurement",
        ),
        correct=1,
        explanation=(
            "Carbon monoxide binds haemoglobin and impairs oxygen carriage and release, but dissolved oxygen—and "
            "therefore PaO2—may remain normal. Conventional pulse oximetry cannot reliably distinguish "
            "oxyhaemoglobin from carboxyhaemoglobin. Co-oximetry directly measures haemoglobin species and is the "
            "appropriate confirmatory test in this exposure pattern."
        ),
        rationales=(
            "Conventional pulse oximetry can appear reassuring because it does not reliably separate carboxyhaemoglobin from oxyhaemoglobin.",
            "Co-oximetry quantifies carboxyhaemoglobin and directly addresses the suspected mechanism despite a normal PaO2.",
            "Methemoglobinaemia is a different dyshemoglobinaemia and is not the expected result of heater-related carbon monoxide exposure.",
            "Lactate may reflect tissue hypoxia and severity but is nonspecific and does not confirm carbon monoxide binding.",
        ),
        evidence="fm-carbon-monoxide",
        difficulty="0.46",
        seconds=65,
        style=QuestionStyle.DATA_INTERPRETATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-063-carbon-monoxide-immediate-treatment",
        subject="forensic-medicine",
        domain=("forensic-toxicology", "Forensic Toxicology"),
        topic=("carbon-monoxide-poisoning", "Carbon Monoxide Poisoning"),
        concept=(
            "carbon-monoxide-recognition-management",
            "Carbon Monoxide Recognition and Immediate Management",
        ),
        objective="Recognize carbon monoxide poisoning despite misleading routine oxygen measurements and initiate confirmatory testing and oxygen therapy.",
        stem=(
            "A garage worker is rescued after running an engine in an enclosed space. He is confused and tachycardic, "
            "and carbon monoxide poisoning is strongly suspected. Blood for co-oximetry has just been drawn. What is "
            "the best immediate treatment while further severity assessment proceeds?"
        ),
        options=(
            "Wait for the carboxyhemoglobin result before giving oxygen",
            "Give intravenous sodium bicarbonate as the specific antidote",
            "Give high-concentration oxygen by a tight-fitting non-rebreather mask",
            "Induce emesis to prevent further toxin absorption",
        ),
        correct=2,
        explanation=(
            "A compatible exposure with neurologic symptoms warrants immediate removal from the source and "
            "high-concentration oxygen; treatment should not wait for the laboratory value. Oxygen accelerates "
            "dissociation of carbon monoxide from haemoglobin. Hyperbaric-oxygen consultation may follow for selected "
            "severe cases, but it does not replace prompt normobaric oxygen."
        ),
        rationales=(
            "Delaying oxygen prolongs tissue hypoxia; the sample can be obtained without withholding treatment.",
            "Bicarbonate is not a carbon monoxide antidote and is not routinely indicated solely for this exposure.",
            "Immediate high-concentration oxygen is the correct first treatment and reduces carboxyhaemoglobin elimination time.",
            "Carbon monoxide is inhaled, so gastrointestinal decontamination and emesis have no role.",
        ),
        evidence="fm-carbon-monoxide",
        difficulty="0.35",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-064-screening-sensitivity-calculation",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("diagnostic-test-evaluation", "Diagnostic Test Evaluation"),
        concept=("sensitivity-specificity-calculation", "Sensitivity and Specificity Calculation"),
        objective="Construct and interpret a two-by-two table to calculate sensitivity and specificity from validation data.",
        stem=(
            "A new screening test is compared with a reference standard in 500 people. Among 100 people with disease, "
            "90 test positive. Among 400 without disease, 80 test positive. What is the sensitivity of the new test?"
        ),
        options=("18%", "75%", "80%", "90%"),
        correct=3,
        explanation=(
            "Sensitivity is the proportion of people with disease who test positive: true positives divided by all "
            "people with disease. Here, 90 of 100 diseased participants test positive, so sensitivity is 90/100 = 90%. "
            "The 80 false positives belong in specificity and predictive-value calculations, not the sensitivity denominator."
        ),
        rationales=(
            "Eighteen percent is 90 divided by the entire sample and is not a conditional measure among diseased people.",
            "Seventy-five percent does not follow from the disease-positive row of the table.",
            "Eighty percent is the number of false positives expressed against the diseased count, which mixes table cells incorrectly.",
            "Ninety true positives among 100 people with disease gives a sensitivity of 90%.",
        ),
        evidence="cm-diagnostic-accuracy",
        difficulty="0.36",
        seconds=70,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-065-screening-specificity-calculation",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("diagnostic-test-evaluation", "Diagnostic Test Evaluation"),
        concept=("sensitivity-specificity-calculation", "Sensitivity and Specificity Calculation"),
        objective="Construct and interpret a two-by-two table to calculate sensitivity and specificity from validation data.",
        stem=(
            "In a validation study, 240 participants do not have the target disease. The test is negative in 216 of "
            "them and positive in 24. What is the specificity?"
        ),
        options=("90%", "10%", "80%", "92%"),
        correct=0,
        explanation=(
            "Specificity conditions on absence of disease: true negatives divided by true negatives plus false "
            "positives. The denominator is all 240 disease-free participants, and 216 are true negatives. Therefore, "
            "specificity = 216/240 = 0.90, or 90%."
        ),
        rationales=(
            "This is the correct calculation: 216 true negatives divided by 240 participants without disease.",
            "Ten percent is the false-positive proportion, the complement of specificity in the disease-free group.",
            "Eighty percent would require 192 true negatives and is not supported by the data.",
            "Ninety-two percent results from an incorrect denominator or rounding; the exact ratio is 90%.",
        ),
        evidence="cm-diagnostic-accuracy",
        difficulty="0.34",
        seconds=65,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-066-predictive-value-higher-prevalence",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("diagnostic-test-evaluation", "Diagnostic Test Evaluation"),
        concept=("prevalence-predictive-values", "Effect of Prevalence on Predictive Values"),
        objective="Predict how changing pretest prevalence alters positive and negative predictive values when sensitivity and specificity are fixed.",
        stem=(
            "The same test, with unchanged sensitivity and specificity, is used first in a low-risk community and then "
            "in a specialist clinic where the target disease is much more prevalent. Which change is expected in the clinic?"
        ),
        options=(
            "Both sensitivity and specificity must increase",
            "Positive predictive value increases",
            "Positive predictive value decreases while sensitivity increases",
            "Negative predictive value increases because disease is more common",
        ),
        correct=1,
        explanation=(
            "With test characteristics held constant, a higher pretest prevalence increases the proportion of positive "
            "results that are true positives, so positive predictive value rises. Conversely, negative predictive value "
            "generally falls because a negative result occurs in a population with more disease. Sensitivity and "
            "specificity are treated as fixed in this comparison."
        ),
        rationales=(
            "Sensitivity and specificity are stipulated to be unchanged; prevalence primarily changes predictive values.",
            "A positive result is more likely to represent true disease in the higher-prevalence clinic population.",
            "The direction for positive predictive value is wrong, and sensitivity is not being changed.",
            "Negative predictive value generally decreases, not increases, as prevalence rises.",
        ),
        evidence="cm-diagnostic-accuracy",
        difficulty="0.48",
        seconds=65,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-067-predictive-value-lower-prevalence",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("diagnostic-test-evaluation", "Diagnostic Test Evaluation"),
        concept=("prevalence-predictive-values", "Effect of Prevalence on Predictive Values"),
        objective="Predict how changing pretest prevalence alters positive and negative predictive values when sensitivity and specificity are fixed.",
        stem=(
            "A rapid test is moved from a symptomatic referral population to universal screening of a population in "
            "which the disease is rare. Its sensitivity and specificity remain unchanged. Which paired change is most likely?"
        ),
        options=(
            "Positive and negative predictive values both fall",
            "Positive predictive value rises and negative predictive value falls",
            "Positive predictive value falls and negative predictive value rises",
            "Neither predictive value changes because the assay is unchanged",
        ),
        correct=2,
        explanation=(
            "Lower prevalence reduces the prior probability that a positive result is a true positive, decreasing "
            "positive predictive value. At the same time, a negative result is even more likely to be a true negative, "
            "so negative predictive value increases. The assay can be analytically identical while its predictive "
            "meaning changes across populations."
        ),
        rationales=(
            "Negative predictive value normally rises in a lower-prevalence population, so both do not fall.",
            "This reverses both expected directions.",
            "This correctly describes the opposing effects of lower prevalence on positive and negative predictive values.",
            "Predictive values incorporate pretest prevalence and therefore change even when the assay characteristics do not.",
        ),
        evidence="cm-diagnostic-accuracy",
        difficulty="0.52",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-068-risk-difference-calculation",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("measures-of-association", "Measures of Association"),
        concept=("risk-ratio-risk-difference", "Risk Ratio and Risk Difference"),
        objective="Calculate and distinguish relative risk from risk difference using exposed and unexposed event risks.",
        stem=(
            "In a cohort, disease develops in 30 of 300 exposed workers and 10 of 500 unexposed workers. What is the "
            "risk difference attributable to the exposure?"
        ),
        options=("3%", "5%", "6%", "8%"),
        correct=3,
        explanation=(
            "Risk among exposed workers is 30/300 = 10%. Risk among unexposed workers is 10/500 = 2%. The risk "
            "difference is 10% - 2% = 8 percentage points. This absolute measure differs from the risk ratio, which "
            "would be 10%/2% = 5."
        ),
        rationales=(
            "Three percent is not produced by subtracting the two group-specific risks.",
            "Five is the risk ratio when expressed without a percent sign, not the absolute risk difference.",
            "Six percent results from an arithmetic error in one of the group risks.",
            "Ten percent minus two percent equals an attributable risk, or risk difference, of eight percentage points.",
        ),
        evidence="cm-effect-measures",
        difficulty="0.49",
        seconds=80,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-069-relative-risk-calculation",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("measures-of-association", "Measures of Association"),
        concept=("risk-ratio-risk-difference", "Risk Ratio and Risk Difference"),
        objective="Calculate and distinguish relative risk from risk difference using exposed and unexposed event risks.",
        stem=(
            "During follow-up, 24 of 200 people with an exposure develop disease, compared with 8 of 200 people without "
            "the exposure. What is the relative risk?"
        ),
        options=("3.0", "0.33", "8.0", "16.0"),
        correct=0,
        explanation=(
            "The risk in the exposed group is 24/200 = 0.12 and in the unexposed group is 8/200 = 0.04. Relative risk "
            "is 0.12/0.04 = 3.0, meaning the observed risk is three times as high in the exposed group. This is a ratio, "
            "not the eight-percentage-point risk difference."
        ),
        rationales=(
            "Dividing 12% by 4% gives the correct relative risk of 3.0.",
            "This is the reciprocal comparison and would describe unexposed relative to exposed.",
            "Eight percentage points is the absolute risk difference, not the relative risk.",
            "Sixteen is the ratio of case counts after an invalid subtraction and is not a standard effect measure here.",
        ),
        evidence="cm-effect-measures",
        difficulty="0.41",
        seconds=75,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-070-rare-exposure-study-design",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("observational-study-design", "Observational Study Design"),
        concept=("select-observational-design", "Selecting an Efficient Observational Design"),
        objective="Choose between cohort and case-control designs by identifying whether the exposure or outcome is the efficient sampling anchor.",
        stem=(
            "Investigators want to study several possible health outcomes after a rare, well-documented industrial "
            "exposure. Employment records identify nearly every exposed worker and a comparable unexposed group. Which "
            "design is most efficient?"
        ),
        options=(
            "Ecological comparison using only district averages",
            "Retrospective cohort assembled from exposure records",
            "Case-control study sampling separately for every possible exposure",
            "Cross-sectional survey restricted to workers currently employed",
        ),
        correct=1,
        explanation=(
            "When a rare exposure can be enumerated reliably and several outcomes are of interest, a cohort anchored on "
            "exposure is efficient. Historical records permit retrospective classification of exposed and unexposed "
            "workers, followed by outcome ascertainment and calculation of risks. Restricting analysis to current "
            "workers would introduce survivorship-related selection."
        ),
        rationales=(
            "Aggregate ecological data discard individual exposure-outcome linkage and invite ecological fallacy.",
            "A retrospective cohort directly exploits the complete rare-exposure roster and can evaluate multiple outcomes.",
            "Case-control sampling is usually anchored on a rare outcome, not chosen merely because the exposure is rare and fully enumerated.",
            "A current-worker cross-section misses former workers and cannot establish the same temporal risk experience.",
        ),
        evidence="cm-study-design",
        difficulty="0.58",
        seconds=80,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-071-rare-disease-study-design",
        subject="community-medicine",
        domain=("epidemiologic-methods", "Epidemiologic Methods"),
        topic=("observational-study-design", "Observational Study Design"),
        concept=("select-observational-design", "Selecting an Efficient Observational Design"),
        objective="Choose between cohort and case-control designs by identifying whether the exposure or outcome is the efficient sampling anchor.",
        stem=(
            "A registry contains 160 newly diagnosed cases of a very rare tumour. Investigators want to compare several "
            "past occupational exposures with those of people from the same source population who do not have the "
            "tumour. Which design best fits this question?"
        ),
        options=(
            "Prospective cohort of the entire national workforce",
            "Randomized trial assigning suspected occupational exposures",
            "Case-control study selecting cases and source-population controls",
            "Case series containing only the 160 affected participants",
        ),
        correct=2,
        explanation=(
            "For a rare outcome, sampling on disease status is efficient: cases are identified first and their prior "
            "exposures are compared with appropriately selected controls from the population that generated the cases. "
            "The odds ratio is the principal association measure. A case series lacks an exposure comparison group, and "
            "assigning harmful exposures is unethical."
        ),
        rationales=(
            "A national cohort could require enormous size and time to accumulate enough cases of the rare tumour.",
            "Deliberately assigning a potentially harmful occupational exposure is unethical and infeasible.",
            "Case-control sampling is efficient for a rare disease and permits assessment of multiple antecedent exposures.",
            "A case series cannot estimate an exposure association because it has no source-population comparison group.",
        ),
        evidence="cm-study-design",
        difficulty="0.45",
        seconds=70,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-072-screening-lead-time-bias",
        subject="community-medicine",
        domain=("preventive-medicine", "Preventive Medicine"),
        topic=("screening-program-evaluation", "Screening Programme Evaluation"),
        concept=("lead-time-length-bias", "Lead-Time and Length Bias"),
        objective="Distinguish apparent survival gains caused by earlier diagnosis or preferential detection of slow disease from true mortality benefit.",
        stem=(
            "After a cancer-screening programme begins, mean survival measured from the date of diagnosis increases by "
            "two years, but disease-specific mortality in the population is unchanged. Screening has advanced the date "
            "of diagnosis by approximately two years. What best explains the apparent survival gain?"
        ),
        options=("Recall bias", "Berkson bias", "Confounding by indication", "Lead-time bias"),
        correct=3,
        explanation=(
            "Lead-time bias occurs when screening moves the date of diagnosis earlier without delaying death. Survival "
            "measured from diagnosis therefore appears longer even though life is not prolonged. Disease-specific "
            "mortality, rather than post-diagnosis survival alone, is needed to judge whether screening improves outcomes."
        ),
        rationales=(
            "Recall bias concerns differential accuracy of remembered exposures and does not explain mechanically earlier diagnosis.",
            "Berkson bias arises from hospital-based selection and is not the stated screening phenomenon.",
            "Confounding by indication concerns treatment selection based on prognosis, not the shift in the diagnostic clock.",
            "The unchanged death time with an earlier diagnosis is the defining mechanism of lead-time bias.",
        ),
        evidence="cm-screening-bias",
        difficulty="0.43",
        seconds=60,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-073-screening-length-bias",
        subject="community-medicine",
        domain=("preventive-medicine", "Preventive Medicine"),
        topic=("screening-program-evaluation", "Screening Programme Evaluation"),
        concept=("lead-time-length-bias", "Lead-Time and Length Bias"),
        objective="Distinguish apparent survival gains caused by earlier diagnosis or preferential detection of slow disease from true mortality benefit.",
        stem=(
            "An intermittent screening programme disproportionately detects indolent tumours with a long preclinical "
            "detectable phase, while rapidly progressive tumours often become symptomatic between rounds. Which bias "
            "makes screen-detected cases appear to have a better prognosis?"
        ),
        options=("Length bias", "Observer bias", "Attrition bias", "Verification bias"),
        correct=0,
        explanation=(
            "Length bias arises because slowly progressive disease remains detectable for longer and is therefore more "
            "likely to be captured at a periodic screen. Screen-detected cases become enriched for biologically "
            "favourable disease, creating better observed prognosis even without a causal screening benefit. This is "
            "distinct from merely advancing the diagnosis date, which is lead-time bias."
        ),
        rationales=(
            "Preferential sampling of conditions with a long detectable phase is the defining mechanism of length bias.",
            "Observer bias reflects systematic differences in measurement by observers, not tumour growth-rate selection.",
            "Attrition bias results from differential loss to follow-up and is not described here.",
            "Verification bias occurs when reference-standard confirmation depends on the index-test result.",
        ),
        evidence="cm-screening-bias",
        difficulty="0.49",
        seconds=65,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-074-secondary-attack-rate-households",
        subject="community-medicine",
        domain=("communicable-disease-control", "Communicable Disease Control"),
        topic=("outbreak-measurement", "Outbreak Measurement"),
        concept=("secondary-attack-rate", "Secondary Attack Rate"),
        objective="Identify susceptible contacts at risk after primary cases and calculate the secondary attack rate using the correct denominator.",
        stem=(
            "Ten households contain 50 people in total. Each household initially has one primary influenza case. During "
            "one incubation period, 8 additional household members develop influenza. Assuming all remaining household "
            "members were susceptible contacts, what is the secondary attack rate?"
        ),
        options=("8%", "20%", "16%", "25%"),
        correct=1,
        explanation=(
            "The ten primary cases are excluded from the susceptible-contact denominator, leaving 50 - 10 = 40 "
            "contacts. Eight secondary cases occur among those 40 contacts. The secondary attack rate is therefore "
            "8/40 x 100 = 20%."
        ),
        rationales=(
            "Eight percent incorrectly divides secondary cases by an unrelated denominator of 100.",
            "Eight secondary cases among 40 susceptible contacts gives the correct value of 20%.",
            "Sixteen percent divides by all 50 household members and fails to remove the primary cases.",
            "Twenty-five percent would result from an incorrect contact denominator of 32.",
        ),
        evidence="cm-secondary-attack-rate",
        difficulty="0.52",
        seconds=85,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-075-secondary-attack-rate-hostel",
        subject="community-medicine",
        domain=("communicable-disease-control", "Communicable Disease Control"),
        topic=("outbreak-measurement", "Outbreak Measurement"),
        concept=("secondary-attack-rate", "Secondary Attack Rate"),
        objective="Identify susceptible contacts at risk after primary cases and calculate the secondary attack rate using the correct denominator.",
        stem=(
            "A hostel wing has 80 residents. Five residents are primary cases of varicella, 15 other residents have "
            "documented prior immunity, and 12 new cases occur among the remaining contacts within one incubation "
            "period. What is the secondary attack rate among susceptible contacts?"
        ),
        options=("15%", "16%", "20%", "25%"),
        correct=2,
        explanation=(
            "The denominator includes susceptible contacts, not primary cases or immune contacts. It is therefore "
            "80 - 5 - 15 = 60. With 12 secondary cases, the secondary attack rate is 12/60 x 100 = 20%."
        ),
        rationales=(
            "Fifteen percent divides the 12 cases by all 80 residents and ignores eligibility for the denominator.",
            "Sixteen percent excludes primary cases but incorrectly retains the 15 immune residents.",
            "Twelve cases among 60 susceptible contacts yields the correct secondary attack rate of 20%.",
            "Twenty-five percent would require a susceptible-contact denominator of 48, which is not supported.",
        ),
        evidence="cm-secondary-attack-rate",
        difficulty="0.62",
        seconds=90,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-076-dtp-dropout-rate",
        subject="community-medicine",
        domain=("health-programme-management", "Health Programme Management"),
        topic=("immunization-programme-monitoring", "Immunization Programme Monitoring"),
        concept=("immunization-coverage-dropout", "Immunization Coverage and Dropout Indicators"),
        objective="Calculate vaccination coverage and series-dropout indicators and distinguish access from completion problems.",
        stem=(
            "A district reports 1,000 infants receiving DTP1 and 850 of those infants receiving DTP3. What is the "
            "DTP1-to-DTP3 dropout rate?"
        ),
        options=("5%", "10%", "12.5%", "15%"),
        correct=3,
        explanation=(
            "Series dropout is calculated relative to those who started: (DTP1 - DTP3)/DTP1 x 100. Here, "
            "150/1,000 x 100 = 15%. This indicator reflects failure to complete the series among children who accessed "
            "the first dose; it is not the same as coverage, which requires the target-population denominator."
        ),
        rationales=(
            "Five percent is not obtained from the difference of 150 among 1,000 starters.",
            "Ten percent would correspond to 900 DTP3 recipients, not 850.",
            "Twelve-and-a-half percent uses an incorrect denominator.",
            "The loss of 150 among 1,000 DTP1 starters gives a dropout rate of 15%.",
        ),
        evidence="cm-immunization-monitoring",
        difficulty="0.45",
        seconds=70,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-077-dtp3-coverage",
        subject="community-medicine",
        domain=("health-programme-management", "Health Programme Management"),
        topic=("immunization-programme-monitoring", "Immunization Programme Monitoring"),
        concept=("immunization-coverage-dropout", "Immunization Coverage and Dropout Indicators"),
        objective="Calculate vaccination coverage and series-dropout indicators and distinguish access from completion problems.",
        stem=(
            "A programme's validated annual target population is 2,000 infants. The register documents 1,600 infants "
            "who received DTP3 during that year. What is the administrative DTP3 coverage?"
        ),
        options=("80%", "20%", "75%", "125%"),
        correct=0,
        explanation=(
            "Administrative coverage is the number in the target population who received the specified dose divided by "
            "the target population: 1,600/2,000 x 100 = 80%. Unlike a dropout rate, this calculation uses the eligible "
            "target population rather than DTP1 recipients as its denominator."
        ),
        rationales=(
            "Dividing 1,600 vaccinated infants by the target of 2,000 gives the correct coverage of 80%.",
            "Twenty percent is the unvaccinated proportion, not DTP3 coverage.",
            "Seventy-five percent would correspond to 1,500 documented DTP3 recipients.",
            "One hundred twenty-five percent reverses the numerator and denominator.",
        ),
        evidence="cm-immunization-monitoring",
        difficulty="0.35",
        seconds=60,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-078-stemi-primary-pci",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("acute-coronary-syndrome", "Acute Coronary Syndrome"),
        concept=("initial-acs-priorities", "Initial Acute Coronary Syndrome Priorities"),
        objective="Select immediate antithrombotic, reperfusion, and haemodynamic priorities for acute coronary syndrome from the ECG and bedside profile.",
        stem=(
            "A 58-year-old man presents 70 minutes after onset of crushing central chest pain. ECG shows 3-mm ST "
            "elevation in V2-V5 with reciprocal inferior changes. A primary-PCI team can open the artery within 60 "
            "minutes. He has no aspirin allergy or active bleeding. What is the best immediate strategy?"
        ),
        options=(
            "Observe for a second troponin before treating because biomarkers may still be negative",
            "Give aspirin and activate immediate primary PCI with guideline-directed adjunctive antithrombotic therapy",
            "Schedule an exercise test after the pain settles",
            "Give fibrinolysis even though timely primary PCI is immediately available",
        ),
        correct=1,
        explanation=(
            "The clinical and ECG findings establish an acute anterior STEMI. Reperfusion must not wait for serial "
            "troponin, and timely primary PCI is preferred when it can be delivered promptly. Aspirin should be given "
            "unless contraindicated, with the remaining antithrombotic regimen and invasive workflow coordinated by "
            "the STEMI team."
        ),
        rationales=(
            "A diagnostic STEMI ECG in a compatible presentation is enough to trigger reperfusion; waiting for biomarkers wastes myocardium.",
            "This combines immediate antiplatelet therapy with the available preferred reperfusion route.",
            "Stress testing is contraindicated in an evolving infarction and would dangerously delay reperfusion.",
            "Fibrinolysis is an alternative when timely PCI cannot be delivered, not the preferred choice when the cath laboratory is immediately available.",
        ),
        evidence="med-acute-coronary-syndromes",
        difficulty="0.44",
        seconds=65,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-079-nstemi-initial-aspirin",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("acute-coronary-syndrome", "Acute Coronary Syndrome"),
        concept=("initial-acs-priorities", "Initial Acute Coronary Syndrome Priorities"),
        objective="Select immediate antithrombotic, reperfusion, and haemodynamic priorities for acute coronary syndrome from the ECG and bedside profile.",
        stem=(
            "A 67-year-old woman has recurrent rest pain, horizontal ST depression in V4-V6, and a rising high-sensitivity "
            "troponin. There is no ST elevation, active bleeding, or aspirin hypersensitivity. Which treatment should be "
            "given promptly while risk-guided invasive management is arranged?"
        ),
        options=(
            "Immediate fibrinolysis because any positive troponin indicates a coronary thrombus",
            "No antithrombotic treatment until coronary anatomy is known",
            "A loading dose of aspirin",
            "A non-steroidal anti-inflammatory drug for analgesia and discharge",
        ),
        correct=2,
        explanation=(
            "This is a non-ST-elevation acute coronary syndrome with objective ischaemia and myocardial injury. Aspirin "
            "is foundational early antiplatelet therapy unless contraindicated. Fibrinolysis is not used for NSTE-ACS; "
            "additional antithrombotic choices and the timing of angiography depend on bleeding risk, ischaemic risk, and "
            "the planned invasive strategy."
        ),
        rationales=(
            "Fibrinolysis has no routine role in NSTE-ACS and can create major bleeding without the STEMI reperfusion benefit.",
            "Withholding aspirin despite a clear ACS diagnosis and no contraindication leaves active platelet thrombosis untreated.",
            "Prompt aspirin is appropriate early therapy while definitive risk stratification and angiography are organized.",
            "NSAIDs other than aspirin can worsen cardiovascular risk and discharge is unsafe with dynamic troponin-positive ischaemia.",
        ),
        evidence="med-acute-coronary-syndromes",
        difficulty="0.41",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-080-right-ventricular-infarction",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("acute-coronary-syndrome", "Acute Coronary Syndrome"),
        concept=("initial-acs-priorities", "Initial Acute Coronary Syndrome Priorities"),
        objective="Select immediate antithrombotic, reperfusion, and haemodynamic priorities for acute coronary syndrome from the ECG and bedside profile.",
        stem=(
            "A 62-year-old man with inferior STEMI becomes hypotensive. His jugular venous pressure is elevated, lungs "
            "are clear, and right-sided lead V4R shows ST elevation. While urgent reperfusion is arranged, which bedside "
            "step is most appropriate?"
        ),
        options=(
            "Give repeated sublingual nitrate doses to lower preload",
            "Start a large loop-diuretic dose for presumed left-ventricular pulmonary oedema",
            "Delay reperfusion until a formal echocardiogram quantifies right-ventricular function",
            "Avoid preload-reducing nitrates and give a cautious isotonic-fluid challenge with close reassessment",
        ),
        correct=3,
        explanation=(
            "Inferior STEMI with hypotension, elevated JVP, clear lungs, and V4R elevation indicates right-ventricular "
            "infarction. Right-ventricular output is preload dependent, so nitrates and unnecessary diuresis can worsen "
            "shock. A cautious crystalloid challenge with repeated assessment may support preload while definitive "
            "reperfusion proceeds; it must not delay PCI."
        ),
        rationales=(
            "Nitrates reduce venous return and may precipitate profound hypotension in preload-dependent right-ventricular infarction.",
            "Clear lungs and elevated JVP argue against left-sided pulmonary congestion; diuresis may further reduce preload.",
            "Bedside findings are sufficient to act, and echocardiography must not postpone reperfusion.",
            "This protects preload without abandoning urgent reperfusion, with reassessment limiting the risk of fluid overload.",
        ),
        evidence="med-acute-coronary-syndromes",
        difficulty="0.65",
        seconds=80,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-081-bradycardia-atropine-failed",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("symptomatic-bradyarrhythmia", "Symptomatic Bradyarrhythmia"),
        concept=("bradycardia-stabilization-sequence", "Bradycardia Stabilization Sequence"),
        objective="Escalate symptomatic bradycardia treatment according to perfusion status and response to atropine.",
        stem=(
            "A 70-year-old patient with complete heart block has a pulse of 32/min, blood pressure 70/40 mmHg, cool "
            "extremities, and confusion. Oxygenation is adequate and an initial atropine dose has not improved the heart "
            "rate. What is the next best action?"
        ),
        options=(
            "Begin transcutaneous pacing while arranging expert help and definitive pacing",
            "Observe for 30 minutes because atropine has a delayed onset",
            "Give an intravenous beta blocker to suppress escape beats",
            "Perform unsynchronized defibrillation",
        ),
        correct=0,
        explanation=(
            "This bradycardia is causing cardiopulmonary compromise and has not responded to atropine. The adult "
            "bradycardia algorithm calls for prompt transcutaneous pacing and/or a dopamine or epinephrine infusion, "
            "with expert consultation and consideration of transvenous pacing. High-grade block with shock should not "
            "be observed while waiting for spontaneous recovery."
        ),
        rationales=(
            "Immediate pacing addresses the critically low rate while a more durable pacing strategy is organized.",
            "Atropine acts rapidly; ongoing shock after an ineffective dose requires escalation rather than passive observation.",
            "A beta blocker would further slow conduction and worsen the haemodynamic collapse.",
            "Defibrillation is used for selected pulseless or unstable tachyarrhythmias, not organized bradycardia with a pulse.",
        ),
        evidence="med-adult-bradycardia",
        difficulty="0.47",
        seconds=60,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-082-bradycardia-first-line-atropine",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("symptomatic-bradyarrhythmia", "Symptomatic Bradyarrhythmia"),
        concept=("bradycardia-stabilization-sequence", "Bradycardia Stabilization Sequence"),
        objective="Escalate symptomatic bradycardia treatment according to perfusion status and response to atropine.",
        stem=(
            "A monitored patient develops sinus bradycardia at 38/min with blood pressure 82/54 mmHg and ischaemic chest "
            "discomfort. Airway and breathing have been supported, intravenous access is present, and no heart transplant "
            "history is reported. Which medication is the appropriate first-line bradycardia treatment?"
        ),
        options=(
            "Adenosine 6 mg rapid intravenous push",
            "Atropine 1 mg intravenous bolus",
            "Amiodarone 300 mg intravenous bolus",
            "Verapamil 5 mg intravenous bolus",
        ),
        correct=1,
        explanation=(
            "The slow rate is accompanied by hypotension and ischaemic discomfort, so it is symptomatic bradycardia "
            "with cardiopulmonary compromise. After airway, breathing, monitoring, and access are addressed, atropine "
            "1 mg IV is first-line. If it is ineffective, pacing and/or a dopamine or epinephrine infusion should follow "
            "without delay."
        ),
        rationales=(
            "Adenosine transiently blocks AV conduction and is used for selected regular supraventricular tachycardias, not bradycardia.",
            "This is the recommended initial drug dose for symptomatic adult bradycardia in the stated setting.",
            "Amiodarone is an antiarrhythmic for selected tachyarrhythmias and would not correct this sinus bradycardia.",
            "Verapamil slows AV nodal conduction and can worsen both bradycardia and hypotension.",
        ),
        evidence="med-adult-bradycardia",
        difficulty="0.38",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-083-bradycardia-transvenous-pacing",
        subject="general-medicine",
        domain=("cardiovascular-medicine", "Cardiovascular Medicine"),
        topic=("symptomatic-bradyarrhythmia", "Symptomatic Bradyarrhythmia"),
        concept=("bradycardia-stabilization-sequence", "Bradycardia Stabilization Sequence"),
        objective="Escalate symptomatic bradycardia treatment according to perfusion status and response to atropine.",
        stem=(
            "A patient with recurrent syncope has alternating 2:1 and complete AV block. Transcutaneous pacing restores "
            "perfusion but repeatedly loses capture during transfer. Which escalation is most appropriate?"
        ),
        options=(
            "Stop pacing and wait for a serum troponin result",
            "Replace pacing with repeated adenosine doses",
            "Obtain urgent expert consultation and prepare temporary transvenous pacing",
            "Discharge with ambulatory rhythm monitoring because a pulse is currently present",
        ),
        correct=2,
        explanation=(
            "Recurrent high-grade AV block with syncope is unstable, and unreliable transcutaneous capture makes the "
            "bridge unsafe. The algorithm supports expert consultation and transvenous pacing when persistent "
            "haemodynamically significant bradycardia is refractory to medical or temporary surface measures. "
            "Reversible causes should be evaluated in parallel, not before stabilization."
        ),
        rationales=(
            "A biomarker result does not stabilize unreliable cardiac output and should not interrupt pacing support.",
            "Adenosine worsens AV block and has no role in treating this bradyarrhythmia.",
            "Temporary transvenous pacing provides a more reliable bridge while the cause and permanent-pacing need are assessed.",
            "The history of syncope and recurrent complete block makes outpatient observation unsafe.",
        ),
        evidence="med-adult-bradycardia",
        difficulty="0.63",
        seconds=75,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-084-septic-shock-norepinephrine",
        subject="general-medicine",
        domain=("critical-care-medicine", "Critical Care Medicine"),
        topic=("distributive-shock", "Distributive Shock"),
        concept=(
            "cause-directed-distributive-shock-treatment",
            "Cause-Directed Treatment of Distributive Shock",
        ),
        objective="Identify the cause of distributive shock and choose its immediate cause-directed life-saving treatment.",
        stem=(
            "A patient with pyelonephritis remains hypotensive with MAP 55 mmHg after an appropriate initial crystalloid "
            "resuscitation. Lactate is elevated, cultures have been obtained, and broad-spectrum antibiotics are running. "
            "Which vasoactive treatment should be started first?"
        ),
        options=(
            "Phenylephrine as routine first choice",
            "Oral midodrine",
            "Dobutamine alone",
            "Norepinephrine infusion",
        ),
        correct=3,
        explanation=(
            "Persistent hypotension after fluid resuscitation in infection is septic shock. Norepinephrine is the "
            "recommended first-line vasopressor and should be titrated to restore an adequate MAP, commonly an initial "
            "target around 65 mmHg. Antibiotics, source control, perfusion reassessment, and additional fluids only when "
            "fluid responsive continue in parallel."
        ),
        rationales=(
            "Pure alpha agonism may be considered in selected circumstances but is not the routine first-line vasopressor for septic shock.",
            "Oral midodrine is too slow and unreliable for acute shock requiring titratable intravenous support.",
            "Dobutamine is an inotrope for selected myocardial dysfunction or persistent hypoperfusion; alone it may worsen vasodilatory hypotension.",
            "Norepinephrine provides titratable vasoconstriction and is the guideline-preferred first vasopressor in septic shock.",
        ),
        evidence="med-septic-shock",
        difficulty="0.42",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-085-adrenal-crisis-hydrocortisone-fluids",
        subject="general-medicine",
        domain=("critical-care-medicine", "Critical Care Medicine"),
        topic=("distributive-shock", "Distributive Shock"),
        concept=(
            "cause-directed-distributive-shock-treatment",
            "Cause-Directed Treatment of Distributive Shock",
        ),
        objective="Identify the cause of distributive shock and choose its immediate cause-directed life-saving treatment.",
        stem=(
            "A 34-year-old woman with autoimmune primary adrenal insufficiency has vomiting, abdominal pain, confusion, "
            "blood pressure 74/42 mmHg, sodium 124 mmol/L, potassium 6.0 mmol/L, and glucose 54 mg/dL after missing "
            "steroid doses. What should be done immediately?"
        ),
        options=(
            "Give parenteral hydrocortisone and rapid isotonic-saline resuscitation, adding dextrose for hypoglycaemia",
            "Wait for a cosyntropin test before administering glucocorticoid",
            "Restrict fluid and start a thiazide diuretic for hyponatraemia",
            "Give levothyroxine alone because autoimmune endocrine disease is likely",
        ),
        correct=0,
        explanation=(
            "The history, shock, gastrointestinal symptoms, hyponatraemia, hyperkalaemia, and hypoglycaemia indicate "
            "adrenal crisis. Treatment is time critical: give parenteral hydrocortisone and isotonic saline immediately, "
            "with dextrose when hypoglycaemia is present. Diagnostic blood samples can be drawn first if this causes no "
            "delay, but testing must never postpone therapy."
        ),
        rationales=(
            "This simultaneously replaces deficient glucocorticoid, restores intravascular volume, and corrects the dangerous low glucose.",
            "Confirmatory testing is inappropriate before treatment in a suspected crisis; delay can be fatal.",
            "Fluid restriction and thiazide therapy would worsen hypovolaemia, sodium loss, and shock.",
            "Thyroid hormone does not treat cortisol deficiency and, if given without glucocorticoid in adrenal insufficiency, can aggravate decompensation.",
        ),
        evidence="med-adrenal-crisis",
        difficulty="0.48",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-086-anaphylaxis-im-epinephrine",
        subject="general-medicine",
        domain=("critical-care-medicine", "Critical Care Medicine"),
        topic=("distributive-shock", "Distributive Shock"),
        concept=(
            "cause-directed-distributive-shock-treatment",
            "Cause-Directed Treatment of Distributive Shock",
        ),
        objective="Identify the cause of distributive shock and choose its immediate cause-directed life-saving treatment.",
        stem=(
            "Minutes after an antibiotic infusion begins, a patient develops generalized urticaria, wheeze, stridor, "
            "and blood pressure 72/38 mmHg. The infusion is stopped and help is called. Which drug and route are the "
            "immediate first-line treatment?"
        ),
        options=(
            "Intravenous chlorpheniramine as the sole emergency drug",
            "Intramuscular epinephrine into the anterolateral thigh",
            "Nebulized salbutamol alone",
            "Subcutaneous hydrocortisone",
        ),
        correct=1,
        explanation=(
            "Airway, breathing, and circulatory involvement after a likely trigger is anaphylaxis. Intramuscular "
            "epinephrine in the anterolateral thigh is first-line and should be given immediately, with repeat dosing if "
            "needed, airway/oxygen support, and early crystalloid resuscitation. Antihistamines and bronchodilators may "
            "treat selected residual symptoms but cannot replace epinephrine."
        ),
        rationales=(
            "An antihistamine does not rapidly reverse airway oedema, bronchospasm, or shock and must not delay epinephrine.",
            "Intramuscular epinephrine provides the fastest appropriate first-line reversal of vasodilation, oedema, and bronchospasm outside refractory expert-managed care.",
            "A beta2 agonist may supplement treatment for persistent wheeze but does not correct upper-airway oedema or hypotension.",
            "Hydrocortisone is neither given subcutaneously for this purpose nor an adequate immediate rescue treatment.",
        ),
        evidence="med-anaphylaxis",
        difficulty="0.34",
        seconds=50,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-087-dka-low-potassium",
        subject="general-medicine",
        domain=("endocrine-medicine", "Endocrine Medicine"),
        topic=("diabetic-ketoacidosis", "Diabetic Ketoacidosis"),
        concept=("dka-treatment-sequencing", "Diabetic Ketoacidosis Treatment Sequencing"),
        objective="Sequence potassium, insulin, dextrose, and monitoring decisions until diabetic ketoacidosis is biochemically resolved.",
        stem=(
            "An adult with diabetic ketoacidosis has received initial isotonic fluid. Repeat potassium is 2.8 mmol/L, "
            "glucose 410 mg/dL, venous pH 7.16, and beta-hydroxybutyrate 5.2 mmol/L. What is the safest next step?"
        ),
        options=(
            "Start insulin and bicarbonate simultaneously without potassium",
            "Give a loop diuretic to accelerate urinary ketone clearance",
            "Replace potassium and postpone insulin until potassium is safely above the severe-hypokalaemia threshold",
            "Stop all intravenous fluid because potassium will dilute further",
        ),
        correct=2,
        explanation=(
            "Although total-body potassium is depleted in DKA, serum potassium can fall rapidly with insulin and "
            "correction of acidosis. At 2.8 mmol/L, immediate insulin could provoke life-threatening arrhythmia and "
            "respiratory weakness. Potassium replacement takes priority and insulin is deferred until potassium has "
            "risen to a safe threshold, with frequent monitoring."
        ),
        rationales=(
            "Insulin would drive potassium into cells, and routine bicarbonate is not indicated at this pH; the combination is hazardous.",
            "Diuresis worsens volume and potassium depletion and does not treat ketogenesis.",
            "This correctly prioritizes correction of severe hypokalaemia before starting insulin-mediated intracellular shift.",
            "DKA requires volume restoration; fluid is adjusted to haemodynamics and electrolytes rather than stopped outright.",
        ),
        evidence="med-dka",
        difficulty="0.59",
        seconds=75,
        style=QuestionStyle.DATA_INTERPRETATION,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-088-dka-add-dextrose-continue-insulin",
        subject="general-medicine",
        domain=("endocrine-medicine", "Endocrine Medicine"),
        topic=("diabetic-ketoacidosis", "Diabetic Ketoacidosis"),
        concept=("dka-treatment-sequencing", "Diabetic Ketoacidosis Treatment Sequencing"),
        objective="Sequence potassium, insulin, dextrose, and monitoring decisions until diabetic ketoacidosis is biochemically resolved.",
        stem=(
            "Four hours into DKA treatment, glucose has fallen to 220 mg/dL, but beta-hydroxybutyrate is 2.8 mmol/L and "
            "venous pH is 7.24. Potassium is 4.1 mmol/L. Which adjustment best permits safe continued clearance of "
            "ketoacidosis?"
        ),
        options=(
            "Stop insulin because glucose is now below 250 mg/dL",
            "Give sodium bicarbonate until the urine ketone strip is negative",
            "Switch immediately to diet alone",
            "Add dextrose to intravenous fluid and continue insulin at an adjusted rate with electrolyte monitoring",
        ),
        correct=3,
        explanation=(
            "Glucose often normalizes before ketonaemia and acidosis resolve. When glucose falls below roughly 250 "
            "mg/dL, dextrose is added and insulin is continued at a reduced or protocol-adjusted rate so ketogenesis can "
            "be suppressed without causing hypoglycaemia. Potassium and acid-base status require continued monitoring."
        ),
        rationales=(
            "Stopping insulin at a glucose threshold leaves active ketogenesis and acidosis untreated.",
            "Routine bicarbonate is not indicated here, and urine ketones can lag or misrepresent beta-hydroxybutyrate clearance.",
            "Diet cannot resolve ongoing DKA and would abandon necessary intravenous treatment.",
            "Dextrose permits continued insulin-driven ketone clearance while reducing the risk of hypoglycaemia.",
        ),
        evidence="med-dka",
        difficulty="0.62",
        seconds=80,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-089-dka-resolution-criteria",
        subject="general-medicine",
        domain=("endocrine-medicine", "Endocrine Medicine"),
        topic=("diabetic-ketoacidosis", "Diabetic Ketoacidosis"),
        concept=("dka-treatment-sequencing", "Diabetic Ketoacidosis Treatment Sequencing"),
        objective="Sequence potassium, insulin, dextrose, and monitoring decisions until diabetic ketoacidosis is biochemically resolved.",
        stem=(
            "Which laboratory pattern most strongly supports biochemical resolution of DKA rather than improvement in "
            "glucose alone?"
        ),
        options=(
            "Plasma beta-hydroxybutyrate below 0.6 mmol/L with venous pH at least 7.3 or bicarbonate at least 18 mmol/L",
            "Capillary glucose below 250 mg/dL despite beta-hydroxybutyrate 3.5 mmol/L",
            "A negative urine glucose result while venous pH remains 7.20",
            "A normal sodium concentration with persistent high ketonaemia",
        ),
        correct=0,
        explanation=(
            "DKA resolution is anchored in clearance of ketonaemia and recovery from metabolic acidosis, not merely a "
            "lower glucose. The consensus definition uses plasma ketone below 0.6 mmol/L plus venous pH at least 7.3 or "
            "bicarbonate at least 18 mmol/L. Glucose may correct hours before these endpoints."
        ),
        rationales=(
            "This pattern demonstrates both ketone clearance and acid-base recovery and therefore supports true DKA resolution.",
            "Marked ketonaemia means DKA persists even when glucose has fallen below 250 mg/dL.",
            "Urine glucose is not a resolution criterion, and persistent acidemia shows ongoing metabolic derangement.",
            "Normal sodium does not demonstrate suppression of ketogenesis or correction of acidosis.",
        ),
        evidence="med-dka",
        difficulty="0.55",
        seconds=65,
        style=QuestionStyle.DATA_INTERPRETATION,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="mock-v1-090-hyperkalaemia-ecg-calcium",
        subject="general-medicine",
        domain=("renal-medicine", "Renal Medicine"),
        topic=("acute-hyperkalaemia", "Acute Hyperkalaemia"),
        concept=("hyperkalaemia-emergency-sequence", "Hyperkalaemia Emergency Sequence"),
        objective="Prioritize cardiac membrane stabilization, intracellular potassium shift, and definitive removal in acute hyperkalaemia.",
        stem=(
            "A patient with acute kidney injury has potassium 7.2 mmol/L, broad QRS complexes, and sine-wave evolution on "
            "the monitor. Which treatment has the highest immediate priority?"
        ),
        options=(
            "Oral potassium-binding resin as the only treatment",
            "Intravenous calcium salt with ECG monitoring",
            "Intravenous furosemide before any cardiac protection",
            "Dietary potassium restriction and repeat testing tomorrow",
        ),
        correct=1,
        explanation=(
            "Toxic ECG changes indicate imminent malignant arrhythmia. Intravenous calcium stabilizes the myocardial "
            "membrane within minutes but does not lower serum potassium. It must therefore be followed immediately by "
            "potassium-shifting therapy and a plan for definitive removal, with continuous ECG and biochemical monitoring."
        ),
        rationales=(
            "A binder acts too slowly and cannot protect the myocardium during evolving conduction toxicity.",
            "Calcium is the immediate cardiac-protection step when hyperkalaemia produces dangerous ECG changes.",
            "A diuretic may help selected patients remove potassium but acts too slowly to precede membrane stabilization.",
            "Outpatient dietary management is unsafe in severe hyperkalaemia with a pre-arrest ECG pattern.",
        ),
        evidence="med-hyperkalaemia",
        difficulty="0.37",
        seconds=50,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-091-hyperkalaemia-insulin-glucose",
        subject="general-medicine",
        domain=("renal-medicine", "Renal Medicine"),
        topic=("acute-hyperkalaemia", "Acute Hyperkalaemia"),
        concept=("hyperkalaemia-emergency-sequence", "Hyperkalaemia Emergency Sequence"),
        objective="Prioritize cardiac membrane stabilization, intracellular potassium shift, and definitive removal in acute hyperkalaemia.",
        stem=(
            "A hospitalized adult has a confirmed potassium of 6.8 mmol/L after a haemolysed sample was excluded. ECG "
            "shows no hyperkalaemic changes, glucose is 112 mg/dL, and definitive potassium removal is being arranged. "
            "Which therapy most rapidly shifts potassium into cells?"
        ),
        options=(
            "Oral sodium polystyrene sulfonate with reassessment in 24 hours",
            "Intravenous calcium alone",
            "Intravenous insulin with glucose and protocolized glucose monitoring",
            "Isotonic saline alone",
        ),
        correct=2,
        explanation=(
            "Insulin rapidly activates cellular potassium uptake; glucose is co-administered to reduce hypoglycaemia risk, "
            "and glucose must be monitored because delayed hypoglycaemia can occur. This is a temporary redistribution, "
            "not potassium removal, so the underlying cause and a removal strategy still require treatment. Calcium is "
            "for cardiac membrane protection and does not lower the potassium concentration."
        ),
        rationales=(
            "A gastrointestinal binder has a slower and less predictable onset and is not adequate as the rapid shift therapy for severe hyperkalaemia.",
            "Calcium stabilizes the myocardium when indicated but leaves extracellular potassium unchanged.",
            "Insulin with glucose provides a rapid intracellular shift while monitoring addresses the important hypoglycaemia risk.",
            "Saline may support volume in selected patients but has no reliable rapid intracellular potassium-shifting action.",
        ),
        evidence="med-hyperkalaemia",
        difficulty="0.44",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-092-hyperkalaemia-emergency-dialysis",
        subject="general-medicine",
        domain=("renal-medicine", "Renal Medicine"),
        topic=("acute-hyperkalaemia", "Acute Hyperkalaemia"),
        concept=("hyperkalaemia-emergency-sequence", "Hyperkalaemia Emergency Sequence"),
        objective="Prioritize cardiac membrane stabilization, intracellular potassium shift, and definitive removal in acute hyperkalaemia.",
        stem=(
            "A patient with oliguric acute kidney injury and pulmonary oedema has potassium 7.0 mmol/L despite repeated "
            "temporizing treatment with calcium when indicated, insulin-glucose, and inhaled beta2 agonist. Potassium "
            "rebounds after each shift and urine output remains negligible. What is the definitive next step?"
        ),
        options=(
            "Continue only dietary restriction for the next 48 hours",
            "Repeat calcium indefinitely as the potassium-removal strategy",
            "Give a large fluid challenge despite pulmonary oedema",
            "Arrange urgent haemodialysis while continuing monitored temporizing care",
        ),
        correct=3,
        explanation=(
            "Redistribution therapies do not remove potassium and rebound is expected when kidney excretion is absent. "
            "Severe refractory hyperkalaemia with oliguric renal failure and pulmonary oedema is an emergency indication "
            "for renal replacement therapy. Cardiac protection and shifting treatments continue as bridges until dialysis "
            "actually lowers total-body potassium."
        ),
        rationales=(
            "Dietary restriction cannot correct a current life-threatening extracellular potassium load.",
            "Calcium protects the cardiac membrane for a limited time but does not remove potassium from the body.",
            "A large fluid load is unlikely to restore excretion in established oliguria and would worsen pulmonary oedema.",
            "Dialysis provides rapid definitive potassium removal and also addresses the volume overload.",
        ),
        evidence="med-hyperkalaemia",
        difficulty="0.55",
        seconds=65,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-093-pulmonary-tb-initial-naat",
        subject="general-medicine",
        domain=("infectious-disease-medicine", "Infectious Disease Medicine"),
        topic=("tuberculosis-diagnosis", "Tuberculosis Diagnosis"),
        concept=("rapid-molecular-tb-testing", "Rapid Molecular Testing for Tuberculosis"),
        objective="Use WHO-recommended rapid molecular testing as the initial diagnostic and resistance-detection pathway in suspected tuberculosis.",
        stem=(
            "An adult has cough, weight loss, night sweats, and an upper-lobe cavitary opacity. A good-quality sputum "
            "sample is available and pulmonary tuberculosis is suspected. According to the current WHO diagnostic "
            "approach, what should be used as the initial bacteriological test?"
        ),
        options=(
            "A WHO-recommended low-complexity automated nucleic-acid amplification test on the respiratory sample",
            "Tuberculin skin testing as the sole test for active pulmonary disease",
            "Empirical response to a fluoroquinolone before any specimen testing",
            "Mycobacterial culture only, with no rapid molecular test",
        ),
        correct=0,
        explanation=(
            "For adults and adolescents with symptoms of pulmonary TB, WHO recommends a low-complexity automated NAAT "
            "on a respiratory sample as the initial diagnostic test rather than smear microscopy or culture alone. It "
            "provides rapid detection of Mycobacterium tuberculosis and can provide early rifampicin-resistance "
            "information. Culture and additional susceptibility testing remain important in the downstream pathway."
        ),
        rationales=(
            "This is the recommended initial rapid bacteriological approach and shortens time to both diagnosis and resistance information.",
            "A skin test measures immune sensitization and cannot by itself establish active pulmonary TB.",
            "An empirical fluoroquinolone trial can delay diagnosis and select resistance; it is not a diagnostic test.",
            "Culture remains valuable but is slower and should not replace an available recommended rapid molecular initial test.",
        ),
        evidence="med-tb-diagnosis",
        difficulty="0.43",
        seconds=65,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-094-tb-meningitis-csf-naat",
        subject="general-medicine",
        domain=("infectious-disease-medicine", "Infectious Disease Medicine"),
        topic=("tuberculosis-diagnosis", "Tuberculosis Diagnosis"),
        concept=("rapid-molecular-tb-testing", "Rapid Molecular Testing for Tuberculosis"),
        objective="Use WHO-recommended rapid molecular testing as the initial diagnostic and resistance-detection pathway in suspected tuberculosis.",
        stem=(
            "A patient has subacute fever, cranial-nerve palsy, basal meningeal enhancement, lymphocytic CSF, low CSF "
            "glucose, and high protein. Tuberculous meningitis is strongly suspected. Which specimen-test combination is "
            "the preferred rapid initial microbiological approach?"
        ),
        options=(
            "Serum interferon-gamma release assay alone",
            "A WHO-recommended low-complexity automated nucleic-acid amplification test on cerebrospinal fluid",
            "Sputum smear microscopy alone, even if no respiratory symptoms are present",
            "CSF Gram stain alone followed by discharge if negative",
        ),
        correct=1,
        explanation=(
            "WHO recommends low-complexity automated NAAT testing of CSF as an initial test when TB meningitis is "
            "suspected. Extrapulmonary TB is often paucibacillary, so a negative result does not automatically eliminate a "
            "high clinical suspicion; culture, additional samples, imaging, and urgent treatment decisions remain "
            "context dependent. The rapid test directly interrogates the disease-site specimen."
        ),
        rationales=(
            "An interferon-gamma release assay cannot distinguish latent infection from active CNS disease and is not a stand-alone diagnostic test here.",
            "Testing CSF with a recommended rapid NAAT directly targets the suspected site and is the preferred initial microbiological approach.",
            "Respiratory testing can be complementary but does not replace testing the CSF in isolated suspected TB meningitis.",
            "A negative Gram stain does not exclude mycobacterial meningitis and cannot justify discharge.",
        ),
        evidence="med-tb-diagnosis",
        difficulty="0.57",
        seconds=70,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-095-tb-rifampicin-resistance-result",
        subject="general-medicine",
        domain=("infectious-disease-medicine", "Infectious Disease Medicine"),
        topic=("tuberculosis-diagnosis", "Tuberculosis Diagnosis"),
        concept=("rapid-molecular-tb-testing", "Rapid Molecular Testing for Tuberculosis"),
        objective="Use WHO-recommended rapid molecular testing as the initial diagnostic and resistance-detection pathway in suspected tuberculosis.",
        stem=(
            "A recommended rapid molecular test on sputum reports Mycobacterium tuberculosis detected and rifampicin "
            "resistance detected. What is the most appropriate interpretation and next diagnostic-management direction?"
        ),
        options=(
            "Call the result latent TB because resistance tests cannot be used on respiratory samples",
            "Ignore resistance until symptoms persist after a standard drug-susceptible regimen",
            "Treat the resistance signal as actionable, obtain prompt expanded drug-susceptibility testing, and enter the drug-resistant-TB pathway",
            "Repeat only a tuberculin skin test to decide whether the molecular result is genuine",
        ),
        correct=2,
        explanation=(
            "A molecular result detecting TB and rifampicin resistance is actionable evidence of bacteriologically "
            "confirmed, likely drug-resistant disease. The patient should promptly enter the appropriate programme "
            "pathway while additional molecular or phenotypic drug-susceptibility testing defines the broader resistance "
            "pattern. Waiting for failure on an ineffective standard regimen risks progression and transmission."
        ),
        rationales=(
            "Detection of M. tuberculosis in a symptomatic respiratory sample supports active bacteriological disease, not merely latent infection.",
            "Deferring action until treatment failure exposes the patient to ineffective therapy and amplifies resistance and transmission risk.",
            "This appropriately acts on the rifampicin-resistance signal while obtaining the additional susceptibility information needed to construct therapy.",
            "A skin test assesses immune sensitization and cannot validate or refute molecular rifampicin-resistance detection.",
        ),
        evidence="med-tb-diagnosis",
        difficulty="0.63",
        seconds=75,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-096-wake-up-stroke-imaging-selection",
        subject="general-medicine",
        domain=("neurologic-medicine", "Neurologic Medicine"),
        topic=("acute-ischaemic-stroke", "Acute Ischaemic Stroke"),
        concept=("stroke-reperfusion-selection", "Acute Stroke Reperfusion Selection"),
        objective="Select intravenous thrombolysis and thrombectomy pathways using disability, vessel imaging, time, and advanced-imaging eligibility.",
        stem=(
            "A 64-year-old man awakens at 05:30 with disabling right hemiparesis; he was last known well at 22:00. Non-contrast "
            "CT shows no haemorrhage or large completed infarct. The centre can perform urgent MRI or CT-perfusion imaging. "
            "What is the best next reperfusion decision?"
        ),
        options=(
            "Exclude every wake-up stroke from reperfusion solely because clock time is unknown",
            "Give aspirin and postpone vascular imaging until the next day",
            "Give full-dose anticoagulation before any vessel or perfusion imaging",
            "Use advanced imaging promptly to assess eligibility for imaging-selected thrombolysis and/or thrombectomy",
        ),
        correct=3,
        explanation=(
            "Unknown-onset stroke is not an automatic exclusion from reperfusion. In appropriately equipped centres, "
            "MRI tissue-clock or CT/MR perfusion criteria can identify patients with salvageable tissue for extended or "
            "unknown-window thrombolysis, and vascular imaging can identify a thrombectomy-eligible large-vessel "
            "occlusion. The evaluation must remain rapid because benefit is time sensitive."
        ),
        rationales=(
            "Modern imaging-selected pathways allow treatment of some unknown-onset strokes; blanket exclusion denies potential benefit.",
            "Aspirin may be used later when appropriate, but it must not replace urgent reperfusion and vessel evaluation in a disabling presentation.",
            "Empiric therapeutic anticoagulation is not an acute reperfusion substitute and increases bleeding risk.",
            "Advanced tissue and vessel imaging is the correct route to determine whether this wake-up stroke remains treatable.",
        ),
        evidence="med-acute-ischaemic-stroke",
        difficulty="0.66",
        seconds=80,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-097-stroke-bridging-thrombectomy",
        subject="general-medicine",
        domain=("neurologic-medicine", "Neurologic Medicine"),
        topic=("acute-ischaemic-stroke", "Acute Ischaemic Stroke"),
        concept=("stroke-reperfusion-selection", "Acute Stroke Reperfusion Selection"),
        objective="Select intravenous thrombolysis and thrombectomy pathways using disability, vessel imaging, time, and advanced-imaging eligibility.",
        stem=(
            "A previously independent patient presents 110 minutes after onset of aphasia and hemiplegia. CT excludes "
            "haemorrhage, CT angiography shows a proximal internal-carotid occlusion, and there is no contraindication to "
            "intravenous thrombolysis. The thrombectomy team is ready. What is the best strategy?"
        ),
        options=(
            "Give eligible intravenous thrombolysis promptly and proceed to thrombectomy without waiting to see whether symptoms improve",
            "Withhold all reperfusion because a large-vessel occlusion predicts haemorrhage",
            "Wait two hours after thrombolysis before contacting the thrombectomy team",
            "Use aspirin alone because intravenous and endovascular reperfusion cannot be combined",
        ),
        correct=0,
        explanation=(
            "A disabling early-window stroke with a proximal large-vessel occlusion is a thrombectomy emergency. If the "
            "patient is independently eligible for intravenous thrombolysis, it should be administered promptly and must "
            "not delay or replace endovascular treatment. Waiting for a clinical response can allow salvageable brain to "
            "become irreversibly infarcted."
        ),
        rationales=(
            "This preserves the benefit of eligible systemic thrombolysis while avoiding any delay in definitive large-vessel recanalization.",
            "Large-vessel occlusion is an indication to evaluate for thrombectomy, not a blanket contraindication to all reperfusion.",
            "A response-waiting period delays thrombectomy and is not recommended.",
            "Antiplatelet therapy alone is inadequate when the patient meets criteria for reperfusion treatment.",
        ),
        evidence="med-acute-ischaemic-stroke",
        difficulty="0.58",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-098-disabling-low-nihss-thrombolysis",
        subject="general-medicine",
        domain=("neurologic-medicine", "Neurologic Medicine"),
        topic=("acute-ischaemic-stroke", "Acute Ischaemic Stroke"),
        concept=("stroke-reperfusion-selection", "Acute Stroke Reperfusion Selection"),
        objective="Select intravenous thrombolysis and thrombectomy pathways using disability, vessel imaging, time, and advanced-imaging eligibility.",
        stem=(
            "A right-handed teacher presents 90 minutes after sudden isolated expressive aphasia. NIHSS is 4, CT shows "
            "no haemorrhage, glucose is normal, and there is no thrombolysis contraindication. Which principle should "
            "guide treatment?"
        ),
        options=(
            "A low numerical NIHSS always makes every deficit non-disabling",
            "Because aphasia is disabling, offer intravenous thrombolysis if otherwise eligible",
            "Delay treatment until MRI proves a completed infarct",
            "Give therapeutic heparin instead of reperfusion",
        ),
        correct=1,
        explanation=(
            "Treatment decisions should consider whether the deficit is disabling, not the NIHSS number alone. Isolated "
            "aphasia can profoundly impair work and independent communication despite a modest score. Within the "
            "treatment window, with haemorrhage excluded and no contraindication, intravenous thrombolysis is appropriate "
            "for an otherwise eligible patient with a disabling deficit."
        ),
        rationales=(
            "NIHSS can underrepresent strategically important deficits such as aphasia, neglect, or severe hand weakness.",
            "The functional impact makes this a disabling presentation despite the low total score, supporting thrombolysis eligibility.",
            "Routine delay for MRI sacrifices time and is unnecessary after adequate CT exclusion of haemorrhage in an otherwise eligible early-window patient.",
            "Therapeutic heparin does not provide equivalent acute reperfusion benefit and adds haemorrhagic risk.",
        ),
        evidence="med-acute-ischaemic-stroke",
        difficulty="0.55",
        seconds=65,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-099-sbp-pmn-threshold",
        subject="general-medicine",
        domain=("gastrointestinal-medicine", "Gastrointestinal Medicine"),
        topic=("spontaneous-bacterial-peritonitis", "Spontaneous Bacterial Peritonitis"),
        concept=(
            "sbp-recognition-prevention",
            "Spontaneous Bacterial Peritonitis Recognition and Prevention",
        ),
        objective="Recognize spontaneous bacterial peritonitis from ascitic neutrophils and prevent recurrence after a treated episode.",
        stem=(
            "A patient with cirrhosis and ascites is admitted with abdominal discomfort and worsening encephalopathy. "
            "Diagnostic paracentesis shows 420 polymorphonuclear cells/mm3; culture is pending and imaging shows no "
            "surgically treatable intra-abdominal source. What is the best action?"
        ),
        options=(
            "Withhold treatment until the culture identifies an organism",
            "Repeat paracentesis in one month without antibiotics",
            "Diagnose spontaneous bacterial peritonitis and start appropriate empiric antibiotics promptly",
            "Treat only with higher-dose diuretics because the PMN count is below 1,000/mm3",
        ),
        correct=2,
        explanation=(
            "An ascitic-fluid PMN count of at least 250 cells/mm3 establishes neutrocytic ascites compatible with SBP in "
            "the absence of a secondary intra-abdominal source. Treatment should start before culture results because "
            "delay increases morbidity and mortality. Culture-negative neutrocytic ascites is treated as SBP; local "
            "resistance and healthcare exposure guide antibiotic selection."
        ),
        rationales=(
            "Ascitic culture has imperfect sensitivity and treatment is triggered by the PMN threshold, not culture confirmation alone.",
            "A month-long delay is unsafe in an active infection associated with encephalopathy.",
            "The PMN count exceeds the diagnostic treatment threshold, so prompt empiric therapy is indicated.",
            "Diuresis does not treat infected ascitic fluid and may worsen renal perfusion during acute infection.",
        ),
        evidence="med-sbp",
        difficulty="0.46",
        seconds=60,
        style=QuestionStyle.DATA_INTERPRETATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-100-sbp-secondary-prophylaxis",
        subject="general-medicine",
        domain=("gastrointestinal-medicine", "Gastrointestinal Medicine"),
        topic=("spontaneous-bacterial-peritonitis", "Spontaneous Bacterial Peritonitis"),
        concept=(
            "sbp-recognition-prevention",
            "Spontaneous Bacterial Peritonitis Recognition and Prevention",
        ),
        objective="Recognize spontaneous bacterial peritonitis from ascitic neutrophils and prevent recurrence after a treated episode.",
        stem=(
            "A patient with decompensated cirrhosis completes successful treatment for a first episode of spontaneous "
            "bacterial peritonitis. Renal function has stabilized and there is no ongoing infection. Which long-term plan "
            "best addresses the high recurrence risk?"
        ),
        options=(
            "No further action because recurrence risk returns to baseline after one cure",
            "Monthly therapeutic paracentesis as infection prophylaxis",
            "Long-term systemic glucocorticoid therapy",
            "Secondary antibiotic prophylaxis selected for local guidance, plus evaluation of overall decompensated-cirrhosis care including transplant candidacy",
        ),
        correct=3,
        explanation=(
            "A previous SBP episode confers a high risk of recurrence. Secondary antibiotic prophylaxis is therefore "
            "recommended after treatment, with the agent adapted to allergies, renal function, resistance patterns, and "
            "local programme guidance. SBP is also a major decompensation event and should prompt optimization of "
            "cirrhosis care and consideration of liver-transplant evaluation."
        ),
        rationales=(
            "Recurrence risk remains high after the first episode; doing nothing misses an established prevention opportunity.",
            "Paracentesis relieves tense ascites or obtains diagnostic fluid but does not prevent bacterial translocation or recurrence.",
            "Glucocorticoids are not SBP prophylaxis and can increase infection risk.",
            "This combines evidence-based recurrence prevention with appropriate escalation of decompensated-cirrhosis management.",
        ),
        evidence="med-sbp",
        difficulty="0.59",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-101-thyroid-storm-iodine-sequence",
        subject="general-medicine",
        domain=("endocrine-medicine", "Endocrine Medicine"),
        topic=("thyroid-storm", "Thyroid Storm"),
        concept=("thyroid-storm-multimodal-treatment", "Thyroid Storm Multimodal Treatment"),
        objective="Assemble and correctly sequence multimodal thyroid-storm treatment while addressing systemic decompensation.",
        stem=(
            "A patient with untreated Graves disease has fever 40.2 C, delirium, atrial fibrillation, vomiting, and heart "
            "failure after pneumonia. Thyroid storm is diagnosed. Which sequence correctly prevents administered iodide "
            "from being used as substrate for new hormone synthesis?"
        ),
        options=(
            "Give a thionamide first, then give iodide after adequate time for organification blockade",
            "Give iodide first and delay thionamide until the following day",
            "Give radioiodine immediately, followed by a thionamide",
            "Use iodide alone because it blocks both synthesis and peripheral hormone effects permanently",
        ),
        correct=0,
        explanation=(
            "A thionamide is administered before iodide so organification and new hormone synthesis are blocked before "
            "the iodine load is delivered. Iodide is then added to inhibit hormone release. This sequence is one part of "
            "multimodal emergency treatment, which also includes appropriate beta blockade, glucocorticoid, supportive "
            "care, and treatment of the precipitating infection."
        ),
        rationales=(
            "This is the correct order: block synthesis first, then use iodide to suppress release.",
            "Giving iodide before a thionamide can provide substrate for hormone synthesis and undermines the intended blockade.",
            "Radioiodine has no useful immediate effect in thyroid storm and is not an acute stabilization intervention.",
            "Iodide alone is incomplete, its inhibitory effect is not permanent, and it does not treat adrenergic or systemic complications.",
        ),
        evidence="med-thyroid-storm",
        difficulty="0.61",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-102-thyroid-storm-complete-regimen",
        subject="general-medicine",
        domain=("endocrine-medicine", "Endocrine Medicine"),
        topic=("thyroid-storm", "Thyroid Storm"),
        concept=("thyroid-storm-multimodal-treatment", "Thyroid Storm Multimodal Treatment"),
        objective="Assemble and correctly sequence multimodal thyroid-storm treatment while addressing systemic decompensation.",
        stem=(
            "Which plan most completely addresses the major pathophysiologic targets in thyroid storm while the "
            "precipitating illness is treated?"
        ),
        options=(
            "Antipyretic support alone until thyroid tests normalize spontaneously",
            "Carefully selected beta blockade, a thionamide, iodide after thionamide, glucocorticoid, intensive supportive care, and treatment of the trigger",
            "Levothyroxine plus an iodine-rich diet",
            "Emergency thyroidectomy before any medical stabilization in every patient",
        ),
        correct=1,
        explanation=(
            "Thyroid storm requires simultaneous control of adrenergic effects, hormone synthesis, hormone release, and "
            "peripheral conversion, alongside cooling, fluids and organ support tailored to the patient. A thionamide is "
            "followed by iodide, glucocorticoid is added, and the precipitating infection or other trigger is treated. "
            "Beta blockade must be individualized and monitored, especially in decompensated heart failure."
        ),
        rationales=(
            "Supportive cooling alone does not stop hormone synthesis, release, conversion, or adrenergic toxicity.",
            "This regimen addresses the complementary treatment targets and the precipitant while acknowledging haemodynamic monitoring.",
            "Thyroid hormone replacement and added iodine would worsen thyrotoxic physiology.",
            "Surgery may be a rescue option in exceptional refractory cases but is not performed before initial medical stabilization in every patient.",
        ),
        evidence="med-thyroid-storm",
        difficulty="0.52",
        seconds=65,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="mock-v1-103-imci-severe-dehydration-classification",
        subject="pediatrics",
        domain=("general-pediatrics", "General Pediatrics"),
        topic=("acute-childhood-diarrhoea", "Acute Childhood Diarrhoea"),
        concept=("imci-severe-dehydration-plan-c", "IMCI Severe Dehydration and Plan C"),
        objective="Classify severe dehydration using IMCI signs and initiate Plan C rehydration without delaying urgent referral or reassessment.",
        stem=(
            "An 18-month-old child with acute watery diarrhoea is lethargic, has sunken eyes, is unable to drink, and has "
            "a skin pinch that returns very slowly. Which classification and management pathway are most appropriate?"
        ),
        options=(
            "No dehydration; home fluids alone under Plan A",
            "Some dehydration; routine outpatient Plan B without reassessment",
            "Severe dehydration; begin Plan C urgently",
            "Persistent diarrhoea; stop all feeding and fluid for six hours",
        ),
        correct=2,
        explanation=(
            "IMCI classifies severe dehydration when at least two severe signs are present, including lethargy or "
            "unconsciousness, sunken eyes, inability to drink or drinking poorly, and a very-slow skin pinch. This child "
            "has all four. Plan C provides rapid rehydration with close reassessment; feeding and breastfeeding are not "
            "routinely withheld."
        ),
        rationales=(
            "Multiple severe signs are present, so home-only Plan A would dangerously underestimate fluid loss.",
            "Plan B is for some dehydration; lethargy and inability to drink place this child in the severe category.",
            "The classification and urgent Plan C response both follow directly from the IMCI severe signs.",
            "Stopping all fluid worsens dehydration, and the duration label does not replace severity assessment.",
        ),
        evidence="ped-imci-dehydration",
        difficulty="0.42",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-104-imci-plan-c-iv-fluid",
        subject="pediatrics",
        domain=("general-pediatrics", "General Pediatrics"),
        topic=("acute-childhood-diarrhoea", "Acute Childhood Diarrhoea"),
        concept=("imci-severe-dehydration-plan-c", "IMCI Severe Dehydration and Plan C"),
        objective="Classify severe dehydration using IMCI signs and initiate Plan C rehydration without delaying urgent referral or reassessment.",
        stem=(
            "A 3-year-old child meets IMCI criteria for severe dehydration from diarrhoea. Intravenous access and trained "
            "staff are immediately available, and there is no condition requiring a different fluid strategy. What is the "
            "best initial Plan C approach?"
        ),
        options=(
            "Give only undiluted fruit juice until urine output returns",
            "Delay rehydration until serum electrolytes and stool culture are reported",
            "Use hypotonic maintenance fluid slowly over 24 hours as the sole therapy",
            "Start intravenous Ringer lactate, or normal saline if unavailable, using the age-appropriate Plan C schedule and frequent reassessment",
        ),
        correct=3,
        explanation=(
            "When IV treatment is immediately available, Plan C uses 100 mL/kg of Ringer lactate, or normal saline if "
            "Ringer lactate is unavailable, divided according to age and accompanied by frequent reassessment. ORS can be "
            "offered while the drip is set up if the child can drink. Therapy should not wait for tests in a child with "
            "severe dehydration."
        ),
        rationales=(
            "Fruit juice has inappropriate carbohydrate and electrolyte composition and is not a replacement for structured severe-dehydration therapy.",
            "Severe dehydration is a clinical emergency; laboratory or culture results must not delay fluid restoration.",
            "Slow hypotonic maintenance does not provide the rapid isotonic volume replacement required by Plan C.",
            "This matches the Plan C fluid, route, age-adjusted sequence, and reassessment requirements.",
        ),
        evidence="ped-imci-dehydration",
        difficulty="0.48",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-105-neonatal-resuscitation-ppv",
        subject="pediatrics",
        domain=("neonatal-medicine", "Neonatal Medicine"),
        topic=("neonatal-resuscitation", "Neonatal Resuscitation"),
        concept=(
            "neonatal-ventilation-compression-sequence",
            "Neonatal Ventilation and Compression Sequence",
        ),
        objective="Escalate neonatal resuscitation from effective positive-pressure ventilation to coordinated compressions based on heart-rate response.",
        stem=(
            "After birth, a term newborn remains apnoeic with a heart rate of 80/min despite warming, positioning, drying, "
            "and stimulation. What is the most important next intervention?"
        ),
        options=(
            "Begin positive-pressure ventilation and assess for a rising heart rate",
            "Start chest compressions before attempting ventilation",
            "Give intravenous epinephrine before establishing effective ventilation",
            "Continue stimulation alone for another five minutes",
        ),
        correct=0,
        explanation=(
            "Ventilation is the primary intervention for a newborn who is apnoeic, gasping, or persistently bradycardic "
            "below 100/min after initial steps. Effective positive-pressure ventilation should begin promptly, and a rise "
            "in heart rate is the key sign that ventilation is working. Most newborns who require resuscitation respond "
            "to ventilation without advanced measures."
        ),
        rationales=(
            "Apnoea with heart rate below 100/min after initial steps is the indication for immediate positive-pressure ventilation.",
            "Compressions are reserved for heart rate below 60/min despite at least 30 seconds of ventilation that inflates the lungs.",
            "Epinephrine is an advanced step after adequate ventilation and compressions fail to raise a heart rate below 60/min.",
            "Continued stimulation delays the intervention most likely to reverse hypoxic bradycardia.",
        ),
        evidence="ped-neonatal-resuscitation",
        difficulty="0.39",
        seconds=55,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-106-neonatal-resuscitation-compressions",
        subject="pediatrics",
        domain=("neonatal-medicine", "Neonatal Medicine"),
        topic=("neonatal-resuscitation", "Neonatal Resuscitation"),
        concept=(
            "neonatal-ventilation-compression-sequence",
            "Neonatal Ventilation and Compression Sequence",
        ),
        objective="Escalate neonatal resuscitation from effective positive-pressure ventilation to coordinated compressions based on heart-rate response.",
        stem=(
            "A newborn's heart rate remains 50/min after 30 seconds of positive-pressure ventilation that visibly moves "
            "the chest; ventilation corrective steps and an alternative airway have ensured lung inflation. What should "
            "the team do next?"
        ),
        options=(
            "Stop ventilation and observe for spontaneous recovery",
            "Begin coordinated chest compressions at a 3:1 compression-to-ventilation ratio, using 100% oxygen during compressions",
            "Give intramuscular epinephrine and continue stimulation only",
            "Administer a fluid bolus before any compressions regardless of blood-loss history",
        ),
        correct=1,
        explanation=(
            "A heart rate below 60/min after 30 seconds of effective ventilation that inflates the lungs is the threshold "
            "for neonatal chest compressions. Compressions are coordinated with ventilation at 3:1, preferably through "
            "an alternative airway, and oxygen is increased during compressions. Epinephrine follows if the heart rate "
            "remains below 60/min despite adequate ventilation and compressions."
        ),
        rationales=(
            "Ongoing profound bradycardia after verified effective ventilation requires escalation, not withdrawal of respiratory support.",
            "This is the guideline sequence and ratio once effective ventilation has failed to raise the heart rate above 60/min.",
            "Intramuscular absorption is unreliable in this setting, and epinephrine does not replace coordinated ventilation and compressions.",
            "Volume is considered when blood loss or hypovolaemia is suspected; it does not precede indicated compressions in every newborn.",
        ),
        evidence="ped-neonatal-resuscitation",
        difficulty="0.53",
        seconds=65,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-107-child-pneumonia-hypoxaemia",
        subject="pediatrics",
        domain=("general-pediatrics", "General Pediatrics"),
        topic=("childhood-pneumonia", "Childhood Pneumonia"),
        concept=("imci-severe-pneumonia-triage", "IMCI Severe Pneumonia Triage"),
        objective="Recognize severe pneumonia or a general danger sign and provide oxygen, pre-referral treatment, and urgent hospital care.",
        stem=(
            "A 2-year-old child has cough, fever, lower-chest indrawing, and oxygen saturation 86% on room air. The child "
            "is conscious but distressed. What is the most important immediate management?"
        ),
        options=(
            "Send the child home with cough syrup and no follow-up",
            "Wait for a chest radiograph before correcting the hypoxaemia",
            "Give oxygen promptly and arrange urgent hospital-level treatment for severe pneumonia",
            "Give an antipyretic only because fever explains the tachypnoea",
        ),
        correct=2,
        explanation=(
            "An oxygen saturation of 86% is severe hypoxaemia and requires immediate oxygen. Lower-chest indrawing and "
            "respiratory distress support severe pneumonia requiring urgent hospital care, appropriate antimicrobial "
            "treatment, monitoring, and supportive management. Imaging can inform later decisions but must not delay "
            "stabilization."
        ),
        rationales=(
            "Severe hypoxaemia makes outpatient symptomatic treatment unsafe.",
            "Oxygen is an immediate life-saving therapy and should not wait for imaging.",
            "This addresses the urgent physiologic threat and the need for definitive severe-pneumonia care.",
            "Fever treatment may improve comfort but cannot correct hypoxaemia or bacterial lower-respiratory disease.",
        ),
        evidence="ped-imci-pneumonia",
        difficulty="0.36",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-108-child-pneumonia-danger-sign",
        subject="pediatrics",
        domain=("general-pediatrics", "General Pediatrics"),
        topic=("childhood-pneumonia", "Childhood Pneumonia"),
        concept=("imci-severe-pneumonia-triage", "IMCI Severe Pneumonia Triage"),
        objective="Recognize severe pneumonia or a general danger sign and provide oxygen, pre-referral treatment, and urgent hospital care.",
        stem=(
            "A 4-year-old with cough and fast breathing is lethargic and unable to drink. There is no wheeze, and a "
            "referral hospital is accessible. How should this child be classified and managed?"
        ),
        options=(
            "Simple cough; reassure without treatment",
            "Non-severe pneumonia; delay review for two weeks",
            "Asthma; give a bronchodilator and discharge despite the danger signs",
            "Severe pneumonia or very severe disease; give indicated pre-referral treatment and refer urgently",
        ),
        correct=3,
        explanation=(
            "Lethargy and inability to drink are general danger signs. In a child with cough or difficult breathing, "
            "either danger sign moves the classification into severe pneumonia or very severe disease and triggers urgent "
            "referral after immediate stabilization and indicated pre-referral treatment. The absence of wheeze does not "
            "make the danger signs less important."
        ),
        rationales=(
            "The systemic danger signs rule out a benign cough classification.",
            "Outpatient delay is unsafe because lethargy and inability to drink predict severe illness.",
            "No wheeze is reported, and even if wheeze were present, the danger signs would still require urgent escalation.",
            "This correctly uses IMCI danger signs to determine both severity and the urgent referral pathway.",
        ),
        evidence="ped-imci-pneumonia",
        difficulty="0.46",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-109-depression-immediate-suicide-risk",
        subject="psychiatry",
        domain=("adult-psychiatry", "Adult Psychiatry"),
        topic=("suicide-risk-management", "Suicide Risk Management"),
        concept=("suicide-risk-disposition-followup", "Suicide-Risk Disposition and Follow-up"),
        objective="Match immediate suicide risk and antidepressant initiation risk to urgent disposition, a safety plan, and appropriately early review.",
        stem=(
            "A patient with severe depression says he intends to die tonight, describes a specific method, has immediate "
            "access to the means, and cannot identify a safe person or place. What is the best next step?"
        ),
        options=(
            "Maintain immediate safety and arrange urgent specialist mental-health assessment in a supervised setting",
            "Provide a routine appointment in six weeks and allow him to leave alone",
            "Ask him to sign a no-suicide contract as the only intervention",
            "Withhold all depression treatment because asking about suicide increases risk",
        ),
        correct=0,
        explanation=(
            "Specific intent, a near-term plan, access to means, and inability to maintain safety indicate considerable "
            "immediate risk. The priority is a supervised safe environment, removal of accessible means where feasible, "
            "and urgent specialist mental-health assessment. A collaborative safety plan and treatment follow, but a "
            "promise or delayed appointment is not a substitute for containment of acute risk."
        ),
        rationales=(
            "This directly responds to the imminent risk and preserves safety while definitive assessment and treatment are arranged.",
            "A long unsupervised delay is incompatible with a stated plan, means, and intent for the same night.",
            "A signed promise does not reliably predict or prevent suicidal behaviour and cannot replace an active risk-management plan.",
            "Suicide risk should be assessed directly, and depression treatment should not be withheld merely because risk is present.",
        ),
        evidence="psych-depression-suicide-risk",
        difficulty="0.37",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-110-antidepressant-suicide-risk-review",
        subject="psychiatry",
        domain=("adult-psychiatry", "Adult Psychiatry"),
        topic=("suicide-risk-management", "Suicide Risk Management"),
        concept=("suicide-risk-disposition-followup", "Suicide-Risk Disposition and Follow-up"),
        objective="Match immediate suicide risk and antidepressant initiation risk to urgent disposition, a safety plan, and appropriately early review.",
        stem=(
            "A 22-year-old with moderate depression has intermittent passive suicidal thoughts but no current plan or "
            "intent after a full risk assessment. An SSRI is started with a collaborative risk-management plan and family "
            "support. When should suicidality be specifically reviewed first?"
        ),
        options=(
            "Only after six months if the medication has not worked",
            "About one week after starting treatment, with further review as often as risk requires",
            "No review is needed because an SSRI eliminates suicide risk immediately",
            "After the patient independently stops the medicine",
        ),
        correct=1,
        explanation=(
            "People aged 18-25 and people at increased suicide risk should be reviewed for suicidality about one week "
            "after starting or increasing an antidepressant, with subsequent review based on clinical need and no later "
            "than the recommended early interval. Treatment is not withheld solely due to risk, but it must be paired "
            "with a risk-management strategy, support, and clear routes to urgent help."
        ),
        rationales=(
            "Six months is far too late to detect early agitation, worsening mood, or emergent suicidal intent.",
            "This matches the early-review recommendation for a 22-year-old and retains individualized follow-up intensity.",
            "Antidepressants do not remove suicide risk immediately, and symptoms may fluctuate early in treatment.",
            "Planned monitoring is required; waiting for unsupervised discontinuation is unsafe and clinically incoherent.",
        ),
        evidence="psych-depression-suicide-risk",
        difficulty="0.48",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-111-schizophrenia-two-trials-clozapine",
        subject="psychiatry",
        domain=("adult-psychiatry", "Adult Psychiatry"),
        topic=("treatment-resistant-schizophrenia", "Treatment-Resistant Schizophrenia"),
        concept=("clozapine-after-two-trials", "Clozapine After Two Adequate Antipsychotic Trials"),
        objective="Confirm two genuinely adequate antipsychotic trials before offering clozapine for treatment-resistant schizophrenia.",
        stem=(
            "A patient with schizophrenia has persistent delusions despite sequential 6-week trials at optimal tolerated "
            "doses of two different antipsychotics, including one non-clozapine second-generation drug. Adherence is "
            "verified and substance use or medical causes do not explain the non-response. What is the next drug strategy?"
        ),
        options=(
            "Continue the ineffective second drug indefinitely without reassessment",
            "Combine three non-clozapine antipsychotics before considering any alternative",
            "Offer clozapine with the required baseline assessment and monitoring programme",
            "Stop all antipsychotic treatment because two failures prove the diagnosis is wrong",
        ),
        correct=2,
        explanation=(
            "Treatment-resistant schizophrenia is considered after sequential adequate trials of at least two different "
            "antipsychotics, with adherence and competing explanations checked; at least one should be a non-clozapine "
            "second-generation agent. Clozapine should then be offered, with informed discussion and the mandatory "
            "haematologic and physical-health monitoring pathway."
        ),
        rationales=(
            "Continuing an adequately failed treatment without a new rationale prolongs uncontrolled illness.",
            "Routine multi-antipsychotic stacking adds adverse effects and delays the evidence-based treatment-resistant pathway.",
            "The documented two adequate failures meet the threshold to offer clozapine with governed safety monitoring.",
            "Non-response does not by itself invalidate the diagnosis, and abrupt withdrawal risks relapse or worsening.",
        ),
        evidence="psych-clozapine",
        difficulty="0.43",
        seconds=65,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-112-schizophrenia-one-trial-not-clozapine",
        subject="psychiatry",
        domain=("adult-psychiatry", "Adult Psychiatry"),
        topic=("treatment-resistant-schizophrenia", "Treatment-Resistant Schizophrenia"),
        concept=("clozapine-after-two-trials", "Clozapine After Two Adequate Antipsychotic Trials"),
        objective="Confirm two genuinely adequate antipsychotic trials before offering clozapine for treatment-resistant schizophrenia.",
        stem=(
            "A patient still hears voices after one four-week antipsychotic trial, but pharmacy records show frequent "
            "missed doses and the prescribed dose never reached the therapeutic range. Which step is most appropriate "
            "before labeling the illness treatment resistant?"
        ),
        options=(
            "Start clozapine immediately because any persistent symptom after four weeks meets the criterion",
            "Add two antipsychotics simultaneously without addressing adherence",
            "Declare permanent treatment failure and offer no further pharmacotherapy",
            "Address adherence and complete adequate sequential therapeutic trials, including a second different antipsychotic if the first truly fails",
        ),
        correct=3,
        explanation=(
            "This has not been an adequate first trial: exposure was inconsistent, dose was subtherapeutic, and duration "
            "was short of the usual optimized 4-6-week assessment. Adherence, dose, tolerability, diagnosis, substance use, "
            "and psychological treatment should be reviewed. Clozapine is offered after two genuinely adequate sequential "
            "antipsychotic trials fail, not after an uninterpretable first attempt."
        ),
        rationales=(
            "Persistent symptoms after an inadequate, poorly adhered-to first trial do not satisfy the two-trial clozapine threshold.",
            "Polypharmacy conceals whether any one treatment works and does not correct the primary adherence problem.",
            "The evidence is insufficient to conclude that standard treatments cannot work, and abandoning care is inappropriate.",
            "This makes the current trial interpretable and preserves the required sequential evidence before a treatment-resistant label.",
        ),
        evidence="psych-clozapine",
        difficulty="0.56",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="mock-v1-113-leprosy-sensory-loss-patch",
        subject="dermatology",
        domain=("infectious-dermatology", "Infectious Dermatology"),
        topic=("leprosy-diagnosis", "Leprosy Diagnosis"),
        concept=("leprosy-cardinal-signs", "Cardinal Signs of Leprosy"),
        objective="Distinguish a cardinal sign that establishes leprosy from nonspecific skin findings requiring further evaluation.",
        stem=(
            "A patient from an endemic area has a sharply demarcated hypopigmented patch. Light touch, pinprick, and "
            "temperature sensation are definitely reduced within the patch compared with adjacent normal skin. Which "
            "interpretation is most appropriate?"
        ),
        options=(
            "Definite sensory loss in a compatible pale patch is a cardinal sign of leprosy",
            "The lesion is diagnostic of vitiligo because all pale patches are anaesthetic",
            "Leprosy is excluded unless fever and neutrophilia are present",
            "The diagnosis requires bilateral symmetrical lesions in every case",
        ),
        correct=0,
        explanation=(
            "Definite loss of sensation in a pale or reddish skin patch is one of the cardinal diagnostic signs of "
            "leprosy. The finding should be documented carefully, accompanied by peripheral-nerve examination and "
            "classification for treatment. Colour change alone is nonspecific, but objective sensory loss makes this "
            "presentation diagnostically important."
        ),
        rationales=(
            "This correctly identifies the combination of a compatible lesion and definite sensory impairment as a cardinal sign.",
            "Vitiligo causes depigmentation but does not characteristically produce objective loss of cutaneous sensation.",
            "Leprosy is a chronic infection and does not require an acute systemic inflammatory response for diagnosis.",
            "Leprosy can be focal or asymmetric; bilateral symmetry is not a diagnostic requirement.",
        ),
        evidence="derm-leprosy",
        difficulty="0.38",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-114-leprosy-thickened-nerve-deficit",
        subject="dermatology",
        domain=("infectious-dermatology", "Infectious Dermatology"),
        topic=("leprosy-diagnosis", "Leprosy Diagnosis"),
        concept=("leprosy-cardinal-signs", "Cardinal Signs of Leprosy"),
        objective="Distinguish a cardinal sign that establishes leprosy from nonspecific skin findings requiring further evaluation.",
        stem=(
            "A patient has no obvious skin patch, but the right ulnar nerve is palpably enlarged and there is objective "
            "sensory loss over its cutaneous distribution with weakness of ulnar-innervated hand muscles. Which statement "
            "is correct?"
        ),
        options=(
            "Nerve involvement can never establish leprosy without a skin lesion",
            "A thickened peripheral nerve with corresponding sensory or motor loss is a cardinal sign of leprosy",
            "Nerve thickening alone always proves leprosy even when function is entirely normal",
            "Only a positive routine bacterial blood culture can establish the diagnosis",
        ),
        correct=1,
        explanation=(
            "A thickened or enlarged peripheral nerve accompanied by sensory loss and/or weakness in the supplied "
            "territory is a cardinal sign of leprosy. Nerve enlargement without functional impairment is less specific "
            "and requires careful evaluation. Early recognition matters because ongoing neuritis can cause irreversible "
            "disability even when skin lesions are subtle or absent."
        ),
        rationales=(
            "Leprosy can present predominantly through peripheral-nerve disease, so a visible patch is not obligatory when another cardinal sign is present.",
            "The matching anatomical nerve enlargement and objective deficit satisfy the nerve-related cardinal sign.",
            "Enlargement without sensory or motor deficit is not reliably diagnostic by itself.",
            "M. leprae is not diagnosed through routine blood culture; clinical cardinal signs and selected skin-smear or other specialist evaluation are used.",
        ),
        evidence="derm-leprosy",
        difficulty="0.49",
        seconds=65,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-115-scabies-household-treatment",
        subject="dermatology",
        domain=("infectious-dermatology", "Infectious Dermatology"),
        topic=("scabies-management", "Scabies Management"),
        concept=("scabies-treatment-household-control", "Scabies Treatment and Household Control"),
        objective="Treat scabies while preventing reinfestation through simultaneous contact management and correct interpretation of post-treatment itch.",
        stem=(
            "A student has nocturnal pruritus and typical burrows in the finger webs. Two roommates share close living "
            "space but are not yet itchy. In addition to treating the student and laundering or isolating exposed items, "
            "what is the best contact-control measure?"
        ),
        options=(
            "Treat only roommates who develop fever",
            "Wait one month because asymptomatic people cannot transmit scabies",
            "Treat all household or close living contacts at the same time, even if they have no symptoms",
            "Give prophylactic systemic antibiotics to the roommates instead of scabicidal treatment",
        ),
        correct=2,
        explanation=(
            "Scabies has an asymptomatic incubation period during which transmission can occur. Simultaneous treatment of "
            "household and close contacts reduces ongoing spread and reinfestation of the index patient. Bedding and "
            "clothing are handled appropriately, and the scabicidal regimen is repeated when indicated because common "
            "treatments may not kill every egg."
        ),
        rationales=(
            "Fever is not the criterion for contact treatment and waiting for it would miss incubating infestation.",
            "Asymptomatic contacts may already be infested and can sustain household transmission.",
            "Simultaneous contact treatment is the key step that prevents a treated patient from being immediately re-exposed.",
            "Antibiotics treat bacterial complications, not the mite infestation itself.",
        ),
        evidence="derm-scabies",
        difficulty="0.36",
        seconds=55,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="mock-v1-116-scabies-post-treatment-itch",
        subject="dermatology",
        domain=("infectious-dermatology", "Infectious Dermatology"),
        topic=("scabies-management", "Scabies Management"),
        concept=("scabies-treatment-household-control", "Scabies Treatment and Household Control"),
        objective="Treat scabies while preventing reinfestation through simultaneous contact management and correct interpretation of post-treatment itch.",
        stem=(
            "Five days after correctly applied scabies treatment, a patient still has itch but no new burrows or papules. "
            "All household contacts were treated simultaneously and environmental measures were completed. What is the "
            "best interpretation?"
        ),
        options=(
            "Persistent itch at day 5 proves antimicrobial resistance and requires broad-spectrum antibiotics",
            "The original diagnosis is excluded because effective treatment stops itch within minutes",
            "Every household member must be isolated in hospital until all itch disappears",
            "Post-treatment itch can persist or transiently worsen for one to two weeks; assess for new lesions or reinfestation before calling treatment failure",
        ),
        correct=3,
        explanation=(
            "Pruritus reflects a hypersensitivity response to mite antigens and may persist or initially worsen after "
            "effective treatment. At five days, itch alone without new lesions or untreated contacts does not establish "
            "failure. The patient should be counselled, treated symptomatically when appropriate, and reassessed for new "
            "burrows, incorrect application, or reinfestation if symptoms persist or evolve."
        ),
        rationales=(
            "Scabies is caused by a mite, and itch alone at day 5 is not evidence for a bacterial process or antibiotic resistance.",
            "Inflammatory itch often outlasts eradication, so immediate disappearance is not expected.",
            "Routine hospital isolation until itch resolves is unnecessary and disproportionate for common scabies after household control.",
            "This correctly separates expected post-scabetic hypersensitivity from evidence of ongoing infestation.",
        ),
        evidence="derm-scabies",
        difficulty="0.45",
        seconds=60,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
)


# One independently measurable primary target per authored item.  The companion form reuses these
# exact targets, producing two fresh observations per concept without broad umbrella labels.
_QUESTION_TARGETS: dict[str, tuple[str, str, str]] = {
    "mock-v1-059-postmortem-lividity-body-moved": (
        "fm-pm-fixed-lividity-body-relocation",
        "Body relocation inferred from fixed lividity",
        "Infer postmortem body relocation when fixed dependent lividity is incompatible with the discovery position.",
    ),
    "mock-v1-060-postmortem-rigor-mechanism": (
        "fm-pm-rigor-atp-crossbridge-lock",
        "ATP depletion in rigor mortis",
        "Identify ATP depletion with persistent actin-myosin cross-bridges as the biochemical basis of rigor mortis.",
    ),
    "mock-v1-061-postmortem-interval-uncertainty": (
        "fm-pm-interval-multifactor-uncertainty",
        "Multifactor postmortem-interval estimation",
        "Report a qualified postmortem interval by integrating scene, temperature, lividity, rigor, and modifying factors.",
    ),
    "mock-v1-062-carbon-monoxide-normal-pao2": (
        "fm-co-cooximetry-normal-pao2",
        "Co-oximetry despite normal PaO2 in carbon monoxide exposure",
        "Use blood co-oximetry to confirm suspected carbon monoxide poisoning despite a normal dissolved-oxygen PaO2.",
    ),
    "mock-v1-063-carbon-monoxide-immediate-treatment": (
        "fm-co-immediate-high-concentration-oxygen",
        "Immediate high-concentration oxygen for carbon monoxide poisoning",
        "Start high-concentration oxygen immediately when carbon monoxide poisoning is suspected without awaiting carboxyhaemoglobin results.",
    ),
    "mock-v1-064-screening-sensitivity-calculation": (
        "cm-test-sensitivity-calculation",
        "Sensitivity calculation from diseased participants",
        "Calculate sensitivity as true positives divided by all participants who have disease by the reference standard.",
    ),
    "mock-v1-065-screening-specificity-calculation": (
        "cm-test-specificity-calculation",
        "Specificity calculation from non-diseased participants",
        "Calculate specificity as true negatives divided by all participants without disease by the reference standard.",
    ),
    "mock-v1-066-predictive-value-higher-prevalence": (
        "cm-test-higher-prevalence-ppv",
        "Higher prevalence increases positive predictive value",
        "Predict the rise in positive predictive value when disease prevalence increases while sensitivity and specificity remain fixed.",
    ),
    "mock-v1-067-predictive-value-lower-prevalence": (
        "cm-test-lower-prevalence-ppv-npv",
        "Lower prevalence decreases PPV and increases NPV",
        "Predict lower positive predictive value and higher negative predictive value when a fixed test is used in a lower-prevalence population.",
    ),
    "mock-v1-068-risk-difference-calculation": (
        "cm-association-risk-difference",
        "Risk-difference calculation",
        "Calculate the absolute excess risk by subtracting unexposed risk from exposed risk.",
    ),
    "mock-v1-069-relative-risk-calculation": (
        "cm-association-relative-risk",
        "Relative-risk calculation",
        "Calculate relative risk as exposed cumulative incidence divided by unexposed cumulative incidence.",
    ),
    "mock-v1-070-rare-exposure-study-design": (
        "cm-design-rare-exposure-retrospective-cohort",
        "Retrospective cohort for a rare documented exposure",
        "Select a retrospective cohort when records efficiently identify a rare exposure and several subsequent outcomes are of interest.",
    ),
    "mock-v1-071-rare-disease-study-design": (
        "cm-design-rare-disease-case-control",
        "Case-control design for a rare disease",
        "Select a case-control design when a rare outcome is the efficient sampling anchor for comparing prior exposures.",
    ),
    "mock-v1-072-screening-lead-time-bias": (
        "cm-screen-lead-time-bias",
        "Lead-time bias without mortality reduction",
        "Recognize longer diagnosis-to-death survival caused only by advancing diagnosis when population mortality is unchanged.",
    ),
    "mock-v1-073-screening-length-bias": (
        "cm-screen-length-bias",
        "Length bias from preferential detection of indolent disease",
        "Recognize apparent prognostic benefit caused by screening preferentially detecting disease with a long preclinical phase.",
    ),
    "mock-v1-074-secondary-attack-rate-households": (
        "cm-outbreak-sar-exclude-primary-cases",
        "Secondary attack rate excluding primary cases",
        "Calculate secondary attack rate among susceptible contacts after removing primary cases from the denominator.",
    ),
    "mock-v1-075-secondary-attack-rate-hostel": (
        "cm-outbreak-sar-exclude-immune-contacts",
        "Secondary attack rate excluding immune contacts",
        "Calculate secondary attack rate after excluding both primary cases and contacts known not to be susceptible.",
    ),
    "mock-v1-076-dtp-dropout-rate": (
        "cm-immunization-dtp1-dtp3-dropout",
        "DTP1-to-DTP3 dropout calculation",
        "Calculate series dropout as DTP1 recipients minus DTP3 recipients divided by DTP1 recipients.",
    ),
    "mock-v1-077-dtp3-coverage": (
        "cm-immunization-dtp3-coverage",
        "DTP3 administrative coverage calculation",
        "Calculate DTP3 coverage as documented DTP3 recipients divided by the validated target infant population.",
    ),
    "mock-v1-078-stemi-primary-pci": (
        "med-acs-stemi-timely-primary-pci",
        "Timely primary PCI for acute STEMI",
        "Activate primary PCI with immediate antithrombotic treatment when STEMI presents within the reperfusion window and PCI is timely available.",
    ),
    "mock-v1-079-nstemi-initial-aspirin": (
        "med-acs-nstemi-prompt-aspirin",
        "Prompt aspirin in NSTEMI",
        "Give a loading dose of aspirin promptly for NSTEMI when there is no active bleeding or aspirin hypersensitivity.",
    ),
    "mock-v1-080-right-ventricular-infarction": (
        "med-acs-rv-infarct-preload-support",
        "Preload support in right-ventricular infarction",
        "Avoid preload-reducing drugs and use a cautious fluid challenge for hypotensive right-ventricular infarction with clear lungs.",
    ),
    "mock-v1-081-bradycardia-atropine-failed": (
        "med-brady-atropine-refractory-transcutaneous-pacing",
        "Transcutaneous pacing after atropine fails",
        "Start transcutaneous pacing when haemodynamically compromising bradycardia does not respond to atropine.",
    ),
    "mock-v1-082-bradycardia-first-line-atropine": (
        "med-brady-first-line-atropine",
        "First-line atropine for symptomatic bradycardia",
        "Select intravenous atropine as initial drug treatment for symptomatic adult bradycardia while preparing escalation.",
    ),
    "mock-v1-083-bradycardia-transvenous-pacing": (
        "med-brady-transvenous-pacing-escalation",
        "Temporary transvenous pacing escalation",
        "Escalate unstable high-grade block with unreliable transcutaneous capture to expert-led temporary transvenous pacing.",
    ),
    "mock-v1-084-septic-shock-norepinephrine": (
        "med-shock-sepsis-first-line-norepinephrine",
        "First-line norepinephrine in septic shock",
        "Start norepinephrine when septic shock remains hypotensive after appropriate initial crystalloid resuscitation.",
    ),
    "mock-v1-085-adrenal-crisis-hydrocortisone-fluids": (
        "med-shock-adrenal-crisis-hydrocortisone-fluid",
        "Immediate hydrocortisone and fluid for adrenal crisis",
        "Treat suspected adrenal crisis immediately with parenteral hydrocortisone and rapid isotonic fluid, adding dextrose when needed.",
    ),
    "mock-v1-086-anaphylaxis-im-epinephrine": (
        "med-shock-anaphylaxis-im-epinephrine",
        "Intramuscular epinephrine for anaphylaxis",
        "Give intramuscular epinephrine in the anterolateral thigh as immediate first-line treatment for anaphylaxis.",
    ),
    "mock-v1-087-dka-low-potassium": (
        "med-dka-hypokalaemia-replace-before-insulin",
        "Potassium replacement before insulin in hypokalaemic DKA",
        "Postpone insulin and replace potassium when DKA presents with potassium below the safe insulin-initiation threshold.",
    ),
    "mock-v1-088-dka-add-dextrose-continue-insulin": (
        "med-dka-dextrose-continue-insulin",
        "Dextrose addition while insulin clears ketoacidosis",
        "Add dextrose and continue adjusted insulin when glucose falls before ketoacidosis has biochemically resolved.",
    ),
    "mock-v1-089-dka-resolution-criteria": (
        "med-dka-biochemical-resolution",
        "Biochemical resolution of DKA",
        "Confirm DKA resolution using ketonaemia with venous pH or bicarbonate rather than glucose normalization alone.",
    ),
    "mock-v1-090-hyperkalaemia-ecg-calcium": (
        "med-hyperk-ecg-calcium-stabilization",
        "Intravenous calcium for hyperkalaemic ECG toxicity",
        "Prioritize intravenous calcium to stabilize the myocardium when acute hyperkalaemia produces ECG toxicity.",
    ),
    "mock-v1-091-hyperkalaemia-insulin-glucose": (
        "med-hyperk-insulin-glucose-shift",
        "Insulin-glucose intracellular potassium shift",
        "Use intravenous insulin with glucose and glucose monitoring to shift potassium intracellularly during acute hyperkalaemia.",
    ),
    "mock-v1-092-hyperkalaemia-emergency-dialysis": (
        "med-hyperk-refractory-urgent-dialysis",
        "Urgent dialysis for refractory hyperkalaemia",
        "Arrange urgent dialysis when severe hyperkalaemia persists or rebounds with negligible renal clearance despite temporizing therapy.",
    ),
    "mock-v1-093-pulmonary-tb-initial-naat": (
        "med-tb-pulmonary-initial-rapid-naat",
        "Initial rapid molecular testing for pulmonary TB",
        "Use a WHO-recommended rapid automated nucleic-acid amplification test as the initial bacteriological test for suspected pulmonary TB.",
    ),
    "mock-v1-094-tb-meningitis-csf-naat": (
        "med-tb-meningitis-csf-rapid-naat",
        "Rapid molecular testing of CSF for TB meningitis",
        "Test cerebrospinal fluid with a WHO-recommended rapid molecular assay when tuberculous meningitis is suspected.",
    ),
    "mock-v1-095-tb-rifampicin-resistance-result": (
        "med-tb-rif-resistance-actionable-pathway",
        "Action after molecular rifampicin resistance detection",
        "Treat a rapid molecular rifampicin-resistance signal as actionable and obtain expanded susceptibility testing through the resistant-TB pathway.",
    ),
    "mock-v1-096-wake-up-stroke-imaging-selection": (
        "med-stroke-wakeup-advanced-imaging-selection",
        "Advanced-imaging selection for wake-up stroke",
        "Use urgent advanced brain and vessel imaging to select eligible wake-up stroke patients for thrombolysis or thrombectomy.",
    ),
    "mock-v1-097-stroke-bridging-thrombectomy": (
        "med-stroke-bridging-thrombolysis-thrombectomy",
        "Bridging thrombolysis without delaying thrombectomy",
        "Give eligible intravenous thrombolysis and proceed directly to thrombectomy for early large-vessel occlusion without awaiting clinical response.",
    ),
    "mock-v1-098-disabling-low-nihss-thrombolysis": (
        "med-stroke-disabling-low-nihss-thrombolysis",
        "Thrombolysis for a disabling low-NIHSS deficit",
        "Base thrombolysis on whether the deficit is disabling rather than excluding treatment solely because the NIHSS score is low.",
    ),
    "mock-v1-099-sbp-pmn-threshold": (
        "med-sbp-ascitic-pmn-250-treatment",
        "SBP diagnosis at ascitic PMN 250/mm3",
        "Diagnose and promptly treat spontaneous bacterial peritonitis when ascitic polymorphonuclear cells are at least 250 per mm3.",
    ),
    "mock-v1-100-sbp-secondary-prophylaxis": (
        "med-sbp-secondary-antibiotic-prophylaxis",
        "Secondary prophylaxis after spontaneous bacterial peritonitis",
        "Start guideline-appropriate secondary antibiotic prophylaxis after recovery from an SBP episode because recurrence risk is high.",
    ),
    "mock-v1-101-thyroid-storm-iodine-sequence": (
        "med-thyroid-storm-thionamide-before-iodide",
        "Thionamide before iodide in thyroid storm",
        "Administer a thionamide before iodide in thyroid storm to block organification before providing an iodine load.",
    ),
    "mock-v1-102-thyroid-storm-complete-regimen": (
        "med-thyroid-storm-multitarget-regimen",
        "Multitarget thyroid-storm treatment",
        "Combine beta blockade, thionamide, delayed iodide, glucocorticoid, supportive care, and trigger treatment in thyroid storm.",
    ),
    "mock-v1-103-imci-severe-dehydration-classification": (
        "ped-imci-severe-dehydration-classification",
        "IMCI classification of severe dehydration",
        "Classify severe dehydration when at least two severe IMCI dehydration signs are present and initiate urgent Plan C care.",
    ),
    "mock-v1-104-imci-plan-c-iv-fluid": (
        "ped-imci-plan-c-isotonic-fluid",
        "Age-adjusted intravenous Plan C rehydration",
        "Start age-adjusted Plan C with Ringer lactate or normal saline when severe dehydration and intravenous capability are present.",
    ),
    "mock-v1-105-neonatal-resuscitation-ppv": (
        "ped-nrp-apnoea-bradycardia-ppv",
        "Positive-pressure ventilation for neonatal apnoea or bradycardia",
        "Begin positive-pressure ventilation when a newborn remains apnoeic, gasping, or has heart rate below 100 after initial steps.",
    ),
    "mock-v1-106-neonatal-resuscitation-compressions": (
        "ped-nrp-compressions-after-effective-ventilation",
        "Neonatal compressions after effective ventilation",
        "Begin coordinated 3:1 chest compressions when heart rate remains below 60 after 30 seconds of effective lung ventilation.",
    ),
    "mock-v1-107-child-pneumonia-hypoxaemia": (
        "ped-imci-pneumonia-hypoxaemia-oxygen-referral",
        "Oxygen and referral for hypoxaemic childhood pneumonia",
        "Give oxygen immediately and arrange hospital-level treatment when childhood pneumonia presents with hypoxaemia.",
    ),
    "mock-v1-108-child-pneumonia-danger-sign": (
        "ped-imci-pneumonia-danger-sign-referral",
        "Urgent referral for a pneumonia danger sign",
        "Classify severe pneumonia or very severe disease and give pre-referral care when cough is accompanied by a general danger sign.",
    ),
    "mock-v1-109-depression-immediate-suicide-risk": (
        "psych-suicide-imminent-supervised-assessment",
        "Supervised urgent assessment for imminent suicide risk",
        "Maintain immediate safety and arrange urgent specialist assessment in a supervised setting when intent, plan, means, and timing indicate imminent risk.",
    ),
    "mock-v1-110-antidepressant-suicide-risk-review": (
        "psych-suicide-young-adult-one-week-review",
        "One-week suicide-risk review after starting an antidepressant",
        "Review suicidality about one week after antidepressant initiation in a young adult at increased risk, then as often as clinically required.",
    ),
    "mock-v1-111-schizophrenia-two-trials-clozapine": (
        "psych-clozapine-after-two-adequate-trials",
        "Clozapine after two adequate antipsychotic trials",
        "Offer clozapine with required monitoring after verified non-response to two sequential adequate antipsychotic trials.",
    ),
    "mock-v1-112-schizophrenia-one-trial-not-clozapine": (
        "psych-clozapine-confirm-adequate-trials-first",
        "Confirm adequate antipsychotic trials before clozapine",
        "Correct adherence and dose-duration inadequacy and complete two genuine sequential trials before diagnosing treatment resistance.",
    ),
    "mock-v1-113-leprosy-sensory-loss-patch": (
        "derm-leprosy-patch-definite-sensory-loss",
        "Definite sensory loss in a compatible leprosy patch",
        "Recognize definite sensory loss within a pale or reddish skin patch as a cardinal sign establishing leprosy.",
    ),
    "mock-v1-114-leprosy-thickened-nerve-deficit": (
        "derm-leprosy-thickened-nerve-functional-loss",
        "Thickened peripheral nerve with functional loss in leprosy",
        "Recognize a thickened peripheral nerve with corresponding sensory or motor impairment as a cardinal sign of leprosy.",
    ),
    "mock-v1-115-scabies-household-treatment": (
        "derm-scabies-simultaneous-contact-treatment",
        "Simultaneous treatment of scabies contacts",
        "Treat household and close contacts simultaneously with the index patient to prevent asymptomatic transmission and reinfestation.",
    ),
    "mock-v1-116-scabies-post-treatment-itch": (
        "derm-scabies-expected-post-treatment-pruritus",
        "Expected pruritus after effective scabies treatment",
        "Recognize short-term persistent itch without new lesions as compatible with successful treatment before diagnosing reinfestation or failure.",
    ),
}

if set(_QUESTION_TARGETS) != {question.slug for question in _BASE_QUESTIONS}:
    raise ValueError("Medicine/allied question target map does not exactly cover the base block")

QUESTIONS: tuple[QuestionSpec, ...] = tuple(
    retarget_question(
        question,
        concept_code=_QUESTION_TARGETS[question.slug][0],
        concept_name=_QUESTION_TARGETS[question.slug][1],
        learning_objective=_QUESTION_TARGETS[question.slug][2],
    )
    for question in _BASE_QUESTIONS
)


__all__ = ("EVIDENCE", "QUESTIONS")

from __future__ import annotations

from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    QuestionStyle,
    companion_q,
    evidence,
    q,
)

EVIDENCE = (
    evidence(
        "req-018-iceberg-evidence",
        "Principles of Epidemiology in Public Health Practice, Third Edition",
        "US Centers for Disease Control and Prevention",
        "https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson1/section9.html",
        (
            "Lesson 1, Section 9, Natural History and Spectrum of Disease: subclinical "
            "disease and the iceberg analogy"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-019-isoniazid-evidence",
        (
            "Official ATS/CDC/IDSA Clinical Practice Guidelines: Treatment of "
            "Drug-Susceptible Tuberculosis"
        ),
        "American Thoracic Society, CDC, and Infectious Diseases Society of America",
        (
            "https://www.cdc.gov/tb/publications/guidelines/pdf/"
            "clin-infect-dis.-2016-nahid-cid_ciw376.pdf"
        ),
        (
            "Table 3, Isoniazid note: pyridoxine 25-50 mg/day for people at risk of "
            "neuropathy and expert-recommended 100 mg/day when peripheral neuropathy is present"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-020-radial-orthosis-evidence",
        "Compressive Radial Mononeuropathy",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK557520/",
        (
            "Treatment / Management: physical rehabilitation and a soft wrist splint that "
            "holds the wrist in extension, with dynamic splinting and range-of-motion work"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-021-ottawa-evidence",
        "Health Promotion Emblem",
        "World Health Organization",
        "https://www.who.int/teams/health-promotion/enhanced-wellbeing/first-global-conference/emblem",
        (
            "Logo explanation, paragraphs a-c: five Ottawa Charter action areas and the "
            "integrated strategies of advocate, enable, and mediate"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-022-magerl-evidence",
        "A comprehensive classification of thoracic and lumbar injuries",
        "European Spine Journal / PubMed",
        "https://pubmed.ncbi.nlm.nih.gov/7866834/",
        (
            "Title and Abstract: Magerl et al. 1994 classification derived from 1,445 "
            "thoracolumbar injuries and based primarily on pathomorphological criteria"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-023-uterine-rupture-evidence",
        "Risk factors and outcomes associated with type of uterine rupture",
        "Archives of Gynecology and Obstetrics / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC9633527/",
        (
            "Methods, Definition of uterine rupture: complete disruption includes serosa "
            "and communicates with the peritoneal cavity; dehiscence leaves serosa intact"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-024-wuchereria-evidence",
        "DPDx: Lymphatic Filariasis",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/dpdx/lymphaticfilariasis/index.html",
        (
            "Wuchereria bancrofti life cycle, Clinical Features, morphology paragraphs "
            "for microfilariae and adults, and Diagnostic Findings: Microscopy"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-025-popq-evidence",
        "How to use the Pelvic Organ Prolapse Quantification (POP-Q) system?",
        "International Urogynecology Journal / PubMed",
        "https://pubmed.ncbi.nlm.nih.gov/30614056/",
        (
            "Abstract, Results: six defined vaginal points, their compartments, hymenal "
            "reference, additional measurements, and staging by the lowest extent"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-026-express-evidence",
        "EX-PRESS Glaucoma Filtration Device: efficacy, safety, and predictability",
        "Medical Devices: Evidence and Research / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC4562650/",
        (
            "Indications for usage and Surgical technique: uncontrolled glaucoma framing "
            "and standard implantation beneath a partial-thickness scleral flap"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-027-graves-pregnancy-evidence",
        "Hyperthyroidism in Pregnancy",
        "American Thyroid Association",
        "https://www.thyroid.org/hyperthyroidism-in-pregnancy/",
        (
            "Treatment options for Graves disease in pregnancy: PTU preferred through week "
            "16, lowest effective dose, free T4 target, monitoring, and no block-and-replace"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-028-ppv-evidence",
        "Screening for Antibody to the Human Immunodeficiency Virus",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/eis/downloads/xscreening-hiv-student-871-703.pdf",
        (
            "Summary of Screening Test Measures: predictive value positive equals true "
            "positives divided by all positive test results, TP / (TP + FP)"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-029-malaria-programme-evidence",
        "National Strategic Plan for Malaria Elimination in India 2023-2027",
        "National Center for Vector Borne Disease Control, Ministry of Health and Family Welfare",
        "https://nhm.hp.gov.in/storage/app/media/National-Strategic-Plan-Malaria-2023-27.pdf",
        (
            "Executive Summary Table 1 (page xxx), Unit 2 Tables 1-2 (pages 9-10), "
            "Unit 3.1 (page 14), and Annexure 9 (page 74): category definitions and goals"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-030-trichomoniasis-evidence",
        "Trichomoniasis: STI Treatment Guidelines",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/std/treatment-guidelines/trichomoniasis.htm",
        (
            "Diagnostic Considerations; Treatment; Other Management Considerations; "
            "Follow-Up; and Management of Sex Partners"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-031-pqli-evidence",
        "First Things First: Meeting Basic Human Needs in the Developing Countries",
        "World Bank",
        "https://documents1.worldbank.org/curated/en/882331468179936655/pdf/997710english.pdf",
        (
            "Chapter 4, page 88: discussion of Morris's historical PQLI, its three equally "
            "weighted indicators, and limitations"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-032-lattice-evidence",
        (
            "Interventions for asymptomatic retinal breaks and lattice degeneration for "
            "preventing retinal detachment"
        ),
        "Cochrane Review / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC4730545/",
        (
            "Background and conclusions: break-mediated rhegmatogenous detachment, the association "
            "of asymptomatic breaks and lattice with later detachment, and insufficient trial "
            "evidence for routine prophylactic treatment"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-033-benralizumab-evidence",
        "FASENRA (benralizumab) injection, Full Prescribing Information",
        "US Food and Drug Administration",
        "https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/761070s023lbl.pdf",
        (
            "Section 12.1, Mechanism of Action: direct IL-5 receptor alpha binding and "
            "afucosylated-Fc-mediated antibody-dependent cellular cytotoxicity"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-034-naegele-evidence",
        "Methods for Estimating the Due Date",
        "American College of Obstetricians and Gynecologists",
        "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2017/05/methods-for-estimating-the-due-date",
        (
            "Background and Recommendations: LMP-based EDD is 280 days and assumes a regular "
            "28-day cycle with ovulation on day 14; first-trimester ultrasound is most accurate"
        ),
        verified_on="2026-07-17",
    ),
)


q018_a = q(
    slug="requested-v1-018-a",
    subject="community-medicine",
    domain=("req-018-epidemiology", "Epidemiology and disease spectrum"),
    topic=("req-018-disease-spectrum", "Clinical and subclinical disease"),
    concept=("req-018-iceberg", "Iceberg phenomenon of disease"),
    objective=(
        "Interpret the epidemiologic iceberg as clinically recognized disease overlying a "
        "larger pool of subclinical, mild, early, or undiagnosed disease."
    ),
    stem=(
        "A community survey detects many infections in people who have no symptoms, while only "
        "a small number of people with the same infection have attended clinics. Which concept "
        "best explains the relation between the clinic count and the survey findings?"
    ),
    options=(
        "A secular trend caused by changes over calendar time",
        "An ecological fallacy caused by applying group data to individuals",
        "Herd protection produced by a high immune proportion",
        "The iceberg phenomenon, with clinical cases forming the visible tip",
    ),
    correct=3,
    explanation=(
        "The iceberg phenomenon describes recognized clinical illness as the visible tip above "
        "a larger reservoir of subclinical, mild, early, or undiagnosed disease. Clinic records "
        "therefore may show only a fraction of the total biologic burden found by active study."
    ),
    rationales=(
        "A secular trend describes change with time, not hidden disease at one point in time.",
        "Ecological fallacy concerns invalid individual inference from group-level associations.",
        "Herd protection concerns reduced transmission among susceptible people, not case visibility.",
        "Clinical diagnoses are the visible tip; inapparent and undetected disease lies beneath it.",
    ),
    evidence="req-018-iceberg-evidence",
    difficulty="0.23",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q018_b = companion_q(
    original=q018_a,
    slug="requested-v1-018-b",
    stem=(
        "After an exposure has initiated a disease process, measurable pathological changes "
        "develop before the affected person notices any symptom. In the natural history of "
        "disease, how should this interval be classified?"
    ),
    options=(
        "The subclinical stage",
        "The stage of clinical disability",
        "The convalescent carrier stage",
        "The stage of population immunity",
    ),
    correct=0,
    explanation=(
        "Subclinical disease extends from initiation of the pathological process until symptoms "
        "begin. The person is asymptomatic or has inapparent disease, although screening or "
        "laboratory methods may already detect changes; some cases never become clinically apparent."
    ),
    rationales=(
        "Pathological change without apparent symptoms is the defining subclinical interval.",
        "Clinical disability occurs after manifestations are apparent and function is affected.",
        "A convalescent carrier has recovered clinically but continues to harbor an infectious agent.",
        "Population immunity is a group property and is not an individual's disease stage.",
    ),
    difficulty="0.18",
    seconds=45,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q018_c = companion_q(
    original=q018_a,
    slug="requested-v1-018-c",
    stem=(
        "Routine surveillance for an infection relies almost entirely on symptomatic people who "
        "seek care. A separate prevalence study shows that mild and asymptomatic infection is "
        "common. Which interpretation of the routine count is most defensible?"
    ),
    options=(
        "It directly measures every infection because symptoms are required for infection",
        "It likely underestimates total infection because much of the iceberg is not diagnosed",
        "It must overestimate prevalence because clinical cases are always false positives",
        "It measures incidence and prevalence identically regardless of follow-up time",
    ),
    correct=1,
    explanation=(
        "When the disease spectrum includes inapparent and mild states, passive clinical "
        "surveillance captures mainly the visible tip. The count remains useful for recognized "
        "illness but cannot be treated as a complete measure of all infections in the population."
    ),
    rationales=(
        "Infection can be asymptomatic, so symptom-based reporting cannot enumerate every infection.",
        "A large subclinical reservoir makes passive clinical counts lower than total infection burden.",
        "Clinical recognition does not make every reported case a false-positive result.",
        "Incidence and prevalence have different numerators and time dimensions despite shared cases.",
    ),
    difficulty="0.27",
    seconds=55,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.APPLICATION,
)


q019_a = q(
    slug="requested-v1-019-a",
    subject="pharmacology",
    domain=("req-019-antimicrobials", "Antimicrobial pharmacology"),
    topic=("req-019-antitubercular", "Antitubercular adverse-effect prevention"),
    concept=("req-019-inh-neuropathy", "Isoniazid neuropathy and pyridoxine"),
    objective=(
        "Select pyridoxine supplementation for people receiving isoniazid who are at risk of "
        "or have developed peripheral neuropathy."
    ),
    stem=(
        "An adult with diabetes is starting an isoniazid-containing regimen. The prescriber wants "
        "to reduce the risk of isoniazid-associated peripheral neuropathy. Which vitamin should "
        "be prescribed for this purpose?"
    ),
    options=(
        "Thiamine (vitamin B1)",
        "Folic acid (vitamin B9)",
        "Pyridoxine (vitamin B6)",
        "Cyanocobalamin (vitamin B12)",
    ),
    correct=2,
    explanation=(
        "Isoniazid can produce a pyridoxine-related peripheral neuropathy. Official tuberculosis "
        "guidance recommends pyridoxine with isoniazid for people at increased neuropathy risk, "
        "including those with diabetes, pregnancy, HIV, malnutrition, alcohol use, or renal failure."
    ),
    rationales=(
        "Thiamine treats or prevents thiamine-deficiency syndromes but is not the INH-specific supplement.",
        "Folic acid supports folate metabolism but does not prevent isoniazid-associated neuropathy.",
        "Pyridoxine is the recommended supplement for isoniazid recipients at neuropathy risk.",
        "Vitamin B12 deficiency can cause neuropathy, but B12 is not the routine INH countermeasure.",
    ),
    evidence="req-019-isoniazid-evidence",
    difficulty="0.18",
    seconds=45,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q019_b = companion_q(
    original=q019_a,
    slug="requested-v1-019-b",
    stem=(
        "A pregnant adult is prescribed daily isoniazid as part of tuberculosis treatment and has "
        "no neuropathic symptoms. Which accompanying pyridoxine plan matches the cited guideline's "
        "prophylaxis for a person at increased neuropathy risk?"
    ),
    options=(
        "Withhold every B vitamin unless numbness develops",
        "Give vitamin B12 at 1 mg intramuscularly each week",
        "Give folic acid alone because pregnancy removes the INH neuropathy risk",
        "Give pyridoxine 25-50 mg orally each day",
    ),
    correct=3,
    explanation=(
        "Pregnancy is specifically listed among the settings in which pyridoxine should accompany "
        "isoniazid because neuropathy risk is increased. The guideline gives a preventive daily "
        "range of 25-50 mg; this is distinct from the higher expert dose used once neuropathy exists."
    ),
    rationales=(
        "Waiting for symptoms misses guideline-supported prevention in an explicitly high-risk setting.",
        "Parenteral vitamin B12 is not the recommended isoniazid neuropathy prophylaxis.",
        "Pregnancy is a reason to provide pyridoxine, not a reason to omit it.",
        "Daily pyridoxine 25-50 mg is the cited preventive range for at-risk isoniazid recipients.",
    ),
    difficulty="0.28",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q019_c = companion_q(
    original=q019_a,
    slug="requested-v1-019-c",
    stem=(
        "During an isoniazid-containing regimen, an adult develops a confirmed peripheral "
        "neuropathy. According to the expert dosing note in the cited tuberculosis guideline, "
        "which pyridoxine dose is recommended for neuropathy that is already present?"
    ),
    options=(
        "100 mg daily",
        "1 mg once monthly",
        "5 mg on alternate days",
        "2 g as a single dose",
    ),
    correct=0,
    explanation=(
        "The guideline distinguishes prevention from treatment of established neuropathy. It lists "
        "25-50 mg of pyridoxine daily for at-risk people receiving isoniazid, while experts "
        "recommend increasing pyridoxine to 100 mg daily when peripheral neuropathy is present."
    ),
    rationales=(
        "The cited expert recommendation for established peripheral neuropathy is pyridoxine 100 mg/day.",
        "One milligram monthly is far below the cited daily therapeutic supplementation approach.",
        "Five milligrams on alternate days does not match either cited prevention or neuropathy dosing.",
        "A two-gram single dose is not a pyridoxine regimen for isoniazid-associated neuropathy.",
    ),
    difficulty="0.34",
    seconds=50,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.RECALL,
)


q020_a = q(
    slug="requested-v1-020-a",
    subject="orthopedics",
    domain=("req-020-peripheral-nerve", "Peripheral nerve rehabilitation"),
    topic=("req-020-radial-palsy", "Radial nerve motor deficit"),
    concept=("req-020-extension-orthosis", "Extension orthosis for radial nerve palsy"),
    objective=(
        "Choose a wrist or dynamic extension orthosis that supports hand function during radial "
        "nerve palsy rehabilitation."
    ),
    stem=(
        "After a radial nerve palsy, an adult has wrist drop and weak finger extension but can flex "
        "the fingers. Which orthotic principle is most appropriate during conservative rehabilitation?"
    ),
    options=(
        "Immobilize the wrist in full flexion to rest the extensors",
        "Support the wrist in extension while preserving useful finger flexion",
        "Block every finger joint in rigid extension throughout the day",
        "Hold the wrist in ulnar deviation without controlling flexion",
    ),
    correct=1,
    explanation=(
        "Radial palsy removes active wrist and digital extension. Supporting the wrist in extension "
        "improves the mechanical position for finger flexion and functional grasp, while an "
        "appropriately designed orthosis should still permit useful motion rather than rigidly fixing the hand."
    ),
    rationales=(
        "Wrist flexion compounds wrist drop and gives the finger flexors a poor functional position.",
        "Extension support substitutes for weak extensors while retaining active grasp through flexion.",
        "Rigidly blocking all finger motion prevents grasp and is not the functional orthotic goal.",
        "Ulnar deviation alone does not correct the central loss of wrist and digital extension.",
    ),
    evidence="req-020-radial-orthosis-evidence",
    difficulty="0.25",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q020_b = companion_q(
    original=q020_a,
    slug="requested-v1-020-b",
    stem=(
        "A hand therapist is selecting a functional device for radial nerve palsy. The desired "
        "device should assist finger and thumb opening but allow the person to close the hand "
        "actively around an object. Which design best meets that aim?"
    ),
    options=(
        "A rigid resting splint that fixes every digit in flexion",
        "A thumb-spica that leaves the dropped wrist unsupported",
        "A dynamic extension orthosis that assists opening and permits active flexion",
        "An elbow brace locked in extension with no hand component",
    ),
    correct=2,
    explanation=(
        "A dynamic radial-palsy orthosis can provide an extension assist for the wrist, fingers, or "
        "thumb while allowing the intact flexors to close the hand. This supports alternating grasp "
        "and release during nerve recovery and rehabilitation rather than immobilizing useful muscles."
    ),
    rationales=(
        "Fixing the digits in flexion prevents opening and does not substitute for lost extension.",
        "A thumb-only device does not address the dropped wrist and finger-extension deficit.",
        "Dynamic extension assistance enables opening while intact flexors remain available for grasp.",
        "Elbow positioning alone cannot restore the wrist and digital mechanics required for release.",
    ),
    difficulty="0.31",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q020_c = companion_q(
    original=q020_a,
    slug="requested-v1-020-c",
    stem=(
        "A person with compressive radial mononeuropathy is managed non-operatively while nerve "
        "recovery is monitored. Which simple splint position is specifically described as part of "
        "physical rehabilitation for this condition?"
    ),
    options=(
        "Forearm pronation with the wrist unsupported",
        "Maximal wrist flexion with tight finger flexion",
        "Neutral wrist position with all digits bound together",
        "The wrist held in extension by a soft wrist splint",
    ),
    correct=3,
    explanation=(
        "Conservative care for compressive radial mononeuropathy includes rehabilitation and a soft "
        "wrist splint that holds the wrist in extension. The position counters wrist drop, supports "
        "hand use, and can be combined with dynamic splinting and range-of-motion exercises."
    ),
    rationales=(
        "Pronation without wrist support leaves the characteristic wrist drop uncorrected.",
        "Maximal flexion worsens the deforming posture and impairs effective finger flexion.",
        "Binding all digits together unnecessarily sacrifices useful independent finger movement.",
        "A soft extension splint is specifically described in conservative radial mononeuropathy care.",
    ),
    difficulty="0.20",
    seconds=45,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.RECALL,
)


q021_a = q(
    slug="requested-v1-021-a",
    subject="community-medicine",
    domain=("req-021-health-promotion", "Health promotion"),
    topic=("req-021-ottawa-actions", "Ottawa Charter action areas"),
    concept=("req-021-ottawa-application", "Application of Ottawa Charter action areas"),
    objective=(
        "Map health-promotion interventions to the five Ottawa Charter action areas rather than "
        "treating all interventions as individual health education."
    ),
    stem=(
        "A city passes and enforces a smoke-free indoor-workplace ordinance after reviewing local "
        "exposure data. Which Ottawa Charter action area is represented most directly?"
    ),
    options=(
        "Build healthy public policy",
        "Develop personal skills",
        "Strengthen community action",
        "Reorient health services",
    ),
    correct=0,
    explanation=(
        "A binding municipal ordinance changes the policy environment in which health choices and "
        "exposures occur, so it is an example of building healthy public policy. Education may "
        "accompany the ordinance, but the defining intervention is the policy itself."
    ),
    rationales=(
        "Legislation and enforcement directly alter public policy to make the environment healthier.",
        "Personal-skills development teaches individual capabilities rather than enacting an ordinance.",
        "Community action centers on collective ownership and control, not merely government legislation.",
        "Reorienting services changes health-care priorities toward prevention and promotion.",
    ),
    evidence="req-021-ottawa-evidence",
    difficulty="0.20",
    seconds=45,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q021_b = companion_q(
    original=q021_a,
    slug="requested-v1-021-b",
    stem=(
        "Residents of several villages form a council, select their own nutrition priorities, "
        "control a local grant, and monitor the agreed activities. Which Ottawa Charter action "
        "area is the closest match?"
    ),
    options=(
        "Create supportive environments",
        "Strengthen community action",
        "Develop personal skills",
        "Reorient health services",
    ),
    correct=1,
    explanation=(
        "The residents collectively set priorities, control resources, and act on decisions. Those "
        "features express community empowerment and ownership, which place the intervention under "
        "strengthening community action rather than a professionally directed education programme."
    ),
    rationales=(
        "Supportive environments concern living and working conditions more than community control itself.",
        "Collective priority-setting and control of resources are central to stronger community action.",
        "Personal skills are individual knowledge and abilities, not community governance of a programme.",
        "No change in the orientation or organization of health-care services is described here.",
    ),
    difficulty="0.25",
    seconds=50,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q021_c = companion_q(
    original=q021_a,
    slug="requested-v1-021-c",
    stem=(
        "A primary-care network shifts staff time and funding from exclusively treating established "
        "disease to prevention, outreach, and collaboration with schools. Which Ottawa Charter "
        "action area does this organizational change illustrate?"
    ),
    options=(
        "Build healthy public policy",
        "Develop personal skills",
        "Reorient health services",
        "Create supportive environments",
    ),
    correct=2,
    explanation=(
        "The network is changing the mandate and resource balance of health care so that prevention, "
        "promotion, outreach, and cross-sector work become core functions. That is reorientation of "
        "health services, even though individual education and community partnership may also occur."
    ),
    rationales=(
        "No law or cross-government policy instrument is the primary intervention in this scenario.",
        "Teaching skills may occur, but the defining change is to the health service's organization.",
        "Moving services toward prevention and collaboration is the reorientation action area.",
        "Supportive settings may result, but the principal change is within the health service itself.",
    ),
    difficulty="0.29",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)


q022_a = q(
    slug="requested-v1-022-a",
    subject="orthopedics",
    domain=("req-022-spine-trauma", "Spine trauma classification"),
    topic=("req-022-historical-classifications", "Historical regional spine classifications"),
    concept=("req-022-magerl-scope", "Historical AO-Magerl thoracolumbar scope"),
    objective=(
        "Recognize that the original 1994 Magerl classification addressed thoracic and lumbar "
        "injuries and avoid applying that historical label ambiguously to cervical schemes."
    ),
    stem=(
        "An archival methods section states that investigators used the classification proposed "
        "by Magerl and colleagues in 1994 after reviewing 1,445 injuries. Which anatomical region "
        "did that original classification address?"
    ),
    options=(
        "Only odontoid fractures of the axis",
        "Only subaxial cervical dislocations",
        "Only sacral insufficiency fractures",
        "Thoracic and lumbar spine injuries",
    ),
    correct=3,
    explanation=(
        "The 1994 Magerl paper is explicitly a comprehensive classification of thoracic and lumbar "
        "injuries and was derived from a thoracolumbar series. Modern AO systems cover additional "
        "regions, so the historical AO-Magerl name should not be used without stating its region and era."
    ),
    rationales=(
        "Odontoid fractures are cervical injuries and were not the scope of the original Magerl paper.",
        "Subaxial cervical trauma has defined cervical systems distinct from this historical source.",
        "The original series was not a classification confined to sacral insufficiency injury.",
        "The title and study population identify thoracic and lumbar injuries as the intended scope.",
    ),
    evidence="req-022-magerl-evidence",
    difficulty="0.25",
    seconds=50,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.RECALL,
)

q022_b = companion_q(
    original=q022_a,
    slug="requested-v1-022-b",
    stem=(
        "A literature table lists several named historical classification systems. One row cites "
        "Magerl, Aebi, Gertzbein, Harms, and Nazarian and says the system is based primarily on "
        "pathomorphological criteria. Which row heading is accurate?"
    ),
    options=(
        "1994 comprehensive classification of thoracic and lumbar injuries",
        "Odontoid fracture-line classification for C2 injuries",
        "Traumatic spondylolisthesis classification for the axis",
        "Mechanistic classification limited to lower cervical injuries",
    ),
    correct=0,
    explanation=(
        "The author list, year, and pathomorphological basis identify the original Magerl "
        "classification of thoracic and lumbar injuries. The other headings describe cervical "
        "classification domains and should not be collapsed into the historical AO-Magerl label."
    ),
    rationales=(
        "This heading matches the original paper's year, authors, regional scope, and stated basis.",
        "A dens fracture-line system concerns the upper cervical spine rather than thoracolumbar injuries.",
        "Traumatic axis spondylolisthesis is a defined cervical injury pattern outside this paper's scope.",
        "A lower-cervical-only mechanistic system is not what Magerl and colleagues described in 1994.",
    ),
    difficulty="0.31",
    seconds=55,
    style=QuestionStyle.DATA_INTERPRETATION,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q022_c = companion_q(
    original=q022_a,
    slug="requested-v1-022-c",
    stem=(
        "A draft report calls an odontoid injury an 'AO-Magerl 1994 cervical fracture' without "
        "defining any cervical system. Which editorial correction best prevents a regional and "
        "historical classification error?"
    ),
    options=(
        "Keep the wording because every AO classification has always covered the entire spine",
        "State that the 1994 Magerl source is thoracic/lumbar and name a defined cervical system instead",
        "Replace the classification with a pelvic-organ prolapse stage",
        "Remove the anatomical level because region never affects spine classification",
    ),
    correct=1,
    explanation=(
        "The original 1994 Magerl work classified thoracic and lumbar injuries. A cervical injury "
        "should be described using an explicitly identified cervical classification appropriate to "
        "its level and pattern; invoking modern AO breadth cannot retroactively change the old paper's scope."
    ),
    rationales=(
        "AO systems have evolved, so treating every historical label as whole-spine is inaccurate.",
        "Naming both the historical scope and the selected cervical scheme removes the ambiguity.",
        "A pelvic-organ staging system is unrelated to traumatic classification of the spine.",
        "Anatomical level is essential because upper cervical, subaxial, and thoracolumbar schemes differ.",
    ),
    difficulty="0.40",
    seconds=65,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q023_a = q(
    slug="requested-v1-023-a",
    subject="obstetrics-gynaecology",
    domain=("req-023-obstetric-emergency", "Obstetric emergencies"),
    topic=("req-023-uterine-scar", "Disruption of a prior uterine scar"),
    concept=("req-023-uterine-rupture", "Uterine rupture versus scar dehiscence"),
    objective=(
        "Distinguish full-thickness uterine rupture through a prior caesarean scar from "
        "incomplete scar dehiscence with intact serosa."
    ),
    stem=(
        "During emergency laparotomy in labour after a previous caesarean birth, the old scar is "
        "found separated through myometrium and serosa, creating a direct opening between the "
        "uterine and peritoneal cavities. What is the correct diagnosis?"
    ),
    options=(
        "Placenta accreta spectrum",
        "Asymptomatic uterine scar dehiscence",
        "Complete uterine rupture through the prior scar",
        "Uterine inversion",
    ),
    correct=2,
    explanation=(
        "Complete uterine rupture is full-thickness disruption of the uterine wall, including the "
        "serosa, with communication to the peritoneal cavity. A previous caesarean scar is a common "
        "site. Dehiscence is incomplete separation in which the serosal covering remains intact."
    ),
    rationales=(
        "Placenta accreta spectrum concerns abnormal placental adherence or invasion, not this wall defect.",
        "Dehiscence retains intact serosa and lacks free uterine-to-peritoneal communication.",
        "Disruption of every wall layer including serosa meets the definition of complete rupture.",
        "Uterine inversion is inward turning of the uterine fundus rather than scar separation.",
    ),
    evidence="req-023-uterine-rupture-evidence",
    difficulty="0.22",
    seconds=50,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q023_b = companion_q(
    original=q023_a,
    slug="requested-v1-023-b",
    stem=(
        "At a repeat caesarean birth, the surgeon incidentally sees a gap in the myometrium at the "
        "old lower-segment scar. The overlying uterine serosa is intact, and there is no direct "
        "communication with the peritoneal cavity. How should this finding be classified?"
    ),
    options=(
        "Complete uterine rupture",
        "Placental abruption",
        "Cervical laceration",
        "Uterine scar dehiscence",
    ),
    correct=3,
    explanation=(
        "An incomplete separation of a uterine scar with preserved serosa is uterine dehiscence. "
        "It may be discovered incidentally and can have few clinical manifestations. Rupture, by "
        "contrast, penetrates the serosa and establishes communication with the peritoneal cavity."
    ),
    rationales=(
        "Complete rupture requires the defect to extend through serosa into the peritoneal cavity.",
        "Placental abruption is premature placental separation and does not define a myometrial scar gap.",
        "A cervical laceration involves the cervix, not thinning and separation at a uterine scar.",
        "Myometrial scar separation covered by intact serosa is the defining pattern of dehiscence.",
    ),
    difficulty="0.24",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q023_c = companion_q(
    original=q023_a,
    slug="requested-v1-023-c",
    stem=(
        "An operative note after urgent birth describes a full-thickness defect along a previous "
        "caesarean scar, torn serosa, haemoperitoneum, and a fetal limb protruding beyond the "
        "uterine cavity. Which feature most decisively separates this from scar dehiscence?"
    ),
    options=(
        "Loss of serosal integrity with a full-thickness uterine defect",
        "The presence of any previous abdominal skin incision",
        "The fact that labour contractions occurred before surgery",
        "Discovery of a thin lower uterine segment at term",
    ),
    correct=0,
    explanation=(
        "The decisive anatomical distinction is whether the uterine serosa remains intact. A "
        "full-thickness defect that includes torn serosa is rupture and permits communication or "
        "extrusion into the peritoneal cavity; an intact serosa would make the defect a dehiscence."
    ),
    rationales=(
        "Torn serosa completes the full-thickness defect and differentiates rupture from dehiscence.",
        "A skin scar indicates prior surgery but does not establish disruption of the uterine wall.",
        "Labour may be associated with rupture, but contractions do not define the anatomical lesion.",
        "A thin lower segment may remain covered by intact serosa and is not itself complete rupture.",
    ),
    difficulty="0.30",
    seconds=55,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q024_a = q(
    slug="requested-v1-024-a",
    subject="microbiology",
    domain=("req-024-parasitology", "Medical parasitology"),
    topic=("req-024-lymphatic-filariasis", "Lymphatic filariasis"),
    concept=("req-024-wuchereria", "Wuchereria bancrofti morphology and lymphatic disease"),
    objective=(
        "Identify Wuchereria bancrofti from its lymphatic habitat and the text morphology of its "
        "sheathed microfilaria with nuclei not reaching the tail tip."
    ),
    stem=(
        "A night blood smear from a person with chronic limb lymphoedema contains sheathed, gently "
        "curved microfilariae. The tail tapers to a point, and the nuclear column does not extend "
        "to its tip. Which parasite is the best match?"
    ),
    options=(
        "Onchocerca volvulus",
        "Wuchereria bancrofti",
        "Dracunculus medinensis",
        "Trichinella spiralis",
    ),
    correct=1,
    explanation=(
        "Wuchereria bancrofti adults live primarily in lymphatic vessels and can cause lymphatic "
        "dysfunction, hydrocele, or lymphoedema. Its circulating microfilariae are sheathed, show "
        "nocturnal periodicity in most regions, and have a tapered tail without nuclei at the tip."
    ),
    rationales=(
        "Onchocerca microfilariae are sought mainly in skin and are not sheathed blood microfilariae.",
        "The clinical site and sheathed, pointed, terminally nucleus-free microfilaria identify W. bancrofti.",
        "Dracunculus presents through an emerging adult worm and does not produce this blood morphology.",
        "Trichinella larvae encyst in striated muscle and are not circulating sheathed microfilariae.",
    ),
    evidence="req-024-wuchereria-evidence",
    difficulty="0.27",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q024_b = companion_q(
    original=q024_a,
    slug="requested-v1-024-b",
    stem=(
        "A laboratory report describes a blood-borne microfilaria as sheathed, approximately a "
        "quarter of a millimetre long, with individually visible nuclei that stop before a pointed "
        "tail tip. What additional finding would support the same species?"
    ),
    options=(
        "Adult worms restricted to the lumen of the large bowel",
        "Adults embedded in subcutaneous nodules with microfilariae chiefly in skin",
        "Long threadlike adults located primarily in lymphatic vessels",
        "Encysted larvae within voluntary skeletal muscle fibres",
    ),
    correct=2,
    explanation=(
        "The described microfilaria is characteristic of W. bancrofti. Its adult worms are long and "
        "threadlike and are found mainly in lymphatic vessels. Their presence and the host response "
        "can impair lymphatic function, producing lymphoedema and genital manifestations such as hydrocele."
    ),
    rationales=(
        "Large-bowel residence is characteristic of intestinal helminths, not W. bancrofti adults.",
        "Subcutaneous nodules and predominantly dermal microfilariae suggest onchocerciasis instead.",
        "Adult W. bancrofti reside primarily in lymphatics, matching the blood-stage morphology.",
        "Larvae encysted in skeletal muscle indicate Trichinella rather than a filarial adult habitat.",
    ),
    difficulty="0.35",
    seconds=65,
    style=QuestionStyle.DATA_INTERPRETATION,
    cognitive=CognitiveLevel.REASONING,
)

q024_c = companion_q(
    original=q024_a,
    slug="requested-v1-024-c",
    stem=(
        "Which text-only parasite-feature pair correctly links the organism to both its diagnostic "
        "blood morphology and the anatomical basis of chronic obstructive swelling?"
    ),
    options=(
        "Loa loa — unsheathed skin microfilariae; adults in the portal vein",
        "Brugia malayi — no sheath and no nocturnal periodicity; adults in the colon",
        "Onchocerca volvulus — sheathed blood forms; adults in renal collecting ducts",
        "Wuchereria bancrofti — sheathed microfilariae without tail-tip nuclei; adults in lymphatics",
    ),
    correct=3,
    explanation=(
        "W. bancrofti is correctly paired with a sheathed circulating microfilaria whose nuclear "
        "column does not reach the pointed tail tip and with long adult worms in lymphatic vessels. "
        "Lymphatic dysfunction explains chronic swelling; the alternative habitat pairings are incorrect."
    ),
    rationales=(
        "Loa loa microfilariae are sheathed and its adults migrate through subcutaneous tissues.",
        "Brugia microfilariae are sheathed, and its adults are filariae rather than colonic worms.",
        "Onchocerca microfilariae are mainly in skin and adults occupy subcutaneous nodules.",
        "Both the terminal nuclear pattern and lymphatic adult habitat correctly identify W. bancrofti.",
    ),
    difficulty="0.40",
    seconds=65,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


q025_a = q(
    slug="requested-v1-025-a",
    subject="obstetrics-gynaecology",
    domain=("req-025-urogynaecology", "Urogynaecology"),
    topic=("req-025-prolapse-assessment", "Pelvic organ prolapse assessment"),
    concept=("req-025-popq", "Purpose and reference points of POP-Q"),
    objective=(
        "Use POP-Q as a reproducible centimetre-based description of pelvic organ prolapse with "
        "the hymenal plane as zero."
    ),
    stem=(
        "A clinician wants a reproducible examination record that describes anterior, posterior, "
        "and apical vaginal descent and permits comparison at follow-up. What is the principal "
        "purpose of the POP-Q system?"
    ),
    options=(
        "To quantify and stage pelvic organ prolapse using defined vaginal points",
        "To measure ureteric obstruction using intravenous contrast",
        "To grade urinary infection from bacterial colony counts",
        "To calculate ovarian reserve from serum hormone values",
    ),
    correct=0,
    explanation=(
        "POP-Q standardizes the description and staging of pelvic organ prolapse. Six defined "
        "vaginal points are measured during maximal strain relative to the hymenal plane, with "
        "genital hiatus, perineal body, and total vaginal length completing the examination record."
    ),
    rationales=(
        "POP-Q gives an objective, reproducible map and stage of vaginal support and descent.",
        "Ureteric imaging is outside the vaginal support measurements defined by POP-Q.",
        "Urine culture quantification does not use the POP-Q anatomical point system.",
        "Ovarian reserve assessment uses endocrine and ultrasound markers rather than POP-Q points.",
    ),
    evidence="req-025-popq-evidence",
    difficulty="0.19",
    seconds=45,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q025_b = companion_q(
    original=q025_a,
    slug="requested-v1-025-b",
    stem=(
        "During maximal strain, a documented POP-Q point is +2 cm. How should its position be "
        "interpreted using the POP-Q sign convention?"
    ),
    options=(
        "Two centimetres proximal to the hymenal plane",
        "Two centimetres distal to the hymenal plane",
        "Exactly at the hymenal plane",
        "Two centimetres from the external urethral meatus in every patient",
    ),
    correct=1,
    explanation=(
        "The hymenal plane is the zero reference for the six POP-Q points. A positive value places "
        "the point distal to or beyond the hymen, whereas a negative value places it proximal to or "
        "above the hymen. The sign conveys direction, not merely the absolute distance."
    ),
    rationales=(
        "A proximal position is recorded with a negative value, not a positive value.",
        "Positive two denotes two centimetres distal to the plane defined as zero.",
        "A point at the hymenal plane is recorded as zero rather than plus two.",
        "Only specific points have fixed anatomical definitions; the sign references the hymen.",
    ),
    difficulty="0.25",
    seconds=45,
    style=QuestionStyle.DATA_INTERPRETATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q025_c = companion_q(
    original=q025_a,
    slug="requested-v1-025-c",
    stem=(
        "A post-hysterectomy prolapse examination must document the most distal part of the vaginal "
        "apex. Which POP-Q point represents the cervix when present or the vaginal cuff scar after "
        "hysterectomy?"
    ),
    options=(
        "Point Aa",
        "Point Bp",
        "Point C",
        "Point D",
    ),
    correct=2,
    explanation=(
        "Point C denotes the most distal edge of the cervix or, after hysterectomy, the vaginal cuff "
        "scar. Points Aa and Ba describe the anterior wall, Ap and Bp the posterior wall, while point "
        "D denotes the posterior fornix and is omitted when the cervix is absent."
    ),
    rationales=(
        "Aa is a defined anterior vaginal wall point rather than the cervix or cuff apex.",
        "Bp records the most distal posterior vaginal wall position, not the apical cuff.",
        "Point C is the cervix or vaginal cuff landmark used for apical support.",
        "Point D is the posterior fornix and is not recorded after hysterectomy removes the cervix.",
    ),
    difficulty="0.31",
    seconds=50,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.RECALL,
)


q026_a = q(
    slug="requested-v1-026-a",
    subject="ophthalmology",
    domain=("req-026-glaucoma-surgery", "Glaucoma surgery"),
    topic=("req-026-filtration-devices", "Subconjunctival filtration devices"),
    concept=("req-026-express", "EX-PRESS glaucoma filtration device"),
    objective=(
        "Recognize the EX-PRESS device as an anterior-chamber filtration microshunt placed under "
        "a scleral flap for appropriately selected uncontrolled glaucoma."
    ),
    stem=(
        "An eye with glaucoma remains uncontrolled despite medical therapy and prior conventional "
        "surgical management. A small non-valved device is planned beneath a partial-thickness "
        "scleral flap to conduct aqueous from the anterior chamber. Which device is described?"
    ),
    options=(
        "Intracapsular tension ring",
        "Dexamethasone intravitreal implant",
        "Encircling scleral buckle",
        "EX-PRESS glaucoma filtration device",
    ),
    correct=3,
    explanation=(
        "The EX-PRESS device is a small glaucoma filtration implant that diverts aqueous from the "
        "anterior chamber and, in the standard technique, is placed beneath a partial-thickness "
        "scleral flap. Its indication is framed around inadequately controlled glaucoma, not routine first-line use."
    ),
    rationales=(
        "A capsular tension ring supports the lens capsule and does not provide glaucoma filtration.",
        "An intravitreal steroid implant treats selected retinal inflammation or oedema, not aqueous outflow.",
        "A scleral buckle treats rhegmatogenous retinal detachment rather than draining anterior-chamber aqueous.",
        "The described subflap anterior-chamber filtration implant is the EX-PRESS device.",
    ),
    evidence="req-026-express-evidence",
    difficulty="0.33",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q026_b = companion_q(
    original=q026_a,
    slug="requested-v1-026-b",
    stem=(
        "During the standard contemporary EX-PRESS filtration procedure, which tissue relationship "
        "is intended to regulate and protect the implant's external outflow pathway?"
    ),
    options=(
        "Placement beneath a partial-thickness scleral flap",
        "Free placement in the vitreous cavity without tissue coverage",
        "Insertion into the suprachoroidal space behind the equator",
        "Fixation to the posterior surface of the crystalline lens",
    ),
    correct=0,
    explanation=(
        "Contemporary EX-PRESS implantation uses a partial-thickness scleral flap, analogous to the "
        "flap in trabeculectomy, with the device entering the anterior chamber at the limbal region. "
        "The flap covers the implant and contributes resistance to subconjunctival filtration."
    ),
    rationales=(
        "Subflap placement is the standard technique described for the current filtration device.",
        "The EX-PRESS implant is not a free-floating vitreous device and requires controlled filtration.",
        "A suprachoroidal location describes a different outflow strategy from the EX-PRESS procedure.",
        "The crystalline lens is not the fixation site for this anterior-chamber glaucoma implant.",
    ),
    difficulty="0.35",
    seconds=55,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q026_c = companion_q(
    original=q026_a,
    slug="requested-v1-026-c",
    stem=(
        "Which statement gives the most defensible indication framing for an EX-PRESS glaucoma "
        "filtration device?"
    ),
    options=(
        "It is a routine substitute for drops in every newly diagnosed ocular-hypertension case",
        "It may lower pressure in selected uncontrolled glaucoma after medical and conventional treatment failure",
        "It is an emergency drug-delivery system for an acute attack of angle closure",
        "It is implanted to repair a retinal break before any pressure-lowering treatment",
    ),
    correct=1,
    explanation=(
        "The device is indicated to reduce intraocular pressure in glaucoma that remains uncontrolled, "
        "including after medical and conventional surgical treatments have failed. This does not make "
        "it universal first-line therapy, an acute angle-closure rescue measure, or a retinal repair device."
    ),
    rationales=(
        "New ocular hypertension is generally assessed and treated without automatic incisional filtration.",
        "This wording preserves the device's selected, uncontrolled-glaucoma indication and treatment history.",
        "Acute angle closure requires immediate pressure control and angle-directed care, not this description.",
        "Retinal-break repair and aqueous filtration address different anatomical diseases and procedures.",
    ),
    difficulty="0.32",
    seconds=55,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


q027_a = q(
    slug="requested-v1-027-a",
    subject="pharmacology",
    domain=("req-027-endocrine-pharmacology", "Endocrine pharmacology"),
    topic=("req-027-thyroid-pregnancy", "Antithyroid therapy in pregnancy"),
    concept=("req-027-graves-ptu", "Overt Graves hyperthyroidism in the first trimester"),
    objective=(
        "Select propylthiouracil at the lowest effective dose for overt Graves hyperthyroidism "
        "requiring treatment in the first trimester, with appropriate monitoring."
    ),
    stem=(
        "At 9 weeks of pregnancy, an adult has overt Graves hyperthyroidism with marked symptoms "
        "and clearly elevated free T4, so observation alone is not appropriate. Which initial "
        "antithyroid strategy is preferred?"
    ),
    options=(
        "Radioactive iodine ablation during the first trimester",
        "High-dose methimazole plus levothyroxine as block-and-replace therapy",
        "Propylthiouracil at the lowest dose that adequately controls maternal hyperthyroidism",
        "No treatment because every case of hyperthyroidism in pregnancy is transient",
    ),
    correct=2,
    explanation=(
        "When overt Graves hyperthyroidism in early pregnancy requires an antithyroid drug, PTU is "
        "preferred through week 16. The lowest effective dose is used, aiming for maternal free T4 "
        "in the high-normal to mildly elevated range while avoiding fetal hypothyroidism and goitre."
    ),
    rationales=(
        "Radioactive iodine is not an acceptable treatment during pregnancy because fetal thyroid is exposed.",
        "Block-and-replace requires more antithyroid drug and increases the risk of fetal hypothyroidism.",
        "PTU is the preferred first-trimester antithyroid drug when overt disease needs therapy.",
        "Overt symptomatic Graves disease can harm pregnancy and should not be dismissed as transient.",
    ),
    evidence="req-027-graves-pregnancy-evidence",
    difficulty="0.24",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q027_b = companion_q(
    original=q027_a,
    slug="requested-v1-027-b",
    stem=(
        "A patient taking methimazole for Graves disease confirms a pregnancy during the first "
        "trimester and still requires antithyroid medication. Which counselling statement best "
        "reflects the current drug choice and its timing?"
    ),
    options=(
        "Continue methimazole unchanged because antithyroid drugs have no fetal effects",
        "Stop all monitoring once PTU is started because thyroid levels remain fixed in pregnancy",
        "Add levothyroxine to permit complete suppression of maternal thyroid hormone production",
        "Use PTU preferentially through week 16, then reassess the antithyroid regimen",
    ),
    correct=3,
    explanation=(
        "PTU is preferred in the first trimester and through week 16 when an antithyroid drug is "
        "required, because the congenital defects associated with PTU are generally less frequent "
        "and less severe than those associated with methimazole. Ongoing monitoring and later reassessment remain essential."
    ),
    rationales=(
        "Methimazole exposure in early pregnancy has recognized congenital risks and needs reassessment.",
        "Pregnancy changes Graves activity, so thyroid function requires close continuing monitoring.",
        "Block-and-replace is discouraged because it can expose the fetus to excessive antithyroid drug.",
        "PTU is preferred in this early interval, with review of therapy after week 16.",
    ),
    difficulty="0.30",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q027_c = companion_q(
    original=q027_a,
    slug="requested-v1-027-c",
    stem=(
        "An adult with overt Graves hyperthyroidism is treated with PTU during the first trimester. "
        "Which accompanying management plan best limits fetal thyroid suppression while treating "
        "the maternal disease?"
    ),
    options=(
        "Use the lowest effective PTU dose, monitor thyroid tests, and avoid routine block-and-replace",
        "Titrate PTU until maternal free T4 is below the pregnancy reference range",
        "Combine PTU with radioiodine so the antithyroid drug can be stopped quickly",
        "Ignore free T4 and increase PTU whenever TSH remains suppressed in early treatment",
    ),
    correct=0,
    explanation=(
        "The treatment target is control of maternal overt hyperthyroidism with the lowest possible "
        "antithyroid dose, generally keeping free T4 high-normal to mildly elevated. Thyroid tests "
        "are monitored closely, and routine levothyroxine plus antithyroid block-and-replace is avoided."
    ),
    rationales=(
        "This plan controls overt disease while limiting fetal goitre and hypothyroidism from overtreatment.",
        "Driving free T4 below range indicates overtreatment and increases fetal and maternal hypothyroid risk.",
        "Radioiodine is contraindicated in pregnancy and cannot be paired with PTU for this purpose.",
        "TSH can remain suppressed, so free hormone values and the clinical course guide dosing.",
    ),
    difficulty="0.38",
    seconds=65,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q028_a = q(
    slug="requested-v1-028-a",
    subject="community-medicine",
    domain=("req-028-screening", "Screening and diagnostic tests"),
    topic=("req-028-predictive-values", "Predictive values"),
    concept=("req-028-ppv", "Positive predictive value calculation"),
    objective=(
        "Calculate positive predictive value as true-positive results divided by all positive "
        "test results."
    ),
    stem=(
        "In a hypothetical screening audit, 160 people have a positive screening test. Reference "
        "testing confirms disease in 120 of those test-positive people. What is the positive "
        "predictive value?"
    ),
    options=(
        "25%",
        "75%",
        "80%",
        "120%",
    ),
    correct=1,
    explanation=(
        "Positive predictive value asks what proportion of positive test results are true "
        "positives. Here PPV = TP / (TP + FP) = 120 / 160 = 0.75, or 75%. The denominator is all "
        "test-positive people, not everyone screened or everyone with disease."
    ),
    rationales=(
        "Twenty-five percent is the false-positive fraction among positives, not the PPV.",
        "One hundred twenty true positives divided by 160 total positives equals 75%.",
        "Eighty percent does not result from the specified true-positive and positive-test counts.",
        "A predictive value is a proportion and cannot exceed 100% with valid counts.",
    ),
    evidence="req-028-ppv-evidence",
    difficulty="0.21",
    seconds=55,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q028_b = companion_q(
    original=q028_a,
    slug="requested-v1-028-b",
    stem=(
        "A hypothetical validation table contains 72 true positives, 18 false positives, 8 false "
        "negatives, and 102 true negatives. What positive predictive value should be reported?"
    ),
    options=(
        "72%",
        "90%",
        "80%",
        "85%",
    ),
    correct=2,
    explanation=(
        "All positive results comprise 72 true positives plus 18 false positives, giving 90. PPV is "
        "therefore 72 / 90 = 0.80, or 80%. False negatives and true negatives are important for "
        "other measures but do not enter the PPV denominator."
    ),
    rationales=(
        "Seventy-two is the true-positive count, but the percentage needs the positive-result denominator.",
        "Ninety is the number of positive tests, not the percentage that are truly diseased.",
        "Dividing 72 true positives by 90 total positive results gives the correct 80% PPV.",
        "Eighty-five percent does not follow from TP divided by the sum of TP and FP.",
    ),
    difficulty="0.27",
    seconds=60,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q028_c = companion_q(
    original=q028_a,
    slug="requested-v1-028-c",
    stem=(
        "A new assay is evaluated in a hypothetical sample. It yields 50 positive results, of "
        "which 35 are confirmed true positives. Which calculation and result correctly express "
        "positive predictive value?"
    ),
    options=(
        "15 / 50 = 30%",
        "35 / 35 = 100%",
        "35 / total people tested, regardless of test result",
        "35 / 50 = 70%",
    ),
    correct=3,
    explanation=(
        "Among the 50 positive results, 35 are true positives and the remaining 15 are false "
        "positives. PPV is the probability of disease given a positive test, calculated as TP / "
        "(TP + FP), so 35 / (35 + 15) = 35 / 50 = 70%."
    ),
    rationales=(
        "Fifteen divided by 50 is the false-positive proportion among positive results.",
        "Using only true positives in both numerator and denominator forces an invalid 100% answer.",
        "The full tested sample is not the PPV denominator unless every test result was positive.",
        "Thirty-five true positives among 50 positive tests gives a PPV of 70%.",
    ),
    difficulty="0.24",
    seconds=55,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


q029_a = q(
    slug="requested-v1-029-a",
    subject="community-medicine",
    domain=("req-029-vector-programme", "Vector-borne disease programmes"),
    topic=("req-029-malaria-elimination", "Indian malaria elimination strategy"),
    concept=("req-029-malaria-categories", "NCVBDC malaria district categories and goals"),
    objective=(
        "Apply the district categories and national goals stated in India's National Strategic "
        "Plan for Malaria Elimination 2023-2027."
    ),
    stem=(
        "Under India's National Strategic Plan for Malaria Elimination 2023-2027, a district "
        "reports zero indigenous malaria cases. Which district category and programme phase are "
        "assigned in the plan?"
    ),
    options=(
        "Category 0 — prevention of re-establishment",
        "Category 1 — elimination phase",
        "Category 2 — pre-elimination phase",
        "Category 3 — intensified control phase",
    ),
    correct=0,
    explanation=(
        "The 2023-2027 national plan defines Category 0 districts or units as those reporting zero "
        "indigenous cases and assigns prevention of re-establishment. This is distinct from "
        "Category 1, which still permits a positive API below one per thousand."
    ),
    rationales=(
        "Zero indigenous cases place the district in Category 0 with prevention of re-establishment.",
        "Category 1 is for API below one but greater than zero, so local cases may remain.",
        "Category 2 covers API from one up to but not including two per thousand.",
        "Category 3 covers API of two or more per thousand and requires intensified control.",
    ),
    evidence="req-029-malaria-programme-evidence",
    difficulty="0.24",
    seconds=50,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q029_b = companion_q(
    original=q029_a,
    slug="requested-v1-029-b",
    stem=(
        "A district's annual parasite incidence is 1.4 confirmed malaria cases per 1,000 population. "
        "Using the district thresholds in India's 2023-2027 malaria plan, how should it be classified?"
    ),
    options=(
        "Category 0, prevention of re-establishment",
        "Category 2, pre-elimination phase",
        "Category 1, elimination phase",
        "Category 3, intensified control phase",
    ),
    correct=1,
    explanation=(
        "The current plan places districts with API at least one but below two per 1,000 in "
        "Category 2, the pre-elimination phase. Category 1 is below one but above zero, whereas "
        "Category 3 begins at an API of two per 1,000."
    ),
    rationales=(
        "Category 0 requires zero indigenous cases, which an API of 1.4 does not satisfy.",
        "An API of 1.4 lies within the Category 2 interval from one to below two.",
        "Category 1 requires API below one per thousand and therefore excludes 1.4.",
        "Category 3 begins at API two or above, so 1.4 remains below its threshold.",
    ),
    difficulty="0.28",
    seconds=55,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q029_c = companion_q(
    original=q029_a,
    slug="requested-v1-029-c",
    stem=(
        "Which pair correctly distinguishes the near-term goal from the longer national mission "
        "in India's National Strategic Plan for Malaria Elimination 2023-2027?"
    ),
    options=(
        "Certify malaria elimination in every country by 2027; stop surveillance in 2030",
        "Reduce only falciparum malaria by 2027; permit other indigenous species indefinitely",
        "Achieve zero indigenous cases throughout India by 2027; achieve malaria elimination by 2030",
        "Eliminate mosquito vectors by 2027; replace parasitological diagnosis by 2030",
    ),
    correct=2,
    explanation=(
        "The plan's goal is to interrupt local transmission and achieve zero indigenous malaria "
        "cases throughout the country by 2027 while creating conditions to prevent re-establishment. "
        "Its mission is malaria elimination in India by 2030, aligned with national and global frameworks."
    ),
    rationales=(
        "Certification follows sustained evidence and surveillance must continue to prevent re-establishment.",
        "The national goal concerns indigenous cases of all human malaria parasites, not one species alone.",
        "This pair reproduces the stated 2027 zero-indigenous-case goal and 2030 elimination mission.",
        "Vector eradication is not the stated goal, and parasitological confirmation remains central.",
    ),
    difficulty="0.30",
    seconds=55,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


q030_a = q(
    slug="requested-v1-030-a",
    subject="microbiology",
    domain=("req-030-sti", "Sexually transmitted infections"),
    topic=("req-030-trichomoniasis", "Trichomonas vaginalis infection"),
    concept=(
        "req-030-trich-guideline",
        "Current trichomoniasis diagnosis, treatment, and partner care",
    ),
    objective=(
        "Apply CDC trichomoniasis guidance for sensitive diagnosis, the recommended regimen in "
        "women, and concurrent management of sex partners."
    ),
    stem=(
        "A nonpregnant woman with vaginal discharge has Trichomonas vaginalis confirmed by a "
        "nucleic acid amplification test. Using the CDC STI guideline regimen for women, which "
        "treatment is recommended?"
    ),
    options=(
        "Intravaginal metronidazole gel once daily for five days",
        "Oral doxycycline 100 mg twice daily for seven days",
        "Oral fluconazole 150 mg as a single dose",
        "Oral metronidazole 500 mg twice daily for seven days",
    ),
    correct=3,
    explanation=(
        "CDC recommends oral metronidazole 500 mg twice daily for seven days for trichomoniasis in "
        "women. Multidose therapy outperformed the single 2-g metronidazole dose in the evidence "
        "used for women, and vaginal gel does not reach all infected genitourinary sites adequately."
    ),
    rationales=(
        "Metronidazole gel is less effective because it does not reach urethral and perivaginal sites.",
        "Doxycycline treats selected bacterial infections but is not effective trichomoniasis therapy.",
        "Fluconazole treats susceptible Candida infection rather than the protozoan T. vaginalis.",
        "Seven days of oral metronidazole 500 mg twice daily is the recommended regimen for women.",
    ),
    evidence="req-030-trichomoniasis-evidence",
    difficulty="0.27",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q030_b = companion_q(
    original=q030_a,
    slug="requested-v1-030-b",
    stem=(
        "A woman begins the recommended oral regimen for confirmed trichomoniasis. What partner "
        "advice is most important for preventing immediate reinfection?"
    ),
    options=(
        "Provide presumptive treatment to current sex partners and abstain until all therapy is complete and symptoms resolve",
        "Treat only partners who first develop discharge because asymptomatic infection cannot transmit",
        "Resume intercourse after the woman's first dose as long as barrier contraception is discussed",
        "Delay partner assessment until the woman's routine retest several months later",
    ),
    correct=0,
    explanation=(
        "Concurrent treatment of current sex partners is vital because untreated partners can "
        "reinfect the treated person. CDC advises abstinence until the patient and partners have "
        "completed therapy and any symptoms have resolved; women should also be retested at about three months."
    ),
    rationales=(
        "Presumptive partner therapy plus temporary abstinence directly interrupts reinfection and transmission.",
        "Partners may carry T. vaginalis without symptoms, so symptom-triggered treatment misses infection.",
        "Sex after one dose occurs before a seven-day regimen is complete and permits reinfection.",
        "Waiting months leaves current partners untreated during the period of greatest reinfection risk.",
    ),
    difficulty="0.24",
    seconds=55,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q030_c = companion_q(
    original=q030_a,
    slug="requested-v1-030-c",
    stem=(
        "A symptomatic woman has a negative saline wet mount for motile trichomonads, but the "
        "specimen was examined after a delay and clinical suspicion remains. Which next diagnostic "
        "approach is most appropriate?"
    ),
    options=(
        "Exclude trichomoniasis permanently because a single wet mount has perfect sensitivity",
        "Perform a sensitive molecular test such as a validated nucleic acid amplification test",
        "Diagnose Candida solely from the negative wet mount without further testing",
        "Use cervical cytology alone as a definitive test without confirmation",
    ),
    correct=1,
    explanation=(
        "Wet-mount microscopy has limited sensitivity, which falls rapidly when reading is delayed. "
        "When the wet mount is negative but suspicion persists, a more sensitive molecular assay, "
        "most commonly a validated NAAT on an appropriate specimen, should be used to test for T. vaginalis."
    ),
    rationales=(
        "Wet-mount sensitivity is limited and declines with delay, so one negative result cannot exclude infection.",
        "NAAT provides substantially greater sensitivity and is appropriate after a negative wet mount.",
        "A negative trichomonad wet mount does not establish an alternative Candida diagnosis.",
        "Cytology can incidentally suggest trichomoniasis but is not a definitive stand-alone diagnostic test.",
    ),
    difficulty="0.32",
    seconds=60,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q031_a = q(
    slug="requested-v1-031-a",
    subject="community-medicine",
    domain=("req-031-health-indicators", "Health and development indicators"),
    topic=("req-031-composite-indices", "Historical composite indices"),
    concept=("req-031-pqli", "Classic Physical Quality of Life Index components"),
    objective=(
        "Recall the three components of the classic historical PQLI and distinguish it from "
        "income-based or contemporary development indices."
    ),
    stem=(
        "A historical development report uses the Physical Quality of Life Index described by "
        "Morris rather than an income measure. Which set contains its three classic components?"
    ),
    options=(
        "Crude birth rate, per-capita income, and unemployment rate",
        "Maternal mortality, school enrolment, and household expenditure",
        "Infant mortality, life expectancy at age one, and basic literacy",
        "Life expectancy at birth, gross national income, and mean years of schooling",
    ),
    correct=2,
    explanation=(
        "The classic PQLI combines infant mortality, life expectancy at age one, and basic literacy. "
        "The indicators are transformed to a common scale and given equal weights. It was designed "
        "as a historical output-oriented alternative to judging development by income alone."
    ),
    rationales=(
        "Birth rate, income, and unemployment are not the three components of the Morris PQLI.",
        "These are important social measures but do not form the classic PQLI triad.",
        "Infant mortality, life expectancy at age one, and literacy are the historical components.",
        "This combination resembles later human-development measures and substitutes income for infant mortality.",
    ),
    evidence="req-031-pqli-evidence",
    difficulty="0.21",
    seconds=45,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.RECALL,
)

q031_b = companion_q(
    original=q031_a,
    slug="requested-v1-031-b",
    stem=(
        "A data analyst is reconstructing the classic PQLI from a historical report. Which proposed "
        "variable should be excluded because it is not one of the three PQLI components?"
    ),
    options=(
        "Infant mortality",
        "Basic literacy",
        "Life expectancy at age one",
        "Gross national product per person",
    ),
    correct=3,
    explanation=(
        "PQLI was proposed partly because monetary output alone did not show how effectively basic "
        "human needs were being met. Its three inputs are infant mortality, life expectancy at age "
        "one, and literacy; gross national product per person is therefore not included in its calculation."
    ),
    rationales=(
        "Infant mortality is one of the two mortality-related components of the classic PQLI.",
        "Basic literacy is the educational component included in the historical index.",
        "Life expectancy specifically at age one is one of the three classic inputs.",
        "Per-person GNP is an income measure that the PQLI was intended to complement, not a component.",
    ),
    difficulty="0.18",
    seconds=45,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q031_c = companion_q(
    original=q031_a,
    slug="requested-v1-031-c",
    stem=(
        "Which methodological description best matches the classic historical Physical Quality of "
        "Life Index after its three component indicators are placed on a common scale?"
    ),
    options=(
        "It combines the three components with equal weights into a composite index",
        "It assigns all weight to gross national product and uses health only as commentary",
        "It uses infant mortality twice and deliberately excludes literacy",
        "It is calculated solely from household reports of subjective happiness",
    ),
    correct=0,
    explanation=(
        "The classic PQLI standardizes infant mortality, life expectancy at age one, and literacy "
        "and combines them with equal weights. The weighting is a known limitation rather than a "
        "claim that the index captures every aspect of welfare, income, or subjective quality of life."
    ),
    rationales=(
        "Equal weighting of the three scaled output indicators is the classic construction.",
        "Income is deliberately not the sole or direct component of this physical quality index.",
        "Literacy is explicitly included, and infant mortality is a single named component.",
        "PQLI uses population outcome indicators rather than only subjective happiness reports.",
    ),
    difficulty="0.27",
    seconds=50,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


q032_a = q(
    slug="requested-v1-032-a",
    subject="ophthalmology",
    domain=("req-032-retina", "Retina and vitreous"),
    topic=("req-032-peripheral-retina", "Peripheral retinal degeneration"),
    concept=("req-032-lattice-rrd", "Lattice degeneration and rhegmatogenous retinal detachment"),
    objective=(
        "Relate lattice degeneration and retinal breaks to rhegmatogenous retinal detachment while "
        "avoiding automatic prophylactic treatment of every asymptomatic lattice lesion."
    ),
    stem=(
        "A highly myopic adult known to have peripheral lattice degeneration develops sudden flashes, "
        "new floaters, and a progressive curtain in the visual field. A full-thickness retinal break "
        "with subretinal fluid is found. Which type of detachment is most likely?"
    ),
    options=(
        "Exudative retinal detachment without a break",
        "Rhegmatogenous retinal detachment",
        "Tractional detachment without a retinal break",
        "Choroidal detachment caused solely by hypotony",
    ),
    correct=1,
    explanation=(
        "Rhegmatogenous retinal detachment occurs when a full-thickness retinal break allows fluid "
        "from the vitreous cavity to enter the subretinal space. Lattice degeneration can contain "
        "atrophic holes or develop tractional tears, so new flashes, floaters, or field loss require urgent assessment."
    ),
    rationales=(
        "Exudative detachment arises from subretinal leakage and does not require a retinal break.",
        "A retinal break plus subretinal fluid defines the rhegmatogenous mechanism.",
        "Pure tractional detachment is produced by contracting membranes without the described break.",
        "Choroidal detachment involves the choroid and does not explain a break-related retinal separation.",
    ),
    evidence="req-032-lattice-evidence",
    difficulty="0.27",
    seconds=60,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.APPLICATION,
)

q032_b = companion_q(
    original=q032_a,
    slug="requested-v1-032-b",
    stem=(
        "During a dilated peripheral retinal examination, a lesion is suspected to be lattice "
        "degeneration. Which text description best matches the underlying vitreoretinal abnormality?"
    ),
    options=(
        "Diffuse choroidal thickening with no retinal involvement",
        "A central macular deposit caused by drusen alone",
        "Localized peripheral retinal thinning with overlying vitreous liquefaction and marginal adhesion",
        "Uniform retinal thickening with complete absence of vitreoretinal attachment",
    ),
    correct=2,
    explanation=(
        "Lattice degeneration is a localized peripheral retinal thinning disorder with vitreous "
        "liquefaction over the lesion and relatively firm vitreoretinal adhesion at its margins. "
        "This combination helps explain associated atrophic holes and tractional tears that can lead to RRD."
    ),
    rationales=(
        "Lattice is a vitreoretinal lesion and is not defined by isolated diffuse choroidal thickening.",
        "Drusen are macular or peripheral deposits and do not define the lattice configuration.",
        "Retinal thinning, liquefaction, and marginal adhesion are the characteristic lattice features.",
        "Lattice has localized thinning and abnormal adhesion rather than uniform thickening and no attachment.",
    ),
    difficulty="0.34",
    seconds=55,
    style=QuestionStyle.DIRECT,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q032_c = companion_q(
    original=q032_a,
    slug="requested-v1-032-c",
    stem=(
        "An asymptomatic adult has stable lattice degeneration found incidentally, without an acute "
        "tear, progressive subretinal fluid, or other specified high-risk feature. Which general "
        "management statement is most accurate?"
    ),
    options=(
        "Every lattice lesion requires immediate vitrectomy",
        "All lattice must receive laser because detachment is inevitable",
        "No follow-up or warning-symptom education is ever needed",
        "Routine prophylactic treatment is not generally advocated; follow-up and risk assessment are appropriate",
    ),
    correct=3,
    explanation=(
        "Most lattice lesions remain stable, and only a small proportion progress to detachment. "
        "Routine prophylactic treatment of every asymptomatic lesion is not generally advocated. "
        "Management is individualized, with examination, follow-up, and education about acute warning symptoms."
    ),
    rationales=(
        "Vitrectomy is not routine treatment for an incidental stable peripheral lattice lesion.",
        "Detachment is not inevitable, so automatic laser treatment overstates both risk and evidence.",
        "Follow-up and prompt reporting of flashes, floaters, or a field defect remain important.",
        "Observation with individualized risk assessment reflects the generally conservative approach.",
    ),
    difficulty="0.35",
    seconds=60,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q033_a = q(
    slug="requested-v1-033-a",
    subject="pharmacology",
    domain=("req-033-biologics", "Biologic pharmacology"),
    topic=("req-033-eosinophil-therapy", "Eosinophil-directed monoclonal antibodies"),
    concept=("req-033-benralizumab-target", "Benralizumab targets IL-5 receptor alpha"),
    objective=(
        "Identify IL-5 receptor alpha, rather than soluble IL-5, as the direct target of benralizumab."
    ),
    stem=(
        "Benralizumab is selected as add-on maintenance treatment for a suitable person with severe "
        "eosinophilic asthma. Which molecule does this monoclonal antibody bind directly?"
    ),
    options=(
        "The alpha subunit of the interleukin-5 receptor",
        "Soluble interleukin-4 only",
        "The immunoglobulin E Fc receptor on mast cells",
        "Tumour necrosis factor alpha",
    ),
    correct=0,
    explanation=(
        "Benralizumab directly binds IL-5 receptor alpha on eosinophils and basophils. It therefore "
        "differs from antibodies that neutralize the IL-5 ligand itself. Its afucosylated Fc region "
        "also promotes immune-effector engagement and depletion of these target cells."
    ),
    rationales=(
        "IL-5R alpha is the direct surface target named in the benralizumab prescribing information.",
        "An IL-4-directed mechanism does not describe benralizumab's eosinophil receptor binding.",
        "Benralizumab is not an anti-IgE antibody and does not target the mast-cell IgE receptor.",
        "TNF-alpha blockade is used by other biologics and is unrelated to benralizumab's target.",
    ),
    evidence="req-033-benralizumab-evidence",
    difficulty="0.23",
    seconds=45,
    style=QuestionStyle.CLINICAL_VIGNETTE,
    cognitive=CognitiveLevel.RECALL,
)

q033_b = companion_q(
    original=q033_a,
    slug="requested-v1-033-b",
    stem=(
        "A pharmacology table mistakenly groups benralizumab with antibodies that directly "
        "neutralize the soluble IL-5 ligand. Which correction should be made?"
    ),
    options=(
        "Relabel benralizumab as a direct IL-13-neutralizing antibody",
        "Relabel benralizumab as an IL-5 receptor alpha-directed cytolytic antibody",
        "Relabel benralizumab as an oral leukotriene-receptor antagonist",
        "Relabel benralizumab as an inhaled corticosteroid",
    ),
    correct=1,
    explanation=(
        "The direct target is IL-5R alpha, not the circulating IL-5 ligand. The FDA label describes "
        "benralizumab as an IL-5 receptor alpha-directed cytolytic monoclonal antibody. That receptor "
        "targeting is the key distinction from ligand-neutralizing anti-IL-5 antibodies."
    ),
    rationales=(
        "Direct IL-13 neutralization is not the mechanism assigned to benralizumab.",
        "IL-5R alpha-directed cytolytic antibody is the correct mechanistic classification.",
        "Benralizumab is an injected monoclonal antibody, not an oral small-molecule antagonist.",
        "An inhaled corticosteroid has a broad intracellular anti-inflammatory mechanism, not this target.",
    ),
    difficulty="0.29",
    seconds=50,
    style=QuestionStyle.DATA_INTERPRETATION,
    cognitive=CognitiveLevel.UNDERSTANDING,
)

q033_c = companion_q(
    original=q033_a,
    slug="requested-v1-033-c",
    stem=(
        "After benralizumab binds its target on an eosinophil, which property of the antibody helps "
        "recruit natural killer cells and promotes eosinophil apoptosis?"
    ),
    options=(
        "A radiolabel that destroys the cell by ionizing radiation",
        "An enzyme that irreversibly blocks eosinophil DNA replication",
        "An afucosylated Fc region that enhances Fc-gamma-RIII engagement and ADCC",
        "A beta-2 agonist domain that directly relaxes airway smooth muscle",
    ),
    correct=2,
    explanation=(
        "Benralizumab has an afucosylated Fc domain that binds Fc-gamma-RIII receptors on immune "
        "effector cells such as natural killer cells. This promotes antibody-dependent cell-mediated "
        "cytotoxicity and apoptosis of IL-5R-alpha-bearing eosinophils and basophils."
    ),
    rationales=(
        "Benralizumab is not a therapeutic radioconjugate and does not deliver ionizing radiation.",
        "It is not a DNA-replication enzyme inhibitor; its action is receptor binding plus immune effector recruitment.",
        "Afucosylated Fc enhances Fc-gamma-RIII binding and supports antibody-dependent cellular cytotoxicity.",
        "Bronchodilation by a beta-2 agonist is a separate pharmacologic mechanism absent from this antibody.",
    ),
    difficulty="0.39",
    seconds=60,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.REASONING,
)


q034_a = q(
    slug="requested-v1-034-a",
    subject="obstetrics-gynaecology",
    domain=("req-034-antenatal-care", "Antenatal care"),
    topic=("req-034-pregnancy-dating", "Estimation of gestational age"),
    concept=("req-034-naegele", "Naegele rule and reliable LMP assumptions"),
    objective=(
        "Calculate an LMP-based estimated due date as 280 days from a reliable LMP and state the "
        "regular 28-day cycle and day-14 ovulation assumptions."
    ),
    stem=(
        "An adult reports a certain first day of the last menstrual period of 12 February 2026, "
        "with regular 28-day cycles and no hormonal contraception around conception. Using the "
        "standard 280-day LMP calculation, what is the estimated due date?"
    ),
    options=(
        "12 October 2026",
        "5 November 2026",
        "12 November 2026",
        "19 November 2026",
    ),
    correct=3,
    explanation=(
        "The conventional LMP estimate is 280 days from the first day of a reliable last menstrual "
        "period. Adding 280 days to 12 February 2026 gives 19 November 2026. This calculation assumes "
        "a regular 28-day cycle with ovulation near day 14 and should be checked against dating ultrasound."
    ),
    rationales=(
        "Twelve October is substantially earlier than the 280-day interval from the stated LMP.",
        "Five November does not result from adding the conventional 40 weeks to this date.",
        "Twelve November is exactly nine calendar months later but omits the additional seven days.",
        "Nineteen November 2026 is 280 days after the reliable LMP of 12 February 2026.",
    ),
    evidence="req-034-naegele-evidence",
    difficulty="0.30",
    seconds=70,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q034_b = companion_q(
    original=q034_a,
    slug="requested-v1-034-b",
    stem=(
        "The first day of a reliably recalled last menstrual period was 30 September 2025, and "
        "cycles were consistently 28 days. What estimated due date follows from adding 280 days?"
    ),
    options=(
        "7 July 2026",
        "30 June 2026",
        "30 July 2026",
        "7 August 2026",
    ),
    correct=0,
    explanation=(
        "Adding 280 days to 30 September 2025 gives 7 July 2026. The same result follows the common "
        "calendar form of adding seven days, subtracting three months, and advancing the year. The "
        "method is appropriate here because the LMP is reliable and the cycle is regular."
    ),
    rationales=(
        "Seven July 2026 is the date 280 days after 30 September 2025.",
        "Thirty June represents nine calendar months but does not include the additional seven days.",
        "Thirty July exceeds the standard 280-day interval for the stated reliable LMP.",
        "Seven August is one month later than the date produced by the standard calculation.",
    ),
    difficulty="0.27",
    seconds=65,
    style=QuestionStyle.CALCULATION,
    cognitive=CognitiveLevel.APPLICATION,
)

q034_c = companion_q(
    original=q034_a,
    slug="requested-v1-034-c",
    stem=(
        "A person is unsure of the last menstrual period and reports cycle lengths that vary widely. "
        "Which statement best explains why an unadjusted Naegele calculation should not be treated "
        "as the most reliable pregnancy dating method in this situation?"
    ),
    options=(
        "The rule assumes pregnancy always lasts exactly nine calendar months in every individual",
        "It assumes a reliable LMP, a regular 28-day cycle, and ovulation near day 14",
        "It can be used only after fetal movement is first perceived",
        "It is based on serum progesterone rather than a menstrual date",
    ),
    correct=1,
    explanation=(
        "LMP dating assumes accurate recall, a regular 28-day cycle, and ovulation around day 14. "
        "Uncertain dates or irregular cycles weaken those assumptions, so a first-trimester "
        "ultrasound is the most accurate way to establish or confirm gestational age and the due date."
    ),
    rationales=(
        "The convention is 280 days from LMP, not a claim of an exact nine-month pregnancy for everyone.",
        "Uncertain LMP and variable cycles directly violate the assumptions underlying the rule.",
        "Perception of fetal movement is not a prerequisite for applying an LMP-based calculation.",
        "The calculation begins with menstrual dating and does not derive the date from progesterone.",
    ),
    difficulty="0.25",
    seconds=55,
    style=QuestionStyle.SEQUENTIAL_REASONING,
    cognitive=CognitiveLevel.UNDERSTANDING,
)


QUESTIONS = (
    q018_a,
    q018_b,
    q018_c,
    q019_a,
    q019_b,
    q019_c,
    q020_a,
    q020_b,
    q020_c,
    q021_a,
    q021_b,
    q021_c,
    q022_a,
    q022_b,
    q022_c,
    q023_a,
    q023_b,
    q023_c,
    q024_a,
    q024_b,
    q024_c,
    q025_a,
    q025_b,
    q025_c,
    q026_a,
    q026_b,
    q026_c,
    q027_a,
    q027_b,
    q027_c,
    q028_a,
    q028_b,
    q028_c,
    q029_a,
    q029_b,
    q029_c,
    q030_a,
    q030_b,
    q030_c,
    q031_a,
    q031_b,
    q031_c,
    q032_a,
    q032_b,
    q032_c,
    q033_a,
    q033_b,
    q033_c,
    q034_a,
    q034_b,
    q034_c,
)

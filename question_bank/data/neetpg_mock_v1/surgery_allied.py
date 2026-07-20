from __future__ import annotations

from dataclasses import dataclass

from .schema import (
    CognitiveLevel,
    EvidenceSpec,
    QuestionSpec,
    QuestionStyle,
    evidence,
    q,
    retarget_question,
)


@dataclass(frozen=True, slots=True)
class _Concept:
    domain: tuple[str, str]
    topic: tuple[str, str]
    concept: tuple[str, str]
    objective: str


def _item(
    *,
    position: int,
    slug: str,
    subject: str,
    taxonomy: _Concept,
    stem: str,
    correct_answer: str,
    correct_rationale: str,
    distractors: tuple[tuple[str, str], tuple[str, str], tuple[str, str]],
    explanation: str,
    evidence_key: str,
    difficulty: str,
    seconds: int = 75,
    style: QuestionStyle = QuestionStyle.CLINICAL_VIGNETTE,
    cognitive: CognitiveLevel = CognitiveLevel.APPLICATION,
) -> QuestionSpec:
    """Build one item while enforcing the catalog-wide answer-position rotation."""

    correct_index = (position - 1) % 4
    choices = list(distractors)
    choices.insert(correct_index, (correct_answer, correct_rationale))
    if len({answer for answer, _ in choices}) != 4:
        raise ValueError(f"Question {slug} has duplicate answer options")

    return q(
        slug=slug,
        subject=subject,
        domain=taxonomy.domain,
        topic=taxonomy.topic,
        concept=taxonomy.concept,
        objective=taxonomy.objective,
        stem=stem,
        options=(choices[0][0], choices[1][0], choices[2][0], choices[3][0]),
        correct=correct_index,
        explanation=explanation,
        rationales=(choices[0][1], choices[1][1], choices[2][1], choices[3][1]),
        evidence=evidence_key,
        difficulty=difficulty,
        seconds=seconds,
        style=style,
        cognitive=cognitive,
    )


EVIDENCE: tuple[EvidenceSpec, ...] = (
    evidence(
        "gs-major-bleeding",
        "Basic Emergency Care: approach to the acutely ill and injured",
        "World Health Organization and International Committee of the Red Cross",
        "https://www.who.int/publications/i/item/9789241513081",
        "Trauma module: external bleeding control and tourniquet use",
    ),
    evidence(
        "gs-surgical-safety",
        "WHO Guidelines for Safe Surgery 2009: Safe Surgery Saves Lives",
        "World Health Organization",
        "https://www.who.int/publications/i/item/9789241598552",
        "WHO Surgical Safety Checklist: Sign In and Time Out phases",
    ),
    evidence(
        "gs-antibiotic-prophylaxis",
        "Surgical site infections: prevention and treatment (NG125)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng125",
        "Recommendations 1.2.12 and 1.2.15-1.2.16: indications, timing and repeat dosing",
    ),
    evidence(
        "gs-gallstone-disease",
        "Gallstone disease: diagnosis and management (CG188)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/cg188",
        "Recommendations 1.2.2-1.2.4 and 1.2.6: cholecystectomy timing",
    ),
    evidence(
        "gs-acute-pancreatitis",
        "Pancreatitis (NG104)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng104",
        "Recommendations 1.2.3 and 1.2.5-1.2.7: prophylactic antimicrobials and nutrition",
    ),
    evidence(
        "gs-red-cell-transfusion",
        "Blood transfusion (NG24)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng24",
        "Recommendations 1.2.2-1.2.6: restrictive thresholds, single-unit transfusion and reassessment",
    ),
    evidence(
        "gs-thyroid-haematoma",
        "Management of haematoma after thyroid surgery: multidisciplinary consensus guidelines",
        "Difficult Airway Society, BAETS and ENT-UK; published in Anaesthesia",
        "https://pubmed.ncbi.nlm.nih.gov/34545943/",
        "Recommendations 2, 5 and 6; DESATS recognition and SCOOP bedside evacuation",
    ),
    evidence(
        "gs-breast-triple-assessment",
        "Standard Treatment Workflow for Breast Cancer",
        "Indian Council of Medical Research",
        "https://www.icmr.gov.in/icmrobject/uploads/STWs/1726568905_breast_cancer.pdf",
        "Work-up of suspected breast cancer: clinical examination, imaging and pathology triple assessment",
    ),
    evidence(
        "gs-breast-discordance",
        "Clinical guidance for breast cancer screening assessment",
        "NHS England",
        "https://www.gov.uk/government/publications/breast-screening-clinical-guidelines-for-screening-management/clinical-guidance-for-breast-cancer-screening-assessment",
        "Needle biopsy and multidisciplinary-team sections: imaging-pathology discordance requires further action such as repeat biopsy",
    ),
    evidence(
        "gs-colorectal-obstruction",
        "2017 WSES guidelines on colon and rectal cancer emergencies: obstruction and perforation",
        "World Society of Emergency Surgery",
        "https://link.springer.com/article/10.1186/s13017-018-0192-3",
        "Diagnosis statements 1.2 and 1.4; perforation statement 2.1; antimicrobial statements 6.3-6.4",
    ),
    evidence(
        "gs-diverticular-abscess",
        "Diverticular disease: diagnosis and management (NG147)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng147",
        "Recommendations 1.3.10-1.3.13 and 1.3.15-1.3.24: CT, intravenous antibiotics and abscess drainage",
    ),
    evidence(
        "oph-glaucoma-case-finding",
        "Glaucoma: diagnosis and management (NG81)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng81",
        "Recommendations 1.1.1-1.1.4 and 1.2.1: case finding and referral",
    ),
    evidence(
        "oph-diabetic-retinopathy",
        "Diabetic retinopathy: management and monitoring (NG242)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng242",
        "Sections 1.5 and 1.6, especially recommendations 1.5.1-1.5.6 and 1.6.5",
    ),
    evidence(
        "oph-trachoma-safe",
        "Trachoma control: a guide for programme managers",
        "World Health Organization",
        "https://www.who.int/publications/i/item/9241546905",
        "SAFE strategy: surgery for trichiasis, antibiotics for ocular C. trachomatis, facial cleanliness and environmental improvement",
    ),
    evidence(
        "ent-sudden-hearing-loss",
        "Hearing loss in adults: assessment and management (NG98)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng98",
        "Recommendation 1.1.2: immediate referral for sudden hearing loss",
    ),
    evidence(
        "ent-tuning-fork-tests",
        "Primary ear and hearing care training manual",
        "World Health Organization",
        "https://www.who.int/publications/i/item/9789240069152",
        "Advanced level, hearing assessment: Rinne and Weber tests",
    ),
    evidence(
        "ent-epistaxis-first-aid",
        "Standard Treatment Workflow for the Management of Epistaxis",
        "Indian Council of Medical Research",
        "https://www.icmr.gov.in/icmrobject/uploads/STWs/1725952351_ent_epistaxis.pdf",
        "Step-wise management principle 3: bidigital compression for 10 minutes in Trotter position",
    ),
    evidence(
        "ob-hypertension-pregnancy",
        "Hypertension in pregnancy: diagnosis and management (NG133)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng133",
        "Sections 1.5-1.8: severe hypertension, pre-eclampsia and magnesium sulfate",
    ),
    evidence(
        "ob-postpartum-haemorrhage",
        "Consolidated guidelines for the prevention, diagnosis and treatment of postpartum haemorrhage",
        "World Health Organization, International Federation of Gynecology and Obstetrics, and International Confederation of Midwives",
        "https://www.who.int/publications/i/item/9789240115637",
        "First-response treatment recommendations 24-29, especially tranexamic acid (27) and the treatment bundle (29)",
    ),
    evidence(
        "ob-antenatal-contacts",
        "WHO recommendations on antenatal care for a positive pregnancy experience",
        "World Health Organization",
        "https://www.who.int/publications/i/item/9789241549912",
        "Recommendation E.7 and implementation considerations: eight-contact model",
    ),
    evidence(
        "ob-gestational-diabetes",
        "Diagnosis and Management of Gestational Diabetes Mellitus: Technical and Operational Guidelines",
        "Ministry of Health and Family Welfare, Government of India",
        "https://nhm.gov.in/New_Updates_2018/NHM_Components/RMNCH_MH_Guidelines/Gestational-Diabetes-Mellitus.pdf",
        "Sections 4.4-4.5 and 11.3.4: repeat testing at 24-28 weeks, single-step 75-g two-hour testing and 75-g OGTT at 6 weeks postpartum",
    ),
    evidence(
        "ob-ectopic-pregnancy",
        "Ectopic pregnancy and miscarriage: diagnosis and initial management (NG126)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng126",
        "Sections 1.3-1.6: assessment and management of tubal ectopic pregnancy",
    ),
    evidence(
        "ob-preterm-labour",
        "Preterm labour and birth (NG25)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng25",
        "Sections 1.9 and 1.10: maternal corticosteroids and magnesium sulfate",
    ),
    evidence(
        "ob-placenta-praevia",
        "Placenta Praevia and Placenta Accreta: Diagnosis and Management (Green-top 27a)",
        "Royal College of Obstetricians and Gynaecologists",
        "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/placenta-praevia-and-placenta-accreta-diagnosis-and-management-green-top-guideline-no-27a/",
        "Sections 4 and 5: diagnosis by ultrasound and assessment of bleeding",
    ),
    evidence(
        "ob-heavy-menstrual-bleeding",
        "Heavy menstrual bleeding: assessment and management (NG88)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng88",
        "Recommendations 1.5.2-1.5.4: first-line pharmacological management",
    ),
    evidence(
        "ob-endometriosis",
        "Endometriosis: diagnosis and management (NG73)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng73",
        "Recommendations 1.4.5-1.4.6 and 1.5.1-1.5.4: hormonal treatment and normal imaging",
    ),
    evidence(
        "ortho-hip-fracture",
        "Hip fracture: management (CG124)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/cg124",
        "Recommendations 1.2.1-1.2.2 and 1.3.1-1.3.6: timing and analgesia",
    ),
    evidence(
        "ortho-open-fracture",
        "Fractures (complex): assessment and management (NG37)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/ng37",
        "Recommendations 1.1.8-1.1.11 and 1.2.20-1.2.31: open-fracture care",
    ),
    evidence(
        "ortho-compartment-syndrome",
        "Standard Treatment Workflows: Orthopaedics",
        "Indian Council of Medical Research",
        "https://www.icmr.gov.in/icmrobject/uploads/STWs/1726645313_12_orthopaedics_all.pdf",
        "Trauma workflows: pain on passive stretch, compartment-syndrome exclusion and fasciotomy escalation",
    ),
    evidence(
        "anaes-airway-oxygenation",
        "All India Difficult Airway Association 2025 Guidelines for the management of unanticipated difficult airway in adults under general anaesthesia",
        "All India Difficult Airway Association; Indian Journal of Anaesthesia",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC12643155/",
        "Pre-oxygenation, mask ventilation, supraglottic-airway and rescue sections plus Tables 1-2: maintain oxygenation and limit repeated attempts",
    ),
    evidence(
        "anaes-high-neuraxial-block",
        "Life Saving Anaesthesia Skills: Revised Curriculum 2024",
        "National Health Mission, Ministry of Health and Family Welfare",
        "https://nhm.gov.in/pdf/2024/LSAS_Revised_Curriculum-2024.pdf",
        "Chapters 13-15, pages 133-135: high-spinal recognition and ABC support; immediate treatment of spinal hypotension",
    ),
    evidence(
        "rad-radiation-optimization",
        "Radiation Protection and Safety in Medical Uses of Ionizing Radiation (SSG-46)",
        "International Atomic Energy Agency",
        "https://www-pub.iaea.org/MTCD/Publications/PDF/PUB1775_web.pdf",
        "Paragraphs 2.7-2.15 and diagnostic-imaging optimization sections: patient dose limits do not apply and image quality must remain fit for purpose",
    ),
    evidence(
        "rad-acute-stroke-imaging",
        "ACR Appropriateness Criteria: Cerebrovascular Diseases-Stroke and Stroke-Related Conditions",
        "American College of Radiology",
        "https://acsearch.acr.org/docs/3149012/Narrative/",
        "Variant 2: adult with focal neurologic deficit and suspected acute ischemic stroke, initial imaging",
    ),
)


GS_MAJOR_BLEEDING = _Concept(
    ("gs-trauma", "Trauma and resuscitation"),
    ("gs-trauma-haem", "External haemorrhage"),
    ("gs-trauma-haem-control", "Immediate control of life-threatening external bleeding"),
    "Select the fastest effective external-haemorrhage control step during trauma resuscitation.",
)
GS_SAFETY_CHECKLIST = _Concept(
    ("gs-periop", "Perioperative care"),
    ("gs-periop-safety", "Surgical safety systems"),
    ("gs-periop-safety-timeout", "Team verification before skin incision"),
    "Apply the WHO checklist phases to prevent wrong-patient, wrong-site and coordination errors.",
)
GS_ANTIBIOTIC_PROPHYLAXIS = _Concept(
    ("gs-periop", "Perioperative care"),
    ("gs-periop-ssi", "Surgical-site infection prevention"),
    ("gs-periop-ssi-proph", "Peri-incision antibiotic prophylaxis"),
    "Choose appropriate timing and redosing of surgical antibiotic prophylaxis.",
)
GS_GALLSTONES = _Concept(
    ("gs-hpb", "Hepatopancreatobiliary surgery"),
    ("gs-hpb-gall", "Gallstone disease"),
    ("gs-hpb-gall-chole", "Indications and timing of laparoscopic cholecystectomy"),
    "Select definitive cholecystectomy timing for symptomatic gallstones and acute cholecystitis.",
)
GS_PANCREATITIS = _Concept(
    ("gs-hpb", "Hepatopancreatobiliary surgery"),
    ("gs-hpb-panc", "Acute pancreatitis"),
    ("gs-hpb-panc-support", "Evidence-based early supportive management"),
    "Avoid ineffective prophylaxis and choose appropriate nutrition in acute pancreatitis.",
)
GS_TRANSFUSION = _Concept(
    ("gs-periop", "Perioperative care"),
    ("gs-periop-blood", "Red-cell transfusion"),
    ("gs-periop-blood-restrict", "Restrictive red-cell transfusion strategy"),
    "Apply restrictive thresholds and single-unit reassessment in stable adults.",
)
GS_THYROID_HAEMATOMA = _Concept(
    ("gs-endo", "Endocrine surgery"),
    ("gs-endo-thy", "Post-thyroidectomy complications"),
    ("gs-endo-thy-haem", "Compressive postoperative neck haematoma"),
    "Recognize and immediately decompress a post-thyroidectomy haematoma threatening the airway.",
)
GS_BREAST_TRIPLE = _Concept(
    ("gs-breast", "Breast surgery"),
    ("gs-breast-lump", "Evaluation of a breast lump"),
    ("gs-breast-lump-triple", "Clinical-radiologic-pathologic triple assessment"),
    "Integrate clinical examination, imaging and needle sampling when evaluating a suspicious breast lump.",
)
GS_COLON_OBSTRUCTION = _Concept(
    ("gs-colorectal", "Colorectal surgery"),
    ("gs-colorectal-cancer", "Colorectal cancer emergencies"),
    ("gs-colorectal-cancer-obstruction", "Malignant large-bowel obstruction"),
    "Recognize and stage an obstructing colorectal cancer while identifying features requiring emergency surgery.",
)
GS_DIVERTICULAR_ABSCESS = _Concept(
    ("gs-colorectal", "Colorectal surgery"),
    ("gs-colorectal-div", "Acute diverticulitis"),
    ("gs-colorectal-div-abscess", "CT diagnosis and drainage of diverticular abscess"),
    "Use contrast CT and abscess size/clinical response to guide complicated-diverticulitis care.",
)

OPH_GLAUCOMA = _Concept(
    ("oph-glaucoma", "Glaucoma"),
    ("oph-glaucoma-case", "Case finding"),
    ("oph-glaucoma-case-comp", "Comprehensive glaucoma case-finding assessment"),
    "Interpret pressure, optic-nerve and visual-field findings together when assessing chronic open-angle glaucoma.",
)
OPH_DIABETIC_RETINOPATHY = _Concept(
    ("oph-retina", "Retina"),
    ("oph-retina-dm", "Diabetic retinopathy"),
    ("oph-retina-dm-sight", "Sight-threatening diabetic retinopathy"),
    "Recognize proliferative retinopathy and centre-involving macular oedema that require specialist treatment.",
)
OPH_TRACHOMA_SAFE = _Concept(
    ("oph-cornea", "Cornea and ocular surface"),
    ("oph-cornea-trach", "Trachoma"),
    ("oph-cornea-trach-safe", "SAFE strategy for trachoma control"),
    "Match clinical trachoma problems with the appropriate component of the SAFE strategy.",
)

ENT_SUDDEN_SNHL = _Concept(
    ("ent-audio", "Audiology and hearing loss"),
    ("ent-audio-sudden", "Sudden hearing loss"),
    ("ent-audio-sudden-ref", "Urgent referral for sudden sensorineural hearing loss"),
    "Recognize sudden unexplained hearing loss as an otologic emergency requiring immediate specialist assessment.",
)
ENT_TUNING_FORK = _Concept(
    ("ent-audio", "Audiology and hearing loss"),
    ("ent-audio-bedside", "Bedside hearing assessment"),
    ("ent-audio-bedside-rw", "Rinne and Weber pattern interpretation"),
    "Localize unilateral conductive or sensorineural hearing loss using Rinne and Weber tests.",
)
ENT_EPISTAXIS = _Concept(
    ("ent-rhino", "Rhinology"),
    ("ent-rhino-epi", "Epistaxis"),
    ("ent-rhino-epi-first", "Correct first aid for uncomplicated anterior epistaxis"),
    "Apply posture and sustained soft-nose compression as immediate first aid for anterior epistaxis.",
)

OB_PREECLAMPSIA = _Concept(
    ("ob-maternal", "Maternal medicine"),
    ("ob-maternal-htn", "Hypertensive disorders of pregnancy"),
    ("ob-maternal-htn-severe", "Severe pre-eclampsia and eclampsia prevention"),
    "Identify severe pre-eclampsia and select magnesium sulfate for seizure prevention or treatment.",
)
OB_PPH = _Concept(
    ("ob-emergency", "Obstetric emergencies"),
    ("ob-emergency-pph", "Postpartum haemorrhage"),
    ("ob-emergency-pph-atony", "Immediate management of atonic postpartum haemorrhage"),
    "Initiate concurrent resuscitation, uterine massage and uterotonic treatment for atonic postpartum haemorrhage.",
)
OB_ANC_CONTACTS = _Concept(
    ("ob-antenatal", "Antenatal care"),
    ("ob-antenatal-contact", "Antenatal contact schedule"),
    ("ob-antenatal-contact-who8", "WHO eight-contact antenatal-care model"),
    "Apply the WHO timing and purpose of the first contact and the eight-contact antenatal model.",
)
OB_GDM = _Concept(
    ("ob-maternal", "Maternal medicine"),
    ("ob-maternal-dm", "Diabetes in pregnancy"),
    ("ob-maternal-dm-gdm", "Testing and postnatal follow-up after gestational diabetes"),
    "Select appropriate antenatal testing and postpartum metabolic follow-up for gestational diabetes.",
)
OB_ECTOPIC = _Concept(
    ("ob-early", "Early pregnancy"),
    ("ob-early-ectopic", "Tubal ectopic pregnancy"),
    ("ob-early-ectopic-triage", "Stability-based management of tubal ectopic pregnancy"),
    "Use haemodynamic stability, symptoms, imaging and hCG to choose urgent surgery or conservative management.",
)
OB_PRETERM = _Concept(
    ("ob-preterm", "Preterm birth"),
    ("ob-preterm-fetal", "Fetal protection before preterm birth"),
    ("ob-preterm-fetal-meds", "Antenatal corticosteroids and magnesium sulfate"),
    "Select antenatal corticosteroids for lung maturation and magnesium sulfate for fetal neuroprotection.",
)
OB_PLACENTA_PRAEVIA = _Concept(
    ("ob-placenta", "Placental disorders"),
    ("ob-placenta-praevia", "Placenta praevia"),
    ("ob-placenta-praevia-dx", "Safe diagnosis in a patient with painless antepartum bleeding"),
    "Avoid digital examination until praevia is excluded and use transvaginal ultrasound for placental localization.",
)
OB_HMB = _Concept(
    ("gyn-aub", "Abnormal uterine bleeding"),
    ("gyn-aub-hmb", "Heavy menstrual bleeding"),
    ("gyn-aub-hmb-med", "First-line medical management without major structural pathology"),
    "Select an LNG-IUS or appropriate non-hormonal therapy for heavy menstrual bleeding without major pathology.",
)
OB_ENDOMETRIOSIS = _Concept(
    ("gyn-endo", "Endometriosis"),
    ("gyn-endo-diag", "Diagnosis and initial management"),
    ("gyn-endo-diag-empiric", "Clinical diagnosis despite normal imaging and initial treatment"),
    "Recognize that normal imaging does not exclude endometriosis and offer appropriate initial analgesic or hormonal treatment.",
)

ORTHO_HIP_FRACTURE = _Concept(
    ("ortho-trauma", "Orthopaedic trauma"),
    ("ortho-trauma-hip", "Hip fracture"),
    ("ortho-trauma-hip-early", "Early surgery and multimodal analgesia"),
    "Prioritize timely hip-fracture surgery and analgesia without avoidable delay.",
)
ORTHO_OPEN_FRACTURE = _Concept(
    ("ortho-trauma", "Orthopaedic trauma"),
    ("ortho-trauma-open", "Open fractures"),
    ("ortho-trauma-open-early", "Immediate antibiotics, alignment and sterile coverage"),
    "Initiate time-critical antibiotics and safe wound/limb care for an open long-bone fracture.",
)
ORTHO_COMPARTMENT = _Concept(
    ("ortho-trauma", "Orthopaedic trauma"),
    ("ortho-trauma-comp", "Acute compartment syndrome"),
    ("ortho-trauma-comp-fasc", "Clinical recognition and urgent fasciotomy"),
    "Recognize evolving acute compartment syndrome and escalate to immediate surgical decompression.",
)

ANAES_AIRWAY = _Concept(
    ("anaes-airway", "Airway management"),
    ("anaes-airway-rescue", "Failed intubation"),
    ("anaes-airway-rescue-o2", "Prioritizing oxygenation after failed intubation"),
    "Use preoxygenation and rescue ventilation to maintain oxygenation when tracheal intubation fails.",
)
ANAES_HIGH_SPINAL = _Concept(
    ("anaes-regional", "Regional anaesthesia"),
    ("anaes-regional-spinal", "Spinal anaesthesia complications"),
    ("anaes-regional-spinal-high", "Recognition and support of a high neuraxial block"),
    "Recognize high neuraxial block and immediately support ventilation and circulation.",
)

RAD_RADIATION = _Concept(
    ("rad-safety", "Radiation safety"),
    ("rad-safety-patient", "Patient radiation protection"),
    ("rad-safety-patient-jo", "Justification and optimization of medical exposure"),
    "Apply justification and optimization rather than arbitrary dose limits to patient imaging.",
)
RAD_STROKE = _Concept(
    ("rad-neuro", "Neuroradiology"),
    ("rad-neuro-stroke", "Acute stroke imaging"),
    (
        "rad-neuro-stroke-initial",
        "Initial CT and vascular imaging in suspected acute ischemic stroke",
    ),
    "Choose rapid noncontrast CT and CT angiography according to the acute-stroke treatment question.",
)


_BASE_QUESTIONS: tuple[QuestionSpec, ...] = (
    _item(
        position=117,
        slug="mock-v1-117-trauma-direct-pressure",
        subject="general-surgery",
        taxonomy=GS_MAJOR_BLEEDING,
        stem=(
            "A motorcyclist arrives with a deep forearm laceration. Bright blood is flowing "
            "continuously, the radial pulse is still palpable, and no foreign body projects "
            "from the wound. What should be done first to control the bleeding?"
        ),
        correct_answer="Apply firm, continuous direct pressure over the wound",
        correct_rationale=(
            "Direct pressure is the fastest first-line control for accessible external bleeding "
            "when no embedded object prevents compression."
        ),
        distractors=(
            (
                "Clamp the bleeding point blindly with an artery forceps",
                "Blind clamping can injure adjacent nerves and vessels and is not initial field control.",
            ),
            (
                "Elevate the limb and observe without compressing the wound",
                "Elevation alone is unreliable for active life-threatening bleeding.",
            ),
            (
                "Delay local control until two large-bore intravenous lines are secured",
                "Resuscitation proceeds concurrently, but visible major bleeding must be controlled immediately.",
            ),
        ),
        explanation=(
            "The trauma sequence addresses catastrophic external haemorrhage immediately. Firm "
            "direct pressure, maintained without repeatedly lifting the dressing, is appropriate "
            "for an accessible bleeding wound; vascular assessment and definitive repair follow."
        ),
        evidence_key="gs-major-bleeding",
        difficulty="0.32",
        seconds=55,
    ),
    _item(
        position=118,
        slug="mock-v1-118-trauma-tourniquet-escalation",
        subject="general-surgery",
        taxonomy=GS_MAJOR_BLEEDING,
        stem=(
            "A construction worker has a near-amputation below the knee with pulsatile bleeding. "
            "A trained responder applies direct pressure and packs the wound, but blood loss remains "
            "uncontrolled and the patient is becoming confused. What is the next local measure?"
        ),
        correct_answer="Place a tourniquet proximal to the wound and record the application time",
        correct_rationale=(
            "A properly placed proximal tourniquet is indicated for life-threatening extremity "
            "bleeding that is not controlled by pressure or packing."
        ),
        distractors=(
            (
                "Remove the packing every minute to inspect whether bleeding has stopped",
                "Repeated removal disrupts clot formation and worsens haemorrhage.",
            ),
            (
                "Apply a tourniquet directly across the open injury",
                "A tourniquet belongs on intact tissue proximal to the wound, not over the injury.",
            ),
            (
                "Wait for systolic pressure to fall below 70 mmHg before escalating",
                "Tourniquet use is driven by uncontrolled life-threatening limb bleeding, not a late pressure threshold.",
            ),
        ),
        explanation=(
            "Uncontrolled extremity haemorrhage can cause preventable death before definitive care. "
            "After effective pressure and packing fail, a commercial tourniquet should be tightened "
            "proximally until bleeding stops, left visible, and its time documented."
        ),
        evidence_key="gs-major-bleeding",
        difficulty="0.38",
        seconds=60,
    ),
    _item(
        position=119,
        slug="mock-v1-119-checklist-time-out",
        subject="general-surgery",
        taxonomy=GS_SAFETY_CHECKLIST,
        stem=(
            "Anaesthesia has been induced for a right hemicolectomy. Before the first incision, the "
            "surgeon asks every team member to stop, introduce themselves, confirm the patient and "
            "site, discuss critical steps, and confirm antibiotic prophylaxis. Which checklist phase "
            "is being performed?"
        ),
        correct_answer="Time Out",
        correct_rationale=(
            "Time Out is the whole-team pause immediately before skin incision for identity, site, "
            "procedure and anticipated-event confirmation."
        ),
        distractors=(
            (
                "Sign In",
                "Sign In occurs before induction of anaesthesia and includes the initial identity and safety checks.",
            ),
            (
                "Sign Out",
                "Sign Out occurs before the patient leaves the operating room and includes counts and specimen labeling.",
            ),
            (
                "Post-anaesthesia discharge check",
                "Recovery-unit discharge is not one of the three operative checklist phases described here.",
            ),
        ),
        explanation=(
            "The WHO checklist has Sign In before anaesthesia, Time Out before skin incision, and "
            "Sign Out before leaving the operating room. The described team pause and anticipated-"
            "event discussion are defining elements of Time Out."
        ),
        evidence_key="gs-surgical-safety",
        difficulty="0.27",
        seconds=50,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _item(
        position=120,
        slug="mock-v1-120-checklist-site-discrepancy",
        subject="general-surgery",
        taxonomy=GS_SAFETY_CHECKLIST,
        stem=(
            "During Sign In for an elective inguinal hernia repair, the consent says left side, the "
            "operating list says right side, and no site mark is visible. The patient is not yet "
            "anaesthetized. What is the safest action?"
        ),
        correct_answer="Stop and reconcile the patient, procedure and site before induction",
        correct_rationale=(
            "An unresolved identity, procedure or laterality discrepancy is a stop condition; it "
            "must be corrected before anaesthesia or incision."
        ),
        distractors=(
            (
                "Induce anaesthesia and resolve the side during Time Out",
                "Proceeding with an unresolved site discrepancy defeats the pre-induction safety barrier.",
            ),
            (
                "Follow the operating list because it was printed most recently",
                "Document recency does not establish correct laterality when sources disagree.",
            ),
            (
                "Prepare both groins and let the surgeon decide after incision",
                "Bilateral preparation does not replace correct consent, site verification and marking.",
            ),
        ),
        explanation=(
            "Sign In is designed to detect exactly this conflict before anaesthesia. The operation "
            "must pause while the awake patient, clinical record, consent, team and site marking are "
            "reconciled; uncertainty is never carried forward to the incision stage."
        ),
        evidence_key="gs-surgical-safety",
        difficulty="0.34",
        seconds=60,
    ),
    _item(
        position=121,
        slug="mock-v1-121-ssi-prophylaxis-timing",
        subject="general-surgery",
        taxonomy=GS_ANTIBIOTIC_PROPHYLAXIS,
        stem=(
            "A patient is scheduled for a clean-contaminated colorectal operation. There is no "
            "active infection and the planned prophylactic drug is appropriate for local resistance "
            "patterns. When should the initial intravenous dose usually be given?"
        ),
        correct_answer="At induction so effective tissue concentrations are present at incision",
        correct_rationale=(
            "Giving prophylaxis at induction places active drug in the tissues when contamination "
            "may begin at incision."
        ),
        distractors=(
            (
                "After fascial closure, before the skin is sutured",
                "Post-closure administration is too late to prevent inoculation during the operation.",
            ),
            (
                "The evening before surgery as a single intravenous dose",
                "A dose many hours earlier may not provide adequate tissue concentration at incision.",
            ),
            (
                "Only if fever develops during the operation",
                "Prophylaxis is preventive and should not wait for signs of infection.",
            ),
        ),
        explanation=(
            "For operations in which prophylaxis is indicated, a single intravenous dose is normally "
            "given when anaesthesia is started. This timing aims for effective blood and tissue levels "
            "at incision; drug choice still follows procedure type, allergy and local policy."
        ),
        evidence_key="gs-antibiotic-prophylaxis",
        difficulty="0.29",
        seconds=55,
    ),
    _item(
        position=122,
        slug="mock-v1-122-ssi-prophylaxis-redose",
        subject="general-surgery",
        taxonomy=GS_ANTIBIOTIC_PROPHYLAXIS,
        stem=(
            "A complex abdominal operation lasts much longer than expected and exceeds the serum "
            "half-life of the prophylactic antibiotic. There has also been substantial blood loss. "
            "What is the best antibiotic-prophylaxis action?"
        ),
        correct_answer="Give an intraoperative repeat prophylactic dose according to the drug interval",
        correct_rationale=(
            "A long procedure or major blood loss can lower antimicrobial exposure, so protocol-based "
            "intraoperative redosing preserves prophylactic concentrations."
        ),
        distractors=(
            (
                "Start a seven-day postoperative antibiotic course in every case",
                "Prolonged routine postoperative prophylaxis adds adverse effects and resistance without replacing correct redosing.",
            ),
            (
                "Do not redose because any second dose converts prophylaxis into treatment",
                "Intraoperative redosing remains prophylaxis when indicated by duration or blood loss.",
            ),
            (
                "Wait for a postoperative wound culture before giving any further dose",
                "A culture-based treatment decision is different from maintaining peri-incision prophylaxis.",
            ),
        ),
        explanation=(
            "Prophylactic tissue concentrations may become inadequate during a prolonged operation or "
            "after major blood loss. Redosing should follow the selected drug's interval and local "
            "protocol; it does not justify an automatic prolonged postoperative course."
        ),
        evidence_key="gs-antibiotic-prophylaxis",
        difficulty="0.48",
        seconds=70,
    ),
    _item(
        position=123,
        slug="mock-v1-123-gallstones-definitive-treatment",
        subject="general-surgery",
        taxonomy=GS_GALLSTONES,
        stem=(
            "A 42-year-old has three episodes of typical postprandial right upper-quadrant pain. "
            "Ultrasound shows mobile gallbladder stones, a thin wall and a normal common bile duct. "
            "She is now pain-free and fit for surgery. What definitive management should be offered?"
        ),
        correct_answer="Elective laparoscopic cholecystectomy",
        correct_rationale=(
            "Symptomatic gallbladder stones are treated definitively with laparoscopic removal of the gallbladder."
        ),
        distractors=(
            (
                "Long-term ursodeoxycholic acid as routine definitive therapy",
                "Routine dissolution therapy has limited durable effectiveness and is not standard definitive care for fit patients.",
            ),
            (
                "Endoscopic retrograde cholangiopancreatography despite a normal duct",
                "ERCP is not indicated for uncomplicated gallbladder stones without evidence of ductal stones or obstruction.",
            ),
            (
                "Observation because symptoms have resolved between attacks",
                "Recurrent typical biliary pain makes the stones symptomatic even when the patient is well between episodes.",
            ),
        ),
        explanation=(
            "Recurrent biliary colic with ultrasound-confirmed gallbladder stones is symptomatic "
            "gallstone disease. In a suitable patient, laparoscopic cholecystectomy prevents further "
            "pain and reduces the risk of cholecystitis, pancreatitis and ductal complications."
        ),
        evidence_key="gs-gallstone-disease",
        difficulty="0.31",
        seconds=65,
    ),
    _item(
        position=124,
        slug="mock-v1-124-acute-cholecystitis-early-surgery",
        subject="general-surgery",
        taxonomy=GS_GALLSTONES,
        stem=(
            "A fit adult is admitted with ultrasound-confirmed acute calculous cholecystitis. After "
            "analgesia, fluids and indicated antibiotics, the patient stabilizes without organ "
            "failure. What is the preferred timing of definitive surgery?"
        ),
        correct_answer="Early laparoscopic cholecystectomy within 1 week of diagnosis",
        correct_rationale=(
            "For uncomplicated acute cholecystitis in a surgical candidate, early laparoscopic "
            "cholecystectomy during the index episode is recommended."
        ),
        distractors=(
            (
                "Delay cholecystectomy for at least 12 weeks in every patient",
                "Routine prolonged delay exposes the patient to recurrent or progressive gallstone complications.",
            ),
            (
                "Perform ERCP as definitive treatment even without ductal obstruction",
                "ERCP treats ductal disease; it does not remove the inflamed stone-bearing gallbladder.",
            ),
            (
                "Avoid surgery permanently once symptoms improve on antibiotics",
                "Clinical improvement does not remove the underlying gallbladder stones or recurrence risk.",
            ),
        ),
        explanation=(
            "Early laparoscopic cholecystectomy, ideally within one week of diagnosis, shortens the "
            "total treatment course and avoids interval attacks. Delay is reserved for a specific "
            "clinical reason, not used automatically after improvement."
        ),
        evidence_key="gs-gallstone-disease",
        difficulty="0.40",
        seconds=65,
    ),
    _item(
        position=125,
        slug="mock-v1-125-pancreatitis-no-prophylactic-antibiotics",
        subject="general-surgery",
        taxonomy=GS_PANCREATITIS,
        stem=(
            "A patient with acute pancreatitis has sterile-appearing peripancreatic inflammation on "
            "CT, no cholangitis, no pneumonia, and no other evidence of infection. Which antibiotic "
            "strategy is appropriate?"
        ),
        correct_answer="Do not give antibiotics solely to prevent pancreatic infection",
        correct_rationale=(
            "Prophylactic antibiotics do not prevent infection of sterile pancreatitis and should "
            "not be used without suspected or confirmed infection."
        ),
        distractors=(
            (
                "Give a carbapenem to every patient with acute pancreatitis",
                "Disease severity alone is not an indication for universal prophylactic carbapenem use.",
            ),
            (
                "Start antifungal prophylaxis because necrosis may develop later",
                "Routine antifungal prophylaxis is not supported and creates avoidable harms.",
            ),
            (
                "Continue broad-spectrum antibiotics until serum lipase normalizes",
                "Lipase normalization does not define an infectious indication or treatment duration.",
            ),
        ),
        explanation=(
            "Acute pancreatitis is inflammatory and is often sterile. Antibiotics are reserved for a "
            "separate infection such as cholangitis, pneumonia or suspected infected necrosis; they "
            "are not prescribed merely because infection could occur later."
        ),
        evidence_key="gs-acute-pancreatitis",
        difficulty="0.36",
        seconds=60,
    ),
    _item(
        position=126,
        slug="mock-v1-126-pancreatitis-enteral-nutrition",
        subject="general-surgery",
        taxonomy=GS_PANCREATITIS,
        stem=(
            "A patient has moderately severe acute pancreatitis and cannot meet nutritional needs "
            "orally because of persistent vomiting. The gut is functional and there is no mechanical "
            "obstruction. What nutritional plan is preferred?"
        ),
        correct_answer="Begin enteral tube feeding within 72 hours",
        correct_rationale=(
            "Early enteral nutrition supports gut integrity and is preferred to parenteral nutrition "
            "when the gastrointestinal tract can be used."
        ),
        distractors=(
            (
                "Keep the patient completely nil by mouth for two weeks",
                "Prolonged bowel rest is not therapeutic and risks avoidable malnutrition.",
            ),
            (
                "Use total parenteral nutrition first despite a functional gut",
                "Parenteral feeding is reserved for situations in which enteral intake is not possible or insufficient.",
            ),
            (
                "Delay all nutrition until amylase and lipase are normal",
                "Biochemical normalization is not required before nutritional support begins.",
            ),
        ),
        explanation=(
            "Moderately severe or severe pancreatitis should not be managed with prolonged starvation. "
            "When oral intake is inadequate but the gut works, enteral feeding should begin early, "
            "with parenteral nutrition reserved for failure or contraindication of the enteral route."
        ),
        evidence_key="gs-acute-pancreatitis",
        difficulty="0.41",
        seconds=65,
    ),
    _item(
        position=127,
        slug="mock-v1-127-restrictive-transfusion-threshold",
        subject="general-surgery",
        taxonomy=GS_TRANSFUSION,
        stem=(
            "A haemodynamically stable postoperative adult has a haemoglobin concentration of 68 g/L. "
            "There is no major haemorrhage, acute coronary syndrome or chronic transfusion programme. "
            "Which threshold strategy is most appropriate?"
        ),
        correct_answer="Use a restrictive threshold around 70 g/L",
        correct_rationale=(
            "A threshold of about 70 g/L is recommended for stable adults without the listed exceptions."
        ),
        distractors=(
            (
                "Transfuse all postoperative patients below 120 g/L",
                "This liberal threshold would expose many stable patients to unnecessary transfusion.",
            ),
            (
                "Never transfuse unless haemoglobin is below 40 g/L",
                "Such an extreme threshold ignores guideline recommendations and clinical risk.",
            ),
            (
                "Base transfusion only on the operation name, not haemoglobin or symptoms",
                "The decision integrates haemoglobin, clinical state and relevant exceptions rather than procedure label alone.",
            ),
        ),
        explanation=(
            "For most stable adults who are not bleeding and do not have acute coronary syndrome, a "
            "restrictive red-cell threshold near 70 g/L is used, with a post-transfusion target of "
            "roughly 70-90 g/L. Symptoms and the overall clinical context still matter."
        ),
        evidence_key="gs-red-cell-transfusion",
        difficulty="0.42",
        seconds=65,
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        position=128,
        slug="mock-v1-128-single-unit-transfusion",
        subject="general-surgery",
        taxonomy=GS_TRANSFUSION,
        stem=(
            "A stable, non-bleeding 58-kg adult meets criteria for red-cell transfusion. There is no "
            "special protocol requiring an exchange or chronic transfusion. What is the safest initial "
            "prescription?"
        ),
        correct_answer="Transfuse one unit, then reassess clinically and check haemoglobin",
        correct_rationale=(
            "Single-unit transfusion followed by reassessment reduces avoidable exposure and guides "
            "whether another unit is actually needed."
        ),
        distractors=(
            (
                "Order four units automatically and reassess after all are given",
                "Automatic multi-unit transfusion risks circulatory overload and unnecessary donor exposure.",
            ),
            (
                "Transfuse until haemoglobin exceeds 140 g/L",
                "This is not the target of a restrictive strategy and would invite overtransfusion.",
            ),
            (
                "Give one unit daily without repeat clinical assessment",
                "Each transfusion decision requires reassessment rather than a standing schedule.",
            ),
        ),
        explanation=(
            "In an adult without active bleeding, one unit should be given at a time. Symptoms, volume "
            "status and haemoglobin are reassessed after each unit so treatment stops once the clinical "
            "goal is reached."
        ),
        evidence_key="gs-red-cell-transfusion",
        difficulty="0.30",
        seconds=55,
    ),
    _item(
        position=129,
        slug="mock-v1-129-thyroid-haematoma-decompression",
        subject="general-surgery",
        taxonomy=GS_THYROID_HAEMATOMA,
        stem=(
            "Thirty minutes after thyroidectomy, a patient becomes agitated and develops neck swelling, "
            "stridor and rapidly increasing oxygen requirement. The surgical team is present at the "
            "bedside. What is the most urgent action?"
        ),
        correct_answer="Immediately release the neck wound and evacuate the compressive haematoma",
        correct_rationale=(
            "A rapidly expanding post-thyroidectomy haematoma can obstruct the airway; bedside wound "
            "release must not wait for transfer or imaging."
        ),
        distractors=(
            (
                "Send the patient for contrast CT of the neck before intervention",
                "Imaging delays life-saving decompression in an obvious rapidly progressive airway emergency.",
            ),
            (
                "Observe for 30 minutes after giving a nebulized bronchodilator",
                "Bronchospasm treatment does not relieve external tracheal compression from a neck haematoma.",
            ),
            (
                "Remove only the skin dressing and wait for spontaneous drainage",
                "Definitive emergency release requires opening the wound layers sufficiently to decompress the haematoma.",
            ),
        ),
        explanation=(
            "Post-thyroidectomy bleeding can cause laryngeal oedema and tracheal compression with very "
            "little warning. The wound should be opened immediately at the bedside while anaesthetic and "
            "operative help is mobilized; airway support and formal haemostasis follow without delay."
        ),
        evidence_key="gs-thyroid-haematoma",
        difficulty="0.44",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=130,
        slug="mock-v1-130-thyroid-haematoma-early-recognition",
        subject="general-surgery",
        taxonomy=GS_THYROID_HAEMATOMA,
        stem=(
            "Two hours after thyroid surgery, a patient repeatedly says the neck feels tight. The voice "
            "has changed, the anterior neck looks fuller than at handover, and oxygen saturation is 97%. "
            "What is the best interpretation?"
        ),
        correct_answer="Suspect an evolving compressive neck haematoma now",
        correct_rationale=(
            "Neck pressure, swelling and voice change may precede desaturation and should trigger immediate assessment and escalation."
        ),
        distractors=(
            (
                "Exclude a haematoma because oxygen saturation is currently normal",
                "Desaturation is a late sign and a normal reading does not make the airway safe.",
            ),
            (
                "Diagnose routine postoperative pain and review at morning rounds",
                "Progressive tightness, fullness and voice change are not reassuring routine pain features.",
            ),
            (
                "Assume isolated hypocalcaemia is causing the neck swelling",
                "Hypocalcaemia can cause neuromuscular irritability but does not explain an enlarging neck.",
            ),
        ),
        explanation=(
            "Early haematoma signs can be subtle: neck pressure, increasing swelling, dysphonia, anxiety "
            "or dysphagia may occur before stridor and hypoxaemia. Immediate senior and airway review is "
            "needed because deterioration can be abrupt."
        ),
        evidence_key="gs-thyroid-haematoma",
        difficulty="0.53",
        seconds=65,
    ),
    _item(
        position=131,
        slug="mock-v1-131-breast-triple-assessment-components",
        subject="general-surgery",
        taxonomy=GS_BREAST_TRIPLE,
        stem=(
            "A 46-year-old has a new hard, irregular breast lump. Which combination constitutes a "
            "complete triple assessment of this lesion?"
        ),
        correct_answer="Clinical examination, appropriate breast imaging, and needle sampling for pathology",
        correct_rationale=(
            "Triple assessment integrates clinical, radiologic and pathologic evaluation rather than relying on any single modality."
        ),
        distractors=(
            (
                "Serum tumour markers, chest radiograph, and repeat examination in six months",
                "Tumour markers and chest radiography do not establish the diagnosis of a new breast lump.",
            ),
            (
                "Inspection, palpation, and transillumination only",
                "These are clinical maneuvers, not three independent diagnostic arms.",
            ),
            (
                "Mammography, bone scan, and abdominal ultrasound",
                "This omits tissue diagnosis and substitutes staging tests before malignancy is established.",
            ),
        ),
        explanation=(
            "A suspicious breast lump is assessed by concordant clinical examination, age- and context-"
            "appropriate imaging, and pathologic sampling, usually core needle biopsy when malignancy is "
            "suspected. Concordance across the three arms supports a reliable diagnosis."
        ),
        evidence_key="gs-breast-triple-assessment",
        difficulty="0.25",
        seconds=50,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _item(
        position=132,
        slug="mock-v1-132-breast-discordant-triple-assessment",
        subject="general-surgery",
        taxonomy=GS_BREAST_TRIPLE,
        stem=(
            "A patient has a hard fixed breast mass and spiculated imaging, but the first core sample is "
            "reported as benign adipose tissue and is described as scant. What is the most appropriate "
            "next step?"
        ),
        correct_answer="Treat the results as discordant and arrange multidisciplinary review with repeat representative sampling",
        correct_rationale=(
            "A nonrepresentative benign sample cannot overrule suspicious clinical and imaging findings; discordance requires resolution."
        ),
        distractors=(
            (
                "Reassure the patient because any benign pathology result ends assessment",
                "Pathology is only reassuring when the sample is representative and concordant with the other assessment arms.",
            ),
            (
                "Start chemotherapy without establishing a tissue diagnosis",
                "Definitive oncologic therapy requires an adequate diagnosis and receptor characterization where relevant.",
            ),
            (
                "Repeat only a serum tumour marker in three months",
                "A tumour marker cannot resolve local clinical-radiologic-pathologic discordance.",
            ),
        ),
        explanation=(
            "Triple assessment is powerful because the three components must be interpreted together. "
            "Suspicious examination and imaging with a scant, nonrepresentative benign core are discordant; "
            "the lesion needs targeted repeat biopsy or another appropriate tissue-acquisition strategy."
        ),
        evidence_key="gs-breast-discordance",
        difficulty="0.51",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=133,
        slug="mock-v1-133-colorectal-obstruction-ct",
        subject="general-surgery",
        taxonomy=GS_COLON_OBSTRUCTION,
        stem=(
            "A 69-year-old has progressive distension, colicky abdominal pain, constipation, weight "
            "loss and an empty rectum. He is stable and has no generalized peritonitis. Which study best "
            "defines the obstruction, its cause and complications for immediate planning?"
        ),
        correct_answer="Contrast-enhanced CT of the abdomen and pelvis",
        correct_rationale=(
            "CT can identify the transition point and likely tumour while evaluating perforation, ischaemia and metastatic disease."
        ),
        distractors=(
            (
                "Routine barium enema before any cross-sectional imaging",
                "A barium study can delay care and is inappropriate if perforation is possible.",
            ),
            (
                "Screening faecal immunochemical test",
                "A screening stool test does not evaluate an established acute obstruction.",
            ),
            (
                "Elective colonoscopy after full oral bowel preparation as the first test",
                "Full preparation and colonoscopy may be unsafe or incomplete during high-grade obstruction.",
            ),
        ),
        explanation=(
            "A stable patient with suspected malignant large-bowel obstruction needs urgent contrast CT. "
            "It defines the level and cause, checks for ischaemia or perforation, and contributes to cancer "
            "staging so decompression or operative strategy can be selected."
        ),
        evidence_key="gs-colorectal-obstruction",
        difficulty="0.43",
        seconds=70,
    ),
    _item(
        position=134,
        slug="mock-v1-134-colorectal-obstruction-peritonitis",
        subject="general-surgery",
        taxonomy=GS_COLON_OBSTRUCTION,
        stem=(
            "A patient with a known obstructing sigmoid tumour suddenly develops constant severe pain, "
            "rigidity, fever, tachycardia and free intraperitoneal air. What management priority now "
            "supersedes elective completion of staging?"
        ),
        correct_answer="Immediate resuscitation, broad-spectrum antibiotics and emergency operative source control",
        correct_rationale=(
            "Perforation with generalized peritonitis is a surgical emergency requiring concurrent resuscitation and source control."
        ),
        distractors=(
            (
                "Complete an outpatient colonoscopy before involving surgery",
                "Colonoscopy delays source control and may worsen contamination in a perforated obstructed colon.",
            ),
            (
                "Begin oral laxatives and reassess after bowel movement",
                "Laxatives are unsafe and ineffective in malignant obstruction with perforation.",
            ),
            (
                "Wait for tissue molecular profiling before treating the perforation",
                "Oncologic characterization is secondary to treatment of immediate sepsis and contamination.",
            ),
        ),
        explanation=(
            "Free air, rigidity and systemic illness indicate perforation and peritonitis rather than "
            "uncomplicated obstruction. Sepsis resuscitation, antibiotics and urgent operative control "
            "take priority; definitive oncologic planning is adapted to the emergency findings."
        ),
        evidence_key="gs-colorectal-obstruction",
        difficulty="0.39",
        seconds=60,
    ),
    _item(
        position=135,
        slug="mock-v1-135-diverticular-abscess-ct",
        subject="general-surgery",
        taxonomy=GS_DIVERTICULAR_ABSCESS,
        stem=(
            "A patient admitted with suspected acute diverticulitis has fever, a tender left lower-"
            "quadrant mass and markedly raised inflammatory markers. Complicated disease is suspected. "
            "Which investigation should be prioritized?"
        ),
        correct_answer="Contrast-enhanced CT of the abdomen and pelvis",
        correct_rationale=(
            "Contrast CT confirms diverticulitis and identifies abscess, perforation, obstruction and alternative diagnoses."
        ),
        distractors=(
            (
                "Immediate colonoscopy through the acutely inflamed segment",
                "Colonoscopy is generally deferred during acute complicated inflammation because of perforation risk.",
            ),
            (
                "Plain abdominal radiography as the only imaging",
                "A plain film may show complications but cannot reliably define a diverticular abscess.",
            ),
            (
                "No imaging because inflammatory markers establish abscess size",
                "Laboratory inflammation cannot determine whether an abscess exists or guide drainage.",
            ),
        ),
        explanation=(
            "When acute diverticulitis may be complicated, contrast CT should be obtained promptly. It "
            "confirms the diagnosis, measures any collection, detects perforation or obstruction, and "
            "provides the anatomy needed for percutaneous or operative planning."
        ),
        evidence_key="gs-diverticular-abscess",
        difficulty="0.37",
        seconds=60,
    ),
    _item(
        position=136,
        slug="mock-v1-136-diverticular-abscess-drainage",
        subject="general-surgery",
        taxonomy=GS_DIVERTICULAR_ABSCESS,
        stem=(
            "CT shows acute sigmoid diverticulitis with a well-defined 5-cm pelvic abscess. The patient "
            "is stable, has no generalized peritonitis, and the collection has a safe image-guided "
            "access route. What is the best initial strategy?"
        ),
        correct_answer="Intravenous antibiotics plus image-guided percutaneous drainage",
        correct_rationale=(
            "A drainable abscess larger than 3 cm can be managed initially with antibiotics and percutaneous drainage when feasible."
        ),
        distractors=(
            (
                "Discharge without antibiotics because the abscess is localized",
                "A 5-cm abscess is complicated diverticulitis and requires active treatment and monitoring.",
            ),
            (
                "Immediate colonoscopy with biopsy of the abscess wall",
                "Colonoscopy is not an acute drainage method and risks perforating inflamed bowel.",
            ),
            (
                "Emergency colectomy is mandatory for every localized abscess",
                "Stable patients without generalized peritonitis can often begin with antibiotics and feasible percutaneous drainage.",
            ),
        ),
        explanation=(
            "For a stable patient with a localized diverticular abscess over 3 cm, antibiotics and "
            "image-guided drainage are considered when anatomically feasible. Emergency surgery is "
            "reserved for generalized peritonitis, uncontrolled sepsis or failure of less invasive care."
        ),
        evidence_key="gs-diverticular-abscess",
        difficulty="0.50",
        seconds=75,
    ),
    _item(
        position=137,
        slug="mock-v1-137-glaucoma-comprehensive-assessment",
        subject="ophthalmology",
        taxonomy=OPH_GLAUCOMA,
        stem=(
            "An asymptomatic adult has a repeatedly raised intraocular pressure during community case "
            "finding. Which assessment set best distinguishes ocular hypertension from chronic open-"
            "angle glaucoma and helps plan referral?"
        ),
        correct_answer=(
            "Goldmann applanation pressure, central corneal thickness, gonioscopy, optic-nerve assessment and standard visual fields"
        ),
        correct_rationale=(
            "Glaucoma case finding requires pressure plus angle, corneal, structural and functional assessment rather than pressure alone."
        ),
        distractors=(
            (
                "Visual-acuity testing and direct pupillary response only",
                "Central acuity and pupils can remain normal despite early glaucomatous field and nerve damage.",
            ),
            (
                "One noncontact tonometry value without optic-disc or field assessment",
                "A single air-puff pressure reading cannot establish glaucoma or characterize risk.",
            ),
            (
                "Colour-vision testing, Schirmer test and corneal staining",
                "These assess other ocular functions and do not provide the core glaucoma evaluation.",
            ),
        ),
        explanation=(
            "Raised pressure is a risk factor, not the definition of glaucoma. Case finding combines "
            "accurate applanation tonometry with central corneal thickness, angle evaluation, optic-disc "
            "or nerve imaging and visual-field testing to detect damage and exclude angle closure."
        ),
        evidence_key="oph-glaucoma-case-finding",
        difficulty="0.49",
        seconds=75,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=138,
        slug="mock-v1-138-glaucoma-air-puff-reading",
        subject="ophthalmology",
        taxonomy=OPH_GLAUCOMA,
        stem=(
            "A healthy 48-year-old has a single noncontact 'air-puff' intraocular pressure reading of "
            "25 mmHg at an optical shop. There are no symptoms and no previous measurements. What is the "
            "most appropriate interpretation and next step?"
        ),
        correct_answer="Do not diagnose glaucoma from this value; repeat pressure properly and complete glaucoma case-finding tests",
        correct_rationale=(
            "A solitary noncontact value needs confirmation and correlation with angle, cornea, optic nerve and visual field findings."
        ),
        distractors=(
            (
                "Diagnose chronic open-angle glaucoma immediately and schedule filtering surgery",
                "Neither the diagnosis nor surgical indication can be made from one screening pressure value.",
            ),
            (
                "Dismiss the result because glaucoma always causes ocular pain",
                "Chronic open-angle glaucoma is commonly painless and asymptomatic until late.",
            ),
            (
                "Diagnose acute angle closure despite the absence of pain or angle assessment",
                "Acute angle closure has a different clinical presentation and requires angle evaluation.",
            ),
        ),
        explanation=(
            "Noncontact tonometry is useful for screening but should not be the sole basis for referral "
            "or diagnosis. Repeat applanation pressure and a complete case-finding examination determine "
            "whether this is measurement variation, ocular hypertension or glaucomatous disease."
        ),
        evidence_key="oph-glaucoma-case-finding",
        difficulty="0.45",
        seconds=70,
    ),
    _item(
        position=139,
        slug="mock-v1-139-proliferative-retinopathy-treatment",
        subject="ophthalmology",
        taxonomy=OPH_DIABETIC_RETINOPATHY,
        stem=(
            "Fundus examination in a patient with diabetes shows new vessels at the optic disc and "
            "elsewhere, with no tractional retinal detachment. Which treatment directly addresses the "
            "proliferative retinopathy and reduces severe visual-loss risk?"
        ),
        correct_answer="Prompt panretinal laser photocoagulation",
        correct_rationale=(
            "Retinal neovascularization defines proliferative disease, for which panretinal laser is a core sight-preserving treatment."
        ),
        distractors=(
            (
                "New distance spectacles alone",
                "Refraction does not treat retinal ischaemia or neovascularization.",
            ),
            (
                "Observation until a dense vitreous haemorrhage occurs",
                "Waiting for haemorrhage permits preventable progression of sight-threatening disease.",
            ),
            (
                "Topical pressure-lowering drops as the sole retinal treatment",
                "Glaucoma drops do not regress retinal neovascularization from diabetic ischaemia.",
            ),
        ),
        explanation=(
            "Disc or retinal neovascularization marks proliferative diabetic retinopathy. Prompt specialist "
            "treatment, classically panretinal photocoagulation, reduces the angiogenic drive; anti-VEGF "
            "therapy may also have a role under an ophthalmic treatment plan."
        ),
        evidence_key="oph-diabetic-retinopathy",
        difficulty="0.38",
        seconds=60,
    ),
    _item(
        position=140,
        slug="mock-v1-140-diabetic-macular-oedema",
        subject="ophthalmology",
        taxonomy=OPH_DIABETIC_RETINOPATHY,
        stem=(
            "A person with diabetes has reduced central vision. OCT confirms centre-involving diabetic "
            "macular oedema with a central retinal thickness of 480 micrometres, and no contraindication "
            "to ocular injection. Which treatment class is generally offered?"
        ),
        correct_answer="Intravitreal anti-VEGF therapy",
        correct_rationale=(
            "Centre-involving oedema with visual impairment and marked central thickening is treated with intravitreal anti-VEGF therapy."
        ),
        distractors=(
            (
                "Panretinal laser alone directed to the peripheral retina",
                "Panretinal laser treats proliferative ischaemic disease and is not the primary treatment for isolated centre-involving oedema.",
            ),
            (
                "Topical antibiotic drops",
                "Macular oedema is not an external ocular infection and will not respond to topical antibiotics.",
            ),
            (
                "No ophthalmic treatment because glycaemic control is the only intervention",
                "Systemic risk-factor control is essential but does not replace indicated sight-preserving ocular therapy.",
            ),
        ),
        explanation=(
            "Diabetic macular oedema threatens central vision. When it involves the centre, impairs vision "
            "and has substantial retinal thickening, intravitreal anti-VEGF treatment is generally offered "
            "alongside optimization of glycaemia, blood pressure and other systemic risks."
        ),
        evidence_key="oph-diabetic-retinopathy",
        difficulty="0.48",
        seconds=65,
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        position=141,
        slug="mock-v1-141-trachoma-trichiasis-surgery",
        subject="ophthalmology",
        taxonomy=OPH_TRACHOMA_SAFE,
        stem=(
            "An adult from a trachoma-endemic district has upper-lid entropion with multiple lashes "
            "rubbing the cornea and early corneal opacity. Which component of the SAFE strategy directly "
            "prevents continued lash trauma?"
        ),
        correct_answer="Surgery for trachomatous trichiasis",
        correct_rationale=(
            "The 'S' component corrects the in-turned lid and removes ongoing lash contact with the cornea."
        ),
        distractors=(
            (
                "Facial cleanliness alone",
                "Facial cleanliness reduces transmission but cannot correct established entropion and trichiasis.",
            ),
            (
                "Environmental improvement alone",
                "Sanitation and fly control reduce community transmission but do not reposition an in-turned eyelid.",
            ),
            (
                "Refraction and spectacles alone",
                "Spectacles do not stop eyelashes from abrading the cornea.",
            ),
        ),
        explanation=(
            "SAFE stands for Surgery, Antibiotics, Facial cleanliness and Environmental improvement. "
            "Once trichiasis threatens the cornea, eyelid surgery is the component that directly stops "
            "mechanical damage; the public-health components remain important for transmission control."
        ),
        evidence_key="oph-trachoma-safe",
        difficulty="0.31",
        seconds=50,
    ),
    _item(
        position=142,
        slug="mock-v1-142-trachoma-active-infection-safe",
        subject="ophthalmology",
        taxonomy=OPH_TRACHOMA_SAFE,
        stem=(
            "A trachoma-control programme identifies active follicular trachoma in many children in an "
            "endemic community. Which SAFE component targets ocular Chlamydia infection rather than the "
            "late eyelid deformity?"
        ),
        correct_answer="Antibiotic treatment according to the programme strategy",
        correct_rationale=(
            "The 'A' component treats ocular chlamydial infection in affected individuals or eligible communities."
        ),
        distractors=(
            (
                "Trichiasis surgery for every child with follicles",
                "Surgery is for established trichiasis, not uncomplicated active follicular infection.",
            ),
            (
                "Facial-cleanliness measures alone for children with established active infection",
                "Facial cleanliness reduces transmission but does not replace the antibiotic component that treats ocular infection.",
            ),
            (
                "Environmental sanitation alone for children with established active infection",
                "Environmental improvement reduces transmission but does not itself eradicate established ocular C. trachomatis infection.",
            ),
        ),
        explanation=(
            "In SAFE, antibiotics target ocular C. trachomatis, while facial cleanliness and environmental "
            "improvement reduce transmission and surgery treats trichiasis. Programme eligibility, drug "
            "selection and coverage should follow the current national elimination protocol."
        ),
        evidence_key="oph-trachoma-safe",
        difficulty="0.28",
        seconds=50,
    ),
    _item(
        position=143,
        slug="mock-v1-143-sudden-hearing-loss-urgent-referral",
        subject="ent",
        taxonomy=ENT_SUDDEN_SNHL,
        stem=(
            "A 52-year-old wakes with marked unilateral hearing loss that developed overnight. Otoscopy "
            "shows no wax, foreign body or middle-ear effusion, and there is no recent trauma. What is the "
            "appropriate referral urgency?"
        ),
        correct_answer="Immediate specialist or emergency assessment, aiming to be seen within 24 hours",
        correct_rationale=(
            "Sudden unexplained hearing loss developing over 3 days or less within the past 30 days needs immediate assessment."
        ),
        distractors=(
            (
                "Routine audiology appointment in three months",
                "Delay can miss a time-sensitive sudden sensorineural hearing loss and secondary causes.",
            ),
            (
                "No referral unless ear pain or discharge appears",
                "Sudden sensorineural loss commonly has a normal, painless ear examination.",
            ),
            (
                "Annual hearing surveillance only",
                "Annual review is inappropriate for an acute major change in one ear.",
            ),
        ),
        explanation=(
            "Sudden hearing loss without an external or middle-ear explanation is an otologic emergency. "
            "Immediate ENT or emergency assessment allows urgent audiometry, exclusion of neurologic or "
            "other causes, and consideration of time-dependent treatment."
        ),
        evidence_key="ent-sudden-hearing-loss",
        difficulty="0.35",
        seconds=55,
    ),
    _item(
        position=144,
        slug="mock-v1-144-sudden-hearing-loss-normal-otoscopy",
        subject="ent",
        taxonomy=ENT_SUDDEN_SNHL,
        stem=(
            "A patient reports that hearing in the left ear fell abruptly four days ago over several "
            "hours. The canal and tympanic membrane look normal. A clinic assistant proposes waiting for "
            "a routine hearing test because the event is no longer 'today.' What is the best response?"
        ),
        correct_answer="Arrange immediate assessment because the sudden loss occurred within the past 30 days",
        correct_rationale=(
            "The urgent pathway still applies when sudden loss developed over 3 days or less and occurred within the previous 30 days."
        ),
        distractors=(
            (
                "Agree; sudden loss is urgent only during the first six hours",
                "The immediate-referral window is not limited to the first six hours.",
            ),
            (
                "Treat empirically as bacterial otitis externa despite a normal canal",
                "A normal canal and abrupt hearing loss do not support otitis externa.",
            ),
            (
                "Wait until the hearing loss has persisted for three months",
                "Such a delay risks missing the window for evaluation and possible treatment.",
            ),
        ),
        explanation=(
            "The relevant feature is rapid onset over no more than three days, with the episode occurring "
            "within the previous month and no obvious external or middle-ear cause. Four days after onset "
            "there is still a need for immediate specialist assessment."
        ),
        evidence_key="ent-sudden-hearing-loss",
        difficulty="0.46",
        seconds=65,
    ),
    _item(
        position=145,
        slug="mock-v1-145-tuning-fork-conductive-right",
        subject="ent",
        taxonomy=ENT_TUNING_FORK,
        stem=(
            "A patient has reduced hearing in the right ear. A 512-Hz tuning fork is heard louder by "
            "bone than air conduction on the right, and the Weber test lateralizes to the right. Which "
            "pattern does this support?"
        ),
        correct_answer="Right-sided conductive hearing loss",
        correct_rationale=(
            "A negative Rinne on the right with Weber lateralization to that ear is the classic unilateral conductive pattern."
        ),
        distractors=(
            (
                "Right-sided sensorineural hearing loss",
                "Sensorineural loss usually retains air greater than bone conduction and Weber lateralizes away from the affected ear.",
            ),
            (
                "Left-sided conductive hearing loss",
                "The negative Rinne is on the right and Weber lateralizes toward, not away from, a conductive deficit.",
            ),
            (
                "Normal symmetric hearing",
                "Normal hearing has positive Rinne bilaterally and no Weber lateralization.",
            ),
        ),
        explanation=(
            "In conductive loss, bone conduction exceeds air conduction in the affected ear and Weber "
            "lateralizes toward that ear. The two tests should be interpreted together and then confirmed "
            "with formal audiometry."
        ),
        evidence_key="ent-tuning-fork-tests",
        difficulty="0.37",
        seconds=60,
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        position=146,
        slug="mock-v1-146-tuning-fork-sensorineural-right",
        subject="ent",
        taxonomy=ENT_TUNING_FORK,
        stem=(
            "A patient describes poorer hearing in the right ear. Air conduction remains better than "
            "bone conduction in both ears, but the Weber sound is louder in the left ear. What is the "
            "most likely localization?"
        ),
        correct_answer="Right-sided sensorineural hearing loss",
        correct_rationale=(
            "Rinne remains positive in sensorineural loss, while Weber lateralizes to the better-hearing left ear."
        ),
        distractors=(
            (
                "Right-sided conductive hearing loss",
                "A clinically significant right conductive deficit would tend to make Rinne negative on the right and Weber louder there.",
            ),
            (
                "Left-sided sensorineural hearing loss",
                "Weber would be expected to lateralize to the better right ear if the left cochlea or nerve were affected.",
            ),
            (
                "Bilateral complete conductive hearing loss",
                "Positive Rinne in both ears does not fit complete bilateral conductive loss.",
            ),
        ),
        explanation=(
            "Air conduction usually remains better than bone conduction in sensorineural loss, so Rinne "
            "is positive. Weber shifts away from the sensorineurally impaired side, making this a right-"
            "sided sensorineural pattern requiring audiologic confirmation."
        ),
        evidence_key="ent-tuning-fork-tests",
        difficulty="0.43",
        seconds=65,
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        position=147,
        slug="mock-v1-147-epistaxis-first-aid",
        subject="ent",
        taxonomy=ENT_EPISTAXIS,
        stem=(
            "A healthy adolescent develops spontaneous bleeding from one nostril. The bleeding appears "
            "anterior, vital signs are normal, and there is no facial trauma. Which first-aid instruction "
            "is most appropriate?"
        ),
        correct_answer="Sit forward and pinch the soft part of the nose continuously for 10 to 15 minutes",
        correct_rationale=(
            "Forward posture limits swallowed blood and sustained compression of the nasal alae tamponades the common anterior source."
        ),
        distractors=(
            (
                "Lie flat with the head tilted backward",
                "This promotes swallowing or aspiration of blood and does not improve compression.",
            ),
            (
                "Pinch the bony nasal bridge for 30 seconds",
                "The bony bridge does not compress the anterior septal bleeding area, and 30 seconds is inadequate.",
            ),
            (
                "Pack both nostrils deeply with an unlubricated sharp object",
                "Improvised traumatic packing can worsen bleeding and injure mucosa.",
            ),
        ),
        explanation=(
            "Initial anterior-epistaxis care is simple but technique-dependent: the patient sits upright "
            "and leans forward, then firmly compresses the soft lower nose without checking repeatedly. "
            "Persistent, recurrent or haemodynamically important bleeding needs escalation."
        ),
        evidence_key="ent-epistaxis-first-aid",
        difficulty="0.24",
        seconds=45,
    ),
    _item(
        position=148,
        slug="mock-v1-148-epistaxis-correct-technique",
        subject="ent",
        taxonomy=ENT_EPISTAXIS,
        stem=(
            "A patient with uncomplicated anterior epistaxis says compression 'did not work.' He "
            "demonstrates that he leaned backward, pinched the upper bony bridge and released it every "
            "20 seconds to check. What should be corrected first?"
        ),
        correct_answer="Lean forward and sustain pressure over the soft nasal alae without repeated release",
        correct_rationale=(
            "Correct site, posture and uninterrupted duration are essential for anterior nasal compression to work."
        ),
        distractors=(
            (
                "Continue the same technique but inhale forcefully through the nose",
                "Forceful nasal airflow and ineffective bridge pressure can disrupt clotting.",
            ),
            (
                "Tilt farther backward so blood is not visible",
                "Hidden posterior flow increases swallowing and aspiration risk without controlling bleeding.",
            ),
            (
                "Release pressure more frequently to monitor the colour of blood",
                "Repeated release prevents a stable clot from forming.",
            ),
        ),
        explanation=(
            "Common failure points are pressing bone instead of the compressible alae, leaning backward, "
            "and checking too soon. Correct sustained soft-nose pressure while leaning forward should be "
            "retried while the patient is observed for features that require cautery, packing or referral."
        ),
        evidence_key="ent-epistaxis-first-aid",
        difficulty="0.30",
        seconds=55,
    ),
    _item(
        position=149,
        slug="mock-v1-149-severe-preeclampsia-magnesium",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PREECLAMPSIA,
        stem=(
            "A primigravida at 34 weeks has blood pressure 170/115 mmHg, severe headache, visual "
            "scotomata and 3+ proteinuria. Antihypertensive treatment and plans for delivery are being "
            "organized. Which medicine is specifically indicated to reduce her risk of eclamptic seizure?"
        ),
        correct_answer="Intravenous magnesium sulfate",
        correct_rationale=(
            "Magnesium sulfate is recommended for seizure prophylaxis in severe pre-eclampsia when birth is planned or neurologic risk is high."
        ),
        distractors=(
            (
                "Oral diazepam as routine prophylaxis",
                "Benzodiazepines are not the preferred routine prophylactic agent for severe pre-eclampsia.",
            ),
            (
                "Intramuscular ergometrine",
                "Ergometrine can worsen hypertension and is a uterotonic, not eclampsia prophylaxis.",
            ),
            (
                "Subcutaneous low-molecular-weight heparin solely for headache relief",
                "Anticoagulation does not prevent an eclamptic seizure and may complicate urgent delivery planning.",
            ),
        ),
        explanation=(
            "Severe hypertension with neurologic symptoms is severe pre-eclampsia and confers substantial "
            "seizure risk. Magnesium sulfate is given for seizure prevention while severe blood pressure "
            "is treated and maternal-fetal stabilization and delivery are planned."
        ),
        evidence_key="ob-hypertension-pregnancy",
        difficulty="0.35",
        seconds=60,
    ),
    _item(
        position=150,
        slug="mock-v1-150-eclampsia-first-line-anticonvulsant",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PREECLAMPSIA,
        stem=(
            "A 37-week pregnant patient with hypertension develops a generalized tonic-clonic seizure. "
            "Airway protection, oxygenation and urgent obstetric support are underway. Which drug is the "
            "first-line anticonvulsant treatment for the presumed eclampsia?"
        ),
        correct_answer="Magnesium sulfate loading dose followed by a maintenance regimen",
        correct_rationale=(
            "Magnesium sulfate is first-line for terminating and preventing recurrent eclamptic seizures."
        ),
        distractors=(
            (
                "Phenytoin as the routine preferred first-line agent",
                "Phenytoin is less effective than magnesium sulfate for eclampsia and is not routine first-line treatment.",
            ),
            (
                "Intravenous diazepam as the routine preferred first-line agent",
                "A benzodiazepine may be needed for another diagnosis or refractory seizure, but it is not preferred over magnesium sulfate for eclampsia.",
            ),
            (
                "Intravenous levetiracetam as the routine preferred first-line agent",
                "Levetiracetam is an anticonvulsant, but magnesium sulfate remains the established first-line treatment for eclampsia.",
            ),
        ),
        explanation=(
            "After immediate airway and injury precautions, magnesium sulfate is the anticonvulsant of "
            "choice for eclampsia. Blood pressure control and timely delivery follow stabilization; delivery "
            "is not attempted while the patient is actively convulsing."
        ),
        evidence_key="ob-hypertension-pregnancy",
        difficulty="0.32",
        seconds=55,
    ),
    _item(
        position=151,
        slug="mock-v1-151-pph-atony-first-response",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PPH,
        stem=(
            "Ten minutes after a vaginal birth, brisk bleeding continues and the uterus is enlarged and "
            "boggy. The placenta appears complete. What should the team initiate immediately?"
        ),
        correct_answer="Call for help, resuscitate, massage the uterus and give an appropriate uterotonic",
        correct_rationale=(
            "A boggy uterus suggests atony; resuscitation, uterine massage and uterotonic treatment begin immediately within the first-response bundle."
        ),
        distractors=(
            (
                "Wait for a haemoglobin result before treating",
                "Laboratory haemoglobin lags acute loss and treatment must not be delayed.",
            ),
            (
                "Send the patient unaccompanied for pelvic ultrasound",
                "Imaging must not interrupt immediate haemorrhage control and resuscitation.",
            ),
            (
                "Observe for 60 minutes because uterine atony usually self-corrects",
                "Ongoing brisk bleeding from atony can rapidly cause shock and requires immediate action.",
            ),
        ),
        explanation=(
            "Postpartum haemorrhage is managed as a team emergency. The current first-response bundle "
            "starts uterine massage, an oxytocic uterotonic, early intravenous tranexamic acid and "
            "intravenous fluids while the genital tract and placenta are examined and care escalates if "
            "bleeding persists. These actions begin rapidly and concurrently rather than in sequence."
        ),
        evidence_key="ob-postpartum-haemorrhage",
        difficulty="0.29",
        seconds=55,
    ),
    _item(
        position=152,
        slug="mock-v1-152-pph-early-tranexamic-acid",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PPH,
        stem=(
            "A woman has clinically diagnosed postpartum haemorrhage from uterine atony 40 minutes after "
            "birth. Massage, oxytocin, resuscitation and evaluation for trauma are underway. Which adjunct "
            "should be given early, provided there is no contraindication?"
        ),
        correct_answer="Intravenous tranexamic acid as soon as possible and within 3 hours of birth",
        correct_rationale=(
            "Early tranexamic acid reduces bleeding death in postpartum haemorrhage and is time-sensitive within 3 hours of birth."
        ),
        distractors=(
            (
                "Delay tranexamic acid until 24 hours after birth",
                "Benefit is time-dependent; late routine administration is not the recommended strategy.",
            ),
            (
                "Replace uterotonics with tranexamic acid monotherapy",
                "Tranexamic acid is an adjunct and does not correct uterine atony.",
            ),
            (
                "Give oral iron as the immediate haemorrhage-control intervention",
                "Iron may help later anaemia recovery but cannot control active major bleeding.",
            ),
        ),
        explanation=(
            "Tranexamic acid should be incorporated early into treatment of diagnosed postpartum "
            "haemorrhage, ideally as soon as possible and no later than three hours after birth. It is "
            "given alongside resuscitation, uterotonics and source-directed mechanical or surgical care."
        ),
        evidence_key="ob-postpartum-haemorrhage",
        difficulty="0.41",
        seconds=60,
    ),
    _item(
        position=153,
        slug="mock-v1-153-anc-first-contact",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ANC_CONTACTS,
        stem=(
            "A healthy woman with a confirmed desired pregnancy asks for the latest recommended timing "
            "of her first routine antenatal contact under the WHO positive-pregnancy-experience model. "
            "What is the best advice?"
        ),
        correct_answer="Arrange the first contact in the first trimester, by 12 weeks",
        correct_rationale=(
            "The eight-contact model begins with an early first-trimester contact to assess risks and initiate preventive care."
        ),
        distractors=(
            (
                "Arrange the first contact by 16 weeks",
                "Sixteen weeks is later than the model's first-trimester target and can delay early assessment and preventive care.",
            ),
            (
                "Arrange the first contact by 20 weeks",
                "Twenty weeks misses the recommended first-trimester contact and postpones dating, screening and risk identification.",
            ),
            (
                "Arrange the first contact by 28 weeks",
                "Waiting until the third trimester omits the early contact central to the eight-contact model.",
            ),
        ),
        explanation=(
            "WHO recommends the first antenatal contact during the first 12 weeks. Early engagement "
            "supports gestational dating, clinical and laboratory assessment, supplementation, preventive "
            "interventions and identification of conditions that alter the care pathway."
        ),
        evidence_key="ob-antenatal-contacts",
        difficulty="0.26",
        seconds=45,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _item(
        position=154,
        slug="mock-v1-154-anc-eight-contact-model",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ANC_CONTACTS,
        stem=(
            "A district is redesigning routine antenatal services around the WHO model for a positive "
            "pregnancy experience. For an uncomplicated pregnancy, how many planned contacts should the "
            "service aim to support?"
        ),
        correct_answer="A minimum of eight antenatal contacts",
        correct_rationale=(
            "WHO's model increases scheduled contact from four visits to at least eight contacts across pregnancy."
        ),
        distractors=(
            (
                "A minimum of four antenatal contacts",
                "Four reflects the older focused-ANC model, which WHO replaced with an eight-contact model.",
            ),
            (
                "A minimum of six antenatal contacts",
                "Six is below the recommended minimum of eight contacts for an uncomplicated pregnancy.",
            ),
            (
                "A minimum of ten antenatal contacts",
                "WHO defines eight, not ten, as the routine minimum; additional contacts are individualized when risk requires them.",
            ),
        ),
        explanation=(
            "The WHO schedule contains at least eight contacts, beginning by 12 weeks and continuing at "
            "specified points through the second and third trimesters. The model describes meaningful "
            "clinical contacts, with frequency increased further when risk or complications require it."
        ),
        evidence_key="ob-antenatal-contacts",
        difficulty="0.24",
        seconds=45,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.RECALL,
    ),
    _item(
        position=155,
        slug="mock-v1-155-gdm-antenatal-ogtt",
        subject="obstetrics-gynaecology",
        taxonomy=OB_GDM,
        stem=(
            "A pregnant woman had a negative gestational-diabetes test at her first antenatal contact. "
            "She returns at 26 weeks, more than four weeks later. Under the Government of India/NHM "
            "pathway, which investigation should now be performed?"
        ),
        correct_answer="Repeat a single-step 75-g oral glucose test and measure plasma glucose 2 hours later",
        correct_rationale=(
            "The national pathway tests all pregnant women and repeats the single-step 75-g, two-hour test at 24-28 weeks when the first test is negative."
        ),
        distractors=(
            (
                "Use a 50-g one-hour challenge, followed by a 100-g three-hour OGTT only if it is positive",
                "That two-step pathway is not the single-step 75-g protocol specified by the Government of India guideline.",
            ),
            (
                "Measure HbA1c alone and omit an oral glucose load",
                "HbA1c alone is not the diagnostic test used in this national antenatal pathway.",
            ),
            (
                "Measure fasting plasma glucose alone and omit the 2-hour post-load sample",
                "The national pathway requires a 75-g glucose load and a two-hour plasma-glucose measurement, not fasting glucose alone.",
            ),
        ),
        explanation=(
            "Government of India guidance recommends universal testing at the first antenatal contact and "
            "repeat testing at 24-28 weeks if the first result is negative, with at least four weeks between "
            "tests. The single-step test gives 75 g glucose in a fasting or non-fasting state and measures "
            "plasma glucose two hours later; a value of at least 140 mg/dL meets its operational threshold."
        ),
        evidence_key="ob-gestational-diabetes",
        difficulty="0.37",
        seconds=55,
    ),
    _item(
        position=156,
        slug="mock-v1-156-gdm-postpartum-test",
        subject="obstetrics-gynaecology",
        taxonomy=OB_GDM,
        stem=(
            "A woman treated for gestational diabetes asks about metabolic follow-up after delivery. "
            "Under the Government of India/NHM pathway, which early postpartum test and timing are "
            "recommended?"
        ),
        correct_answer="A 75-g oral glucose tolerance test at 6 weeks after birth",
        correct_rationale=(
            "The national guideline specifies a 75-g OGTT at six weeks postpartum, followed by linkage to ongoing NCD follow-up according to the result."
        ),
        distractors=(
            (
                "Fasting plasma glucose alone at 6 to 13 weeks after birth",
                "A fasting-only pathway does not match the Government of India recommendation for a 75-g postpartum OGTT at six weeks.",
            ),
            (
                "HbA1c alone at 6 weeks after birth",
                "HbA1c alone is not the specified early postpartum assessment in this pathway.",
            ),
            (
                "No maternal glucose test until a subsequent pregnancy",
                "Prior gestational diabetes confers continuing diabetes risk, so follow-up cannot wait for another pregnancy.",
            ),
        ),
        explanation=(
            "The Government of India guideline directs all women who had gestational diabetes to a 75-g "
            "OGTT at six weeks after delivery. Results guide referral or management, and women with a normal "
            "result remain linked to the NCD programme for annual diabetes screening and lifestyle follow-up."
        ),
        evidence_key="ob-gestational-diabetes",
        difficulty="0.47",
        seconds=60,
    ),
    _item(
        position=157,
        slug="mock-v1-157-ectopic-unstable-surgery",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ECTOPIC,
        stem=(
            "A woman with seven weeks of amenorrhoea has severe unilateral pelvic pain, syncope, shoulder-"
            "tip pain, blood pressure 78/46 mmHg and a positive pregnancy test. Bedside ultrasound shows "
            "free intraperitoneal fluid and no definite intrauterine pregnancy. What is the priority?"
        ),
        correct_answer="Resuscitate and proceed to urgent operative management for suspected ruptured ectopic pregnancy",
        correct_rationale=(
            "Haemodynamic instability with intraperitoneal bleeding requires emergency surgery rather than serial testing or medical therapy."
        ),
        distractors=(
            (
                "Stabilize her, then use single-dose methotrexate as definitive treatment without surgery",
                "Methotrexate is inappropriate when rupture and haemodynamic instability require immediate operative control.",
            ),
            (
                "Observe with serial hCG and repeat ultrasound until the pregnancy location is certain",
                "Pregnancy-of-unknown-location surveillance is unsafe in shock with sonographic haemoperitoneum.",
            ),
            (
                "Perform uterine aspiration first and defer operative assessment of the haemoperitoneum",
                "Uterine aspiration cannot control bleeding from a suspected ruptured tubal pregnancy and would delay source control.",
            ),
        ),
        explanation=(
            "The combination of early pregnancy, collapse, hypotension, shoulder-tip pain and free fluid "
            "is a ruptured ectopic pregnancy until proved otherwise. Large-bore access, blood products and "
            "urgent operative source control proceed concurrently."
        ),
        evidence_key="ob-ectopic-pregnancy",
        difficulty="0.31",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=158,
        slug="mock-v1-158-ectopic-expectant-management",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ECTOPIC,
        stem=(
            "A clinically stable, pain-free woman has a confirmed 24-mm tubal ectopic pregnancy with no "
            "visible heartbeat. Her serum hCG is 780 IU/L, she can return reliably for follow-up, and she "
            "understands the warning symptoms. Which option can be offered?"
        ),
        correct_answer="Expectant management with protocol-based serial hCG review and emergency access",
        correct_rationale=(
            "A stable, pain-free patient with a small nonviable tubal ectopic and low hCG can be offered expectant care if follow-up is reliable."
        ),
        distractors=(
            (
                "Immediate hysterectomy because every ectopic pregnancy requires it",
                "Hysterectomy is not routine treatment for a small stable tubal ectopic pregnancy.",
            ),
            (
                "No further monitoring because low hCG proves complete resolution",
                "Resolution must be demonstrated with serial measurements and clinical surveillance.",
            ),
            (
                "Routine curettage as definitive treatment of the tubal mass",
                "Uterine curettage does not remove a tubal ectopic pregnancy.",
            ),
        ),
        explanation=(
            "Expectant management is an option when the patient is stable and pain-free, the tubal mass "
            "is under 35 mm without cardiac activity, hCG is low, and follow-up is dependable. Rising hCG, "
            "new pain or instability requires prompt reassessment and a different treatment pathway."
        ),
        evidence_key="ob-ectopic-pregnancy",
        difficulty="0.56",
        seconds=80,
        style=QuestionStyle.DATA_INTERPRETATION,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=159,
        slug="mock-v1-159-preterm-corticosteroids",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PRETERM,
        stem=(
            "A patient at 30+2 weeks has confirmed preterm labour with intact membranes and birth is "
            "considered likely within the next several days. Which antenatal medicine primarily accelerates "
            "fetal lung maturation?"
        ),
        correct_answer="A course of maternal corticosteroids",
        correct_rationale=(
            "Antenatal corticosteroids reduce neonatal respiratory and other complications when preterm birth is likely in the recommended gestational range."
        ),
        distractors=(
            (
                "Nifedipine for short-term tocolysis",
                "Tocolysis may create time for indicated treatment or transfer, but it does not itself accelerate fetal lung maturation.",
            ),
            (
                "Intravenous magnesium sulfate for fetal neuroprotection",
                "Magnesium sulfate is used for fetal neuroprotection in a defined gestational window, not for lung maturation.",
            ),
            (
                "A course of broad-spectrum maternal antibiotics",
                "Antibiotics are used for indications such as infection or preterm prelabour membrane rupture, not to mature fetal lungs.",
            ),
        ),
        explanation=(
            "When preterm birth is suspected, diagnosed or planned within the gestational range covered by "
            "the guideline, antenatal corticosteroids reduce respiratory distress and other neonatal morbidity. "
            "They complement, rather than replace, management of the cause and safe birth planning."
        ),
        evidence_key="ob-preterm-labour",
        difficulty="0.28",
        seconds=50,
    ),
    _item(
        position=160,
        slug="mock-v1-160-preterm-magnesium-neuroprotection",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PRETERM,
        stem=(
            "At 28+4 weeks, a patient is in established preterm labour and birth is expected within 24 "
            "hours. Corticosteroids have been addressed. Which additional maternal medicine is offered "
            "principally for fetal neuroprotection?"
        ),
        correct_answer="Intravenous magnesium sulfate",
        correct_rationale=(
            "Before very preterm birth, maternal magnesium sulfate reduces the child's risk of cerebral palsy."
        ),
        distractors=(
            (
                "Antenatal corticosteroids",
                "Corticosteroids support fetal lung maturation; they are not the medicine used principally to reduce cerebral-palsy risk.",
            ),
            (
                "Nifedipine for tocolysis",
                "Nifedipine may be used as a tocolytic in selected patients but is not the fetal neuroprotective agent.",
            ),
            (
                "Latency antibiotics",
                "Antibiotics have specific roles such as infection treatment or latency after membrane rupture, not direct fetal neuroprotection.",
            ),
        ),
        explanation=(
            "Maternal magnesium sulfate is offered when very preterm birth is imminent because it lowers "
            "the risk of cerebral palsy. Its gestational window and regimen are protocol-specific; maternal "
            "respiratory rate, reflexes and renal function require appropriate monitoring."
        ),
        evidence_key="ob-preterm-labour",
        difficulty="0.36",
        seconds=55,
    ),
    _item(
        position=161,
        slug="mock-v1-161-praevia-avoid-digital-exam",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PLACENTA_PRAEVIA,
        stem=(
            "A 32-week pregnant patient presents with painless bright-red vaginal bleeding. Maternal vital "
            "signs are currently stable, but placental location is unknown. Which examination should be "
            "withheld until placenta praevia has been excluded?"
        ),
        correct_answer="Digital vaginal examination",
        correct_rationale=(
            "Digital examination can disrupt a praevial placenta and provoke catastrophic bleeding before placental location is known."
        ),
        distractors=(
            (
                "Maternal blood-pressure measurement",
                "Haemodynamic assessment is essential in antepartum bleeding and carries no placental disruption risk.",
            ),
            (
                "Abdominal palpation performed gently",
                "Gentle abdominal assessment helps evaluate uterine tenderness, contractions and presentation.",
            ),
            (
                "External fetal heart-rate assessment",
                "Fetal assessment is indicated and does not mechanically disturb the placenta.",
            ),
        ),
        explanation=(
            "Painless third-trimester bleeding is compatible with placenta praevia. Resuscitation and "
            "maternal-fetal assessment start immediately, but a digital vaginal examination is avoided until "
            "ultrasound has excluded a placenta over or close to the internal cervical os."
        ),
        evidence_key="ob-placenta-praevia",
        difficulty="0.30",
        seconds=50,
    ),
    _item(
        position=162,
        slug="mock-v1-162-praevia-transvaginal-ultrasound",
        subject="obstetrics-gynaecology",
        taxonomy=OB_PLACENTA_PRAEVIA,
        stem=(
            "A low-lying placenta was reported at the fetal anomaly scan. At 32 weeks, the team needs an "
            "accurate measurement of the placental edge relative to the internal cervical os. Which imaging "
            "approach is preferred?"
        ),
        correct_answer="Transvaginal ultrasound performed by an appropriately trained practitioner",
        correct_rationale=(
            "Transvaginal ultrasound is safe and more accurate than transabdominal imaging for defining the placental edge and internal os."
        ),
        distractors=(
            (
                "Digital vaginal examination to feel the placental edge",
                "Palpating a suspected praevial placenta can provoke severe haemorrhage.",
            ),
            (
                "Plain pelvic radiography",
                "Radiography does not accurately localize the placenta relative to the cervical os.",
            ),
            (
                "No follow-up because placental position never changes after 20 weeks",
                "Many low placentas no longer remain low as the lower uterine segment develops, so follow-up is necessary.",
            ),
        ),
        explanation=(
            "Transvaginal ultrasound provides the most accurate and reproducible relationship between the "
            "placental edge and internal os and is safe when performed correctly. This measurement guides "
            "additional follow-up and delivery planning."
        ),
        evidence_key="ob-placenta-praevia",
        difficulty="0.40",
        seconds=55,
    ),
    _item(
        position=163,
        slug="mock-v1-163-hmb-lng-ius-first-line",
        subject="obstetrics-gynaecology",
        taxonomy=OB_HMB,
        stem=(
            "A 36-year-old has heavy regular menstrual bleeding that impairs quality of life. Pregnancy is "
            "excluded; examination and ultrasound show no pathology and no cavity-distorting fibroid. She "
            "does not currently desire pregnancy. Which treatment is generally offered first?"
        ),
        correct_answer="Levonorgestrel-releasing intrauterine system",
        correct_rationale=(
            "An LNG-IUS is a recommended first treatment for heavy menstrual bleeding without identified pathology or major cavity distortion."
        ),
        distractors=(
            (
                "Immediate hysterectomy without discussing medical options",
                "Major surgery is not first-line when effective less invasive treatment is suitable.",
            ),
            (
                "Long-term broad-spectrum antibiotics",
                "There is no evidence of infection, and antibiotics do not treat this bleeding pattern.",
            ),
            (
                "Endometrial ablation before confirming that future fertility is undesired",
                "Ablation is not first-line and requires careful counselling about fertility and alternatives.",
            ),
        ),
        explanation=(
            "For heavy menstrual bleeding without significant structural disease, an LNG-IUS provides "
            "effective local progestogenic treatment and is generally first-line when acceptable. The patient "
            "should be counselled that improvement may take several cycles."
        ),
        evidence_key="ob-heavy-menstrual-bleeding",
        difficulty="0.34",
        seconds=60,
    ),
    _item(
        position=164,
        slug="mock-v1-164-hmb-tranexamic-alternative",
        subject="obstetrics-gynaecology",
        taxonomy=OB_HMB,
        stem=(
            "A patient with heavy menstrual bleeding and no structural pathology declines an intrauterine "
            "system and wants a non-hormonal medicine taken only during menses. She has no thrombotic "
            "contraindication. Which option best matches her preference?"
        ),
        correct_answer="Tranexamic acid during the bleeding days",
        correct_rationale=(
            "Tranexamic acid is a non-hormonal antifibrinolytic used during menstruation to reduce blood loss."
        ),
        distractors=(
            (
                "Daily testosterone injections",
                "Androgen therapy is not a recommended routine treatment and has substantial adverse effects.",
            ),
            (
                "Continuous prophylactic antibiotics",
                "Antibiotics do not reduce noninfectious heavy menstrual bleeding.",
            ),
            (
                "Warfarin during each menstrual period",
                "Anticoagulation would tend to worsen bleeding rather than treat it.",
            ),
        ),
        explanation=(
            "If an LNG-IUS is declined or unsuitable, non-hormonal options include tranexamic acid and an "
            "NSAID when clinically appropriate. Tranexamic acid is taken during menstruation and choice "
            "requires review of thrombotic history and other contraindications."
        ),
        evidence_key="ob-heavy-menstrual-bleeding",
        difficulty="0.30",
        seconds=50,
    ),
    _item(
        position=165,
        slug="mock-v1-165-endometriosis-normal-ultrasound",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ENDOMETRIOSIS,
        stem=(
            "A 27-year-old has cyclical deep pelvic pain, dyspareunia and dyschezia. Pelvic examination and "
            "transvaginal ultrasound are normal, but symptoms persist despite simple analgesia. What is the "
            "best interpretation?"
        ),
        correct_answer="Normal examination and ultrasound do not exclude endometriosis; continue assessment and management",
        correct_rationale=(
            "Superficial endometriosis may not be visible on routine imaging, so a compatible symptom pattern remains clinically important."
        ),
        distractors=(
            (
                "Endometriosis is definitively excluded by a normal ultrasound",
                "Ultrasound can miss superficial disease and some lesions outside routinely visualized sites.",
            ),
            (
                "The symptoms must be fabricated because imaging is normal",
                "Normal imaging does not invalidate a characteristic pain syndrome and such dismissal causes diagnostic delay.",
            ),
            (
                "Start antibiotics indefinitely for presumed pelvic infection",
                "Chronic cyclical symptoms without infection evidence do not justify indefinite antibiotics.",
            ),
        ),
        explanation=(
            "Endometriosis remains a clinical possibility despite a normal examination or ultrasound. "
            "Persistent or function-limiting symptoms justify treatment and gynecologic evaluation; imaging "
            "is valuable for endometrioma and deep disease but is not a universal rule-out test."
        ),
        evidence_key="ob-endometriosis",
        difficulty="0.42",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=166,
        slug="mock-v1-166-endometriosis-initial-hormonal-treatment",
        subject="obstetrics-gynaecology",
        taxonomy=OB_ENDOMETRIOSIS,
        stem=(
            "A patient with suspected endometriosis has cyclical pain that persists despite an adequate "
            "trial of an NSAID. Pregnancy is not currently desired, and there are no contraindications to "
            "combined hormonal contraception. Which next treatment is reasonable while evaluation continues?"
        ),
        correct_answer="Offer a combined hormonal contraceptive or a progestogen",
        correct_rationale=(
            "Hormonal suppression can reduce endometriosis-associated pain and may be offered for suspected as well as confirmed disease."
        ),
        distractors=(
            (
                "Withhold all treatment until surgical histology is available",
                "Initial analgesic or hormonal treatment can begin on clinical suspicion and need not await surgery.",
            ),
            (
                "Give ovulation induction despite no current fertility goal",
                "Ovulation induction does not treat endometriosis pain and conflicts with the stated pregnancy preference.",
            ),
            (
                "Use long-term opioid monotherapy as first-line disease treatment",
                "Opioids do not suppress endometriosis and carry major long-term harms.",
            ),
        ),
        explanation=(
            "When pregnancy is not desired, combined hormonal contraception or a progestogen can be "
            "offered to reduce endometriosis-associated pain without requiring prior laparoscopy. Treatment "
            "choice is individualized while red flags, fertility goals and need for specialist assessment are reviewed."
        ),
        evidence_key="ob-endometriosis",
        difficulty="0.39",
        seconds=65,
    ),
    _item(
        position=167,
        slug="mock-v1-167-hip-fracture-early-surgery",
        subject="orthopedics",
        taxonomy=ORTHO_HIP_FRACTURE,
        stem=(
            "An 82-year-old with a displaced intracapsular hip fracture is admitted on Monday morning. "
            "She is haemodynamically stable, pain is controlled, and no correctable medical problem makes "
            "anaesthesia unsafe. When should surgery be targeted?"
        ),
        correct_answer="On the day of admission or the following day",
        correct_rationale=(
            "Early hip-fracture surgery is recommended once immediately correctable medical issues have been addressed."
        ),
        distractors=(
            (
                "After six weeks of bed rest to allow biological healing",
                "Prolonged immobilization increases pressure injury, thromboembolism, pneumonia and deconditioning.",
            ),
            (
                "Only after every chronic laboratory abnormality is normalized",
                "Optimization should focus on conditions that materially make surgery unsafe, not create avoidable delay for chronic minor abnormalities.",
            ),
            (
                "At an elective appointment three months later",
                "A displaced hip fracture in an older adult requires urgent inpatient management, not delayed elective review.",
            ),
        ),
        explanation=(
            "Hip-fracture surgery should occur on the day of admission or the next day. The team rapidly "
            "corrects reversible problems such as significant volume depletion, electrolyte disturbance or "
            "uncontrolled heart failure while avoiding unnecessary tests or consultations that delay surgery."
        ),
        evidence_key="ortho-hip-fracture",
        difficulty="0.34",
        seconds=60,
    ),
    _item(
        position=168,
        slug="mock-v1-168-hip-fracture-nerve-block",
        subject="orthopedics",
        taxonomy=ORTHO_HIP_FRACTURE,
        stem=(
            "An older adult with a hip fracture has severe movement pain despite scheduled paracetamol, "
            "and additional systemic opioid is causing drowsiness. Which analgesic strategy is appropriate "
            "while arranging timely surgery?"
        ),
        correct_answer="Offer an appropriately performed nerve block without using it to delay surgery",
        correct_rationale=(
            "A nerve block can improve analgesia and reduce opioid need, but it is an adjunct rather than a substitute for early surgery."
        ),
        distractors=(
            (
                "Withhold all analgesia so serial examination remains possible",
                "Hip-fracture pain should be assessed and treated; analgesia does not justify avoidable suffering.",
            ),
            (
                "Use a nerve block as definitive treatment and cancel fracture surgery",
                "A block treats pain temporarily but does not stabilize or repair the fracture.",
            ),
            (
                "Prescribe a nonsteroidal anti-inflammatory drug routinely to every frail patient",
                "Routine NSAID use is not recommended in this population because of renal, gastrointestinal and cardiovascular risk.",
            ),
        ),
        explanation=(
            "Multimodal hip-fracture analgesia starts promptly and is reassessed regularly. When paracetamol "
            "and carefully titrated opioids are insufficient or poorly tolerated, a trained clinician can "
            "perform a nerve block, while the pathway to early surgery continues."
        ),
        evidence_key="ortho-hip-fracture",
        difficulty="0.42",
        seconds=65,
    ),
    _item(
        position=169,
        slug="mock-v1-169-open-fracture-antibiotics",
        subject="orthopedics",
        taxonomy=ORTHO_OPEN_FRACTURE,
        stem=(
            "A farm worker arrives 40 minutes after a tibial fracture that communicates with a soil-"
            "contaminated wound. Neurovascular status has been documented and the limb is being aligned and "
            "splinted. Which medication step is time-critical now?"
        ),
        correct_answer="Administer intravenous prophylactic antibiotics immediately according to the open-fracture protocol",
        correct_rationale=(
            "Early intravenous antibiotics reduce infection risk and should be given as soon as an open fracture is recognized."
        ),
        distractors=(
            (
                "Wait for final culture results before giving any antibiotic",
                "Prophylaxis is time-sensitive and should not wait for cultures from a contaminated traumatic wound.",
            ),
            (
                "Use topical antibiotic cream as the only antimicrobial treatment",
                "Topical cream does not provide adequate systemic prophylaxis for a contaminated open long-bone fracture.",
            ),
            (
                "Delay antibiotics until after definitive fixation the next day",
                "Deferring therapy forfeits the benefit of early prophylaxis during the period of contamination.",
            ),
        ),
        explanation=(
            "An open fracture is an orthopaedic emergency. Intravenous prophylactic antibiotics are given "
            "immediately, with regimen selected for injury and contamination under the local protocol, while "
            "tetanus status, limb alignment, sterile coverage and urgent specialist care are addressed."
        ),
        evidence_key="ortho-open-fracture",
        difficulty="0.28",
        seconds=50,
    ),
    _item(
        position=170,
        slug="mock-v1-170-open-fracture-wound-cover",
        subject="orthopedics",
        taxonomy=ORTHO_OPEN_FRACTURE,
        stem=(
            "In the emergency department, an open tibial fracture has been photographed once for the "
            "record, gross contamination is noted, and antibiotics have started. Before formal debridement "
            "in theatre, how should the wound be handled?"
        ),
        correct_answer="Cover it with saline-soaked sterile gauze and an occlusive film, then avoid repeated exposure",
        correct_rationale=(
            "Sterile saline-moistened occlusive coverage protects the wound until planned surgical debridement and limits repeated manipulation."
        ),
        distractors=(
            (
                "Probe the wound repeatedly to determine whether bone can be felt",
                "Repeated probing adds contamination and tissue injury without improving definitive assessment.",
            ),
            (
                "Perform high-pressure irrigation in the emergency cubicle before orthopaedic review",
                "Definitive wound excision and irrigation belong in the planned surgical environment rather than indiscriminate ED washout.",
            ),
            (
                "Leave the wound uncovered so drainage remains visible",
                "Open exposure permits further contamination and desiccation.",
            ),
        ),
        explanation=(
            "After one necessary inspection and documentation, the wound is covered with saline-soaked "
            "sterile gauze under an occlusive layer and the limb is aligned and splinted. Repeated opening, "
            "probing or unplanned irrigation should not delay formal debridement by the specialist team."
        ),
        evidence_key="ortho-open-fracture",
        difficulty="0.50",
        seconds=70,
    ),
    _item(
        position=171,
        slug="mock-v1-171-compartment-syndrome-recognition",
        subject="orthopedics",
        taxonomy=ORTHO_COMPARTMENT,
        stem=(
            "Six hours after a tibial fracture is splinted, a patient has escalating leg pain despite "
            "opioids. The compartments feel tense and passive extension of the toes causes marked pain; "
            "pedal pulses remain palpable. What is the most concerning diagnosis?"
        ),
        correct_answer="Acute compartment syndrome",
        correct_rationale=(
            "Disproportionate escalating pain, tense compartments and pain on passive stretch are early warning features even when pulses remain present."
        ),
        distractors=(
            (
                "Uncomplicated fracture pain because the pulse is present",
                "Palpable pulses do not exclude dangerous intracompartmental pressure.",
            ),
            (
                "Chronic exertional compartment syndrome",
                "The acute post-traumatic setting and progressive rest pain do not fit a chronic exercise-related syndrome.",
            ),
            (
                "Isolated superficial skin infection",
                "The temporal relationship to fracture plus stretch pain and tense deep compartments points to pressure-related ischaemia.",
            ),
        ),
        explanation=(
            "Acute compartment syndrome is primarily a clinical emergency. Pain out of proportion and pain "
            "with passive muscle stretch often precede weakness, sensory loss and pulselessness; waiting for "
            "late vascular signs can cost the limb."
        ),
        evidence_key="ortho-compartment-syndrome",
        difficulty="0.36",
        seconds=55,
    ),
    _item(
        position=172,
        slug="mock-v1-172-compartment-syndrome-fasciotomy",
        subject="orthopedics",
        taxonomy=ORTHO_COMPARTMENT,
        stem=(
            "A patient with a forearm crush injury has a convincing clinical diagnosis of acute compartment "
            "syndrome and progressive median-nerve sensory change. Constrictive dressings have been removed "
            "and the limb is kept at heart level. What definitive treatment is required?"
        ),
        correct_answer="Urgent complete surgical fasciotomy of all affected compartments",
        correct_rationale=(
            "Established acute compartment syndrome requires immediate decompression to restore tissue perfusion and prevent irreversible necrosis."
        ),
        distractors=(
            (
                "Elevate the limb far above the heart and observe overnight",
                "Excessive elevation can reduce arterial inflow and observation delays decompression.",
            ),
            (
                "Inject corticosteroid into the tight compartment",
                "Injection adds volume and does not relieve the mechanical pressure emergency.",
            ),
            (
                "Wait for pulselessness before consulting surgery",
                "Pulselessness is a late sign; fasciotomy should occur before irreversible ischaemia.",
            ),
        ),
        explanation=(
            "Once acute compartment syndrome is clinically established, the definitive treatment is urgent "
            "fasciotomy. Removing external constriction and correcting hypotension are immediate adjuncts but "
            "must not create a watch-and-wait period in a progressing syndrome."
        ),
        evidence_key="ortho-compartment-syndrome",
        difficulty="0.34",
        seconds=55,
    ),
    _item(
        position=173,
        slug="mock-v1-173-airway-preoxygenation",
        subject="anaesthesiology",
        taxonomy=ANAES_AIRWAY,
        stem=(
            "A patient requires emergency general anaesthesia and has reduced oxygen reserve because of "
            "obesity and lung disease. Before administering an induction drug and neuromuscular blocker, "
            "which action most directly increases the safe apnoea interval?"
        ),
        correct_answer="Deliver effective preoxygenation with a well-sealed mask and high inspired oxygen",
        correct_rationale=(
            "Preoxygenation replaces alveolar nitrogen with oxygen and increases the oxygen reservoir available during apnoea."
        ),
        distractors=(
            (
                "Remove all airway equipment from the room to reduce distraction",
                "Airway and rescue equipment must be checked and immediately available before induction.",
            ),
            (
                "Give a sedative and wait for spontaneous desaturation",
                "Inducing hypoventilation without preoxygenation shortens, rather than lengthens, safe apnoea time.",
            ),
            (
                "Use room air because high inspired oxygen has no role before intubation",
                "Room air leaves a smaller alveolar oxygen store and accelerates desaturation during apnoea.",
            ),
        ),
        explanation=(
            "Effective preoxygenation is a core preparation step whenever apnoea is anticipated. A good "
            "mask seal, appropriate flow and sufficient breathing time increase functional-residual-capacity "
            "oxygen content while the team prepares primary and rescue airway plans."
        ),
        evidence_key="anaes-airway-oxygenation",
        difficulty="0.27",
        seconds=50,
    ),
    _item(
        position=174,
        slug="mock-v1-174-failed-intubation-prioritize-oxygenation",
        subject="anaesthesiology",
        taxonomy=ANAES_AIRWAY,
        stem=(
            "After induction, two careful laryngoscopy attempts fail. Mask ventilation is possible and "
            "oxygen saturation improves with two-person technique. What principle should guide the next step?"
        ),
        correct_answer="Stop repeated attempts, call for help and maintain oxygenation with mask or a supraglottic airway",
        correct_rationale=(
            "After failed intubation, oxygenation takes priority; repeated traumatic attempts should give way to a declared rescue plan."
        ),
        distractors=(
            (
                "Continue identical laryngoscopy attempts until the tube passes",
                "Repeated attempts cause oedema, bleeding and progressive loss of a currently ventilatable airway.",
            ),
            (
                "Remove the mask and wait for saturation to fall before acting",
                "Withholding effective ventilation creates a preventable hypoxic emergency.",
            ),
            (
                "Proceed with surgery while providing no ventilation",
                "Surgery cannot proceed safely without an adequate oxygenation and airway plan.",
            ),
        ),
        explanation=(
            "Failed intubation should be declared early. If mask ventilation is effective, the team "
            "reoxygenates, calls for skilled help, limits further attempts and uses an appropriate rescue "
            "airway while deciding whether to wake the patient or proceed under a defined safe plan."
        ),
        evidence_key="anaes-airway-oxygenation",
        difficulty="0.46",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=175,
        slug="mock-v1-175-spinal-hypotension-immediate-support",
        subject="anaesthesiology",
        taxonomy=ANAES_HIGH_SPINAL,
        stem=(
            "Soon after spinal anaesthesia for caesarean birth, the patient becomes nauseated and pale. "
            "Blood pressure is 68/38 mmHg and heart rate 48/min, but she is still speaking normally. What "
            "is the best immediate response?"
        ),
        correct_answer="Call for help, give oxygen, relieve aortocaval compression, use a vasopressor and optimize intravenous fluid",
        correct_rationale=(
            "Spinal sympathectomy can cause abrupt hypotension and bradycardia requiring simultaneous positioning, vasopressor and circulatory support."
        ),
        distractors=(
            (
                "Wait for spontaneous recovery without monitoring",
                "Profound hypotension threatens maternal consciousness and uteroplacental perfusion and needs immediate treatment.",
            ),
            (
                "Place the patient upright and remove all intravenous access",
                "Upright positioning may worsen venous return, and vascular access is essential for treatment.",
            ),
            (
                "Administer an additional full spinal dose",
                "More intrathecal local anaesthetic can worsen block height and cardiovascular collapse.",
            ),
        ),
        explanation=(
            "Neuraxial sympathetic blockade reduces vascular tone and venous return. In an obstetric patient, "
            "left uterine displacement, oxygen, rapid vasopressor treatment, appropriate fluid support and "
            "treatment of significant bradycardia are instituted while block height and airway are reassessed."
        ),
        evidence_key="anaes-high-neuraxial-block",
        difficulty="0.50",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=176,
        slug="mock-v1-176-high-spinal-airway-management",
        subject="anaesthesiology",
        taxonomy=ANAES_HIGH_SPINAL,
        stem=(
            "Minutes after a spinal injection, numbness rises to the hands, the patient's voice becomes "
            "weak, tidal volume falls and consciousness begins to deteriorate despite initial blood-pressure "
            "support. What is the priority management?"
        ),
        correct_answer="Support ventilation with 100% oxygen, secure the airway as needed and continue aggressive circulatory support",
        correct_rationale=(
            "A high or total spinal can paralyze respiratory muscles and impair consciousness; ventilation and circulation must be supported until recovery."
        ),
        distractors=(
            (
                "Ask the patient to walk to redistribute the block",
                "Ambulation is unsafe with motor block, hypotension and evolving respiratory failure.",
            ),
            (
                "Give another intrathecal injection to push the block downward",
                "Additional intrathecal drug would intensify the high block.",
            ),
            (
                "Observe without airway equipment because spinal anaesthesia cannot affect breathing",
                "A sufficiently high block can impair intercostal function, phrenic function and consciousness.",
            ),
        ),
        explanation=(
            "Upper-limb symptoms, weak phonation, respiratory impairment and reduced consciousness indicate "
            "a high or total neuraxial block. Immediate assisted ventilation and airway control, vasopressor "
            "and fluid support, bradycardia treatment and continuous monitoring are life-saving bridges until the block recedes."
        ),
        evidence_key="anaes-high-neuraxial-block",
        difficulty="0.52",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=177,
        slug="mock-v1-177-medical-exposure-no-dose-limit",
        subject="radiodiagnosis",
        taxonomy=RAD_RADIATION,
        stem=(
            "A clinician asks why the public annual dose limit is not simply applied to a patient's "
            "medically indicated CT examination. Which explanation best reflects radiation-protection principles?"
        ),
        correct_answer="Patient medical exposure is justified by clinical benefit and optimized; a fixed dose limit could deny needed imaging",
        correct_rationale=(
            "For patients, justification and optimization replace occupational or public-style dose limits because the exposure is intended to benefit the patient."
        ),
        distractors=(
            (
                "Patient radiation dose is irrelevant and never needs recording or optimization",
                "Medical benefit does not remove the duty to optimize technique and monitor exposure.",
            ),
            (
                "Every CT examination must deliver exactly the same dose to every patient",
                "Protocols should be tailored to patient size and the diagnostic task.",
            ),
            (
                "A medically indicated scan is exempt from justification",
                "Each exposure still requires a net clinical-benefit justification.",
            ),
        ),
        explanation=(
            "Radiation protection for medical exposure rests on justification—perform the examination only "
            "when expected benefit outweighs harm—and optimization—use the exposure needed for the diagnostic "
            "task. Applying a public dose limit to patients could block a beneficial examination."
        ),
        evidence_key="rad-radiation-optimization",
        difficulty="0.49",
        seconds=70,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _item(
        position=178,
        slug="mock-v1-178-ct-protocol-optimization",
        subject="radiodiagnosis",
        taxonomy=RAD_RADIATION,
        stem=(
            "A department is designing a low-dose CT protocol. One protocol has the smallest numerical "
            "dose but produces images too noisy to answer the clinical question; another uses a modestly "
            "higher dose and provides reliable diagnosis. Which protocol follows optimization?"
        ),
        correct_answer="Use the lowest exposure that still provides image quality adequate for the clinical task",
        correct_rationale=(
            "Optimization balances radiation detriment with diagnostic performance rather than minimizing dose regardless of usefulness."
        ),
        distractors=(
            (
                "Always choose the lowest numerical dose even when the scan is nondiagnostic",
                "A nondiagnostic study can cause missed disease and repeat exposure, so it is not optimized.",
            ),
            (
                "Use the maximum scanner output for every patient to guarantee attractive images",
                "Image quality beyond the clinical requirement adds avoidable radiation burden.",
            ),
            (
                "Ignore patient size and indication when selecting exposure parameters",
                "Optimization requires tailoring the protocol to both patient and diagnostic objective.",
            ),
        ),
        explanation=(
            "Optimization does not mean the absolute minimum possible dose; it means exposure commensurate "
            "with the diagnostic task. Technique, scan range, phases and reconstruction are tailored so the "
            "image is diagnostically sufficient without unnecessary exposure."
        ),
        evidence_key="rad-radiation-optimization",
        difficulty="0.40",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        position=179,
        slug="mock-v1-179-acute-stroke-noncontrast-ct",
        subject="radiodiagnosis",
        taxonomy=RAD_STROKE,
        stem=(
            "A 68-year-old develops aphasia and right hemiparesis 70 minutes ago. Blood glucose is normal, "
            "and the acute stroke pathway is activated. Which rapid initial brain study is used to exclude "
            "intracranial haemorrhage before reperfusion decisions?"
        ),
        correct_answer="Noncontrast CT of the head",
        correct_rationale=(
            "Noncontrast head CT is rapid and reliably identifies acute intracranial haemorrhage that changes reperfusion treatment."
        ),
        distractors=(
            (
                "Plain skull radiograph",
                "A skull radiograph cannot exclude intracranial haemorrhage or characterize acute stroke.",
            ),
            (
                "Carotid Doppler alone without brain imaging",
                "Doppler may assess extracranial carotids but cannot exclude an intracranial bleed.",
            ),
            (
                "Delay imaging until neurologic deficits persist for 24 hours",
                "Acute reperfusion benefit is time-sensitive, so imaging must be immediate.",
            ),
        ),
        explanation=(
            "The first imaging question in a hyperacute focal deficit is usually whether haemorrhage is "
            "present. Noncontrast CT answers this rapidly and may show early ischaemic change, allowing the "
            "stroke team to proceed to thrombolysis and vascular-imaging decisions without avoidable delay."
        ),
        evidence_key="rad-acute-stroke-imaging",
        difficulty="0.29",
        seconds=50,
    ),
    _item(
        position=180,
        slug="mock-v1-180-acute-stroke-ct-angiography",
        subject="radiodiagnosis",
        taxonomy=RAD_STROKE,
        stem=(
            "Noncontrast CT in a patient with a severe acute left hemispheric stroke shows no haemorrhage "
            "and only minimal early ischaemic change. The team is assessing eligibility for mechanical "
            "thrombectomy. Which additional imaging most directly identifies a treatable large-vessel occlusion?"
        ),
        correct_answer="CT angiography of the head and neck",
        correct_rationale=(
            "CTA rapidly maps intracranial and cervical vessels and demonstrates the site of a large-vessel occlusion relevant to thrombectomy."
        ),
        distractors=(
            (
                "CT perfusion without vascular imaging",
                "Perfusion imaging estimates core and penumbral tissue but does not map the occluded artery as directly as angiography.",
            ),
            (
                "Diffusion-weighted MRI of the brain without angiography",
                "Diffusion-weighted MRI is sensitive to infarcted tissue but does not directly provide the head-and-neck arterial map needed here.",
            ),
            (
                "Carotid duplex ultrasonography alone",
                "Duplex assesses the extracranial carotids but cannot define an intracranial large-vessel occlusion for thrombectomy planning.",
            ),
        ),
        explanation=(
            "When endovascular therapy is being considered, rapid noninvasive vascular imaging is needed. "
            "CTA of the head and neck identifies the occlusion and relevant arterial anatomy; perfusion "
            "imaging may add selection information in specified time windows but does not replace vessel imaging."
        ),
        evidence_key="rad-acute-stroke-imaging",
        difficulty="0.34",
        seconds=55,
    ),
)


# Each authored item has one independently measurable primary target.  Keeping the mapping
# explicit makes concept changes reviewable without duplicating the domain/topic definitions in
# the item bodies.  The coverage checks below prevent a silently omitted or stale mapping.
_QUESTION_TARGETS: dict[str, tuple[str, str, str]] = {
    "mock-v1-117-trauma-direct-pressure": (
        "gs-trauma-haem-direct-pressure",
        "Direct pressure for accessible external bleeding",
        "Select firm continuous direct pressure as the first local intervention for an accessible bleeding wound.",
    ),
    "mock-v1-118-trauma-tourniquet-escalation": (
        "gs-trauma-haem-tourniquet-escalation",
        "Tourniquet escalation for uncontrolled limb bleeding",
        "Escalate to a correctly positioned and time-documented tourniquet when pressure and packing fail to control life-threatening limb bleeding.",
    ),
    "mock-v1-119-checklist-time-out": (
        "gs-periop-safety-time-out-phase",
        "WHO Time Out before skin incision",
        "Identify the pre-incision team pause as the WHO Surgical Safety Checklist Time Out phase.",
    ),
    "mock-v1-120-checklist-site-discrepancy": (
        "gs-periop-safety-site-discrepancy",
        "Stopping Sign In for an unresolved site discrepancy",
        "Stop progression to anaesthesia until conflicting patient, procedure, consent, list, and site-mark information is reconciled.",
    ),
    "mock-v1-121-ssi-prophylaxis-timing": (
        "gs-periop-ssi-preincision-dose",
        "Pre-incision antibiotic prophylaxis timing",
        "Give indicated intravenous surgical prophylaxis at induction so effective tissue concentrations are present at incision.",
    ),
    "mock-v1-122-ssi-prophylaxis-redose": (
        "gs-periop-ssi-intraoperative-redose",
        "Intraoperative prophylactic antibiotic redosing",
        "Recognize prolonged operating time or major blood loss as reasons to repeat prophylaxis according to the drug dosing interval.",
    ),
    "mock-v1-123-gallstones-definitive-treatment": (
        "gs-hpb-gall-symptomatic-elective-chole",
        "Elective cholecystectomy for symptomatic gallstones",
        "Offer elective laparoscopic cholecystectomy as definitive treatment for recurrent uncomplicated symptomatic gallbladder stones.",
    ),
    "mock-v1-124-acute-cholecystitis-early-surgery": (
        "gs-hpb-gall-acute-early-chole",
        "Early cholecystectomy for acute cholecystitis",
        "Plan laparoscopic cholecystectomy within one week of diagnosis for a fit patient with stabilized acute calculous cholecystitis.",
    ),
    "mock-v1-125-pancreatitis-no-prophylactic-antibiotics": (
        "gs-hpb-panc-avoid-prophylactic-antibiotics",
        "Avoiding prophylactic antibiotics in acute pancreatitis",
        "Withhold antimicrobials when acute pancreatitis has no evidence of infected necrosis or another established infection.",
    ),
    "mock-v1-126-pancreatitis-enteral-nutrition": (
        "gs-hpb-panc-early-enteral-nutrition",
        "Early enteral nutrition in acute pancreatitis",
        "Use enteral tube feeding within 72 hours when oral intake is inadequate and the gastrointestinal tract remains functional.",
    ),
    "mock-v1-127-restrictive-transfusion-threshold": (
        "gs-periop-blood-restrictive-threshold",
        "Restrictive red-cell transfusion threshold",
        "Apply an approximately 70 g/L haemoglobin threshold to stable adults without major bleeding, acute coronary syndrome, or a chronic transfusion programme.",
    ),
    "mock-v1-128-single-unit-transfusion": (
        "gs-periop-blood-single-unit-reassessment",
        "Single-unit red-cell transfusion with reassessment",
        "Prescribe one red-cell unit at a time for a stable non-bleeding adult and reassess clinically and with haemoglobin before further transfusion.",
    ),
    "mock-v1-129-thyroid-haematoma-decompression": (
        "gs-endo-thy-haem-emergency-decompression",
        "Emergency decompression of thyroid-bed haematoma",
        "Immediately open the thyroid wound and evacuate a rapidly expanding haematoma when airway compromise is developing.",
    ),
    "mock-v1-130-thyroid-haematoma-early-recognition": (
        "gs-endo-thy-haem-early-recognition",
        "Early recognition of compressive thyroid-bed haematoma",
        "Treat new neck tightness, swelling, voice change, agitation, or respiratory signs after thyroid surgery as an evolving haematoma even before desaturation.",
    ),
    "mock-v1-131-breast-triple-assessment-components": (
        "gs-breast-lump-triple-components",
        "Components of breast triple assessment",
        "Identify clinical examination, appropriate imaging, and representative needle pathology as the three components of breast-lump assessment.",
    ),
    "mock-v1-132-breast-discordant-triple-assessment": (
        "gs-breast-lump-triple-discordance",
        "Management of discordant breast triple assessment",
        "Escalate suspicious clinical and imaging findings with nonrepresentative benign pathology for multidisciplinary review and repeat representative sampling.",
    ),
    "mock-v1-133-colorectal-obstruction-ct": (
        "gs-colorectal-cancer-obstruction-ct",
        "CT assessment of malignant large-bowel obstruction",
        "Use contrast-enhanced CT of the abdomen and pelvis to define the level, cause, and complications of suspected malignant large-bowel obstruction.",
    ),
    "mock-v1-134-colorectal-obstruction-peritonitis": (
        "gs-colorectal-cancer-perforation-source-control",
        "Emergency source control for perforated colorectal obstruction",
        "Prioritize resuscitation, broad-spectrum antibiotics, and emergency operative source control when an obstructing colorectal tumour perforates with peritonitis.",
    ),
    "mock-v1-135-diverticular-abscess-ct": (
        "gs-colorectal-div-abscess-diagnostic-ct",
        "CT diagnosis of diverticular abscess",
        "Prioritize contrast-enhanced abdominal and pelvic CT when clinical findings suggest abscess complicating acute diverticulitis.",
    ),
    "mock-v1-136-diverticular-abscess-drainage": (
        "gs-colorectal-div-abscess-percutaneous-drainage",
        "Percutaneous drainage of a diverticular abscess",
        "Combine intravenous antibiotics with image-guided drainage for a stable patient with a safely accessible sizeable diverticular abscess.",
    ),
    "mock-v1-137-glaucoma-comprehensive-assessment": (
        "oph-glaucoma-case-comprehensive-tests",
        "Comprehensive glaucoma case-finding tests",
        "Combine applanation tonometry, central corneal thickness, gonioscopy, optic-nerve assessment, and standard visual fields when evaluating possible chronic glaucoma.",
    ),
    "mock-v1-138-glaucoma-air-puff-reading": (
        "oph-glaucoma-case-repeat-air-puff",
        "Confirmation after an isolated air-puff pressure reading",
        "Avoid diagnosing glaucoma from one noncontact pressure reading and arrange repeat applanation pressure plus complete case-finding assessment.",
    ),
    "mock-v1-139-proliferative-retinopathy-treatment": (
        "oph-retina-dm-pdr-panretinal-laser",
        "Panretinal laser for proliferative diabetic retinopathy",
        "Recognize retinal neovascularization as proliferative diabetic retinopathy requiring prompt panretinal photocoagulation when appropriate.",
    ),
    "mock-v1-140-diabetic-macular-oedema": (
        "oph-retina-dm-centre-oedema-anti-vegf",
        "Anti-VEGF treatment for centre-involving diabetic macular oedema",
        "Select intravitreal anti-VEGF therapy for vision-impairing centre-involving diabetic macular oedema meeting treatment criteria.",
    ),
    "mock-v1-141-trachoma-trichiasis-surgery": (
        "oph-cornea-trach-trichiasis-surgery",
        "SAFE surgery for trachomatous trichiasis",
        "Match cornea-rubbing trachomatous trichiasis to the surgery component of the SAFE strategy.",
    ),
    "mock-v1-142-trachoma-active-infection-safe": (
        "oph-cornea-trach-active-antibiotics",
        "SAFE antibiotics for active trachoma",
        "Match active follicular trachoma and ocular Chlamydia transmission to the antibiotic component of the SAFE strategy.",
    ),
    "mock-v1-143-sudden-hearing-loss-urgent-referral": (
        "ent-audio-sudden-unexplained-emergency",
        "Sudden unexplained hearing loss as an otologic emergency",
        "Recognize rapid unilateral hearing loss without an external- or middle-ear cause as requiring specialist assessment within 24 hours.",
    ),
    "mock-v1-144-sudden-hearing-loss-normal-otoscopy": (
        "ent-audio-sudden-thirty-day-window",
        "Immediate referral within the sudden-loss 30-day window",
        "Apply immediate referral when sudden hearing loss developed over three days or less and occurred within the previous 30 days, despite delayed presentation.",
    ),
    "mock-v1-145-tuning-fork-conductive-right": (
        "ent-audio-bedside-right-conductive-pattern",
        "Right conductive Rinne-Weber pattern",
        "Localize right conductive hearing loss from a negative right Rinne test with Weber lateralization to the right.",
    ),
    "mock-v1-146-tuning-fork-sensorineural-right": (
        "ent-audio-bedside-right-sensorineural-pattern",
        "Right sensorineural Rinne-Weber pattern",
        "Localize right sensorineural hearing loss from bilateral positive Rinne tests with Weber lateralization to the left.",
    ),
    "mock-v1-147-epistaxis-first-aid": (
        "ent-rhino-epi-forward-soft-compression",
        "Forward posture and soft-nose compression for epistaxis",
        "Instruct a stable patient with uncomplicated anterior epistaxis to lean forward and compress the soft nasal alae continuously for 10 to 15 minutes.",
    ),
    "mock-v1-148-epistaxis-correct-technique": (
        "ent-rhino-epi-correct-failed-compression",
        "Correction of ineffective epistaxis compression",
        "Correct backward posture, bony-bridge pinching, and repeated pressure release when initial epistaxis first aid fails.",
    ),
    "mock-v1-149-severe-preeclampsia-magnesium": (
        "ob-maternal-htn-magnesium-prophylaxis",
        "Magnesium sulfate prophylaxis in severe pre-eclampsia",
        "Use magnesium sulfate to prevent eclamptic seizures when severe pre-eclampsia has neurologic or other high-risk features.",
    ),
    "mock-v1-150-eclampsia-first-line-anticonvulsant": (
        "ob-maternal-htn-magnesium-eclampsia-treatment",
        "Magnesium sulfate treatment of eclampsia",
        "Select a magnesium sulfate loading and maintenance regimen as first-line anticonvulsant therapy for eclampsia.",
    ),
    "mock-v1-151-pph-atony-first-response": (
        "ob-emergency-pph-atony-first-response-bundle",
        "Concurrent first-response bundle for atonic PPH",
        "Initiate help, resuscitation, uterine massage, uterotonic treatment, and cause assessment concurrently for atonic postpartum haemorrhage.",
    ),
    "mock-v1-152-pph-early-tranexamic-acid": (
        "ob-emergency-pph-early-tranexamic-acid",
        "Tranexamic acid within three hours for PPH",
        "Add intravenous tranexamic acid as soon as possible and within three hours of birth to the postpartum-haemorrhage treatment bundle.",
    ),
    "mock-v1-153-anc-first-contact": (
        "ob-antenatal-contact-first-by-twelve-weeks",
        "First antenatal contact by 12 weeks",
        "Schedule the first routine antenatal contact during the first trimester and no later than 12 weeks under the WHO model.",
    ),
    "mock-v1-154-anc-eight-contact-model": (
        "ob-antenatal-contact-eight-contact-schedule",
        "WHO eight-contact antenatal schedule",
        "Recognize eight planned contacts as the WHO minimum routine antenatal-care model for an uncomplicated pregnancy.",
    ),
    "mock-v1-155-gdm-antenatal-ogtt": (
        "ob-maternal-dm-gdm-repeat-75g-test",
        "Repeat 75-g two-hour gestational-diabetes test",
        "Repeat the Government of India single-step 75-g oral glucose test with a two-hour plasma glucose measurement at 24 to 28 weeks after an earlier negative test.",
    ),
    "mock-v1-156-gdm-postpartum-test": (
        "ob-maternal-dm-gdm-postpartum-ogtt",
        "Six-week postpartum 75-g OGTT after GDM",
        "Arrange a 75-g oral glucose tolerance test six weeks after birth for a woman diagnosed with gestational diabetes.",
    ),
    "mock-v1-157-ectopic-unstable-surgery": (
        "ob-early-ectopic-unstable-operative-management",
        "Operative management of unstable ruptured ectopic pregnancy",
        "Resuscitate and proceed urgently to operative management when ectopic pregnancy presents with shock and haemoperitoneum.",
    ),
    "mock-v1-158-ectopic-expectant-management": (
        "ob-early-ectopic-expectant-eligibility",
        "Eligibility for expectant ectopic-pregnancy management",
        "Offer protocol-based expectant management only to a stable, pain-free, reliable patient with a small nonviable tubal ectopic pregnancy and low hCG.",
    ),
    "mock-v1-159-preterm-corticosteroids": (
        "ob-preterm-fetal-antenatal-corticosteroids",
        "Antenatal corticosteroids for fetal lung maturation",
        "Give antenatal corticosteroids when early preterm birth is likely to accelerate fetal lung maturation.",
    ),
    "mock-v1-160-preterm-magnesium-neuroprotection": (
        "ob-preterm-fetal-magnesium-neuroprotection",
        "Maternal magnesium sulfate for fetal neuroprotection",
        "Offer maternal intravenous magnesium sulfate when very preterm birth is imminent to reduce fetal neurologic injury.",
    ),
    "mock-v1-161-praevia-avoid-digital-exam": (
        "ob-placenta-praevia-withhold-digital-exam",
        "Withholding digital examination before excluding placenta praevia",
        "Avoid digital vaginal examination in painless antepartum bleeding until placenta praevia has been excluded by imaging.",
    ),
    "mock-v1-162-praevia-transvaginal-ultrasound": (
        "ob-placenta-praevia-transvaginal-localization",
        "Transvaginal ultrasound localization of a low placenta",
        "Use appropriately performed transvaginal ultrasound to measure the placental edge relative to the internal cervical os.",
    ),
    "mock-v1-163-hmb-lng-ius-first-line": (
        "gyn-aub-hmb-lng-ius-first-line",
        "LNG-IUS first-line treatment for uncomplicated HMB",
        "Offer a levonorgestrel-releasing intrauterine system first for heavy menstrual bleeding without significant structural pathology when acceptable.",
    ),
    "mock-v1-164-hmb-tranexamic-alternative": (
        "gyn-aub-hmb-tranexamic-nonhormonal",
        "Tranexamic acid as a non-hormonal HMB option",
        "Select tranexamic acid during bleeding days when a patient with heavy menstrual bleeding wants non-hormonal episodic therapy and has no contraindication.",
    ),
    "mock-v1-165-endometriosis-normal-ultrasound": (
        "gyn-endo-diag-normal-imaging-does-not-exclude",
        "Endometriosis despite normal examination and ultrasound",
        "Continue endometriosis assessment and symptom management when a compatible history persists despite normal examination and transvaginal ultrasound.",
    ),
    "mock-v1-166-endometriosis-initial-hormonal-treatment": (
        "gyn-endo-diag-empiric-hormonal-treatment",
        "Empiric hormonal treatment of suspected endometriosis",
        "Offer combined hormonal contraception or a progestogen for suspected endometriosis when pregnancy is not desired and analgesia alone is inadequate.",
    ),
    "mock-v1-167-hip-fracture-early-surgery": (
        "ortho-trauma-hip-surgery-day-zero-one",
        "Hip-fracture surgery on admission day or next day",
        "Target hip-fracture surgery for the day of admission or the following day unless a specific correctable contraindication requires brief optimization.",
    ),
    "mock-v1-168-hip-fracture-nerve-block": (
        "ortho-trauma-hip-nerve-block-analgesia",
        "Nerve-block analgesia without delaying hip surgery",
        "Use an appropriately performed nerve block when systemic analgesia is inadequate or poorly tolerated without allowing it to delay fracture surgery.",
    ),
    "mock-v1-169-open-fracture-antibiotics": (
        "ortho-trauma-open-immediate-iv-antibiotics",
        "Immediate intravenous antibiotics for open fracture",
        "Administer protocol-appropriate intravenous prophylactic antibiotics immediately after identifying an open long-bone fracture.",
    ),
    "mock-v1-170-open-fracture-wound-cover": (
        "ortho-trauma-open-sterile-occlusive-cover",
        "Sterile occlusive coverage of an open-fracture wound",
        "After one documented inspection, cover an open-fracture wound with saline-soaked sterile gauze and an occlusive film and avoid repeated exposure before theatre.",
    ),
    "mock-v1-171-compartment-syndrome-recognition": (
        "ortho-trauma-comp-clinical-recognition",
        "Clinical recognition of acute compartment syndrome",
        "Recognize escalating disproportionate pain, tense compartments, and pain with passive stretch as acute compartment syndrome despite preserved distal pulses.",
    ),
    "mock-v1-172-compartment-syndrome-fasciotomy": (
        "ortho-trauma-comp-urgent-fasciotomy",
        "Urgent complete fasciotomy for acute compartment syndrome",
        "Proceed to urgent complete decompression of every affected compartment once acute compartment syndrome is clinically established.",
    ),
    "mock-v1-173-airway-preoxygenation": (
        "anaes-airway-rescue-effective-preoxygenation",
        "Effective preoxygenation before emergency induction",
        "Use a well-sealed mask and high inspired oxygen before induction to increase oxygen reserve and extend safe apnoea time.",
    ),
    "mock-v1-174-failed-intubation-prioritize-oxygenation": (
        "anaes-airway-rescue-oxygenation-after-failed-intubation",
        "Prioritizing oxygenation after failed intubation",
        "Limit repeated laryngoscopy, call for help, and maintain oxygenation with effective mask or supraglottic ventilation after failed intubation.",
    ),
    "mock-v1-175-spinal-hypotension-immediate-support": (
        "anaes-regional-spinal-hypotension-support",
        "Immediate support for spinal-anaesthesia hypotension",
        "Treat severe hypotension and bradycardia after obstetric spinal anaesthesia with help, oxygen, left uterine displacement, vasopressor, and appropriate fluid.",
    ),
    "mock-v1-176-high-spinal-airway-management": (
        "anaes-regional-spinal-high-airway-circulation",
        "Airway and circulatory rescue in high spinal block",
        "Recognize a rapidly ascending neuraxial block and immediately support ventilation, secure the airway as required, and maintain circulation.",
    ),
    "mock-v1-177-medical-exposure-no-dose-limit": (
        "rad-safety-patient-no-fixed-dose-limit",
        "No fixed dose limit for justified patient exposure",
        "Explain that medically indicated patient exposure is governed by justification and optimization rather than a public fixed dose limit.",
    ),
    "mock-v1-178-ct-protocol-optimization": (
        "rad-safety-patient-diagnostic-quality-optimization",
        "Diagnostic-quality radiation optimization",
        "Choose the lowest exposure that still yields image quality adequate for the specific clinical task rather than an unusably low numerical dose.",
    ),
    "mock-v1-179-acute-stroke-noncontrast-ct": (
        "rad-neuro-stroke-noncontrast-ct",
        "Noncontrast CT before acute-stroke reperfusion",
        "Use immediate noncontrast head CT to exclude intracranial haemorrhage before acute ischaemic-stroke reperfusion decisions.",
    ),
    "mock-v1-180-acute-stroke-ct-angiography": (
        "rad-neuro-stroke-cta-large-vessel-occlusion",
        "CT angiography for large-vessel occlusion",
        "Use CT angiography of the head and neck to identify and localize a treatable large-vessel occlusion for thrombectomy planning.",
    ),
}

if set(_QUESTION_TARGETS) != {question.slug for question in _BASE_QUESTIONS}:
    raise ValueError("Surgery/allied question target map does not exactly cover the base block")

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

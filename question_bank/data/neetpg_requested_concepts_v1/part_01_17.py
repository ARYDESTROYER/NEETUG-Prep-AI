from __future__ import annotations

from typing import cast

from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    QuestionSpec,
    QuestionStyle,
    companion_q,
    evidence,
    q,
)

EVIDENCE = (
    evidence(
        "req-001-lachman-evidence",
        "Evidence-based recommendations for the management of anterior cruciate ligament rupture",
        "British Journal of Sports Medicine / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC6723618/",
        (
            "Diagnosis section: integrated history and examination, with the Lachman test "
            "identified as the most accurate clinical test for an ACL rupture"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-002-kanavel-evidence",
        "In Brief: Kanavel's Signs and Pyogenic Flexor Tenosynovitis",
        "Clinical Orthopaedics and Related Research / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC4686527/",
        (
            "Description and Conclusions: four Kanavel signs, consequences of delayed "
            "treatment, and the warning that absence of one sign does not exclude the diagnosis"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-003-neisseria-carbohydrate-evidence",
        "Laboratory Methods for the Diagnosis of Meningitis",
        "US Centers for Disease Control and Prevention",
        "https://stacks.cdc.gov/view/cdc/11374/cdc_11374_DS1.pdf",
        (
            "Chapter VI, Identification of Neisseria meningitidis: classical carbohydrate "
            "utilization table distinguishing N. meningitidis from N. gonorrhoeae"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-004-diphtheria-carrier-evidence",
        "Manual for the Surveillance of Vaccine-Preventable Diseases: Chapter 1, Diphtheria",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/surv-manual/php/table-of-contents/chapter-1-diphtheria.html",
        (
            "Isolation, follow-up testing, and close-contact management sections: treatment "
            "of asymptomatic carriage and clearance cultures for toxigenic C. diphtheriae"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-005-mucormycosis-evidence",
        (
            "Global guideline for the diagnosis and management of mucormycosis: an "
            "initiative of the ECMM in cooperation with the MSG ERC"
        ),
        "The Lancet Infectious Diseases / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8559573/",
        (
            "Abstract, diagnosis pathway, and treatment recommendations: urgent imaging and "
            "tissue diagnosis, liposomal amphotericin B, surgery, and reversal of risk factors"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-006-posterior-hip-evidence",
        "Hip Dislocations",
        "Merck Manual Professional Edition",
        "https://www.merckmanuals.com/professional/injuries-poisoning/dislocations/hip-dislocations",
        (
            "Posterior hip dislocation presentation, urgent reduction, neurovascular "
            "assessment, and post-reduction computed tomography for native hips"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-007-uterine-shape-evidence",
        "Evidence-based diagnosis and treatment for uterine septum: a guideline",
        "American Society for Reproductive Medicine",
        (
            "https://www.asrm.org/practice-guidance/practice-committee-documents/"
            "evidence-based-diagnosis-and-treatment-for-uterine-septum-a-guideline-2024/"
        ),
        (
            "Recommendation 1 and diagnostic discussion: three-dimensional transvaginal "
            "ultrasound as first-line assessment of internal and external uterine contours"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-008-mcfadyean-evidence",
        "Anthrax in Humans and Animals, Fourth Edition",
        "World Health Organization",
        "https://iris.who.int/bitstream/handle/10665/97503/9789241547536_eng.pdf",
        (
            "Annex 1, microscopy discussion: the M'Fadyean reaction and its presumptive "
            "demonstration of capsular material surrounding B. anthracis bacilli"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-009-gonorrhea-diagnosis-evidence",
        "Gonococcal Infections Among Adolescents and Adults: STI Treatment Guidelines",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/std/treatment-guidelines/gonorrhea-adults.htm",
        (
            "Diagnostic Considerations and suspected treatment-failure guidance: NAAT, "
            "culture, and phenotypic antimicrobial-susceptibility testing roles"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-010-mess-evidence",
        "Limb Salvage or Early Amputation Clinical Practice Guideline",
        "American Academy of Orthopaedic Surgeons",
        "https://www.aaos.org/globalassets/quality-and-practice-resources/dod/lsa-cpg-final-draft-12-14-20.pdf",
        (
            "Lower extremity injury scores section: extremity-specific scores should not "
            "select salvage versus amputation or be used alone to predict outcomes"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-011-crl-dating-evidence",
        "Methods for Estimating the Due Date",
        "American College of Obstetricians and Gynecologists",
        "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2017/05/methods-for-estimating-the-due-date",
        (
            "First-trimester clinical considerations: crown-rump length dating through "
            "13 6/7 weeks, expected precision, and limitations of mean sac diameter"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-012-vanaspati-vitamin-a-evidence",
        "Food Safety and Standards Regulations, Chapter 2.2: Fats, oils and fat emulsions",
        "Food Safety and Standards Authority of India",
        (
            "https://www.fssai.gov.in/upload/uploadfiles/files/"
            "Chapter%202_2_Fats%20oils%20and%20fat%20emulsions.pdf"
        ),
        (
            "Section 2.2.6, Hydrogenated Vegetable Oils, Vanaspati, requirement (vii)(e): "
            "synthetic vitamin A minimum in international units per gram at packing"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-013-hand-oa-evidence",
        "2023 EULAR classification criteria for hand osteoarthritis",
        "Annals of the Rheumatic Diseases / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC11503154/",
        (
            "Introduction and criteria development: typical distal interphalangeal, "
            "proximal interphalangeal, and thumb-base distributions"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-014-pneumococcal-lyta-evidence",
        "Laboratory Methods for the Diagnosis of Meningitis",
        "US Centers for Disease Control and Prevention",
        "https://stacks.cdc.gov/view/cdc/11632/cdc_11632_DS1.pdf",
        (
            "Identification of S. pneumoniae and molecular diagnosis chapters: aging-colony "
            "central depression, autolysis, and the pneumococcal autolysin gene lytA"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-015-ace-pregnancy-evidence",
        "Lisinopril tablets: Full Prescribing Information",
        "US Food and Drug Administration / DailyMed",
        "https://dailymed.nlm.nih.gov/dailymed/fda/fdaDrugXsl.cfm?setid=f2b42895-ae25-2d2b-e053-2995a90a899a",
        (
            "Warnings and Precautions, Fetal Toxicity, and Use in Specific Populations, "
            "Pregnancy: fetal renal effects of second- and third-trimester exposure"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-016-maternal-flow-evidence",
        "Plasticity of the Maternal Vasculature During Pregnancy",
        "Annual Review of Physiology / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC6571171/",
        (
            "Overview and key points: augmented regional flows in pregnancy and the "
            "particularly large adaptation of the uterine circulation"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-017-giant-cell-tumor-evidence",
        "Imaging of giant cell tumor of bone",
        "Indian Journal of Orthopaedics / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC2989147/",
        (
            "Conventional radiography section: eccentric epiphyseal lysis extending to "
            "subchondral bone, typically without matrix mineralization or periosteal reaction"
        ),
        verified_on="2026-07-17",
    ),
)


_DISTRACTOR_SELECTIONS = ((0, 1, 2), (1, 3, 4), (0, 4, 5))


def _build_triplet(
    *,
    number: int,
    subject: str,
    domain: tuple[str, str],
    topic: tuple[str, str],
    concept: tuple[str, str],
    objective: str,
    evidence_key: str,
    stems: tuple[str, str, str],
    correct_answer: str,
    correct_rationale: str,
    explanation: str,
    distractors: tuple[tuple[str, str], ...],
    difficulties: tuple[str, str, str] = ("0.42", "0.50", "0.58"),
    seconds: tuple[int, int, int] = (70, 65, 75),
    styles: tuple[QuestionStyle, QuestionStyle, QuestionStyle] = (
        QuestionStyle.CLINICAL_VIGNETTE,
        QuestionStyle.DIRECT,
        QuestionStyle.SEQUENTIAL_REASONING,
    ),
    cognitive_levels: tuple[CognitiveLevel, CognitiveLevel, CognitiveLevel] = (
        CognitiveLevel.APPLICATION,
        CognitiveLevel.UNDERSTANDING,
        CognitiveLevel.REASONING,
    ),
) -> tuple[QuestionSpec, QuestionSpec, QuestionSpec]:
    """Build three separately framed checks while preserving the global key cycle."""

    if len(distractors) != 6:
        raise ValueError("Each requested concept requires exactly six authored distractors.")

    built: list[QuestionSpec] = []
    for variant_index, suffix in enumerate("abc"):
        global_index = (number - 1) * 3 + variant_index + 1
        correct_index = (global_index - 1) % 4
        selected = [distractors[index] for index in _DISTRACTOR_SELECTIONS[variant_index]]
        options = [entry[0] for entry in selected]
        rationales = [entry[1] for entry in selected]
        options.insert(correct_index, correct_answer)
        rationales.insert(correct_index, correct_rationale)
        typed_options = cast(tuple[str, str, str, str], tuple(options))
        typed_rationales = cast(tuple[str, str, str, str], tuple(rationales))
        slug = f"requested-v1-{number:03d}-{suffix}"

        if variant_index == 0:
            question = q(
                slug=slug,
                subject=subject,
                domain=domain,
                topic=topic,
                concept=concept,
                objective=objective,
                stem=stems[variant_index],
                options=typed_options,
                correct=correct_index,
                explanation=explanation,
                rationales=typed_rationales,
                evidence=evidence_key,
                difficulty=difficulties[variant_index],
                seconds=seconds[variant_index],
                style=styles[variant_index],
                cognitive=cognitive_levels[variant_index],
            )
        else:
            question = companion_q(
                original=built[0],
                slug=slug,
                stem=stems[variant_index],
                options=typed_options,
                correct=correct_index,
                explanation=explanation,
                rationales=typed_rationales,
                difficulty=difficulties[variant_index],
                seconds=seconds[variant_index],
                style=styles[variant_index],
                cognitive=cognitive_levels[variant_index],
            )
        built.append(question)

    return built[0], built[1], built[2]


def _d(text: str, rationale: str) -> tuple[str, str]:
    return text, rationale


q001 = _build_triplet(
    number=1,
    subject="orthopedics",
    domain=("req-001-knee-ligament-examination", "Knee ligament examination"),
    topic=("req-001-acl-bedside-assessment", "Anterior cruciate ligament assessment"),
    concept=("req-001-lachman-test", "Lachman test interpretation"),
    objective=(
        "Recognize the Lachman maneuver and interpret increased anterior tibial translation "
        "with a soft endpoint as evidence supporting anterior cruciate ligament insufficiency."
    ),
    evidence_key="req-001-lachman-evidence",
    stems=(
        (
            "After a non-contact pivot injury, a patient has an early knee effusion. With the "
            "knee slightly flexed, the examiner stabilizes the femur and draws the proximal tibia "
            "forward, finding increased translation and a soft endpoint. Which interpretation is best?"
        ),
        (
            "Which bedside finding most directly supports anterior cruciate ligament insufficiency "
            "when the knee is held in approximately 20 to 30 degrees of flexion?"
        ),
        (
            "An acutely swollen knee limits a conventional anterior drawer examination. A second "
            "maneuver performed in lesser flexion shows asymmetric anterior tibial movement without "
            "a firm endpoint. How should that result be classified?"
        ),
    ),
    correct_answer="A positive Lachman finding supporting anterior cruciate ligament insufficiency",
    correct_rationale=(
        "The maneuver and soft, increased anterior translation are characteristic of a positive "
        "Lachman assessment of the anterior cruciate ligament."
    ),
    explanation=(
        "The Lachman test assesses anterior translation of the tibia with the knee in modest flexion. "
        "Excess translation compared with the other knee and a soft or absent endpoint support ACL "
        "insufficiency. It is the most accurate single clinical test, but diagnosis still integrates "
        "the injury history, the rest of the examination, and imaging when clinically indicated."
    ),
    distractors=(
        _d(
            "A posterior sag finding supporting posterior cruciate ligament insufficiency",
            "Posterior sag is observed with posterior tibial displacement and evaluates the posterior cruciate ligament.",
        ),
        _d(
            "A varus stress finding supporting lateral collateral ligament insufficiency",
            "Varus stress assesses lateral-sided opening, not anterior translation of the proximal tibia.",
        ),
        _d(
            "A McMurray finding supporting a displaced meniscal tear",
            "McMurray testing uses rotation and joint-line loading to assess a meniscus rather than ACL laxity.",
        ),
        _d(
            "A patellar apprehension finding supporting lateral patellar instability",
            "Patellar apprehension is elicited by lateral patellar translation and does not test anterior tibial stability.",
        ),
        _d(
            "A valgus stress finding supporting medial collateral ligament insufficiency",
            "Valgus stress evaluates medial joint opening rather than the endpoint of anterior tibial translation.",
        ),
        _d(
            "A Thompson finding supporting Achilles tendon rupture",
            "The Thompson calf-squeeze maneuver concerns the Achilles tendon and is unrelated to knee ligament translation.",
        ),
    ),
)


q002 = _build_triplet(
    number=2,
    subject="orthopedics",
    domain=("req-002-hand-infections", "Hand infections"),
    topic=("req-002-flexor-sheath-infection", "Flexor tendon sheath infection"),
    concept=("req-002-kanavel-signs", "Kanavel signs and urgent management"),
    objective=(
        "Identify pyogenic flexor tenosynovitis from the Kanavel sign pattern and recognize the "
        "need for urgent hand-surgical evaluation even when every sign is not yet present."
    ),
    evidence_key="req-002-kanavel-evidence",
    stems=(
        (
            "A finger puncture is followed by rapidly increasing pain. The digit is held partly "
            "flexed, is diffusely fusiform, and is exquisitely painful when passively extended, with "
            "tenderness along the flexor sheath. What is the priority diagnosis?"
        ),
        (
            "A patient has tenderness tracking along a digital flexor sheath, pain on passive "
            "extension, and a resting flexed posture, but little visible fusiform swelling early in "
            "the illness. Which interpretation is safest?"
        ),
        (
            "Following a small volar finger wound, pain and restricted motion progress over hours. "
            "Three Kanavel signs are present. What diagnosis-and-disposition pairing best addresses "
            "the risk of tendon necrosis and adhesions?"
        ),
    ),
    correct_answer="Pyogenic flexor tenosynovitis requiring urgent hand-surgical evaluation",
    correct_rationale=(
        "The flexor-sheath distribution and Kanavel findings indicate a closed-space infection for "
        "which prompt specialist evaluation is needed."
    ),
    explanation=(
        "Pyogenic flexor tenosynovitis is suggested by fusiform swelling, a flexed resting posture, "
        "tenderness along the flexor sheath, and pain with passive extension. Not every Kanavel sign "
        "must be present, particularly early. Because delay can lead to tendon necrosis, rupture, "
        "adhesion, and loss of function, suspected disease warrants urgent hand-surgical assessment."
    ),
    distractors=(
        _d(
            "Uncomplicated dorsal cellulitis suitable for routine observation alone",
            "Dorsal cellulitis does not account for flexor-sheath tenderness and marked pain with passive extension.",
        ),
        _d(
            "A felon confined to the distal fingertip pulp",
            "A felon produces a tense painful pulp-space infection rather than tenderness along the entire flexor sheath.",
        ),
        _d(
            "Acute paronychia limited to the lateral nail fold",
            "Paronychia centers on an inflamed nail fold and does not explain the characteristic tendon-sheath pattern.",
        ),
        _d(
            "Stenosing flexor tenosynovitis managed as an elective trigger finger",
            "Trigger finger causes catching near the A1 pulley, not an acute infectious Kanavel-sign presentation.",
        ),
        _d(
            "Extensor tendon irritation without a closed-space infection",
            "An extensor process would not produce longitudinal flexor-sheath tenderness and passive-extension pain.",
        ),
        _d(
            "Dupuytren contracture causing a chronic flexion deformity",
            "Dupuytren disease progresses chronically through palmar cords and lacks acute inflammatory sheath findings.",
        ),
    ),
)


q003 = _build_triplet(
    number=3,
    subject="microbiology",
    domain=("req-003-neisseria-identification", "Neisseria identification"),
    topic=("req-003-classical-carbohydrate-patterns", "Classical carbohydrate patterns"),
    concept=(
        "req-003-meningococcus-gonococcus-distinction",
        "Meningococcus and gonococcus distinction",
    ),
    objective=(
        "Recall the classical carbohydrate-utilization distinction between Neisseria meningitidis "
        "and Neisseria gonorrhoeae while recognizing that modern confirmation uses validated methods."
    ),
    evidence_key="req-003-neisseria-carbohydrate-evidence",
    stems=(
        (
            "A teaching laboratory summary compares two oxidase-positive pathogenic Neisseria "
            "species using their classical carbohydrate reactions. Which paired pattern correctly "
            "separates meningococcus from gonococcus?"
        ),
        (
            "Which statement accurately describes the traditional glucose-and-maltose distinction "
            "used in phenotypic teaching about N. meningitidis and N. gonorrhoeae?"
        ),
        (
            "A classical identification table lists acid production from selected carbohydrates. "
            "One pathogenic Neisseria species is positive with glucose and maltose, while the other "
            "is positive only with glucose. How should the species be assigned?"
        ),
    ),
    correct_answer="N. meningitidis: glucose and maltose; N. gonorrhoeae: glucose only",
    correct_rationale=(
        "This is the classical teaching pattern that distinguishes meningococcus from gonococcus "
        "in carbohydrate-utilization tables."
    ),
    explanation=(
        "In the classical phenotypic distinction, N. meningitidis produces acid from glucose and "
        "maltose, whereas N. gonorrhoeae produces acid from glucose but not maltose. This pattern is "
        "a high-level identification clue rather than a stand-alone guarantee of identity; clinical "
        "laboratories use validated contemporary identification and confirmation workflows."
    ),
    distractors=(
        _d(
            "N. meningitidis: glucose only; N. gonorrhoeae: glucose and maltose",
            "This reverses the classical maltose distinction between meningococcus and gonococcus.",
        ),
        _d(
            "Both species: glucose and maltose",
            "Gonococcus is classically glucose positive but maltose negative, so the patterns are not identical.",
        ),
        _d(
            "Both species: maltose only",
            "Both pathogenic species in this comparison use glucose classically; maltose-only is not the expected pattern.",
        ),
        _d(
            "N. meningitidis: lactose only; N. gonorrhoeae: sucrose only",
            "Lactose-only and sucrose-only reactions do not describe the classical profiles of these organisms.",
        ),
        _d(
            "N. meningitidis: no carbohydrate; N. gonorrhoeae: maltose only",
            "The pair ignores the expected glucose reaction and incorrectly assigns maltose to gonococcus.",
        ),
        _d(
            "Carbohydrate reactions cannot provide any classical distinction between the species",
            "They are not sufficient alone for modern confirmation, but a classical glucose-maltose distinction does exist.",
        ),
    ),
)


q004 = _build_triplet(
    number=4,
    subject="microbiology",
    domain=("req-004-diphtheria-control", "Diphtheria control"),
    topic=("req-004-asymptomatic-carriage", "Asymptomatic toxigenic carriage"),
    concept=("req-004-carrier-eradication", "Diphtheria carrier eradication and clearance"),
    objective=(
        "Select current public-health management for an asymptomatic toxigenic C. diphtheriae "
        "carrier, including eradication therapy and documented microbiologic clearance."
    ),
    evidence_key="req-004-diphtheria-carrier-evidence",
    stems=(
        (
            "During contact investigation around respiratory diphtheria, an asymptomatic household "
            "contact has toxigenic C. diphtheriae detected. Which management principle is most appropriate?"
        ),
        (
            "A person without respiratory symptoms remains culture-positive for toxigenic "
            "C. diphtheriae. Which plan addresses both eradication of carriage and the public-health "
            "need to show that transmission risk has resolved?"
        ),
        (
            "An asymptomatic carrier has completed the recommended antimicrobial course. Before "
            "public-health restrictions are lifted, what overall strategy best reflects current "
            "guidance for toxigenic C. diphtheriae?"
        ),
    ),
    correct_answer=(
        "Give an eradication antibiotic under public-health guidance and document clearance of toxigenic carriage"
    ),
    correct_rationale=(
        "Carriage requires antimicrobial eradication, coordinated follow-up specimens, and documented "
        "clearance rather than symptom-based reassurance alone."
    ),
    explanation=(
        "An asymptomatic carrier should receive an appropriate eradication antibiotic under public-health "
        "direction. For toxin-producing C. diphtheriae, clearance is documented with two consecutive "
        "negative cultures collected at least 24 hours apart and after therapy is complete. Antitoxin treats "
        "clinical toxin-mediated respiratory disease; vaccination is important but does not itself clear carriage."
    ),
    distractors=(
        _d(
            "Give diphtheria antitoxin alone and omit antimicrobial follow-up",
            "Antitoxin is not a carriage-eradication treatment and does not replace antibiotics or clearance assessment.",
        ),
        _d(
            "Update vaccination only because immunization eliminates existing carriage",
            "Vaccination improves protection against toxin-mediated disease but does not eradicate an established carrier state.",
        ),
        _d(
            "Take no action unless respiratory symptoms or a pseudomembrane appear",
            "Asymptomatic carriage can contribute to transmission and warrants active public-health management.",
        ),
        _d(
            "Use systemic corticosteroids to suppress pharyngeal inflammation",
            "Corticosteroids do not eradicate C. diphtheriae and could distract from indicated control measures.",
        ),
        _d(
            "Declare clearance immediately after the final antibiotic dose without testing",
            "For toxigenic carriage, completion of therapy alone does not provide the recommended microbiologic clearance evidence.",
        ),
        _d(
            "Arrange surgical removal of colonized pharyngeal tissue",
            "Surgery is not the standard eradication strategy for asymptomatic pharyngeal carriage.",
        ),
    ),
)


q005 = _build_triplet(
    number=5,
    subject="microbiology",
    domain=("req-005-invasive-fungal-disease", "Invasive fungal disease"),
    topic=("req-005-rhino-orbital-cerebral-syndrome", "Rhino-orbital-cerebral syndrome"),
    concept=("req-005-dka-mucormycosis", "Mucormycosis in diabetic ketoacidosis"),
    objective=(
        "Recognize rhino-orbital-cerebral mucormycosis in diabetic ketoacidosis and initiate "
        "urgent combined diagnostic, antifungal, surgical, and metabolic management."
    ),
    evidence_key="req-005-mucormycosis-evidence",
    stems=(
        (
            "A patient being treated for diabetic ketoacidosis develops unilateral facial pain, "
            "periorbital swelling, ophthalmoplegia, and dark necrotic nasal tissue. Which immediate "
            "management package best matches the suspected diagnosis?"
        ),
        (
            "Which combination is most appropriate when rhino-orbital-cerebral mucormycosis is "
            "strongly suspected in a patient with uncontrolled diabetes?"
        ),
        (
            "Imaging shows invasive sinonasal disease extending toward the orbit in a patient with "
            "ketoacidosis. While urgent tissue diagnosis is arranged, which treatment strategy should "
            "not be delayed for final culture results?"
        ),
    ),
    correct_answer=(
        "Urgent imaging and tissue diagnosis, immediate liposomal amphotericin B, debridement, and reversal of ketoacidosis"
    ),
    correct_rationale=(
        "Suspected invasive mucormycosis requires parallel diagnosis and immediate combined antifungal, "
        "surgical, and risk-factor-directed care."
    ),
    explanation=(
        "Diabetic ketoacidosis is a major risk setting for rhino-orbital-cerebral mucormycosis. Unilateral "
        "sinonasal or orbital findings and tissue necrosis demand urgent imaging and tissue confirmation, "
        "but strong suspicion should trigger immediate liposomal amphotericin B, early surgical debridement, "
        "and correction of hyperglycemia and acidosis rather than waiting for a final culture report."
    ),
    distractors=(
        _d(
            "Correct ketoacidosis alone and reassess the sinus findings after metabolic recovery",
            "Risk-factor reversal is essential but cannot substitute for urgent antifungal and surgical treatment.",
        ),
        _d(
            "Treat as routine bacterial sinusitis and wait several days before obtaining tissue",
            "The invasive necrotic orbital pattern requires immediate evaluation and therapy beyond routine sinusitis care.",
        ),
        _d(
            "Begin high-dose corticosteroids to reduce orbital inflammation before diagnosis",
            "Immunosuppression may worsen invasive fungal disease and does not provide definitive treatment.",
        ),
        _d(
            "Use voriconazole alone because it is first-line for every invasive mould infection",
            "Mucormycosis differs from invasive aspergillosis; voriconazole alone is not the recommended first-line therapy.",
        ),
        _d(
            "Wait for complete microbiologic identification before starting antifungal therapy",
            "Treatment delay in suspected mucormycosis can permit rapid tissue invasion and worsen outcomes.",
        ),
        _d(
            "Manage with anticoagulation alone because vascular invasion is the only problem",
            "Vascular invasion is part of the disease, but anticoagulation does not eradicate the invasive fungus.",
        ),
    ),
)


q006 = _build_triplet(
    number=6,
    subject="orthopedics",
    domain=("req-006-hip-trauma", "Hip trauma"),
    topic=("req-006-native-hip-dislocation", "Native hip dislocation"),
    concept=("req-006-posterior-dislocation", "Traumatic posterior hip dislocation"),
    objective=(
        "Recognize traumatic posterior native-hip dislocation and prioritize prompt reduction, "
        "serial neurovascular examination, and appropriate post-reduction assessment."
    ),
    evidence_key="req-006-posterior-hip-evidence",
    stems=(
        (
            "After a dashboard-type collision, a patient lies with the hip flexed, adducted, and "
            "internally rotated. Imaging confirms a posterior dislocation of a native hip. After "
            "initial trauma stabilization, what is the priority plan?"
        ),
        (
            "Which management statement is most accurate for a traumatic posterior dislocation of "
            "a native hip without a contraindication to immediate closed reduction?"
        ),
        (
            "A posterior native-hip dislocation is reduced in the emergency setting. Which sequence "
            "best captures the time-sensitive action and the examinations that must bracket it?"
        ),
    ),
    correct_answer=(
        "Promptly reduce after stabilization and document sciatic neurovascular status before and after reduction"
    ),
    correct_rationale=(
        "Urgent reduction limits ongoing joint risk, while serial sciatic and distal neurovascular "
        "findings distinguish pre-existing from procedure-associated deficits."
    ),
    explanation=(
        "A posterior dislocation typically produces flexion, adduction, and internal rotation after "
        "high-energy trauma. Once immediate life threats are addressed, the hip should be reduced as "
        "soon as feasible because delay increases complications. Sciatic and distal neurovascular "
        "status must be recorded before and after reduction, and a native hip generally receives "
        "post-reduction CT assessment for fracture fragments or intra-articular debris."
    ),
    distractors=(
        _d(
            "Delay reduction until elective magnetic resonance imaging defines every soft-tissue injury",
            "Routine delay for magnetic resonance imaging prolongs dislocation and is not the time-sensitive priority.",
        ),
        _d(
            "Maintain traction for several days before attempting reduction",
            "Prolonged traction before reduction leaves the femoral head dislocated and delays definitive urgent care.",
        ),
        _d(
            "Permit protected walking first to determine whether the joint will reduce spontaneously",
            "Weight bearing on a dislocated hip is unsafe and spontaneous reduction is not an appropriate plan.",
        ),
        _d(
            "Assess the sciatic nerve only after reduction because the pre-reduction finding is irrelevant",
            "A pre-reduction examination is crucial for attributing a neurologic deficit and guiding care.",
        ),
        _d(
            "End evaluation after a satisfactory bedside reduction without post-reduction imaging",
            "Native hips need assessment for associated fracture or retained intra-articular material after reduction.",
        ),
        _d(
            "Schedule routine arthroplasty without first restoring the native joint",
            "A traumatic native-hip dislocation is reduced urgently; arthroplasty is not the default first action.",
        ),
    ),
)


q007 = _build_triplet(
    number=7,
    subject="obstetrics-gynaecology",
    domain=("req-007-mullerian-anomalies", "Mullerian anomalies"),
    topic=("req-007-uterine-contour-assessment", "Uterine contour assessment"),
    concept=("req-007-septate-bicornuate-distinction", "Septate versus bicornuate uterus"),
    objective=(
        "Choose three-dimensional transvaginal ultrasound as the first-line noninvasive method "
        "for distinguishing a septate from a bicornuate uterus by assessing both uterine contours."
    ),
    evidence_key="req-007-uterine-shape-evidence",
    stems=(
        (
            "A patient with recurrent pregnancy loss has a divided endometrial cavity on prior "
            "hysterosalpingography, but the external fundal contour was not visualized. Which "
            "noninvasive study is the best next test to distinguish septate from bicornuate anatomy?"
        ),
        (
            "Which first-line imaging method can display both the internal endometrial cavity and "
            "the external fundal contour needed to classify a suspected septate or bicornuate uterus?"
        ),
        (
            "A cavity-only study suggests two uterine horns but cannot determine whether the fundus "
            "is externally indented. What assessment most directly resolves the classification question "
            "without beginning with an invasive procedure?"
        ),
    ),
    correct_answer=(
        "Three-dimensional transvaginal ultrasound assessing the cavity and external fundal contour"
    ),
    correct_rationale=(
        "Three-dimensional transvaginal ultrasound depicts both contours and is recommended as the "
        "first-line noninvasive uterine-shape assessment."
    ),
    explanation=(
        "Distinguishing a septate from a bicornuate uterus requires assessment of both the internal "
        "cavity and the external fundal contour. Current ASRM guidance recommends three-dimensional "
        "transvaginal ultrasound, with or without saline infusion, as first-line noninvasive uterine-shape "
        "assessment. Hysterosalpingography or hysteroscopy alone shows the cavity but not the external contour."
    ),
    distractors=(
        _d(
            "Hysterosalpingography alone because cavity shape proves the external fundal contour",
            "Hysterosalpingography outlines the cavity but cannot reliably display the external uterine contour.",
        ),
        _d(
            "Diagnostic hysteroscopy alone as a complete assessment of the uterine exterior",
            "Hysteroscopy visualizes the cavity and septal tissue but cannot by itself classify the external fundus.",
        ),
        _d(
            "Endometrial biopsy to distinguish the two structural anomalies",
            "Histologic sampling does not define the internal and external geometry of a Mullerian anomaly.",
        ),
        _d(
            "Mandatory magnetic resonance imaging before any ultrasound assessment",
            "Magnetic resonance imaging can help in selected cases but is not mandatory before recommended first-line ultrasound.",
        ),
        _d(
            "Combined laparoscopy and hysteroscopy as the first test in every patient",
            "The anatomy can usually be classified noninvasively first, avoiding routine initial operative assessment.",
        ),
        _d(
            "Two-dimensional transabdominal ultrasound showing only the endometrial stripe",
            "A limited two-dimensional cavity view may not provide the coronal-plane contour information required.",
        ),
    ),
)


q008 = _build_triplet(
    number=8,
    subject="microbiology",
    domain=("req-008-anthrax-recognition", "Anthrax recognition"),
    topic=("req-008-capsule-demonstration", "Presumptive capsule demonstration"),
    concept=("req-008-mcfadyean-reaction", "McFadyean reaction"),
    objective=(
        "Associate the McFadyean reaction with presumptive visualization of capsular material "
        "around Bacillus anthracis while avoiding stand-alone confirmation claims."
    ),
    evidence_key="req-008-mcfadyean-evidence",
    stems=(
        (
            "A historical anthrax microscopy description reports blue-black bacilli surrounded by "
            "pink amorphous capsular material in a stained animal specimen. Which named reaction is being described?"
        ),
        (
            "The McFadyean reaction is classically associated with which high-level presumptive finding?"
        ),
        (
            "An examination note uses a named reaction to link visible capsular material around large "
            "bacilli with suspected anthrax. How should this observation be interpreted?"
        ),
    ),
    correct_answer="A presumptive McFadyean reaction showing capsular material around B. anthracis",
    correct_rationale=(
        "The McFadyean reaction is the classical presumptive association between anthrax bacilli and "
        "contrasting surrounding capsular material."
    ),
    explanation=(
        "The McFadyean reaction is a classical microscopy finding in which capsular material around "
        "Bacillus anthracis contrasts with the bacilli. It can rapidly support presumptive recognition "
        "in an appropriate setting, but morphology and a named staining reaction are not sufficient alone "
        "for definitive modern confirmation, which belongs in an appropriately equipped reference workflow."
    ),
    distractors=(
        _d(
            "An India-ink halo that by itself confirms Cryptococcus neoformans",
            "India-ink halo teaching concerns an encapsulated yeast and is not the McFadyean anthrax reaction.",
        ),
        _d(
            "Metachromatic granules that identify Corynebacterium diphtheriae",
            "Metachromatic granules are associated with corynebacteria rather than capsular material around anthrax bacilli.",
        ),
        _d(
            "Bipolar safety-pin staining that identifies Yersinia pestis",
            "Bipolar staining is a different morphologic association and does not describe the anthrax capsule reaction.",
        ),
        _d(
            "Acid-fast bacilli that establish pulmonary tuberculosis",
            "Acid-fast bacilli are unrelated to the capsular contrast described by the McFadyean reaction.",
        ),
        _d(
            "A spore stain that proves every Bacillus isolate is pathogenic",
            "Spore formation is not the named capsular reaction and does not establish species or pathogenicity alone.",
        ),
        _d(
            "A viral inclusion body that confirms rabies infection",
            "A viral cytoplasmic inclusion is biologically distinct from a bacterial capsule demonstration.",
        ),
    ),
)


q009 = _build_triplet(
    number=9,
    subject="microbiology",
    domain=("req-009-gonococcal-infection", "Gonococcal infection"),
    topic=("req-009-diagnostic-methods", "Gonorrhea diagnostic methods"),
    concept=("req-009-naat-culture-roles", "NAAT, culture, and susceptibility roles"),
    objective=(
        "Use NAAT for sensitive gonorrhea detection and recognize when culture with phenotypic "
        "susceptibility testing is required, especially for suspected resistance or treatment failure."
    ),
    evidence_key="req-009-gonorrhea-diagnosis-evidence",
    stems=(
        (
            "A patient returns with persistent urethral symptoms after recommended gonorrhea treatment, "
            "and reinfection is considered unlikely. Which diagnostic plan best addresses both detection "
            "and possible antimicrobial resistance?"
        ),
        (
            "Which statement best summarizes the complementary current roles of nucleic-acid amplification "
            "and culture in diagnosing gonococcal infection?"
        ),
        (
            "A laboratory can perform a sensitive molecular test, but clinicians also need a viable isolate "
            "for phenotypic susceptibility testing in a suspected treatment failure. Which strategy is appropriate?"
        ),
    ),
    correct_answer=(
        "Use NAAT for sensitive detection and obtain culture with phenotypic susceptibility testing when failure or resistance is suspected"
    ),
    correct_rationale=(
        "NAAT offers sensitive detection, while a viable cultured isolate is needed for phenotypic "
        "antimicrobial-susceptibility assessment."
    ),
    explanation=(
        "NAAT is generally more sensitive than culture and supports testing across recommended specimen "
        "types. It does not provide a viable isolate for phenotypic antimicrobial-susceptibility testing. "
        "When treatment failure or resistance is suspected, culture should be obtained, preferably alongside "
        "NAAT, and the isolate tested for susceptibility. Selective culture remains useful for recovering viable "
        "gonococci from specimens that may contain competing flora."
    ),
    distractors=(
        _d(
            "Use NAAT alone because every molecular positive result includes a complete susceptibility profile",
            "Routine gonococcal NAAT detects nucleic acid but does not supply a viable isolate or phenotypic susceptibility result.",
        ),
        _d(
            "Abandon culture because it has no role after molecular testing became available",
            "Culture remains essential when phenotypic susceptibility or investigation of treatment failure is needed.",
        ),
        _d(
            "Exclude gonorrhea whenever a urethral Gram stain is negative",
            "A negative Gram stain does not exclude infection, particularly outside a narrowly defined symptomatic setting.",
        ),
        _d(
            "Order serum antibody testing as the preferred test for active uncomplicated gonorrhea",
            "Serology is not the preferred diagnostic method for current uncomplicated mucosal gonococcal infection.",
        ),
        _d(
            "Repeat empirical therapy indefinitely without collecting a specimen",
            "Repeated treatment without specimens misses the opportunity to confirm infection and assess possible resistance.",
        ),
        _d(
            "Use microscopy alone for every asymptomatic and extragenital infection",
            "Microscopy lacks adequate sensitivity for many asymptomatic or extragenital presentations and cannot provide full evaluation.",
        ),
    ),
)


q010 = _build_triplet(
    number=10,
    subject="orthopedics",
    domain=("req-010-severe-limb-trauma", "Severe limb trauma"),
    topic=("req-010-salvage-amputation-decision", "Limb salvage and amputation decisions"),
    concept=("req-010-mess-adjunct", "MESS as a decision adjunct"),
    objective=(
        "Interpret the Mangled Extremity Severity Score as structured adjunctive information rather "
        "than a stand-alone threshold for choosing limb salvage or amputation."
    ),
    evidence_key="req-010-mess-evidence",
    stems=(
        (
            "A patient with a severely injured lower limb has a high Mangled Extremity Severity Score. "
            "Perfusion is restored, but nerve injury, contamination, soft-tissue loss, systemic condition, "
            "and reconstructability still require assessment. How should the score influence the decision?"
        ),
        (
            "Which statement most accurately reflects guideline-based use of MESS in a salvage-versus-amputation decision?"
        ),
        (
            "Two patients have the same MESS value but very different tissue loss, comorbidities, goals, "
            "and reconstructive options. What is the most defensible way to use the score?"
        ),
    ),
    correct_answer=(
        "Use MESS as an adjunct and decide through multidisciplinary assessment of limb and patient factors"
    ),
    correct_rationale=(
        "An injury score can organize information, but it cannot reliably replace individualized clinical "
        "judgment about salvage or amputation."
    ),
    explanation=(
        "MESS combines features such as skeletal or soft-tissue injury, ischemia, shock, and age, but modern "
        "guidance advises against using an extremity score to select amputation versus salvage or to predict "
        "outcome by itself. The score may support communication, while the decision integrates perfusion, "
        "nerve and muscle viability, contamination, systemic state, reconstructability, expected function, and informed patient goals."
    ),
    distractors=(
        _d(
            "Perform amputation automatically whenever MESS reaches a historical cutoff",
            "Historical cutoffs do not have sufficient reliability to mandate amputation in contemporary practice.",
        ),
        _d(
            "Guarantee limb salvage whenever the score remains below a cutoff",
            "A lower score cannot guarantee technical feasibility, safety, healing, or a useful functional outcome.",
        ),
        _d(
            "Ignore perfusion and nerve status because the composite score already replaces examination",
            "Perfusion, neurologic status, and tissue viability remain central clinical findings that a score cannot replace.",
        ),
        _d(
            "Repeat the score until it produces the preferred operation",
            "Recalculation cannot turn an adjunctive score into a valid stand-alone decision rule.",
        ),
        _d(
            "Use the score as the sole predictor of long-term quality of life",
            "MESS alone does not reliably predict patient-centered function or quality-of-life outcomes.",
        ),
        _d(
            "Choose the operation from age alone and disregard injury anatomy",
            "Chronological age alone cannot replace anatomic, physiologic, reconstructive, and patient-centered assessment.",
        ),
    ),
)


q011 = _build_triplet(
    number=11,
    subject="obstetrics-gynaecology",
    domain=("req-011-pregnancy-dating", "Pregnancy dating"),
    topic=("req-011-first-trimester-ultrasound", "First-trimester ultrasound dating"),
    concept=("req-011-crown-rump-length", "Crown-rump length dating"),
    objective=(
        "Use first-trimester ultrasound crown-rump length as the most accurate method to establish "
        "or confirm gestational age when dates are uncertain or discrepant."
    ),
    evidence_key="req-011-crl-dating-evidence",
    stems=(
        (
            "A pregnant patient is unsure of the last menstrual period. Ultrasound shows a single living "
            "embryo in the first trimester with a measurable crown-rump length. Which parameter should be "
            "used to establish the best obstetric estimate?"
        ),
        (
            "Which ultrasound measurement is the most accurate basis for gestational-age dating through "
            "13 weeks and 6 days when a measurable embryo is present?"
        ),
        (
            "An early pregnancy has uncertain menstrual dates and a discrepancy between history and imaging. "
            "The embryo is still within the validated first-trimester crown-rump-length range. Which dating method should guide care?"
        ),
    ),
    correct_answer="Use first-trimester ultrasound crown-rump length to establish or confirm gestational age",
    correct_rationale=(
        "Crown-rump length is the most accurate first-trimester ultrasound measure for establishing or confirming gestational age."
    ),
    explanation=(
        "First-trimester ultrasonography through 13 weeks and 6 days is the most accurate way to establish "
        "or confirm gestational age. Crown-rump length is measured in a true midsagittal view and generally "
        "dates pregnancy within about five to seven days. When a measurable embryo is present, mean sac diameter "
        "is not the recommended dating parameter, and later biometric measures are less precise for initial dating."
    ),
    distractors=(
        _d(
            "Use mean gestational-sac diameter instead of measuring the embryo",
            "Mean sac diameter is not recommended for due-date estimation when crown-rump length can be obtained.",
        ),
        _d(
            "Use fundal height as the most precise first-trimester dating method",
            "Fundal height is not sufficiently precise for first-trimester establishment of gestational age.",
        ),
        _d(
            "Wait for perceived fetal movement before assigning any gestational age",
            "Perceived movement occurs later and varies too much to replace early ultrasound dating.",
        ),
        _d(
            "Use biparietal diameter as the preferred measurement before the embryo is fully measurable",
            "Biparietal diameter is a later biometric measure and is not preferred over first-trimester crown-rump length.",
        ),
        _d(
            "Always retain the menstrual estimate even when the dates are uncertain",
            "An uncertain menstrual history cannot provide a more reliable estimate than valid early crown-rump-length dating.",
        ),
        _d(
            "Date the pregnancy from a single serum human chorionic gonadotropin value",
            "A single hormone concentration varies widely and does not replace ultrasound crown-rump-length dating.",
        ),
    ),
)


q012 = _build_triplet(
    number=12,
    subject="community-medicine",
    domain=("req-012-food-fortification", "Food fortification standards"),
    topic=("req-012-vanaspati-standard", "Vanaspati composition standard"),
    concept=("req-012-vitamin-a-units", "Vitamin A requirement with correct units"),
    objective=(
        "State and interpret the current FSSAI vanaspati synthetic-vitamin-A requirement with "
        "the correct minimum, denominator, and time point."
    ),
    evidence_key="req-012-vanaspati-vitamin-a-evidence",
    stems=(
        (
            "A quality-control report for a newly packed batch of vanaspati lists synthetic vitamin A "
            "as 24 IU per gram. Using the current FSSAI compositional standard, which interpretation is correct?"
        ),
        (
            "Which unit-aware statement accurately gives the current official Indian minimum for synthetic "
            "vitamin A in vanaspati at the time of packing?"
        ),
        (
            "A reviewer sees the value 2500 IU quoted without a denominator in a vanaspati fortification note. "
            "Which formulation removes the ambiguity and matches the current regulation?"
        ),
    ),
    correct_answer=(
        "At packing: at least 25 IU of synthetic vitamin A per gram, equivalent to 2500 IU per 100 g"
    ),
    correct_rationale=(
        "The regulation specifies a minimum of 25 IU per gram at packing; multiplying by 100 gives the "
        "equivalent 2500 IU per 100 grams."
    ),
    explanation=(
        "The current FSSAI vanaspati standard specifies synthetic vitamin A at not less than 25.0 "
        "international units per gram at the time of packing. The same concentration is 2500 IU per "
        "100 grams, but writing 2500 IU without its denominator is ambiguous. A batch reported at 24 IU/g "
        "is therefore below the stated packing minimum; the requirement is a lower bound, not an exact target."
    ),
    distractors=(
        _d(
            "At packing: at least 25 IU per 100 g of vanaspati",
            "This denominator makes the concentration one hundred times lower than the official per-gram minimum.",
        ),
        _d(
            "At packing: at least 2500 IU of synthetic vitamin A per gram",
            "This incorrectly attaches the per-100-gram equivalent to a one-gram denominator.",
        ),
        _d(
            "At packing: exactly 25 IU/g, with any higher value automatically prohibited",
            "The wording is not less than 25 IU/g, so it defines a minimum rather than an exact concentration.",
        ),
        _d(
            "At packing: at least 25 milligrams of vitamin A per gram",
            "The official requirement is expressed in international units, not milligrams per gram.",
        ),
        _d(
            "No synthetic vitamin A level is specified for vanaspati",
            "The current compositional standard explicitly states a synthetic-vitamin-A minimum.",
        ),
        _d(
            "At retail: exactly 2500 IU in any package regardless of package mass",
            "The standard is a concentration at packing, not a fixed amount for every package size.",
        ),
    ),
)


q013 = _build_triplet(
    number=13,
    subject="general-medicine",
    domain=("req-013-degenerative-joint-disease", "Degenerative joint disease"),
    topic=("req-013-hand-joint-patterns", "Hand joint distribution patterns"),
    concept=(
        "req-013-hand-osteoarthritis-distribution",
        "Typical hand osteoarthritis distribution",
    ),
    objective=(
        "Recognize the typical distal and proximal interphalangeal and thumb-base distribution of "
        "hand osteoarthritis and identify an MCP-predominant inflammatory pattern as atypical."
    ),
    evidence_key="req-013-hand-oa-evidence",
    stems=(
        (
            "An older adult has hard nodal enlargement at several distal and proximal interphalangeal "
            "joints plus pain at the thumb base. There is no prominent inflammatory swelling of the "
            "metacarpophalangeal joints. Which distribution best fits the diagnosis?"
        ),
        (
            "Which set of hand joints is most characteristic of hand osteoarthritis rather than an "
            "MCP-predominant inflammatory arthropathy?"
        ),
        (
            "A hand examination shows Heberden and Bouchard nodes with first carpometacarpal tenderness. "
            "How should this joint pattern be interpreted?"
        ),
    ),
    correct_answer="DIP and PIP joints together with the thumb base are typical hand-osteoarthritis sites",
    correct_rationale=(
        "The distal and proximal interphalangeal joints and the first carpometacarpal region form the "
        "classic distribution of hand osteoarthritis."
    ),
    explanation=(
        "Hand osteoarthritis characteristically affects distal interphalangeal joints, proximal "
        "interphalangeal joints, and the thumb base. Hard DIP and PIP nodes are commonly termed Heberden "
        "and Bouchard nodes. Marked inflammatory swelling centered on MCP joints or wrists should prompt "
        "consideration of another diagnosis, although no single joint distribution is an absolute exclusion by itself."
    ),
    distractors=(
        _d(
            "MCP joints and wrists are the defining exclusive sites of hand osteoarthritis",
            "An MCP-and-wrist-centered inflammatory pattern is atypical for the usual hand-osteoarthritis distribution.",
        ),
        _d(
            "Only the DIP joints can be affected; PIP and thumb-base disease exclude osteoarthritis",
            "Hand osteoarthritis commonly includes PIP joints and the thumb base as well as DIP joints.",
        ),
        _d(
            "The elbow and shoulder must be affected before hand osteoarthritis can be diagnosed",
            "Proximal large-joint involvement is not a prerequisite for recognizing the characteristic hand pattern.",
        ),
        _d(
            "Isolated tenosynovial swelling without any articular involvement is the typical pattern",
            "Hand osteoarthritis is an articular disorder and is not defined by isolated tendon-sheath swelling.",
        ),
        _d(
            "Symmetric MCP synovitis is more characteristic than interphalangeal hard nodes",
            "MCP synovitis points more strongly toward an inflammatory arthropathy than toward typical hand osteoarthritis.",
        ),
        _d(
            "Nail-fold inflammation alone establishes the joint distribution",
            "Nail-fold inflammation does not identify which articular sites are affected by osteoarthritis.",
        ),
    ),
)


q014 = _build_triplet(
    number=14,
    subject="microbiology",
    domain=("req-014-pneumococcal-identification", "Pneumococcal identification"),
    topic=("req-014-autolysis-colony-morphology", "Autolysis and colony morphology"),
    concept=("req-014-lyta-draughtsman", "LytA and central colony depression"),
    objective=(
        "Connect pneumococcal LytA autolysin activity with autolysis and the central depression "
        "that may appear in aging Streptococcus pneumoniae colonies."
    ),
    evidence_key="req-014-pneumococcal-lyta-evidence",
    stems=(
        (
            "An alpha-hemolytic isolate consistent with Streptococcus pneumoniae forms colonies that "
            "flatten and develop central depression as they age. Which molecular-physiologic association "
            "best explains the accompanying autolytic tendency?"
        ),
        (
            "Which pairing correctly links a pneumococcal gene target with the characteristic central "
            "depression of older colonies sometimes described as draughtsman-like?"
        ),
        (
            "A report notes both a positive pneumococcal lytA molecular target and central umbilication "
            "of aging colonies. Which interpretation unifies these observations?"
        ),
    ),
    correct_answer="Pneumococcal LytA autolysin contributes to autolysis and aging-colony central depression",
    correct_rationale=(
        "LytA is a major pneumococcal autolysin, and autolytic change accompanies flattening and central "
        "depression in older pneumococcal colonies."
    ),
    explanation=(
        "Streptococcus pneumoniae colonies can flatten and develop a depressed center as they age, a "
        "classic draughtsman-like appearance associated with autolytic change. The lytA target encodes a "
        "major pneumococcal autolysin and is also used in molecular identification. The morphology is a "
        "supporting clue rather than a stand-alone species confirmation and should be interpreted with validated identification results."
    ),
    distractors=(
        _d(
            "Catalase production causes the central depression and identifies staphylococci",
            "Pneumococci are not identified by catalase production, and this does not explain their autolytic colony change.",
        ),
        _d(
            "A coagulase gene drives pneumococcal autolysis and capsule loss",
            "Coagulase is associated with staphylococcal identification and is not the pneumococcal LytA mechanism.",
        ),
        _d(
            "Mycolic-acid synthesis creates a depressed center in pneumococcal colonies",
            "Mycolic acids characterize mycobacteria and are unrelated to pneumococcal autolysis.",
        ),
        _d(
            "Urease activity alone produces the aging-colony morphology",
            "Urease is not the defining mechanism for pneumococcal central depression and autolysis.",
        ),
        _d(
            "An influenza neuraminidase gene accounts for the bacterial colony change",
            "A viral neuraminidase gene cannot explain autolysis in Streptococcus pneumoniae colonies.",
        ),
        _d(
            "The depressed center proves that no further identification is needed",
            "Colony morphology is supportive but cannot replace validated confirmatory identification.",
        ),
    ),
)


q015 = _build_triplet(
    number=15,
    subject="obstetrics-gynaecology",
    domain=("req-015-medication-safety-pregnancy", "Medication safety in pregnancy"),
    topic=("req-015-raas-blockade", "Renin-angiotensin system blockade"),
    concept=("req-015-ace-inhibitor-fetotoxicity", "ACE-inhibitor fetotoxicity"),
    objective=(
        "Recognize fetal toxicity from later-pregnancy ACE-inhibitor exposure and discontinue the "
        "drug promptly in favor of individualized pregnancy-compatible blood-pressure treatment."
    ),
    evidence_key="req-015-ace-pregnancy-evidence",
    stems=(
        (
            "At 24 weeks of pregnancy, a patient is still taking lisinopril. Ultrasound now shows "
            "oligohydramnios, raising concern for impaired fetal renal function. Which medication action is most appropriate?"
        ),
        (
            "Which statement best describes the clinically important fetal risk of ACE-inhibitor "
            "exposure during the second and third trimesters?"
        ),
        (
            "Pregnancy is detected in a patient taking an ACE inhibitor for hypertension. How should "
            "the fetal renal toxicity warning change management?"
        ),
    ),
    correct_answer=(
        "Stop the ACE inhibitor promptly and use an individualized pregnancy-compatible alternative because later exposure can impair fetal renal function"
    ),
    correct_rationale=(
        "Renin-angiotensin blockade later in pregnancy can cause fetal renal dysfunction and oligohydramnios, "
        "so exposure should be stopped promptly."
    ),
    explanation=(
        "ACE inhibitors should be discontinued as soon as pregnancy is detected. Exposure during the "
        "second and third trimesters can reduce fetal renal function, causing oligohydramnios and potentially "
        "anuria, renal failure, lung hypoplasia, skeletal effects, hypotension, or death. Management includes "
        "prompt discontinuation, assessment of fetal well-being as indicated, and selection of a suitable "
        "pregnancy-compatible antihypertensive based on the patient's clinical circumstances."
    ),
    distractors=(
        _d(
            "Continue the ACE inhibitor unchanged because only maternal kidneys are affected",
            "Later-pregnancy renin-angiotensin blockade directly threatens fetal renal function and amniotic-fluid volume.",
        ),
        _d(
            "Switch from the ACE inhibitor to an angiotensin-receptor blocker",
            "Angiotensin-receptor blockers also inhibit the fetal renin-angiotensin system and are not a safe substitute.",
        ),
        _d(
            "Wait until delivery to change treatment if maternal blood pressure is controlled",
            "Good maternal pressure control does not remove the ongoing fetal toxicity risk from later exposure.",
        ),
        _d(
            "Reduce the dose slightly but maintain fetal renin-angiotensin blockade",
            "Dose reduction does not resolve the labeled fetal toxicity concern; prompt discontinuation is recommended.",
        ),
        _d(
            "Add a nonsteroidal anti-inflammatory drug to increase amniotic fluid",
            "Nonsteroidal anti-inflammatory drugs do not reverse ACE-inhibitor fetotoxicity and may add fetal risk.",
        ),
        _d(
            "Assume a normal early scan excludes toxicity from continued later exposure",
            "A normal earlier assessment cannot protect against renal toxicity developing with continued second- or third-trimester exposure.",
        ),
    ),
)


q016 = _build_triplet(
    number=16,
    subject="physiology",
    domain=("req-016-pregnancy-circulation", "Maternal circulation in pregnancy"),
    topic=("req-016-regional-blood-flow", "Regional maternal blood flow"),
    concept=("req-016-uterine-flow-adaptation", "Qualitative uterine and regional flow adaptation"),
    objective=(
        "Describe the qualitative increase in maternal regional blood flows during pregnancy and "
        "recognize the uterine circulation as showing the greatest regional adaptation."
    ),
    evidence_key="req-016-maternal-flow-evidence",
    stems=(
        (
            "A physiology discussion compares maternal organ perfusion before and during a normal "
            "pregnancy without asking for numerical percentages. Which qualitative statement is most accurate?"
        ),
        (
            "How does normal pregnancy generally alter maternal regional blood flow, particularly in the uterine circulation?"
        ),
        (
            "A learner claims that increased cardiac output is distributed equally to every maternal "
            "organ. Which alternative better reflects the regional vascular adaptation of pregnancy?"
        ),
    ),
    correct_answer=(
        "Flow increases in several maternal beds, with the uterine circulation showing the greatest regional rise"
    ),
    correct_rationale=(
        "Pregnancy augments multiple regional circulations, but the uterine vascular bed undergoes the "
        "most pronounced relative adaptation."
    ),
    explanation=(
        "Normal pregnancy increases cardiac output and augments flow in multiple regional beds, including "
        "the uterine, renal, splanchnic, pulmonary, and skin circulations. The redistribution is not uniform. "
        "The uterine circulation undergoes the greatest regional increase to support the developing placenta "
        "and fetus. This qualitative hierarchy is more defensible for this objective than memorizing a single "
        "percentage that varies with gestation and measurement method."
    ),
    distractors=(
        _d(
            "Uterine blood flow remains unchanged while all extra output goes to skeletal muscle",
            "The uterine vascular bed undergoes a major pregnancy adaptation rather than remaining unchanged.",
        ),
        _d(
            "Every maternal organ receives an identical proportional increase in blood flow",
            "Regional vascular adaptations differ substantially, so the additional output is not distributed uniformly.",
        ),
        _d(
            "Renal and skin flows fall as blood is diverted exclusively to the uterus",
            "Pregnancy augments several nonuterine beds as well as the uterine circulation.",
        ),
        _d(
            "Only pulmonary flow increases; systemic regional flows remain at baseline",
            "Systemic circulations including uterine and renal beds also show important increases.",
        ),
        _d(
            "The cerebral circulation necessarily has the greatest regional rise",
            "The particularly large regional adaptation described in normal pregnancy is uterine rather than necessarily cerebral.",
        ),
        _d(
            "Pregnancy lowers total cardiac output while preserving every regional flow",
            "Normal pregnancy raises cardiac output and reshapes regional perfusion rather than lowering total output.",
        ),
    ),
)


q017 = _build_triplet(
    number=17,
    subject="orthopedics",
    domain=("req-017-bone-tumors", "Bone tumors"),
    topic=("req-017-epiphyseal-lytic-lesions", "Epiphyseal lytic lesions"),
    concept=("req-017-giant-cell-tumor-pattern", "Giant cell tumor radiographic pattern"),
    objective=(
        "Recognize the text-described radiographic pattern of a giant cell tumor of bone as an "
        "eccentric epiphyseal lytic lesion extending toward subchondral bone in a skeletally mature patient."
    ),
    evidence_key="req-017-giant-cell-tumor-evidence",
    stems=(
        (
            "A skeletally mature adult has pain around the knee. The radiology report describes an "
            "eccentric expansile lytic lesion centered in the epiphysis, reaching the subchondral bone, "
            "without mineralized tumor matrix. Which pattern most strongly supports giant cell tumor?"
        ),
        (
            "Which text-only radiographic description is most characteristic of a conventional giant cell tumor of bone?"
        ),
        (
            "A lesion at the end of a long bone extends from the epiphysis into the metaphysis and approaches "
            "the articular cortex. It is eccentric and lytic, with no matrix mineralization or periosteal reaction "
            "unless a fracture is present. How should this pattern be classified?"
        ),
    ),
    correct_answer="An eccentric expansile epiphyseal lytic lesion extending to subchondral bone",
    correct_rationale=(
        "That epiphyseal, eccentric, purely lytic pattern reaching the articular subchondral region is "
        "characteristic of a conventional giant cell tumor."
    ),
    explanation=(
        "A conventional giant cell tumor of bone in a skeletally mature patient is typically an eccentric, "
        "expansile, lytic lesion centered in the epiphysis with metaphyseal extension and close approach to "
        "subchondral bone. Matrix mineralization is usually absent, and periosteal reaction is generally absent "
        "unless there is a pathologic fracture. This pattern narrows the differential but does not replace full "
        "imaging assessment and tissue diagnosis before definitive treatment."
    ),
    distractors=(
        _d(
            "A metaphyseal mixed sclerotic lesion with aggressive periosteal bone formation",
            "A metaphyseal matrix-producing aggressive lesion suggests a different primary bone tumor pattern.",
        ),
        _d(
            "A diaphyseal permeative lesion with a laminated periosteal reaction",
            "A diaphyseal permeative lesion with layered periosteal response is not the usual giant-cell-tumor pattern.",
        ),
        _d(
            "A small cortical nidus surrounded by dense reactive sclerosis",
            "A small nidus with marked reactive sclerosis is characteristic of osteoid osteoma rather than giant cell tumor.",
        ),
        _d(
            "A central metaphyseal cyst that remains remote from subchondral bone",
            "A central metaphyseal cyst lacks the typical eccentric epiphyseal extension of giant cell tumor.",
        ),
        _d(
            "A cartilage-capped exophytic projection continuous with the parent cortex and medulla",
            "An exophytic lesion with cortical and medullary continuity describes osteochondroma, not an epiphyseal lytic tumor.",
        ),
        _d(
            "A densely mineralized intramedullary lesion with no bone destruction",
            "Dense matrix mineralization without lysis conflicts with the usual purely lytic appearance of giant cell tumor.",
        ),
    ),
)


QUESTIONS = (
    *q001,
    *q002,
    *q003,
    *q004,
    *q005,
    *q006,
    *q007,
    *q008,
    *q009,
    *q010,
    *q011,
    *q012,
    *q013,
    *q014,
    *q015,
    *q016,
    *q017,
)

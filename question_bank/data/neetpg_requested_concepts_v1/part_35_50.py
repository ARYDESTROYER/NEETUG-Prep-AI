from __future__ import annotations

from question_bank.data.neetpg_mock_v1.schema import evidence
from question_bank.data.neetpg_requested_concepts_v1.builder import (
    DistractorSpec,
    RequestedConceptSpec,
    build_triplet,
)

EVIDENCE = (
    evidence(
        "req-035-hiv-window-evidence",
        "Clinical Testing Guidance for HIV",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/hivnexus/hcp/diagnosis-testing/index.html",
        (
            "Testing windows section: eclipse versus window period and the detection order "
            "of nucleic-acid, laboratory antigen/antibody, and antibody tests"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-036-neonatal-chlamydia-evidence",
        "Chlamydial Infections: STI Treatment Guidelines",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/std/treatment-guidelines/chlamydia.htm",
        (
            "Chlamydial infection among neonates and ophthalmia neonatorum sections: "
            "timing, diagnostic specimens, systemic treatment, and follow-up"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-037-leprosy-reaction-evidence",
        "Leprosy/Hansen Disease: Management of reactions and prevention of disabilities",
        "World Health Organization Regional Office for South-East Asia",
        "https://iris.who.int/bitstream/handle/10665/332022/9789290227595-eng.pdf?sequence=1",
        (
            "Section 33.1: recognition of type 1 reactions and neuritis, nerve-function "
            "assessment, and indications for corticosteroid treatment"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-038-horner-ptosis-evidence",
        "Muller's muscle-conjunctival resection procedure in the treatment of ptosis in Horner's syndrome",
        "Ophthalmic Surgery / PubMed",
        "https://pubmed.ncbi.nlm.nih.gov/2330204/",
        (
            "Abstract: phenylephrine-guided Muller muscle-conjunctival resection outcomes in six "
            "patients with Horner-related ptosis"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-039-tetanus-wound-evidence",
        "Clinical Guidance for Wound Management to Prevent Tetanus",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/tetanus/hcp/clinical-guidance/index.html",
        (
            "Wound classification, vaccination-status evaluation, and TIG assessment: "
            "clean minor wounds, complete primary series, and ten-year booster threshold"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-040-melanosis-coli-evidence",
        (
            "Pseudomelanosis coli, its relation to laxative use and association with "
            "colorectal neoplasms: A comprehensive review"
        ),
        "Journal of Digestive Diseases / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8171148/",
        (
            "Abstract, pathophysiology, and conclusion: brown colonic pigmentation, "
            "lipofuscin-laden macrophages, and association with anthraquinone laxatives"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-041-sydenham-evidence",
        "Treatments and Outcomes Among Patients with Sydenham Chorea: A Meta-Analysis",
        "JAMA Network Open / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC11022117/",
        (
            "Introduction and outcomes: Sydenham chorea as a neurologic manifestation of "
            "acute rheumatic fever and the limited observational treatment evidence"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-042-yuzpe-evidence",
        "Emergency Contraception: U.S. Selected Practice Recommendations",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/contraception/hcp/usspr/emergency-contraception.html",
        (
            "Emergency contraceptive pills section: current options and exact two-dose "
            "ethinyl-estradiol plus levonorgestrel Yuzpe schedule"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-043-jones-evidence",
        "Revision of the Jones Criteria for the Diagnosis of Acute Rheumatic Fever",
        "American Heart Association",
        (
            "https://www.heartuniversity.org/wp-content/uploads/"
            "aha-2015-statement-revision-of-the-jones-criteria-for-the-diagnosis-of-acute-rheumatic-fever.pdf"
        ),
        (
            "Risk-stratified joint manifestations: polyarthralgia remains a minor "
            "manifestation for low-risk populations"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-044-taysachs-evidence",
        "HEXA Disorders",
        "GeneReviews / NCBI Bookshelf",
        "https://www.ncbi.nlm.nih.gov/books/NBK1218/",
        (
            "Acute infantile Tay-Sachs presentation and molecular genetics: HEXA-related "
            "hexosaminidase A deficiency, GM2 accumulation, regression, and cherry-red macula"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-045-anticholinergic-evidence",
        "Toxidromes",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/nceh/hsb/elearning/toi/Mod6/Toxidromes_Chart-508.pdf",
        (
            "Anticholinergic row: dry flushed skin and mucosae, mydriasis, delirium, "
            "tachycardia, hyperthermia, and urinary retention"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-046-campylobacter-evidence",
        "Clinical Overview of Campylobacter",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/campylobacter/hcp/clinical-overview/index.html",
        (
            "Etiology, transmission, clinical features, and diagnosis: microaerophilic "
            "gram-negative Campylobacter jejuni, growth at 37-42 degrees Celsius, poultry "
            "association, and diarrheal illness"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-047-thyroid-eye-evidence",
        "Thyroid Eye Disease",
        "Missouri Medicine / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC9462910/",
        (
            "Extraocular muscle dysfunction and imaging: inferior and medial rectus are "
            "most often involved; tendon-sparing belly enlargement and movement restriction"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-048-angle-closure-evidence",
        "Acute Closed-Angle Glaucoma: An Ophthalmological Emergency",
        "Deutsches Arzteblatt International / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8841641/",
        (
            "Presentation and treatment: painful red eye with high pressure and shallow "
            "anterior chamber; urgent pressure reduction followed by mechanism-directed care"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-049-pachymetry-evidence",
        (
            "Central Corneal Thickness Measurements with Different Imaging Devices: Ultrasound "
            "Pachymetry, Noncontact Specular Microscopy, and Tono-Pachymetry"
        ),
        "Beyoglu Eye Journal / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8874255/",
        (
            "Introduction and methods: ultrasound pachymetry as a standard direct thickness "
            "measurement and the range of optical and noncontact CCT methods"
        ),
        verified_on="2026-07-17",
    ),
    evidence(
        "req-050-leiomyoma-evidence",
        "Uterine Fibroids",
        "American College of Obstetricians and Gynecologists",
        "https://www.acog.org/womens-health/faqs/uterine-fibroids",
        (
            "Definition, location, symptoms, examination and hysteroscopy: benign smooth-"
            "muscle growths that may project into the cavity and cause heavy bleeding"
        ),
        verified_on="2026-07-17",
    ),
)


def _d(text: str, rationale: str) -> DistractorSpec:
    return DistractorSpec(text=text, rationale=rationale)


SPECS = (
    RequestedConceptSpec(
        number=35,
        subject="microbiology",
        domain=("req-035-virology", "Clinical virology"),
        topic=("req-035-hiv-testing", "HIV diagnostic testing"),
        concept=("req-035-test-windows", "Assay-specific HIV testing windows"),
        objective=(
            "Compare HIV nucleic-acid, antigen/antibody, and antibody test windows without "
            "treating a single negative early test as definitive exclusion."
        ),
        evidence_key="req-035-hiv-window-evidence",
        stems=(
            (
                "A person presents soon after a possible HIV exposure. The clinician explains "
                "that different assays become reactive at different times. Which test type "
                "usually detects infection earliest when antiretroviral medicines are absent?"
            ),
            (
                "Three HIV assays are compared during very early infection: a nucleic-acid test, "
                "a laboratory antigen/antibody test, and an antibody-only test. Which ordering "
                "from earliest to latest usual detection is most accurate?"
            ),
            (
                "An early antibody test is nonreactive after a recent exposure, but clinical "
                "concern remains. Which principle best explains why selecting a more sensitive "
                "early assay and arranging follow-up may still be appropriate?"
            ),
        ),
        correct_answer=(
            "Nucleic-acid testing usually detects first, followed by laboratory antigen/antibody "
            "testing and then antibody-only testing"
        ),
        correct_rationale=(
            "CDC guidance describes this assay-dependent detection order and warns that every "
            "test type has its own window period."
        ),
        explanation=(
            "The HIV window period is assay-specific, not a single fixed interval. A nucleic-acid "
            "test can identify viral RNA before a laboratory combination assay detects p24 antigen "
            "or antibody, while antibody-only assays generally become reactive later. Timing, "
            "specimen type, and antiretroviral exposure all affect interpretation."
        ),
        distractors=(
            _d(
                "Antibody-only testing always detects first because antibodies appear immediately",
                "Antibodies require time to develop and therefore do not provide the earliest usual detection.",
            ),
            _d(
                "All three test types share one identical window period",
                "CDC explicitly distinguishes the windows of nucleic-acid, combination, and antibody assays.",
            ),
            _d(
                "A nonreactive early antibody test permanently excludes infection",
                "A result obtained within that assay's window cannot by itself provide permanent exclusion.",
            ),
            _d(
                "The eclipse period begins only after an antibody test becomes reactive",
                "The eclipse period is the earliest interval when no currently available diagnostic test detects infection.",
            ),
            _d(
                "A finger-stick antibody assay usually precedes a blood nucleic-acid assay",
                "Nucleic-acid testing generally detects infection before antibody-only point-of-care assays.",
            ),
            _d(
                "Test timing is irrelevant once a possible exposure is documented",
                "Elapsed time from exposure is essential to interpreting a nonreactive HIV result.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=36,
        subject="ophthalmology",
        domain=("req-036-paediatric-eye", "Paediatric ocular infection"),
        topic=("req-036-neonatal-conjunctivitis", "Neonatal conjunctivitis"),
        concept=("req-036-chlamydial-ophthalmia", "Chlamydial ophthalmia neonatorum"),
        objective=(
            "Recognize the usual timing and systemic treatment implications of neonatal "
            "chlamydial conjunctivitis while considering gonococcal coinfection."
        ),
        evidence_key="req-036-neonatal-chlamydia-evidence",
        stems=(
            (
                "A 9-day-old infant develops conjunctival discharge after birth to a parent whose "
                "prenatal chlamydia status is unknown. Which diagnosis and management principle "
                "best fit this timing?"
            ),
            (
                "A neonatal ocular swab is being collected for suspected chlamydial conjunctivitis. "
                "Which accompanying interpretation is most consistent with current STI guidance?"
            ),
            (
                "An infant younger than 30 days has conjunctivitis, and testing supports Chlamydia "
                "trachomatis. Which statement best captures why topical drops alone are insufficient?"
            ),
        ),
        correct_answer=(
            "Chlamydial ophthalmia commonly appears at 5-12 days and requires systemic, not "
            "topical-only, evaluation and treatment"
        ),
        correct_rationale=(
            "Perinatal chlamydia may involve several mucosal sites and can accompany pneumonia, "
            "so CDC guidance uses systemic therapy and follow-up."
        ),
        explanation=(
            "Chlamydia trachomatis conjunctivitis is usually recognized 5-12 days after birth. "
            "Evaluation should use a proper conjunctival cellular specimen, should also consider "
            "Neisseria gonorrhoeae, and should lead to age-appropriate systemic therapy with follow-up. "
            "Topical antibiotic therapy alone does not eradicate infection at other sites."
        ),
        distractors=(
            _d(
                "Chemical conjunctivitis is proven whenever symptoms begin after day five",
                "Timing alone does not prove a chemical cause, and day five to twelve supports chlamydial consideration.",
            ),
            _d(
                "Topical antibiotic drops alone reliably eradicate all neonatal chlamydial infection",
                "Topical-only treatment is inadequate because neonatal chlamydia is not limited to the ocular surface.",
            ),
            _d(
                "Chlamydial conjunctivitis cannot occur until after three months of age",
                "Neonatal conjunctivitis commonly appears within the first two weeks rather than after three months.",
            ),
            _d(
                "A swab of discharge alone is always sufficient for culture or DFA",
                "The sampled material should contain conjunctival cells rather than exudate alone for those methods.",
            ),
            _d(
                "Testing for gonorrhea is unnecessary once chlamydia is suspected",
                "CDC advises testing neonatal ocular specimens for gonorrhea as well as chlamydia.",
            ),
            _d(
                "Ocular prophylaxis at birth reliably prevents chlamydial ophthalmia",
                "Routine neonatal ocular prophylaxis does not prevent chlamydial conjunctivitis or pneumonia.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=37,
        subject="dermatology",
        domain=("req-037-infectious-dermatology", "Infectious dermatology"),
        topic=("req-037-leprosy", "Leprosy reactions"),
        concept=("req-037-type1-reaction", "Type 1 leprosy reaction and neuritis"),
        objective=(
            "Recognize a type 1 leprosy reaction as an inflammatory emergency requiring prompt "
            "nerve-function assessment rather than automatically labeling it treatment failure."
        ),
        evidence_key="req-037-leprosy-reaction-evidence",
        stems=(
            (
                "A person previously treated for leprosy develops acutely inflamed raised existing "
                "lesions with new tenderness along a peripheral nerve. Which interpretation should "
                "guide the first assessment?"
            ),
            (
                "During or after multidrug therapy, a patient develops sudden erythema and swelling "
                "of established leprosy patches plus weakness in the supplied muscles. What is the "
                "most important diagnostic framing?"
            ),
            (
                "A clinician is deciding whether new inflammatory skin changes after leprosy "
                "treatment represent relapse or an immune reaction. Which feature most strongly "
                "supports urgent reaction-focused evaluation?"
            ),
        ),
        correct_answer=(
            "A type 1 leprosy reaction with urgent sensory, motor, and nerve-tenderness assessment"
        ),
        correct_rationale=(
            "Type 1 reactions can occur during or after antimicrobial treatment and can rapidly "
            "damage nerves, so structured nerve-function assessment is time-critical."
        ),
        explanation=(
            "A type 1, or reversal, reaction is an acute inflammatory change in existing leprosy "
            "lesions and nerves. It may arise before, during, or after multidrug therapy and does not "
            "by itself prove antimicrobial failure. New weakness, sensory loss, or nerve pain demands "
            "prompt assessment because delayed control of neuritis can leave permanent disability."
        ),
        distractors=(
            _d(
                "Definite bacterial relapse that should be diagnosed from redness alone",
                "Inflammatory redness after therapy is not sufficient to establish microbiologic relapse.",
            ),
            _d(
                "A harmless cosmetic flare for which nerve testing can wait several months",
                "New nerve symptoms can progress to irreversible impairment and require prompt assessment.",
            ),
            _d(
                "Erythema nodosum leprosum proven solely by swelling of old plaques",
                "Inflammation of existing plaques with neuritis is characteristic of a type 1 reaction.",
            ),
            _d(
                "An allergic drug eruption that never affects peripheral nerve function",
                "A reactional leprosy state can directly involve nerves and cause motor or sensory loss.",
            ),
            _d(
                "Completion of multidrug therapy excludes every later immune reaction",
                "Leprosy reactions can occur after antimicrobial treatment has been completed.",
            ),
            _d(
                "Restarting antimicrobial therapy is the only assessment needed",
                "The immediate priority is documenting reaction severity and nerve function before tailored management.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=38,
        subject="ophthalmology",
        domain=("req-038-neuro-ophthalmology", "Neuro-ophthalmology"),
        topic=("req-038-horner", "Horner syndrome"),
        concept=("req-038-horner-ptosis", "Ptosis assessment in Horner syndrome"),
        objective=(
            "Relate mild Horner ptosis and preserved levator function to posterior ptosis repair "
            "options only after potentially serious causes have been evaluated."
        ),
        evidence_key="req-038-horner-ptosis-evidence",
        stems=(
            (
                "An adult with established, fully investigated Horner syndrome has stable mild "
                "visually symptomatic ptosis, good levator function, and improvement with a "
                "phenylephrine test. Which repair principle is most compatible with these findings?"
            ),
            (
                "A ptosis surgeon evaluates a stable Horner syndrome after the neurologic cause has "
                "been addressed. Mild lid droop improves after phenylephrine and levator excursion "
                "is normal. Which option best matches that phenotype?"
            ),
            (
                "Before choosing surgery for a patient with Horner-related lid droop, the team "
                "documents mild ptosis, preserved levator function, and adrenergic responsiveness. "
                "What conclusion is most appropriate?"
            ),
        ),
        correct_answer=(
            "Muller muscle-conjunctival resection is a possible repair for mild responsive ptosis "
            "with good levator function"
        ),
        correct_rationale=(
            "A posterior Muller muscle-conjunctival approach is used for selected mild ptosis with "
            "good levator function and a favorable phenylephrine response."
        ),
        explanation=(
            "Horner syndrome usually produces mild ptosis from sympathetic denervation while the "
            "levator remains functional. Once urgent causes of Horner syndrome have been excluded or "
            "treated, visually significant stable ptosis can be considered for individualized repair. "
            "Muller muscle-conjunctival resection is one option; it is not an automatic first step."
        ),
        distractors=(
            _d(
                "Immediate frontalis sling regardless of levator function",
                "A frontalis sling is generally reserved for poor levator function, which is not described here.",
            ),
            _d(
                "No etiologic investigation is needed when ptosis is mild",
                "New Horner syndrome can signal serious disease and its cause must be evaluated first.",
            ),
            _d(
                "Complete levator paralysis is the expected mechanism in Horner syndrome",
                "The levator is typically preserved; sympathetic loss affects the accessory Muller muscle.",
            ),
            _d(
                "Corneal transplantation corrects the sympathetic eyelid deficit",
                "Corneal surgery does not address the eyelid-elevation mechanism in Horner syndrome.",
            ),
            _d(
                "A posterior repair is chosen only when levator function is absent",
                "Posterior Muller muscle-conjunctival repair is considered when levator function is good.",
            ),
            _d(
                "Phenylephrine response proves that every cause of Horner syndrome is benign",
                "The test can inform lid-repair planning but does not determine the underlying neurologic cause.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=39,
        subject="community-medicine",
        domain=("req-039-immunization", "Immunization and prevention"),
        topic=("req-039-tetanus", "Tetanus wound prophylaxis"),
        concept=("req-039-clean-wound", "Clean minor wound booster decision"),
        objective=(
            "Apply the wound category, primary-series status, and elapsed time since the last "
            "tetanus-containing vaccine to decide on booster vaccination and TIG."
        ),
        evidence_key="req-039-tetanus-wound-evidence",
        stems=(
            (
                "An immunocompetent adult with a documented complete tetanus primary series has a "
                "clean superficial cut. The last tetanus-containing vaccine was 11 years ago. Which "
                "prophylaxis plan is appropriate under current CDC guidance?"
            ),
            (
                "A clean minor wound is treated in a person who completed the primary tetanus series; "
                "the record shows no booster for a decade. Which combination of vaccine and immune "
                "globulin is indicated?"
            ),
            (
                "Wound care has been completed for a small uncontaminated laceration. The patient is "
                "immunocompetent, has three or more prior tetanus-containing doses, and the most "
                "recent was more than ten years earlier. What should happen next?"
            ),
        ),
        correct_answer=(
            "Give an age-appropriate tetanus-containing booster; tetanus immune globulin is not "
            "indicated for a clean minor wound"
        ),
        correct_rationale=(
            "With a complete primary series, a clean minor wound triggers a booster at ten or more "
            "years, while TIG is never indicated for that wound category."
        ),
        explanation=(
            "Tetanus wound prophylaxis is a matrix, not a one-size-fits-all injection. After cleaning "
            "the wound, classify it and verify immunization. For a clean minor wound in someone with "
            "a complete primary series, vaccination is recommended when the last dose was at least "
            "ten years earlier, and tetanus immune globulin is not used."
        ),
        distractors=(
            _d(
                "Give tetanus immune globulin alone and omit active vaccination",
                "TIG is not indicated for clean minor wounds, whereas the overdue booster is indicated.",
            ),
            _d(
                "Give both immune globulin and a complete new three-dose primary series",
                "The primary series is already complete and the clean wound does not justify TIG.",
            ),
            _d(
                "Give prophylactic antibiotics specifically to prevent tetanus",
                "CDC does not recommend topical or systemic antibiotics solely for tetanus prevention.",
            ),
            _d(
                "No vaccine is needed because any completed primary series protects for life",
                "Protection is maintained with boosters, including at the ten-year threshold for clean wounds.",
            ),
            _d(
                "Delay all wound cleaning until antibody titres are measured",
                "Prompt cleaning is standard care and routine antibody titres are not required for this decision.",
            ),
            _d(
                "Administer immune globulin because more than five years have elapsed",
                "The five-year vaccine threshold applies to dirty or major wounds, not TIG for a clean minor wound.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=40,
        subject="pathology",
        domain=("req-040-gastro-pathology", "Gastrointestinal pathology"),
        topic=("req-040-colonic-pigment", "Colonic pigment disorders"),
        concept=("req-040-melanosis-coli", "Pseudomelanosis coli"),
        objective=(
            "Recognize pseudomelanosis coli as lipofuscin accumulation in macrophages associated "
            "most often with chronic anthraquinone stimulant-laxative exposure."
        ),
        evidence_key="req-040-melanosis-coli-evidence",
        stems=(
            (
                "Colonoscopy shows diffuse reticular brown pigmentation in a patient with chronic "
                "constipation. Biopsy demonstrates pigment-laden macrophages in the lamina propria. "
                "Which medication history best explains this pattern?"
            ),
            (
                "A colonic biopsy from a darkly pigmented mucosa contains macrophages filled with "
                "lipofuscin-like material rather than melanin. Which clinicopathologic diagnosis "
                "and exposure pairing is most likely?"
            ),
            (
                "During colonoscopy, pale polyps contrast against a diffusely brown colonic mucosa. "
                "The patient reports long-term self-treatment for constipation. Which mechanism "
                "best accounts for the background pigmentation?"
            ),
        ),
        correct_answer=(
            "Pseudomelanosis coli from chronic anthraquinone stimulant laxatives such as senna"
        ),
        correct_rationale=(
            "Anthraquinone exposure promotes epithelial apoptosis and leaves lipofuscin-containing "
            "macrophages that create the characteristic brown mucosa."
        ),
        explanation=(
            "Pseudomelanosis coli is a usually benign, often reversible brown pigmentation of the "
            "colonic mucosa. The deposited material is predominantly lipofuscin within lamina propria "
            "macrophages, produced after epithelial injury and apoptosis. It is classically associated "
            "with prolonged anthraquinone stimulant laxatives, including senna."
        ),
        distractors=(
            _d(
                "Psyllium causing iron deposition within crypt epithelial cells",
                "Bulk-forming psyllium is not the classic anthraquinone exposure and the pigment is not iron.",
            ),
            _d(
                "Lactulose causing true melanin production by colonic melanocytes",
                "The bowel does not become pigmented through laxative-induced melanocyte proliferation.",
            ),
            _d(
                "Polyethylene glycol causing copper accumulation in the submucosa",
                "Osmotic polyethylene glycol is not the classic cause and copper is not the pigment.",
            ),
            _d(
                "A short course of bran causing hemosiderin-laden macrophages",
                "Dietary fibre is not the classic exposure and pseudomelanosis pigment is lipofuscin.",
            ),
            _d(
                "Bisacodyl causing metastatic melanoma throughout normal mucosa",
                "The finding represents macrophage pigment rather than metastatic malignant melanocytes.",
            ),
            _d(
                "A single dose of magnesium hydroxide causing acute mucosal necrosis",
                "The pattern is linked to chronic exposure rather than one routine osmotic-laxative dose.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=41,
        subject="pediatrics",
        domain=("req-041-neurology", "Paediatric movement disorders"),
        topic=("req-041-poststreptococcal", "Post-streptococcal syndromes"),
        concept=("req-041-sydenham-chorea", "Sydenham chorea"),
        objective=(
            "Recognize Sydenham chorea as a neurologic manifestation of acute rheumatic fever and "
            "separate diagnosis from evidence-limited choices for symptomatic therapy."
        ),
        evidence_key="req-041-sydenham-evidence",
        stems=(
            (
                "A school-aged child develops flowing, purposeless movements, emotional lability, "
                "and motor impersistence several months after pharyngitis. Which diagnosis best "
                "unifies the delayed neurologic syndrome?"
            ),
            (
                "A child with evidence of prior group A streptococcal infection has irregular "
                "non-rhythmic movements that disappear during sleep and a milkmaid grip. Which "
                "acute-rheumatic-fever manifestation is this?"
            ),
            (
                "A movement disorder is being assessed in a patient with previous rheumatic carditis. "
                "The movements are rapid, unpredictable, and purposeless rather than sustained or "
                "rhythmic. Which diagnostic framing is most appropriate?"
            ),
        ),
        correct_answer="Sydenham chorea, a neurologic manifestation of acute rheumatic fever",
        correct_rationale=(
            "Delayed choreiform movements, motor impersistence, and behavioral change after "
            "streptococcal infection are characteristic of Sydenham chorea."
        ),
        explanation=(
            "Sydenham chorea is an immune-mediated neurologic manifestation of acute rheumatic fever. "
            "It often follows the infection by months and produces irregular purposeless movements, "
            "motor impersistence, hypotonia, and behavioral symptoms. Treatment evidence is largely "
            "observational, so an item should not imply that one symptomatic drug is universally superior."
        ),
        distractors=(
            _d(
                "A focal motor seizure with preserved repetitive rhythm",
                "Chorea is continuously variable and purposeless rather than a stereotyped rhythmic seizure.",
            ),
            _d(
                "Wilson disease proven by the history of pharyngitis alone",
                "The temporal post-streptococcal pattern and rheumatic features support Sydenham chorea instead.",
            ),
            _d(
                "Huntington disease with an acute childhood postinfectious onset",
                "Huntington disease is inherited and progressive, not a typical delayed post-streptococcal syndrome.",
            ),
            _d(
                "A simple motor tic because all movements are suppressible",
                "Sydenham movements are irregular and motor impersistence is prominent; they are not merely tics.",
            ),
            _d(
                "Parkinsonism caused by basal ganglia dopamine deficiency",
                "Parkinsonism produces bradykinesia and rigidity rather than flowing choreiform movement.",
            ),
            _d(
                "Tetany from hypocalcaemia presenting as carpopedal spasm",
                "Tetany causes sustained neuromuscular irritability rather than unpredictable purposeless movements.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=42,
        subject="obstetrics-gynaecology",
        domain=("req-042-contraception", "Contraception"),
        topic=("req-042-emergency-contraception", "Emergency contraception"),
        concept=("req-042-yuzpe", "Yuzpe combined-pill regimen"),
        objective=(
            "Identify the exact combined estrogen-progestin Yuzpe schedule while recognizing it "
            "as one option among newer emergency-contraception methods."
        ),
        evidence_key="req-042-yuzpe-evidence",
        stems=(
            (
                "A formulary lists the historical Yuzpe emergency-contraception method. Which "
                "hormones and dose schedule define that combined-pill regimen?"
            ),
            (
                "A learner must distinguish the Yuzpe regimen from levonorgestrel-only and "
                "ulipristal emergency contraception. Which description is specific to Yuzpe?"
            ),
            (
                "A table of emergency contraceptive pills contains one two-dose combined "
                "estrogen-progestin option. Which entry should be labelled the Yuzpe method?"
            ),
        ),
        correct_answer=(
            "Ethinyl estradiol 100 micrograms plus levonorgestrel 0.50 mg, repeated once after 12 hours"
        ),
        correct_rationale=(
            "CDC defines Yuzpe as two combined doses, each containing 100 micrograms of ethinyl "
            "estradiol and 0.50 mg of levonorgestrel, twelve hours apart."
        ),
        explanation=(
            "The Yuzpe regimen is the combined estrogen-progestin emergency contraceptive pill method: "
            "100 micrograms ethinyl estradiol plus 0.50 mg levonorgestrel, followed by the same dose "
            "12 hours later. It must not be confused with single-dose ulipristal, levonorgestrel-only "
            "regimens, or the copper intrauterine device."
        ),
        distractors=(
            _d(
                "Levonorgestrel 1.5 mg once without estrogen",
                "That is a levonorgestrel-only emergency contraceptive regimen rather than Yuzpe.",
            ),
            _d(
                "Ulipristal acetate 30 mg once",
                "Ulipristal is a selective progesterone-receptor modulator and is not the Yuzpe combination.",
            ),
            _d(
                "Ethinyl estradiol alone for five consecutive days",
                "Yuzpe combines estrogen with levonorgestrel in two doses rather than estrogen alone.",
            ),
            _d(
                "Desogestrel plus etonogestrel repeated every six hours",
                "Those agents and that schedule do not define the combined Yuzpe method.",
            ),
            _d(
                "Copper intrauterine device inserted as two oral doses",
                "A copper intrauterine device is a highly effective non-pill method and cannot be an oral regimen.",
            ),
            _d(
                "Mifepristone plus misoprostol as a routine Yuzpe schedule",
                "That combination is not the CDC definition of Yuzpe emergency contraception.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=43,
        subject="pediatrics",
        domain=("req-043-cardiology", "Paediatric cardiology"),
        topic=("req-043-rheumatic-fever", "Acute rheumatic fever"),
        concept=("req-043-jones-low-risk", "Low-risk Jones joint criteria"),
        objective=(
            "Apply population-risk stratification when classifying joint manifestations in the "
            "revised Jones criteria for acute rheumatic fever."
        ),
        evidence_key="req-043-jones-evidence",
        stems=(
            (
                "A patient is being evaluated for acute rheumatic fever in a population that meets "
                "the American Heart Association definition of low risk. Which joint manifestation "
                "is classified as a minor Jones criterion in this setting?"
            ),
            (
                "While applying the revised Jones criteria to a low-risk community, the clinician "
                "must place polyarthralgia in the correct category. How should it be classified?"
            ),
            (
                "A student compares the risk-stratified joint criteria for acute rheumatic fever. "
                "Which statement remains correct specifically for a low-risk population?"
            ),
        ),
        correct_answer="Polyarthralgia is a minor manifestation in a low-risk population",
        correct_rationale=(
            "In low-risk populations, polyarthritis is major, whereas polyarthralgia is retained "
            "as a minor manifestation in the revised Jones criteria."
        ),
        explanation=(
            "The revised Jones criteria deliberately classify joint findings differently by baseline "
            "population risk. For low-risk populations, migratory polyarthritis is a major criterion "
            "and polyarthralgia is minor. In moderate- or high-risk populations, monoarthritis or "
            "polyarthritis and polyarthralgia can enter broader major/minor definitions."
        ),
        distractors=(
            _d(
                "Polyarthralgia is always a major manifestation in every population",
                "Population risk changes the classification; low-risk polyarthralgia is a minor manifestation.",
            ),
            _d(
                "Carditis is a minor joint manifestation in low-risk populations",
                "Carditis is a major non-joint Jones manifestation rather than a minor joint finding.",
            ),
            _d(
                "Subcutaneous nodules become a minor criterion when population risk is low",
                "Subcutaneous nodules remain a major manifestation rather than moving to the minor list.",
            ),
            _d(
                "Monoarthralgia alone is the required major joint manifestation at low risk",
                "The low-risk major joint criterion is polyarthritis, not isolated monoarthralgia.",
            ),
            _d(
                "Joint manifestations are excluded if echocardiography is normal",
                "Normal echocardiography does not erase independently assessed Jones joint manifestations.",
            ),
            _d(
                "Population risk has no role in the revised Jones criteria",
                "The revision explicitly introduced different thresholds for low- and higher-risk populations.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=44,
        subject="biochemistry",
        domain=("req-044-metabolic", "Inherited metabolic disease"),
        topic=("req-044-lysosomal", "Lysosomal storage disorders"),
        concept=("req-044-taysachs", "Infantile Tay-Sachs disease"),
        objective=(
            "Connect infantile neuroregression, exaggerated startle, and a cherry-red macula with "
            "HEXA-related hexosaminidase A deficiency and GM2 accumulation."
        ),
        evidence_key="req-044-taysachs-evidence",
        stems=(
            (
                "An infant develops exaggerated startle, progressive weakness, loss of acquired "
                "motor skills, and a cherry-red macula. Which molecular defect best explains this "
                "clinical pattern?"
            ),
            (
                "A previously thriving infant plateaus at 7 months and then regresses. Fundoscopy "
                "shows a cherry-red macular spot without hepatosplenomegaly. Which enzyme-substrate "
                "pair is most closely associated with the disorder?"
            ),
            (
                "Genetic counselling is offered after a child is diagnosed with classic infantile "
                "Tay-Sachs disease. Which biochemical description should be used to explain the "
                "underlying lysosomal storage defect?"
            ),
        ),
        correct_answer="Deficient hexosaminidase A from HEXA variants, causing GM2 ganglioside accumulation",
        correct_rationale=(
            "HEXA-related loss of beta-hexosaminidase A prevents normal GM2 degradation and causes "
            "the classic progressive neurodegenerative phenotype."
        ),
        explanation=(
            "Classic infantile Tay-Sachs disease lies on the HEXA-disorder spectrum. Markedly reduced "
            "hexosaminidase A activity causes lysosomal accumulation of GM2 ganglioside in neurons, "
            "leading to exaggerated startle, developmental plateau followed by regression, visual "
            "decline, seizures, and the characteristic cherry-red macular appearance."
        ),
        distractors=(
            _d(
                "Deficient glucocerebrosidase causing glucocerebroside accumulation",
                "That enzyme-substrate pair describes Gaucher disease rather than Tay-Sachs disease.",
            ),
            _d(
                "Deficient sphingomyelinase causing sphingomyelin accumulation",
                "That biochemical defect describes acid sphingomyelinase deficiency, not HEXA disease.",
            ),
            _d(
                "Deficient alpha-galactosidase A causing globotriaosylceramide accumulation",
                "That X-linked enzyme defect causes Fabry disease rather than infantile Tay-Sachs.",
            ),
            _d(
                "Deficient iduronate sulfatase causing dermatan sulfate accumulation",
                "That defect causes Hunter syndrome and does not match the HEXA phenotype.",
            ),
            _d(
                "Deficient arylsulfatase A causing sulfatide accumulation",
                "That pair is associated with metachromatic leukodystrophy rather than Tay-Sachs.",
            ),
            _d(
                "Deficient homogentisate oxidase causing homogentisic acid accumulation",
                "That cytosolic pathway defect causes alkaptonuria, not a GM2 lysosomal disorder.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=45,
        subject="pharmacology",
        domain=("req-045-toxicology", "Clinical toxicology"),
        topic=("req-045-toxidromes", "Toxidrome recognition"),
        concept=("req-045-anticholinergic", "Anticholinergic toxidrome"),
        objective=(
            "Distinguish the anticholinergic toxidrome from sympathomimetic, cholinergic, opioid, "
            "and sedative syndromes by integrating skin, pupils, bowel sounds, and mental status."
        ),
        evidence_key="req-045-anticholinergic-evidence",
        stems=(
            (
                "A delirious patient has tachycardia, mydriasis, flushed dry skin, dry mucosae, "
                "urinary retention, and reduced bowel sounds after ingesting an unknown plant. "
                "Which toxidrome best fits the entire pattern?"
            ),
            (
                "Two agitated patients are tachycardic and have dilated pupils. One is profusely "
                "sweaty; the other is hot, dry, and has absent bowel sounds. Which syndrome is "
                "suggested by the second patient's dryness?"
            ),
            (
                "An overdose causes hallucinations, hyperthermia, dry flushed skin, mydriasis, and "
                "urinary retention. Which receptor-level mechanism most directly unifies these findings?"
            ),
        ),
        correct_answer="An anticholinergic toxidrome caused by muscarinic receptor blockade",
        correct_rationale=(
            "Central delirium together with peripheral anhidrosis, mydriasis, ileus, and urinary "
            "retention is the characteristic antimuscarinic pattern."
        ),
        explanation=(
            "Muscarinic blockade reduces sweating and secretions, impairs pupillary constriction, "
            "slows gut and bladder smooth muscle activity, and produces tachycardia. Central effects "
            "add agitation, delirium, or hallucinations. Sympathomimetic toxicity may also cause "
            "tachycardia and mydriasis, but sweating rather than marked dryness is a useful discriminator."
        ),
        distractors=(
            _d(
                "A sympathomimetic toxidrome with intense diaphoresis",
                "Sympathomimetic patients are typically sweaty, whereas antimuscarinic patients are characteristically dry.",
            ),
            _d(
                "A cholinergic toxidrome with excess secretions and diarrhoea",
                "Cholinergic excess produces wet secretions, miosis, and increased bowel activity, the opposite pattern.",
            ),
            _d(
                "An opioid toxidrome with miosis and respiratory depression",
                "Opioid toxicity classically causes small pupils and depressed respiration rather than dry delirium.",
            ),
            _d(
                "A sedative-hypnotic toxidrome with isolated central depression",
                "Sedative toxicity does not explain the full peripheral antimuscarinic pattern.",
            ),
            _d(
                "A serotonin syndrome defined by clonus and hyperreflexia",
                "Clonus and hyperreflexia are key serotonergic findings and are absent from this dry ileus pattern.",
            ),
            _d(
                "A muscarinic agonist syndrome with bronchorrhoea",
                "Muscarinic agonism increases secretions rather than producing dry skin and mucosae.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=46,
        subject="microbiology",
        domain=("req-046-bacteriology", "Clinical bacteriology"),
        topic=("req-046-enteric-pathogens", "Bacterial enteric infection"),
        concept=("req-046-campylobacter", "Campylobacter jejuni infection"),
        objective=(
            "Recognize Campylobacter jejuni from its curved microaerophilic gram-negative morphology, "
            "poultry association, growth temperature, and inflammatory diarrhoeal presentation."
        ),
        evidence_key="req-046-campylobacter-evidence",
        stems=(
            (
                "A patient develops fever, cramping abdominal pain, and bloody diarrhoea after eating "
                "undercooked poultry. The organism is a curved gram-negative microaerophile that "
                "grows well near 42 degrees Celsius. Which pathogen is most likely?"
            ),
            (
                "Stool culture requires a microaerophilic atmosphere and a higher incubation "
                "temperature for a fragile curved enteric bacillus. Which common human species "
                "best matches these laboratory clues?"
            ),
            (
                "A culture-independent stool test detects a Campylobacter species in a patient with "
                "inflammatory diarrhoea after poultry exposure. Which organism best matches the "
                "common curved, thermotolerant microaerophile in this setting?"
            ),
        ),
        correct_answer=(
            "Campylobacter jejuni, a curved microaerophilic gram-negative enteric pathogen often linked to poultry"
        ),
        correct_rationale=(
            "C. jejuni causes most human Campylobacter illness and fits the poultry exposure, "
            "inflammatory diarrhoea, microaerophilic growth, and thermotolerance clues."
        ),
        explanation=(
            "Campylobacter jejuni is the dominant cause of human campylobacteriosis. It is a fragile, "
            "curved gram-negative microaerophile adapted to the high body temperature of birds and is "
            "commonly acquired from contaminated poultry. Disease often includes fever, abdominal "
            "pain, and sometimes bloody diarrhoea; culture adds susceptibility and typing information."
        ),
        distractors=(
            _d(
                "Shigella dysenteriae, a straight nonmotile facultative bacillus",
                "Shigella can cause bloody diarrhoea but does not fit the curved thermophilic microaerophile profile.",
            ),
            _d(
                "Vibrio cholerae, an aquatic organism causing classic rice-water diarrhoea",
                "Vibrio differs in ecology and typically produces secretory rather than inflammatory bloody diarrhoea.",
            ),
            _d(
                "Bacillus cereus, a gram-positive spore-forming foodborne bacillus",
                "B. cereus has different morphology and causes toxin-mediated vomiting or watery diarrhoea.",
            ),
            _d(
                "Clostridioides difficile, an anaerobic spore-former linked to antibiotics",
                "C. difficile is not the curved microaerophilic poultry-associated organism described.",
            ),
            _d(
                "Enterotoxigenic Escherichia coli, a straight facultative rod",
                "ETEC commonly causes watery traveller's diarrhoea and lacks the distinctive growth requirements.",
            ),
            _d(
                "Staphylococcus aureus, a gram-positive coccus producing preformed toxin",
                "Staphylococcal food poisoning causes abrupt vomiting and does not match the culture morphology.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=47,
        subject="ophthalmology",
        domain=("req-047-orbit", "Orbital disease"),
        topic=("req-047-thyroid-eye", "Thyroid eye disease"),
        concept=("req-047-inferior-rectus", "Inferior rectus restriction in thyroid eye disease"),
        objective=(
            "Connect thyroid eye disease with tendon-sparing extraocular-muscle belly enlargement, "
            "especially inferior rectus fibrosis causing restricted elevation."
        ),
        evidence_key="req-047-thyroid-eye-evidence",
        stems=(
            (
                "A patient with thyroid eye disease has vertical diplopia and cannot elevate one eye. "
                "Orbital imaging shows fusiform enlargement of an extraocular muscle belly with "
                "relative tendon sparing. Which muscle abnormality best explains the movement deficit?"
            ),
            (
                "During upgaze, one eye remains hypotropic in a patient with restrictive thyroid "
                "orbitopathy. Which extraocular muscle is most likely fibrotic and unable to relax?"
            ),
            (
                "Computed tomography shows the classic tendon-sparing pattern of thyroid eye disease. "
                "If the inferior rectus is the dominant involved muscle, which motility change is "
                "most expected?"
            ),
        ),
        correct_answer="Fibrotic inferior rectus involvement causing restriction of elevation",
        correct_rationale=(
            "The inferior rectus is commonly affected in thyroid eye disease; restriction prevents "
            "normal relaxation during upgaze and leaves the eye hypotropic."
        ),
        explanation=(
            "Thyroid eye disease enlarges extraocular muscle bellies, often with relative sparing of "
            "the tendons. The inferior and medial recti are frequently involved. Fibrosis of the "
            "inferior rectus mechanically limits elevation and can create hypotropia and vertical "
            "diplopia; this is restriction, not paralysis of the elevator muscles."
        ),
        distractors=(
            _d(
                "Paralysis of the inferior rectus causing excessive depression",
                "The deficit is mechanical fibrosis and restriction, not loss of inferior-rectus innervation.",
            ),
            _d(
                "Fibrosis of the superior oblique causing isolated loss of adduction",
                "Superior-oblique pathology does not produce the classic thyroid-related elevation restriction described.",
            ),
            _d(
                "Lateral rectus denervation causing an isolated dilated pupil",
                "Lateral rectus palsy affects abduction and does not itself change pupillary size.",
            ),
            _d(
                "Complete oculomotor nerve palsy with ptosis and mydriasis",
                "A third-nerve palsy is neurogenic and differs from tendon-sparing restrictive orbitopathy.",
            ),
            _d(
                "Medial rectus fibrosis causing improved abduction",
                "Medial rectus fibrosis restricts abduction rather than improving it.",
            ),
            _d(
                "Superior rectus overaction causing unrestricted elevation",
                "The described hypotropia and impaired upgaze point to inferior-rectus restriction.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=48,
        subject="ophthalmology",
        domain=("req-048-glaucoma", "Glaucoma"),
        topic=("req-048-angle-closure", "Acute angle closure"),
        concept=("req-048-angle-crisis", "Recognition of acute angle-closure crisis"),
        objective=(
            "Recognize acute angle closure as an ophthalmic emergency and state the two-stage "
            "principle of rapid pressure reduction followed by correction of the mechanism."
        ),
        evidence_key="req-048-angle-closure-evidence",
        stems=(
            (
                "An older adult develops sudden severe unilateral eye pain, blurred vision with "
                "haloes, nausea, a red eye, corneal oedema, a mid-dilated sluggish pupil, and a "
                "shallow anterior chamber. Which diagnosis and priority best fit?"
            ),
            (
                "A patient in emergency care has very high intraocular pressure with a painful red "
                "eye and a closed anterior-chamber angle. Which overarching treatment sequence is "
                "most appropriate while ophthalmology assesses the exact mechanism?"
            ),
            (
                "A crowded anterior segment develops sudden trabecular obstruction and a rapid "
                "pressure rise. Which statement correctly captures both the emergency and its "
                "definitive mechanistic goal?"
            ),
        ),
        correct_answer=(
            "Acute angle-closure crisis: urgently lower intraocular pressure, then eliminate the "
            "responsible block or other closing mechanism"
        ),
        correct_rationale=(
            "Rapid pressure reduction protects the optic nerve and clears the cornea, after which "
            "mechanism-directed intervention prevents persistent or recurrent closure."
        ),
        explanation=(
            "Acute angle closure is an ophthalmic emergency characterized by abrupt painful visual "
            "loss, a red eye, corneal oedema, a shallow chamber, a mid-dilated pupil, and markedly "
            "raised pressure. Management principles are immediate pressure reduction and urgent "
            "ophthalmic treatment of the cause, commonly relief of pupillary block when present."
        ),
        distractors=(
            _d(
                "Simple conjunctivitis that can wait for routine review",
                "Conjunctivitis does not explain the shallow chamber, fixed pupil, corneal oedema, and high pressure.",
            ),
            _d(
                "Open-angle glaucoma that always presents with sudden severe pain",
                "Primary open-angle glaucoma is usually chronic and asymptomatic rather than an acute painful crisis.",
            ),
            _d(
                "Anterior uveitis proven by a mid-dilated pupil and very high pressure",
                "Uveitis more often causes a constricted irregular pupil and requires a different mechanism assessment.",
            ),
            _d(
                "Observe until corneal oedema clears without lowering pressure",
                "Delay risks irreversible optic-nerve injury; pressure reduction is urgent.",
            ),
            _d(
                "Treat nausea only because the ocular findings are secondary",
                "Nausea is a systemic response to the ocular emergency and symptomatic care alone is inadequate.",
            ),
            _d(
                "Use one identical definitive procedure for every secondary mechanism",
                "Definitive treatment depends on whether closure is pupillary-block or a different secondary mechanism.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=49,
        subject="ophthalmology",
        domain=("req-049-cornea", "Corneal assessment"),
        topic=("req-049-corneal-measurement", "Corneal measurements"),
        concept=("req-049-pachymetry", "Corneal pachymetry"),
        objective=(
            "Identify pachymetry as direct corneal-thickness measurement and distinguish ultrasound "
            "or optical thickness methods from keratometry, topography, and endothelial imaging."
        ),
        evidence_key="req-049-pachymetry-evidence",
        stems=(
            (
                "A refractive-surgery evaluation requires a direct measurement of central and "
                "minimum corneal thickness. Which investigation is designed for this purpose?"
            ),
            (
                "A glaucoma work-up needs central corneal thickness to contextualize applanation "
                "pressure. Which named measurement should be obtained rather than relying on "
                "corneal curvature alone?"
            ),
            (
                "An ultrasound probe or a non-contact optical device reports corneal thickness in "
                "micrometres. What is the generic name for this examination?"
            ),
        ),
        correct_answer="Corneal pachymetry using an ultrasound or validated optical thickness method",
        correct_rationale=(
            "Pachymetry is the direct measurement of corneal thickness; ultrasound remains a common "
            "method while several optical platforms also provide thickness data."
        ),
        explanation=(
            "Pachymetry means measuring corneal thickness. Contact ultrasound pachymetry is widely "
            "used, and optical coherence tomography, Scheimpflug tomography, or other validated "
            "platforms can also measure or map thickness. Keratometry measures curvature, topography "
            "principally maps anterior shape, and specular microscopy evaluates endothelial cells."
        ),
        distractors=(
            _d(
                "Keratometry alone, which directly measures stromal thickness",
                "Keratometry measures corneal curvature rather than direct tissue thickness.",
            ),
            _d(
                "Direct ophthalmoscopy, which maps the posterior corneal surface",
                "Ophthalmoscopy examines the fundus and is not a corneal thickness technique.",
            ),
            _d(
                "Gonioscopy, which reports central corneal thickness in micrometres",
                "Gonioscopy examines the anterior chamber angle rather than measuring central thickness.",
            ),
            _d(
                "Perimetry, which measures corneal thickness through visual fields",
                "Perimetry assesses visual-field function and provides no direct corneal thickness value.",
            ),
            _d(
                "Specular microscopy alone, whose primary output is corneal curvature",
                "Specular microscopy primarily images endothelial cell morphology and density, not curvature.",
            ),
            _d(
                "Retinoscopy, which directly measures pachymetric maps",
                "Retinoscopy evaluates refractive error and does not produce a corneal thickness map.",
            ),
        ),
    ),
    RequestedConceptSpec(
        number=50,
        subject="obstetrics-gynaecology",
        domain=("req-050-benign-gynaecology", "Benign gynaecology"),
        topic=("req-050-leiomyoma", "Uterine leiomyoma"),
        concept=("req-050-prolapsed-fibroid", "Prolapsed submucosal leiomyoma"),
        objective=(
            "Recognize a prolapsed pedunculated submucosal leiomyoma in a patient with heavy bleeding "
            "and a smooth firm mass protruding through the cervical canal."
        ),
        evidence_key="req-050-leiomyoma-evidence",
        stems=(
            (
                "A patient with heavy uterine bleeding has a smooth firm round mass protruding through "
                "the cervical os. Imaging shows that the mass arises from the uterine cavity on a "
                "pedicle. Which diagnosis is most likely?"
            ),
            (
                "Pelvic examination reveals a firm globular lesion within the vagina while the cervix "
                "can be identified around its stalk. The uterus contains other fibroids and bleeding "
                "is heavy. How should the protruding lesion be classified?"
            ),
            (
                "Hysteroscopy demonstrates a smooth-muscle tumour arising just beneath the endometrium, "
                "projecting into the cavity, and descending through the cervical canal. Which lesion "
                "best explains these findings?"
            ),
        ),
        correct_answer="A prolapsed pedunculated submucosal uterine leiomyoma",
        correct_rationale=(
            "A cavity-directed smooth-muscle fibroid can become pedunculated and descend through the "
            "cervix, producing a firm smooth mass and heavy bleeding."
        ),
        explanation=(
            "Uterine leiomyomas are benign smooth-muscle tumours whose symptoms depend strongly on "
            "size and location. A submucosal fibroid projects toward the endometrial cavity and may "
            "become pedunculated. When it descends through the cervical canal it can present as a "
            "smooth firm vaginal mass with heavy or irregular uterine bleeding."
        ),
        distractors=(
            _d(
                "A cervical ectropion forming a firm pedunculated uterine mass",
                "Ectropion is exposed endocervical epithelium and does not create a firm smooth-muscle mass.",
            ),
            _d(
                "A placental polyp two decades after the last pregnancy",
                "Remote pregnancy and the smooth-muscle uterine origin make retained placental tissue implausible.",
            ),
            _d(
                "Diffuse adenomyosis prolapsing through the cervical canal",
                "Adenomyosis is diffuse or focal myometrial disease and does not usually form this pedunculated mass.",
            ),
            _d(
                "A simple ovarian cyst passing through the cervical os",
                "An adnexal cyst cannot descend from the uterine cavity through the cervical canal.",
            ),
            _d(
                "A Bartholin cyst attached to the endometrial cavity",
                "Bartholin cysts arise at the posterolateral vaginal introitus, not from the uterus.",
            ),
            _d(
                "A hypertrophied cervix arising on an intracavitary stalk",
                "The cervix itself is not an intracavitary smooth-muscle tumour attached by a pedicle.",
            ),
        ),
    ),
)


QUESTIONS = tuple(question for spec in SPECS for question in build_triplet(spec))

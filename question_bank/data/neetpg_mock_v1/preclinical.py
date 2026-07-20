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
        "anat-middle-meningeal",
        "Neuroanatomy, Middle Meningeal Arteries",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK519545/",
        "Structure and Function; Clinical Significance: Epidural Hematoma",
    ),
    evidence(
        "anat-radial-nerve",
        "Radial Nerve Injury",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK537304/",
        "Anatomy and clinical localization after humeral shaft injury",
    ),
    evidence(
        "anat-recurrent-laryngeal",
        "Anatomy, Head and Neck, Larynx Recurrent Laryngeal Nerve",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK470179/",
        (
            "Nerves; Nerve Variation; Clinical Significance: recurrent laryngeal nerve course "
            "behind the thyroid, variable relation to the inferior thyroid artery, and vocal-cord "
            "paralysis after thyroid-surgery injury"
        ),
    ),
    evidence(
        "anat-tracheal-epithelium",
        "Anatomy and Physiology 2e: 22.1 Organs and Structures of the Respiratory System",
        "OpenStax, Rice University",
        (
            "https://openstax.org/books/anatomy-and-physiology-2e/pages/"
            "22-1-organs-and-structures-of-the-respiratory-system"
        ),
        (
            "Respiratory epithelium and Trachea: pseudostratified ciliated columnar epithelium; "
            "coordinated ciliary beating moves mucus and trapped debris toward the pharynx"
        ),
    ),
    evidence(
        "anat-neural-crest",
        "Embryology, Midgut",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK553156/",
        "Development: enteric nervous system formation from migrating neural crest cells",
    ),
    evidence(
        "anat-midgut-rotation",
        "Embryology, Midgut",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK553156/",
        "Development: 270-degree counterclockwise rotation around the superior mesenteric artery",
    ),
    evidence(
        "anat-glomerulus",
        "Histology, Kidney and Glomerulus",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK554544/",
        "Glomerular filtration barrier and podocyte foot processes",
    ),
    evidence(
        "phys-baroreceptors",
        "Physiology, Baroreceptors",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK538172/",
        "Function and Mechanism: response to an acute decrease in arterial pressure",
    ),
    evidence(
        "phys-acid-base",
        "Physiology, Acid Base Balance",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK507807/",
        "Organ Systems Involved and acid-base compensation",
    ),
    evidence(
        "phys-gfr-clearance",
        "Physiology, Glomerular Filtration Rate",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK500032/",
        "Function: renal clearance and filtration measurements",
    ),
    evidence(
        "phys-afterload",
        "Physiology, Afterload Reduction",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK493174/",
        "Function: an acute increase in afterload decreases stroke volume and increases end-systolic volume",
    ),
    evidence(
        "phys-oxygen-dissociation",
        "Anatomy and Physiology 2e: 22.5 Transport of Gases",
        "OpenStax, Rice University",
        "https://openstax.org/books/anatomy-and-physiology-2e/pages/22-5-transport-of-gases",
        (
            "Oxygen Dissociation from Hemoglobin: higher temperature, increased carbon dioxide and "
            "hydrogen ions, and BPG promote oxygen unloading"
        ),
    ),
    evidence(
        "phys-emphysema",
        "Chronic Obstructive Pulmonary Disease",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK559281/",
        (
            "Pathophysiology—Emphysema: loss of alveolar elastic recoil causes dynamic airway "
            "collapse during exhalation, gas trapping, and hyperinflation"
        ),
    ),
    evidence(
        "phys-primary-aldosteronism",
        "Primary Aldosteronism: An Endocrine Society Clinical Practice Guideline",
        "Endocrine Society",
        "https://www.endocrine.org/clinical-practice-guidelines/primary-aldosteronism-2",
        (
            "Essential Points and Recommendation 3: aldosterone production is autonomous of the "
            "suppressed renin-angiotensin system, and low renin is the diagnostic hallmark"
        ),
    ),
    evidence(
        "biochem-enzyme-kinetics",
        "Biochemistry, Proteins Enzymes",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK554481/",
        "Fundamentals: Michaelis-Menten kinetics and competitive inhibition",
    ),
    evidence(
        "biochem-urea-cycle",
        "Physiology, Urea Cycle",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK513323/",
        "Clinical Significance: ornithine transcarbamylase deficiency and orotic acid",
    ),
    evidence(
        "biochem-g6pd",
        "Glucose-6-Phosphate Dehydrogenase Deficiency",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK470315/",
        "Pathophysiology and Evaluation: NADPH-dependent antioxidant defense and oxidant hemolysis",
    ),
    evidence(
        "biochem-vitamin-b12",
        "Vitamin B12: Fact Sheet for Health Professionals",
        "US National Institutes of Health, Office of Dietary Supplements",
        "https://ods.od.nih.gov/factsheets/VitaminB12-HealthProfessional/",
        "Assessing Vitamin B12 Status: serum methylmalonic acid as a sensitive marker",
    ),
    evidence(
        "biochem-pah",
        "Phenylalanine Hydroxylase Deficiency",
        "NCBI Bookshelf / GeneReviews, University of Washington",
        "https://www.ncbi.nlm.nih.gov/books/NBK1504/",
        "Molecular genetics and biochemical pathway: phenylalanine hydroxylase and tetrahydrobiopterin",
    ),
    evidence(
        "biochem-huntington",
        "Huntington Disease",
        "NCBI Bookshelf / GeneReviews, University of Washington",
        "https://www.ncbi.nlm.nih.gov/books/NBK1305/",
        "Genetic Counseling: anticipation and paternal CAG-repeat instability",
    ),
    evidence(
        "biochem-mitochondrial",
        "Primary Mitochondrial Disorders Overview",
        "NCBI Bookshelf / GeneReviews, University of Washington",
        "https://www.ncbi.nlm.nih.gov/books/NBK1224/",
        "Genetic Counseling: maternal inheritance, heteroplasmy, and threshold effects",
    ),
    evidence(
        "pharm-pharmacokinetics",
        "Pharmacokinetics",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK557744/",
        "Bioavailability, clearance, volume of distribution, and half-life",
    ),
    evidence(
        "pharm-steady-state",
        "Steady State Concentration",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK553132/",
        "Definition and time to steady state during repeated administration",
    ),
    evidence(
        "pharm-pharmacodynamics",
        "Making Sense of Pharmacology: Inverse Agonism and Functional Selectivity",
        "International Journal of Neuropsychopharmacology / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC6165953/",
        (
            "What Is Inverse Agonism?: mutual receptor-occupancy exclusivity and competition by a "
            "partial agonist with lower intrinsic efficacy reduce a full agonist's response"
        ),
    ),
    evidence(
        "pharm-organophosphate",
        "Toxicological Profile for Ethion, Chapter 2",
        "US Agency for Toxic Substances and Disease Registry",
        "https://www.atsdr.cdc.gov/toxprofiles/tp152-c2.pdf",
        "Clinical management of organophosphate poisoning: atropine and pralidoxime",
    ),
    evidence(
        "pharm-acetaminophen",
        "ACMT Practice Statement: Duration of Intravenous Acetylcysteine Therapy following Acetaminophen Overdose (2026 update)",
        "American College of Medical Toxicology",
        (
            "https://www.acmt.net/news/acmt-practice-statement-duration-of-intravenous-"
            "acetylcysteine-therapy-following-acetaminophen-overdose-2026-update/"
        ),
        (
            "Approved January 2026, opening recommendations: administer intravenous NAC within eight "
            "hours for maximal efficacy and as soon as possible when presentation is later than eight hours"
        ),
    ),
    evidence(
        "pharm-hit",
        "American Society of Hematology 2018 Guidelines for Management of Venous Thromboembolism: Heparin-Induced Thrombocytopenia",
        "American Society of Hematology",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC6258919/",
        "Recommendations 3.1-3.2: discontinue heparin and initiate a non-heparin anticoagulant",
    ),
    evidence(
        "pharm-ace-inhibitor",
        "ACE Inhibitors",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK430896/",
        "Adverse Effects: dry cough from reduced bradykinin degradation",
    ),
    evidence(
        "pharm-aminoglycoside",
        "Aminoglycosides",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK541105/",
        "Pharmacokinetics, renal elimination, therapeutic monitoring, and nephrotoxicity",
    ),
    evidence(
        "pharm-warfarin",
        "Warfarin Drug Interactions",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK441964/",
        "Drug-drug interactions: CYP2C9 inhibition and increased anticoagulant effect",
    ),
    evidence(
        "pharm-sulfonylurea",
        "Factitious Hypoglycemia",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK542310/",
        "Treatment: octreotide with dextrose for persistent sulfonylurea-induced hypoglycemia",
    ),
    evidence(
        "pharm-local-anesthetic",
        "Local Anesthetic Systemic Toxicity Checklist",
        "American Society of Regional Anesthesia and Pain Medicine",
        "https://asra.com/docs/default-source/guidelines-articles/local-anesthetic-systemic-toxicity-rgb.pdf?sfvrsn=33b348e_2",
        "Checklist: early lipid emulsion therapy for local-anesthetic systemic toxicity",
    ),
    evidence(
        "pharm-vancomycin",
        "Vancomycin Injection: Full Prescribing Information",
        "US National Library of Medicine, DailyMed",
        "https://dailymed.nlm.nih.gov/dailymed/fda/fdaDrugXsl.cfm?setid=60bee69b-be70-412c-9e83-a24a0a8a5e7b",
        (
            "Dosage and Administration 2.3 and Warnings and Precautions 5.3: renal dose adjustment, "
            "serum-level and renal-function monitoring, and dose reduction or discontinuation after AKI"
        ),
    ),
    evidence(
        "path-apoptosis",
        "Apoptosis",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK499821/",
        "Anatomical Pathology: cell shrinkage, apoptotic bodies, and absent inflammation",
    ),
    evidence(
        "path-inflammation",
        "Pathology, Inflammation",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK534820/",
        "Acute inflammation and leukocyte recruitment",
    ),
    evidence(
        "path-iron",
        "Iron-Binding Capacity",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK559119/",
        "Clinical Significance: iron-deficiency pattern of low stores and increased TIBC",
    ),
    evidence(
        "path-minimal-change",
        "Minimal Change Disease",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK560639/",
        "Histopathology: normal light microscopy and diffuse podocyte foot-process effacement",
    ),
    evidence(
        "path-cancer-genetics",
        "Genetics of Colorectal Cancer (PDQ), Health Professional Version",
        "US National Cancer Institute",
        "https://www.cancer.gov/types/colorectal/hp/colorectal-genetics-pdq",
        "Familial adenomatous polyposis and APC-associated tumorigenesis",
    ),
    evidence(
        "path-breast-biomarkers",
        "Breast Cancer Treatment (PDQ), Health Professional Version",
        "US National Cancer Institute",
        "https://www.cancer.gov/types/breast/hp/breast-treatment-pdq",
        "Biomarker assessment: HER2 overexpression or ERBB2 amplification",
    ),
    evidence(
        "path-thyroid",
        "Papillary Thyroid Carcinoma",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK536943/",
        "Histopathology: papillary architecture and diagnostic nuclear morphology",
    ),
    evidence(
        "path-hodgkin",
        "Hodgkin Lymphoma",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK499969/",
        "Histopathology and immunophenotype of classical Hodgkin lymphoma",
    ),
    evidence(
        "path-granuloma",
        "Macrophage activation by armed CD4 TH1 cells",
        "NCBI Bookshelf / Garland Science",
        "https://www.ncbi.nlm.nih.gov/books/NBK27153/",
        "Sections 8-26 and 8-29: IFN-gamma-mediated macrophage activation and granulomas",
    ),
    evidence(
        "path-amyloid",
        "Amyloidosis",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK470285/",
        "Histopathology: Congo-red positivity and apple-green birefringence",
    ),
    evidence(
        "path-dic",
        "Disseminated Intravascular Coagulation",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK441834/",
        "Evaluation: platelet, PT, aPTT, fibrinogen, and fibrin-degradation findings",
    ),
    evidence(
        "path-transfusion",
        "Hemolytic Transfusion Reaction",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK448158/",
        "Pathophysiology: ABO incompatibility, complement, and acute intravascular hemolysis",
    ),
    evidence(
        "path-retinoblastoma",
        "Retinoblastoma Treatment (PDQ), Health Professional Version",
        "US National Cancer Institute",
        "https://www.cancer.gov/types/retinoblastoma/hp/retinoblastoma-treatment-pdq",
        "Heritable disease, germline RB1 variants, and bilateral early-onset tumors",
    ),
    evidence(
        "micro-staphylococcus",
        "Staphylococcus",
        "NCBI Bookshelf / University of Texas Medical Branch at Galveston",
        "https://www.ncbi.nlm.nih.gov/books/NBK8448/",
        (
            "Identification of Staphylococci in the Clinical Laboratory: clustered gram-positive "
            "cocci, catalase positivity, and coagulase as the traditional marker for S. aureus"
        ),
    ),
    evidence(
        "micro-mycobacterial-wall",
        "Mycobacteria and Nocardia",
        "NCBI Bookshelf / University of Texas Medical Branch at Galveston",
        "https://www.ncbi.nlm.nih.gov/books/NBK7812/",
        (
            "Mycobacterium tuberculosis Complex—Structure: the mycolic-acid-rich cell wall retains "
            "carbolfuchsin during acid-alcohol decolorization"
        ),
    ),
    evidence(
        "micro-listeria",
        "Listeria monocytogenes: the silent assassin",
        "Journal of Medical Microbiology / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC10963902/",
        (
            "Clinical presentation, Diagnosis, and Epidemiology: meningitis in older or "
            "immunocompromised hosts; small gram-positive rod with tumbling motility at "
            "20-25 degrees Celsius; growth at refrigeration temperature and association "
            "with refrigerated ready-to-eat meat"
        ),
    ),
    evidence(
        "micro-pseudomonas",
        "Pseudomonas",
        "NCBI Bookshelf / University of Texas Medical Branch at Galveston",
        "https://www.ncbi.nlm.nih.gov/books/NBK8326/",
        (
            "Clinical Manifestations and Diagnosis: invasive burn-wound infection; oxidase-positive "
            "non-lactose fermenter with pyocyanin/fluorescein pigment and a characteristic odor"
        ),
    ),
    evidence(
        "micro-cdiff",
        "Clostridioides difficile Infection",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK431054/",
        (
            "Pathophysiology: toxins A and B inactivate Rho-family pathways, damaging colonocytes, "
            "disrupting tight junctions, and causing antibiotic-associated colitis"
        ),
    ),
    evidence(
        "micro-hepatitis-b",
        "Clinical Testing and Diagnosis for Hepatitis B",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/hepatitis-b/hcp/diagnosis-testing/index.html",
        "Interpretation of HBsAg, anti-HBs, and total/IgM anti-HBc",
    ),
    evidence(
        "micro-hypersensitivity",
        "Type III Hypersensitivity Reaction",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK559122/",
        "Immune-complex deposition, complement consumption, and serum sickness",
    ),
    evidence(
        "micro-complement",
        "Complement Deficiency",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK557581/",
        "Terminal complement deficiency and recurrent Neisseria infection",
    ),
    evidence(
        "micro-digeorge",
        "DiGeorge Syndrome",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK549798/",
        "Thymic and parathyroid hypoplasia, T-cell deficiency, and 22q11.2 deletion",
    ),
    evidence(
        "micro-malaria",
        "Complement C1s cleaves PfEMP1 at interdomain conserved sites inhibiting Plasmodium falciparum cytoadherence",
        "Proceedings of the National Academy of Sciences / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8179237/",
        (
            "Significance and Introduction: surface PfEMP1 mediates endothelial cytoadhesion and "
            "sequestration of infected erythrocytes, contributing to microvascular obstruction and "
            "severe organ disease"
        ),
    ),
    evidence(
        "micro-amebiasis",
        "Amebiasis",
        "Clinics in Colon and Rectal Surgery / PubMed Central",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC2780147/",
        (
            "Pathogenesis: trophozoites may contain ingested erythrocytes, form flask-shaped colonic "
            "ulcers, and reach the liver through the portal circulation to cause an abscess"
        ),
    ),
    evidence(
        "micro-cysticercosis",
        "DPDx: Cysticercosis",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/dpdx/cysticercosis/index.html",
        (
            "Causal Agent, Life Cycle, and Clinical Presentation: ingestion of T. solium eggs leads "
            "to larval cysticerci with an invaginated scolex in tissue, including the CNS"
        ),
    ),
)


_GENERAL_ANATOMY = ("general-anatomy", "General Anatomy")
_EMBRYOLOGY = ("embryology", "Embryology")
_HISTOLOGY = ("histology", "Histology")
_ANAT_CLINICAL_TOPIC = ("anatomy-clinical-relations", "Clinically vulnerable structures")
_ANAT_CLINICAL_CONCEPT = (
    "anatomy-localize-vulnerable-structure",
    "Localize a vulnerable structure from the deficit or injury pattern",
)
_ANAT_CLINICAL_OBJECTIVE = (
    "Infer the injured neurovascular structure from a precise anatomical relation and the "
    "resulting clinical deficit."
)
_ANAT_HISTOLOGY_TOPIC = ("anatomy-epithelial-specialization", "Epithelial specialization")
_ANAT_HISTOLOGY_CONCEPT = (
    "anatomy-identify-specialized-epithelium",
    "Identify specialized epithelial cells from structure and function",
)
_ANAT_HISTOLOGY_OBJECTIVE = (
    "Relate a specialized epithelial cell's microscopic structure to its barrier, transport, "
    "or secretory function."
)
_ANAT_EMBRYOLOGY_TOPIC = (
    "anatomy-enteric-development",
    "Development of the enteric nervous system and midgut",
)
_ANAT_EMBRYOLOGY_CONCEPT = (
    "anatomy-explain-enteric-developmental-defect",
    "Explain an enteric disorder from neural-crest migration or midgut rotation",
)
_ANAT_EMBRYOLOGY_OBJECTIVE = (
    "Connect a neonatal intestinal presentation to the relevant neural-crest migration or "
    "midgut rotation event."
)

_GENERAL_PHYSIOLOGY = ("general-physiology", "General Physiology")
_PHYS_HOMEOSTASIS_TOPIC = ("physiology-homeostatic-responses", "Integrated homeostatic responses")
_PHYS_HOMEOSTASIS_CONCEPT = (
    "physiology-predict-feedback-response",
    "Predict a compensatory response from the initiating physiologic change",
)
_PHYS_HOMEOSTASIS_OBJECTIVE = (
    "Predict the direction of autonomic, gas-transport, or endocrine feedback responses after a "
    "defined perturbation."
)
_PHYS_QUANT_TOPIC = ("physiology-quantitative-renal-acid-base", "Renal and acid-base calculations")
_PHYS_QUANT_CONCEPT = (
    "physiology-calculate-compensation-or-clearance",
    "Calculate expected respiratory compensation or renal clearance",
)
_PHYS_QUANT_OBJECTIVE = (
    "Apply standard physiologic equations to distinguish appropriate compensation and quantify "
    "renal solute clearance."
)
_PHYS_MECHANICS_TOPIC = ("physiology-cardiorespiratory-mechanics", "Cardiorespiratory mechanics")
_PHYS_MECHANICS_CONCEPT = (
    "physiology-predict-pressure-flow-change",
    "Predict pressure-volume or airway-flow consequences of altered mechanics",
)
_PHYS_MECHANICS_OBJECTIVE = (
    "Infer how altered load or pressure relationships change ventricular volume or expiratory "
    "airflow."
)

_GENERAL_BIOCHEMISTRY = ("general-biochemistry", "General Biochemistry")
_GENETICS = ("genetics", "Genetics")
_BIOCHEM_MECHANISM_TOPIC = (
    "biochemistry-mechanism-interpretation",
    "Biochemical mechanism interpretation",
)
_BIOCHEM_MECHANISM_CONCEPT = (
    "biochemistry-infer-mechanism-from-marker",
    "Infer an enzyme or cofactor mechanism from kinetic or metabolite data",
)
_BIOCHEM_MECHANISM_OBJECTIVE = (
    "Use kinetic behavior or a discriminating metabolite to identify the affected biochemical "
    "mechanism."
)
_BIOCHEM_PATHWAY_TOPIC = ("biochemistry-inborn-pathway-defects", "Inborn metabolic pathway defects")
_BIOCHEM_PATHWAY_CONCEPT = (
    "biochemistry-localize-inborn-pathway-defect",
    "Localize an inborn metabolic defect from the trigger and accumulated metabolite",
)
_BIOCHEM_PATHWAY_OBJECTIVE = (
    "Integrate presentation, trigger, and metabolite pattern to localize a deficient enzyme or "
    "cofactor-dependent pathway."
)
_BIOCHEM_INHERITANCE_TOPIC = (
    "genetics-nonmendelian-patterns",
    "Dynamic and mitochondrial inheritance",
)
_BIOCHEM_INHERITANCE_CONCEPT = (
    "genetics-explain-variable-inheritance",
    "Explain variable expression through repeat instability or mitochondrial heteroplasmy",
)
_BIOCHEM_INHERITANCE_OBJECTIVE = (
    "Distinguish repeat-expansion anticipation from mitochondrial heteroplasmy when explaining "
    "variation within a family."
)

_GENERAL_PHARMACOLOGY = ("general-pharmacology", "General Pharmacology")
_PHARM_PK_TOPIC = ("pharmacology-quantitative-pk", "Quantitative pharmacokinetics")
_PHARM_PK_CONCEPT = (
    "pharmacology-calculate-exposure-or-steady-state",
    "Calculate bioavailability or time to steady state",
)
_PHARM_PK_OBJECTIVE = (
    "Use exposure and half-life data to calculate systemic bioavailability or time to near steady "
    "state."
)
_PHARM_MECH_TOPIC = ("pharmacology-mechanism-effect", "Mechanism-to-effect reasoning")
_PHARM_MECH_CONCEPT = (
    "pharmacology-predict-effect-from-target",
    "Predict a clinical effect from receptor or enzyme pharmacology",
)
_PHARM_MECH_OBJECTIVE = (
    "Predict efficacy or an adverse effect from intrinsic activity, target competition, or "
    "enzyme-mediated substrate accumulation."
)
_PHARM_ANTIDOTE_TOPIC = ("pharmacology-antidote-selection", "Time-critical antidote selection")
_PHARM_ANTIDOTE_CONCEPT = (
    "pharmacology-select-antidote-from-toxidrome",
    "Select an antidote from a toxidrome and exposure timeline",
)
_PHARM_ANTIDOTE_OBJECTIVE = (
    "Choose the immediately indicated antidote using the dominant toxidrome, toxic metabolite, "
    "and time since exposure."
)
_PHARM_ANTICOAG_TOPIC = (
    "pharmacology-anticoagulant-harm",
    "Anticoagulant complications and interactions",
)
_PHARM_ANTICOAG_CONCEPT = (
    "pharmacology-recognize-anticoagulant-harm",
    "Recognize and respond to anticoagulant-related harm",
)
_PHARM_ANTICOAG_OBJECTIVE = (
    "Identify immune or metabolic mechanisms of anticoagulant harm and the pharmacologically "
    "appropriate response."
)
_PHARM_RENAL_TOPIC = ("pharmacology-renal-antibiotic-pk", "Renal pharmacokinetics of antibiotics")
_PHARM_RENAL_CONCEPT = (
    "pharmacology-adjust-renally-cleared-antibiotic",
    "Adjust a renally cleared antibiotic when clearance falls",
)
_PHARM_RENAL_OBJECTIVE = (
    "Predict accumulation of a renally eliminated antibiotic and select the dosing or monitoring "
    "change that preserves exposure while limiting toxicity."
)
_PHARM_RESCUE_TOPIC = ("pharmacology-drug-toxicity-rescue", "Mechanism-directed rescue therapy")
_PHARM_RESCUE_CONCEPT = (
    "pharmacology-select-mechanism-directed-rescue",
    "Select rescue therapy for persistent drug-induced metabolic or cardiac toxicity",
)
_PHARM_RESCUE_OBJECTIVE = (
    "Select a mechanism-directed rescue treatment when supportive therapy alone permits recurrent "
    "or escalating drug toxicity."
)

_CYTOLOGY = ("cytology", "Cytology")
_PATH_ANATOMY = ("pathological-anatomy", "Pathological Anatomy")
_PATH_CELL_INJURY_TOPIC = (
    "pathology-cell-injury-inflammation",
    "Cell injury and inflammatory responses",
)
_PATH_CELL_INJURY_CONCEPT = (
    "pathology-identify-cellular-response",
    "Identify a cellular response from morphology and inflammatory signaling",
)
_PATH_CELL_INJURY_OBJECTIVE = (
    "Use morphology and leukocyte-signaling context to distinguish programmed cell death, acute "
    "recruitment, and granulomatous activation."
)
_PATH_HEME_TOPIC = ("pathology-hematologic-patterns", "Hematologic laboratory patterns")
_PATH_HEME_CONCEPT = (
    "pathology-interpret-hematologic-pattern",
    "Interpret an anemia, consumption, or immune-hemolysis pattern",
)
_PATH_HEME_OBJECTIVE = (
    "Integrate blood indices, coagulation studies, or transfusion timing to identify the underlying "
    "hematologic process."
)
_PATH_RENAL_TOPIC = ("pathology-renal-deposition", "Glomerular and deposition pathology")
_PATH_RENAL_CONCEPT = (
    "pathology-identify-renal-or-deposition-lesion",
    "Identify a lesion from microscopy and special staining",
)
_PATH_RENAL_OBJECTIVE = (
    "Match light, electron, or polarized-light findings to a glomerular or protein-deposition "
    "disorder."
)
_PATH_MOLECULAR_TOPIC = ("pathology-molecular-oncogenesis", "Molecular oncogenesis")
_PATH_MOLECULAR_CONCEPT = (
    "pathology-infer-driver-alteration",
    "Infer a driver alteration from hereditary pattern or biomarker testing",
)
_PATH_MOLECULAR_OBJECTIVE = (
    "Infer the relevant tumor-suppressor or oncogene alteration from inheritance, age, and "
    "molecular test findings."
)
_PATH_MORPH_TOPIC = ("pathology-tumor-morphology", "Diagnostic tumor morphology")
_PATH_MORPH_CONCEPT = (
    "pathology-diagnose-tumor-from-morphology",
    "Diagnose a tumor from defining morphology and immunophenotype",
)
_PATH_MORPH_OBJECTIVE = (
    "Recognize a neoplasm from its defining nuclear, cellular, or immunophenotypic features."
)

_GENERAL_MICROBIOLOGY = ("general-microbiology", "General Microbiology")
_IMMUNOLOGY = ("immunology", "Immunology")
_PARASITOLOGY = ("parasitology", "Parasitology")
_MICRO_PHENOTYPE_TOPIC = ("microbiology-bacterial-phenotypes", "Clinical bacterial phenotypes")
_MICRO_PHENOTYPE_CONCEPT = (
    "microbiology-identify-bacterium-from-phenotype",
    "Identify a bacterium from host setting, microscopy, and culture phenotype",
)
_MICRO_PHENOTYPE_OBJECTIVE = (
    "Identify a bacterial pathogen by integrating host risk, Gram morphology, and a discriminating "
    "culture or biochemical feature."
)
_MICRO_PATHOGENESIS_TOPIC = (
    "microbiology-structure-toxin-pathogenesis",
    "Structural and toxin-mediated pathogenesis",
)
_MICRO_PATHOGENESIS_CONCEPT = (
    "microbiology-link-structure-to-disease",
    "Link a microbial structural or toxin factor to disease expression",
)
_MICRO_PATHOGENESIS_OBJECTIVE = (
    "Connect a microbial cell-envelope feature or secreted toxin with its diagnostic or tissue "
    "effect."
)
_MICRO_IMMUNE_TOPIC = (
    "immunology-serology-hypersensitivity",
    "Serology and immune-complex disease",
)
_MICRO_IMMUNE_CONCEPT = (
    "immunology-interpret-antibody-complement-pattern",
    "Interpret an antibody or complement pattern in infection and hypersensitivity",
)
_MICRO_IMMUNE_OBJECTIVE = (
    "Use antigen, antibody, and complement findings to identify an infection phase or immune-complex "
    "mechanism."
)
_MICRO_DEFICIENCY_TOPIC = ("immunology-primary-deficiency", "Primary immunodeficiency patterns")
_MICRO_DEFICIENCY_CONCEPT = (
    "immunology-localize-primary-deficiency",
    "Localize a primary immune defect from the infection and lymphoid pattern",
)
_MICRO_DEFICIENCY_OBJECTIVE = (
    "Infer the missing immune component from recurrent organisms, lymphocyte profile, and associated "
    "developmental findings."
)
_MICRO_PARASITE_TOPIC = (
    "parasitology-tissue-invasive-disease",
    "Tissue-invasive parasitic disease",
)
_MICRO_PARASITE_CONCEPT = (
    "parasitology-identify-tissue-invasive-parasite",
    "Identify a tissue-invasive parasite from exposure and organ findings",
)
_MICRO_PARASITE_OBJECTIVE = (
    "Integrate exposure, microscopy or imaging, and organ involvement to identify a tissue-invasive "
    "parasite."
)


_QUESTIONS: tuple[QuestionSpec, ...] = (
    q(
        slug="anatomy-pterion-epidural-vessel",
        subject="anatomy",
        domain=_GENERAL_ANATOMY,
        topic=_ANAT_CLINICAL_TOPIC,
        concept=_ANAT_CLINICAL_CONCEPT,
        objective=_ANAT_CLINICAL_OBJECTIVE,
        stem=(
            "A young adult is briefly unconscious after a blow to the temple, becomes lucid, and "
            "then rapidly deteriorates. CT shows a biconvex extra-axial hematoma deep to a pterion "
            "fracture. Which structure was most likely torn?"
        ),
        options=(
            "Anterior division of the middle meningeal artery",
            "Superficial middle cerebral vein",
            "Superior sagittal sinus",
            "Anterior cerebral artery",
        ),
        correct=0,
        explanation=(
            "The pterion is a thin junction of frontal, parietal, temporal, and sphenoid bones. The "
            "anterior division of the middle meningeal artery runs against its inner surface, so a "
            "fracture can cause a rapidly expanding arterial epidural hematoma. Dural attachment at "
            "the sutures produces the classic biconvex shape."
        ),
        rationales=(
            "Correct: this artery is fixed against the inner table at the pterion and is the classic source of a traumatic epidural hematoma.",
            "Incorrect: cortical veins may contribute to other intracranial bleeds but are not the vessel classically vulnerable at the pterion.",
            "Incorrect: injury to this midline dural sinus would not be localized beneath a lateral pterion fracture.",
            "Incorrect: this intracerebral artery is not apposed to the inner table at the pterion.",
        ),
        evidence="anat-middle-meningeal",
        difficulty="0.42",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="anatomy-humeral-shaft-radial-lesion",
        subject="anatomy",
        domain=_GENERAL_ANATOMY,
        topic=_ANAT_CLINICAL_TOPIC,
        concept=_ANAT_CLINICAL_CONCEPT,
        objective=_ANAT_CLINICAL_OBJECTIVE,
        stem=(
            "After a midshaft humeral fracture, a patient cannot extend the wrist or the "
            "metacarpophalangeal joints. Elbow extension is preserved, and sensation is reduced over "
            "the dorsal first web space. Which nerve segment is injured?"
        ),
        options=(
            "Posterior interosseous nerve in the supinator",
            "Radial nerve in the radial groove",
            "Lower trunk of the brachial plexus",
            "Median nerve at the elbow",
        ),
        correct=1,
        explanation=(
            "The radial nerve lies in the radial groove along the humeral shaft and is vulnerable in "
            "shaft fractures. Injury there weakens wrist and finger extension and affects the "
            "superficial radial sensory territory, while branches to most of triceps arise proximally, "
            "preserving elbow extension."
        ),
        rationales=(
            "Incorrect: a posterior interosseous lesion is motor-only and would not reduce sensation in the dorsal first web space.",
            "Correct: this localization explains wrist drop, finger-extension weakness, preserved triceps, and superficial radial sensory loss.",
            "Incorrect: a lower-trunk lesion would prominently affect intrinsic hand muscles and medial forearm or hand sensation.",
            "Incorrect: median neuropathy does not produce wrist drop or dorsal first-web-space sensory loss.",
        ),
        evidence="anat-radial-nerve",
        difficulty="0.56",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="anatomy-thyroid-surgery-hoarseness",
        subject="anatomy",
        domain=_GENERAL_ANATOMY,
        topic=_ANAT_CLINICAL_TOPIC,
        concept=_ANAT_CLINICAL_CONCEPT,
        objective=_ANAT_CLINICAL_OBJECTIVE,
        stem=(
            "Immediately after thyroidectomy, a patient has a weak, breathy voice. Laryngoscopy "
            "shows one vocal fold fixed near the paramedian position. Which nerve was most likely "
            "injured while the inferior thyroid artery was being ligated?"
        ),
        options=(
            "Internal branch of the superior laryngeal nerve",
            "External branch of the superior laryngeal nerve",
            "Recurrent laryngeal nerve",
            "Glossopharyngeal nerve",
        ),
        correct=2,
        explanation=(
            "The recurrent laryngeal nerve ascends in the tracheoesophageal groove and has a close, "
            "variable relation to the inferior thyroid artery. It supplies every intrinsic laryngeal "
            "muscle except cricothyroid; unilateral injury therefore immobilizes a vocal fold and "
            "causes postoperative hoarseness."
        ),
        rationales=(
            "Incorrect: this branch supplies supraglottic sensation; its injury chiefly impairs the afferent cough reflex.",
            "Incorrect: this branch supplies cricothyroid, so injury mainly impairs pitch rather than fixing the fold.",
            "Correct: its course beside the inferior thyroid artery and broad motor supply explain the postoperative vocal-fold paralysis.",
            "Incorrect: this nerve supplies pharyngeal sensation and stylopharyngeus, not the intrinsic laryngeal muscles.",
        ),
        evidence="anat-recurrent-laryngeal",
        difficulty="0.54",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="anatomy-tracheal-epithelium-clearance",
        subject="anatomy",
        domain=_HISTOLOGY,
        topic=_ANAT_HISTOLOGY_TOPIC,
        concept=_ANAT_HISTOLOGY_CONCEPT,
        objective=_ANAT_HISTOLOGY_OBJECTIVE,
        stem=(
            "A bronchial biopsy from a long-term smoker shows replacement of the normal conducting "
            "airway lining by stratified squamous epithelium. Loss of which normal epithelial feature "
            "most directly impairs upward clearance of inhaled particles?"
        ),
        options=(
            "Apical microvilli on absorptive enterocytes",
            "Keratinized superficial cells",
            "Intercellular canaliculi between parietal cells",
            "Motile apical cilia on pseudostratified columnar cells",
        ),
        correct=3,
        explanation=(
            "Conducting airways are lined by pseudostratified ciliated columnar epithelium with mucus-"
            "secreting goblet cells. Coordinated ciliary beating moves trapped particles toward the "
            "pharynx. Squamous metaplasia improves resistance to injury but sacrifices this "
            "mucociliary-clearance function."
        ),
        rationales=(
            "Incorrect: enterocyte microvilli increase intestinal absorptive area and do not drive airway particle transport.",
            "Incorrect: keratinization is a protective specialization of skin, not the normal conducting airway.",
            "Incorrect: parietal-cell canaliculi support gastric acid secretion and are unrelated to respiratory clearance.",
            "Correct: ciliary motion propels the mucus layer and its trapped particles toward the pharynx.",
        ),
        evidence="anat-tracheal-epithelium",
        difficulty="0.45",
        seconds=60,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="anatomy-glomerular-podocyte",
        subject="anatomy",
        domain=_HISTOLOGY,
        topic=_ANAT_HISTOLOGY_TOPIC,
        concept=_ANAT_HISTOLOGY_CONCEPT,
        objective=_ANAT_HISTOLOGY_OBJECTIVE,
        stem=(
            "Electron microscopy of a renal corpuscle shows cells whose primary processes divide "
            "into interdigitating pedicels bridged by slit diaphragms. Which cell type is being "
            "described?"
        ),
        options=(
            "Podocyte",
            "Mesangial cell",
            "Macula densa cell",
            "Principal cell",
        ),
        correct=0,
        explanation=(
            "Podocytes form the visceral epithelial layer of Bowman's capsule. Their interdigitating "
            "foot processes cover glomerular capillaries, and slit diaphragms between pedicels are an "
            "essential component of the filtration barrier. Loss or effacement of these processes is "
            "associated with heavy proteinuria."
        ),
        rationales=(
            "Correct: podocyte pedicels and slit diaphragms form the outer cellular component of the glomerular filtration barrier.",
            "Incorrect: mesangial cells provide support and phagocytosis between capillary loops but do not form filtration slits.",
            "Incorrect: macula densa cells are specialized distal-tubular cells that sense luminal sodium chloride.",
            "Incorrect: principal cells line the collecting duct and regulate sodium, potassium, and water handling.",
        ),
        evidence="anat-glomerulus",
        difficulty="0.38",
        seconds=55,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="anatomy-hirschsprung-neural-crest",
        subject="anatomy",
        domain=_EMBRYOLOGY,
        topic=_ANAT_EMBRYOLOGY_TOPIC,
        concept=_ANAT_EMBRYOLOGY_CONCEPT,
        objective=_ANAT_EMBRYOLOGY_OBJECTIVE,
        stem=(
            "A term newborn fails to pass meconium and develops abdominal distension. Rectal biopsy "
            "shows no ganglion cells in either the submucosal or myenteric plexus. Failure of which "
            "embryologic process best explains this finding?"
        ),
        options=(
            "Recanalization of the hindgut lumen",
            "Caudal migration of neural crest cells into the bowel wall",
            "Partitioning of the cloaca by the urorectal septum",
            "Rotation of the stomach around its longitudinal axis",
        ),
        correct=1,
        explanation=(
            "Enteric ganglion cells derive from neural crest cells that migrate rostrocaudally along "
            "the developing gut. Failure of migration into a distal segment produces aganglionosis, "
            "tonic contraction, and functional obstruction characteristic of Hirschsprung disease."
        ),
        rationales=(
            "Incorrect: failed recanalization causes atresia or stenosis, not selective absence of enteric ganglion cells.",
            "Correct: absent neural-crest-derived ganglia in both enteric plexuses produces the aganglionic segment.",
            "Incorrect: abnormal cloacal partitioning produces anorectal or urogenital fistulous anomalies rather than enteric aganglionosis.",
            "Incorrect: gastric rotation determines stomach and vagal orientation, not distal bowel innervation.",
        ),
        evidence="anat-neural-crest",
        difficulty="0.48",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="anatomy-midgut-malrotation-axis",
        subject="anatomy",
        domain=_EMBRYOLOGY,
        topic=_ANAT_EMBRYOLOGY_TOPIC,
        concept=_ANAT_EMBRYOLOGY_CONCEPT,
        objective=_ANAT_EMBRYOLOGY_OBJECTIVE,
        stem=(
            "A neonate with bilious vomiting has a corkscrew configuration of the proximal small "
            "bowel, consistent with malrotation and midgut volvulus. Normal midgut development would "
            "have completed which movement?"
        ),
        options=(
            "A 90-degree clockwise rotation around the inferior mesenteric artery",
            "A 180-degree clockwise rotation around the celiac trunk",
            "A 270-degree counterclockwise rotation around the superior mesenteric artery",
            "A 360-degree counterclockwise rotation around the vitelline duct",
        ),
        correct=2,
        explanation=(
            "During physiologic herniation and return to the abdomen, the midgut undergoes a total "
            "270-degree counterclockwise rotation when viewed from the front. The superior mesenteric "
            "artery forms the axis. Incomplete rotation and fixation leave a narrow mesenteric base "
            "that predisposes to volvulus."
        ),
        rationales=(
            "Incorrect: the inferior mesenteric artery supplies hindgut derivatives and is not the axis of midgut rotation.",
            "Incorrect: the celiac trunk supplies foregut derivatives; neither the direction nor the degree is correct.",
            "Correct: normal midgut rotation totals 270 degrees counterclockwise around the superior mesenteric artery.",
            "Incorrect: the vitelline duct marks the loop apex but is not the vascular rotation axis, and the total is not 360 degrees.",
        ),
        evidence="anat-midgut-rotation",
        difficulty="0.44",
        seconds=60,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="physiology-hemorrhage-baroreflex",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_HOMEOSTASIS_TOPIC,
        concept=_PHYS_HOMEOSTASIS_CONCEPT,
        objective=_PHYS_HOMEOSTASIS_OBJECTIVE,
        stem=(
            "Immediately after an acute hemorrhage, arterial pressure falls before blood volume can "
            "be restored. Which combination is expected from the arterial baroreceptor reflex?"
        ),
        options=(
            "Increased carotid sinus firing with reduced sympathetic outflow",
            "Increased vagal outflow with arteriolar vasodilation",
            "Reduced renin release with increased venous capacitance",
            "Reduced baroreceptor firing with increased sympathetic outflow",
        ),
        correct=3,
        explanation=(
            "Reduced arterial stretch lowers firing from carotid-sinus and aortic-arch baroreceptors. "
            "Reduced input to the nucleus tractus solitarius releases sympathetic pathways from "
            "inhibition and reduces vagal influence, increasing heart rate, contractility, arteriolar "
            "resistance, and venous return."
        ),
        rationales=(
            "Incorrect: falling pressure decreases, rather than increases, stretch-receptor firing.",
            "Incorrect: compensation requires reduced vagal activity and vasoconstriction, not vasodilation.",
            "Incorrect: sympathetic renal stimulation increases renin, while venoconstriction decreases venous capacitance.",
            "Correct: decreased afferent firing initiates sympathetic tachycardia, inotropy, and vasoconstriction.",
        ),
        evidence="phys-baroreceptors",
        difficulty="0.48",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="physiology-winters-formula",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_QUANT_TOPIC,
        concept=_PHYS_QUANT_CONCEPT,
        objective=_PHYS_QUANT_OBJECTIVE,
        stem=(
            "Arterial blood gas values are pH 7.25, bicarbonate 12 mmol/L, and PCO2 26 mm Hg. Using "
            "the expected PCO2 = 1.5 x bicarbonate + 8 +/- 2 rule, how should the respiratory response "
            "be interpreted?"
        ),
        options=(
            "Appropriate respiratory compensation for metabolic acidosis",
            "Concurrent respiratory acidosis",
            "Concurrent respiratory alkalosis",
            "Primary respiratory acidosis with renal compensation",
        ),
        correct=0,
        explanation=(
            "The low pH and bicarbonate identify metabolic acidosis. Winter's formula gives an "
            "expected PCO2 of 1.5 x 12 + 8 = 26 mm Hg, with an approximate range of 24-28. The measured "
            "value is therefore appropriate compensation, with no additional respiratory disorder."
        ),
        rationales=(
            "Correct: the measured PCO2 exactly matches the calculated compensatory value.",
            "Incorrect: respiratory acidosis would raise PCO2 above the expected range.",
            "Incorrect: respiratory alkalosis would lower PCO2 below the expected range.",
            "Incorrect: the primary disturbance is the marked bicarbonate reduction, not carbon-dioxide retention.",
        ),
        evidence="phys-acid-base",
        difficulty="0.62",
        seconds=80,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="physiology-renal-clearance-calculation",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_QUANT_TOPIC,
        concept=_PHYS_QUANT_CONCEPT,
        objective=_PHYS_QUANT_OBJECTIVE,
        stem=(
            "A solute has a urine concentration of 80 mg/dL, plasma concentration of 2 mg/dL, and "
            "urine flow of 1 mL/min. What is its renal clearance?"
        ),
        options=("20 mL/min", "40 mL/min", "80 mL/min", "160 mL/min"),
        correct=1,
        explanation=(
            "Renal clearance is U x V / P. Substituting the values gives 80 mg/dL x 1 mL/min divided "
            "by 2 mg/dL = 40 mL/min. Matching concentration units cancel, leaving volume per unit time."
        ),
        rationales=(
            "Incorrect: 20 mL/min results from dividing once too many or halving the correct ratio.",
            "Correct: (80 x 1) / 2 equals 40 mL/min.",
            "Incorrect: this omits division by the plasma concentration.",
            "Incorrect: this multiplies rather than divides by the plasma concentration.",
        ),
        evidence="phys-gfr-clearance",
        difficulty="0.46",
        seconds=60,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="physiology-afterload-pressure-volume",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_MECHANICS_TOPIC,
        concept=_PHYS_MECHANICS_CONCEPT,
        objective=_PHYS_MECHANICS_OBJECTIVE,
        stem=(
            "In an isolated left ventricle with unchanged preload and contractility, aortic pressure "
            "is abruptly increased for the next beat. Which immediate pressure-volume change is most "
            "likely?"
        ),
        options=(
            "Reduced end-systolic volume with increased stroke volume",
            "Unchanged end-systolic volume with reduced end-diastolic volume",
            "Increased end-systolic volume with reduced stroke volume",
            "Increased end-diastolic volume with unchanged stroke volume",
        ),
        correct=2,
        explanation=(
            "A higher aortic pressure increases afterload. At unchanged contractility, the ventricle "
            "ejects less before reaching end systole, so end-systolic volume rises and stroke volume "
            "falls. End-diastolic volume was stipulated to be unchanged for this immediate beat."
        ),
        rationales=(
            "Incorrect: reduced end-systolic volume and increased stroke volume are expected with reduced afterload or increased contractility.",
            "Incorrect: afterload directly affects ejection and therefore end-systolic volume.",
            "Correct: greater resistance to ejection leaves more blood at end systole and lowers stroke volume.",
            "Incorrect: preload is fixed for this beat, and stroke volume is not preserved when afterload acutely rises.",
        ),
        evidence="phys-afterload",
        difficulty="0.58",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="physiology-right-shift-exercise",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_HOMEOSTASIS_TOPIC,
        concept=_PHYS_HOMEOSTASIS_CONCEPT,
        objective=_PHYS_HOMEOSTASIS_OBJECTIVE,
        stem=(
            "During intense exercise, active skeletal muscle becomes warmer and more acidic and "
            "produces more carbon dioxide. What is the net effect on hemoglobin in those capillaries?"
        ),
        options=(
            "A left shift with reduced P50 and reduced oxygen unloading",
            "A left shift with increased affinity caused by higher hydrogen-ion concentration",
            "No shift because temperature and carbon dioxide effects cancel",
            "A right shift with increased P50 and enhanced oxygen unloading",
        ),
        correct=3,
        explanation=(
            "Increased temperature, carbon dioxide, and hydrogen-ion concentration shift the "
            "oxyhemoglobin dissociation curve to the right. Hemoglobin affinity falls, P50 rises, and "
            "oxygen unloading is enhanced precisely where metabolic demand is greatest."
        ),
        rationales=(
            "Incorrect: reduced P50 indicates higher affinity, the opposite of the exercising-tissue response.",
            "Incorrect: increased hydrogen ions lower oxygen affinity through the Bohr effect.",
            "Incorrect: temperature, carbon dioxide, and acidity all favor the same rightward direction.",
            "Correct: the coordinated right shift facilitates oxygen delivery to active tissue.",
        ),
        evidence="phys-oxygen-dissociation",
        difficulty="0.40",
        seconds=55,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="physiology-emphysema-dynamic-compression",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_MECHANICS_TOPIC,
        concept=_PHYS_MECHANICS_CONCEPT,
        objective=_PHYS_MECHANICS_OBJECTIVE,
        stem=(
            "A patient with emphysema has marked flow limitation during forced expiration. Which "
            "change most directly promotes premature dynamic collapse of small airways?"
        ),
        options=(
            "Loss of elastic recoil and reduced tethering of noncartilaginous airways",
            "Increased elastic recoil pressure of the lung",
            "Reduced compliance of distal airspaces",
            "Increased radial traction from surrounding alveoli",
        ),
        correct=0,
        explanation=(
            "Emphysema destroys alveolar walls, reducing lung elastic recoil and the radial traction "
            "that normally holds small airways open. During forced expiration, pleural pressure can "
            "therefore exceed intraluminal pressure earlier along the airway, causing dynamic "
            "compression and flow limitation."
        ),
        rationales=(
            "Correct: loss of recoil and radial traction lets pleural pressure narrow small airways earlier during forced expiration.",
            "Incorrect: emphysema decreases elastic recoil; greater recoil would raise expiratory driving pressure.",
            "Incorrect: emphysematous lungs have increased, not reduced, compliance.",
            "Incorrect: increased radial traction would oppose airway collapse, not promote it.",
        ),
        evidence="phys-emphysema",
        difficulty="0.66",
        seconds=80,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="physiology-primary-aldosteronism-feedback",
        subject="physiology",
        domain=_GENERAL_PHYSIOLOGY,
        topic=_PHYS_HOMEOSTASIS_TOPIC,
        concept=_PHYS_HOMEOSTASIS_CONCEPT,
        objective=_PHYS_HOMEOSTASIS_OBJECTIVE,
        stem=(
            "A patient has autonomous aldosterone secretion, hypertension, hypokalemia, and metabolic "
            "alkalosis. Which renin-angiotensin measurement pattern is expected after sodium intake is "
            "adequate?"
        ),
        options=(
            "High renin and high angiotensin II",
            "Low renin and low angiotensin II",
            "High renin and low angiotensin II",
            "Low renin and high angiotensin II",
        ),
        correct=1,
        explanation=(
            "Autonomous aldosterone expands extracellular volume and raises arterial pressure. "
            "Negative feedback suppresses juxtaglomerular renin release, so angiotensin II also falls. "
            "This low-renin state distinguishes primary aldosteronism from secondary aldosterone "
            "elevation driven by renal hypoperfusion."
        ),
        rationales=(
            "Incorrect: this pattern supports renin-driven secondary hyperaldosteronism.",
            "Correct: volume expansion suppresses renin, which reduces downstream angiotensin II.",
            "Incorrect: high renin should generate, not suppress, angiotensin II unless ACE is inhibited.",
            "Incorrect: angiotensin II normally tracks renin and is not autonomously elevated here.",
        ),
        evidence="phys-primary-aldosteronism",
        difficulty="0.52",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="biochemistry-competitive-inhibition-kinetics",
        subject="biochemistry",
        domain=_GENERAL_BIOCHEMISTRY,
        topic=_BIOCHEM_MECHANISM_TOPIC,
        concept=_BIOCHEM_MECHANISM_CONCEPT,
        objective=_BIOCHEM_MECHANISM_OBJECTIVE,
        stem=(
            "An inhibitor resembles an enzyme's substrate and binds reversibly at the active site. "
            "When substrate concentration is made sufficiently high, the original maximal reaction "
            "velocity is reached. Which kinetic change is expected?"
        ),
        options=(
            "Decreased apparent Km and decreased Vmax",
            "Unchanged apparent Km and decreased Vmax",
            "Increased apparent Km and unchanged Vmax",
            "Unchanged apparent Km and unchanged Vmax",
        ),
        correct=2,
        explanation=(
            "A competitive inhibitor reduces apparent substrate affinity because more substrate is "
            "needed to reach half-maximal velocity, so apparent Km increases. Sufficient substrate "
            "outcompetes the inhibitor, allowing the same Vmax to be achieved."
        ),
        rationales=(
            "Incorrect: competitive inhibition does not increase apparent affinity or lower the attainable maximum velocity.",
            "Incorrect: a reduced Vmax with unchanged Km is the classic idealized pattern of pure noncompetitive inhibition.",
            "Correct: active-site competition raises apparent Km while excess substrate preserves Vmax.",
            "Incorrect: if both measures were unchanged, the inhibitor would have no detectable kinetic effect.",
        ),
        evidence="biochem-enzyme-kinetics",
        difficulty="0.51",
        seconds=65,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="biochemistry-otc-deficiency-pattern",
        subject="biochemistry",
        domain=_GENERAL_BIOCHEMISTRY,
        topic=_BIOCHEM_PATHWAY_TOPIC,
        concept=_BIOCHEM_PATHWAY_CONCEPT,
        objective=_BIOCHEM_PATHWAY_OBJECTIVE,
        stem=(
            "A 3-day-old boy develops poor feeding, tachypnea, lethargy, and marked hyperammonemia. "
            "Urinary orotic acid is increased, and plasma citrulline is low. Which enzyme deficiency "
            "best explains this pattern?"
        ),
        options=(
            "Carbamoyl-phosphate synthetase I",
            "Arginase",
            "Argininosuccinate synthetase",
            "Ornithine transcarbamylase",
        ),
        correct=3,
        explanation=(
            "Ornithine transcarbamylase deficiency blocks mitochondrial conversion of ornithine and "
            "carbamoyl phosphate to citrulline. Excess carbamoyl phosphate enters cytosolic pyrimidine "
            "synthesis, increasing orotic acid. The disorder is X-linked, making an affected newborn "
            "boy a characteristic presentation."
        ),
        rationales=(
            "Incorrect: CPS I deficiency causes hyperammonemia with low citrulline but does not provide excess carbamoyl phosphate for orotic-acid production.",
            "Incorrect: arginase deficiency causes hyperargininemia and commonly presents later with neurologic findings.",
            "Incorrect: argininosuccinate synthetase deficiency produces marked citrullinemia rather than low citrulline.",
            "Correct: OTC deficiency combines hyperammonemia, low citrulline, increased orotic acid, and X-linked inheritance.",
        ),
        evidence="biochem-urea-cycle",
        difficulty="0.62",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="biochemistry-g6pd-nadph-defense",
        subject="biochemistry",
        domain=_GENERAL_BIOCHEMISTRY,
        topic=_BIOCHEM_PATHWAY_TOPIC,
        concept=_BIOCHEM_PATHWAY_CONCEPT,
        objective=_BIOCHEM_PATHWAY_OBJECTIVE,
        stem=(
            "A man develops jaundice and dark urine after receiving an oxidant drug. The smear shows "
            "bite cells, and supravital staining reveals Heinz bodies. Deficient generation of which "
            "molecule makes his erythrocytes vulnerable?"
        ),
        options=("NADPH", "FADH2", "NADH", "ATP"),
        correct=0,
        explanation=(
            "G6PD is the rate-limiting enzyme of the pentose-phosphate pathway and generates NADPH. "
            "Erythrocytes require NADPH to maintain glutathione in its reduced form; reduced glutathione "
            "detoxifies peroxides. Oxidative stress therefore denatures hemoglobin into Heinz bodies "
            "and promotes membrane damage and hemolysis."
        ),
        rationales=(
            "Correct: NADPH maintains reduced glutathione, the erythrocyte's central defense against oxidant injury.",
            "Incorrect: FADH2 transfers electrons in mitochondria, which mature erythrocytes lack.",
            "Incorrect: erythrocytes generate NADH through glycolysis, but this does not replace the NADPH-dependent glutathione system.",
            "Incorrect: ATP supports membrane pumps, but the drug-triggered Heinz-body pattern specifically indicates impaired antioxidant reducing power.",
        ),
        evidence="biochem-g6pd",
        difficulty="0.50",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="biochemistry-b12-methylmalonic-marker",
        subject="biochemistry",
        domain=_GENERAL_BIOCHEMISTRY,
        topic=_BIOCHEM_MECHANISM_TOPIC,
        concept=_BIOCHEM_MECHANISM_CONCEPT,
        objective=_BIOCHEM_MECHANISM_OBJECTIVE,
        stem=(
            "A patient has macrocytic anemia, glossitis, impaired vibration sensation, and an elevated "
            "homocysteine concentration. Which additional laboratory result most strongly favors "
            "vitamin B12 deficiency over isolated folate deficiency?"
        ),
        options=(
            "Reduced serum methionine",
            "Elevated methylmalonic acid",
            "Elevated formiminoglutamate after histidine",
            "Reduced red-cell folate",
        ),
        correct=1,
        explanation=(
            "Vitamin B12 is required by methylmalonyl-CoA mutase, so deficiency increases "
            "methylmalonic acid. Both vitamin B12 and folate deficiencies can impair methionine "
            "synthesis and increase homocysteine, but isolated folate deficiency does not raise "
            "methylmalonic acid or usually cause the characteristic neurologic syndrome."
        ),
        rationales=(
            "Incorrect: methionine may fall in either folate or vitamin B12 deficiency and is not the best discriminator.",
            "Correct: methylmalonic acid accumulates when the vitamin-B12-dependent mutase reaction is impaired.",
            "Incorrect: increased FIGLU reflects impaired folate-dependent one-carbon transfer and is not specific for vitamin B12 deficiency.",
            "Incorrect: low red-cell folate supports folate deficiency rather than distinguishing vitamin B12 deficiency.",
        ),
        evidence="biochem-vitamin-b12",
        difficulty="0.55",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="biochemistry-pah-bh4-cofactor",
        subject="biochemistry",
        domain=_GENERAL_BIOCHEMISTRY,
        topic=_BIOCHEM_PATHWAY_TOPIC,
        concept=_BIOCHEM_PATHWAY_CONCEPT,
        objective=_BIOCHEM_PATHWAY_OBJECTIVE,
        stem=(
            "A newborn screen shows persistent hyperphenylalaninemia. Enzyme testing shows structurally "
            "normal phenylalanine hydroxylase but deficient activity because its required reducing "
            "cofactor cannot be regenerated. Which cofactor is involved?"
        ),
        options=(
            "Pyridoxal phosphate",
            "Biotin",
            "Tetrahydrobiopterin",
            "Tetrahydrofolate",
        ),
        correct=2,
        explanation=(
            "Phenylalanine hydroxylase converts phenylalanine to tyrosine using tetrahydrobiopterin "
            "(BH4). Defects in BH4 synthesis or regeneration can therefore cause "
            "hyperphenylalaninemia even when the hydroxylase protein is normal and may also impair "
            "other aromatic-amino-acid hydroxylases."
        ),
        rationales=(
            "Incorrect: pyridoxal phosphate supports many transamination and decarboxylation reactions but is not the PAH reducing cofactor.",
            "Incorrect: biotin transfers carbon dioxide in carboxylase reactions.",
            "Correct: BH4 donates reducing equivalents to phenylalanine hydroxylase and must be regenerated.",
            "Incorrect: tetrahydrofolate carries one-carbon units but does not directly support phenylalanine hydroxylation.",
        ),
        evidence="biochem-pah",
        difficulty="0.58",
        seconds=70,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="biochemistry-huntington-paternal-anticipation",
        subject="biochemistry",
        domain=_GENETICS,
        topic=_BIOCHEM_INHERITANCE_TOPIC,
        concept=_BIOCHEM_INHERITANCE_CONCEPT,
        objective=_BIOCHEM_INHERITANCE_OBJECTIVE,
        stem=(
            "A man developed Huntington disease at age 48. His son develops unequivocal symptoms at "
            "age 31 and has a longer HTT CAG repeat. Which event most directly explains this "
            "anticipation?"
        ),
        options=(
            "Somatic loss of the normal HTT allele in the son",
            "Methylation-mediated silencing of the maternal allele",
            "Unequal X-chromosome inactivation",
            "Repeat expansion during paternal gametogenesis",
        ),
        correct=3,
        explanation=(
            "Huntington disease results from an expanded CAG repeat. The repeat is unstable during "
            "transmission and can expand further, producing earlier onset in the next generation. This "
            "anticipation is particularly associated with paternal transmission because repeat "
            "instability occurs during spermatogenesis."
        ),
        rationales=(
            "Incorrect: Huntington disease is a dominant toxic-gain-of-function disorder, not a classic two-hit tumor-suppressor process.",
            "Incorrect: genomic imprinting is not the mechanism driving increasing HTT repeat length.",
            "Incorrect: HTT is autosomal, so X-inactivation cannot explain the pattern.",
            "Correct: paternal germline repeat expansion can lengthen the CAG tract and advance onset.",
        ),
        evidence="biochem-huntington",
        difficulty="0.54",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="biochemistry-mitochondrial-heteroplasmy",
        subject="biochemistry",
        domain=_GENETICS,
        topic=_BIOCHEM_INHERITANCE_TOPIC,
        concept=_BIOCHEM_INHERITANCE_CONCEPT,
        objective=_BIOCHEM_INHERITANCE_OBJECTIVE,
        stem=(
            "Two siblings inherit the same pathogenic mitochondrial-DNA variant from their mother, "
            "but one has severe encephalomyopathy and the other has mild exercise intolerance. Which "
            "principle best explains the difference?"
        ),
        options=(
            "Different proportions of mutant mitochondrial genomes crossing tissue-specific thresholds",
            "Random X-chromosome inactivation in skeletal muscle",
            "Paternal imprinting of the mitochondrial chromosome",
            "A two-hit loss of the normal mitochondrial allele",
        ),
        correct=0,
        explanation=(
            "Cells can contain mixtures of normal and mutant mitochondrial genomes, termed "
            "heteroplasmy. Replicative segregation produces different mutant loads among siblings and "
            "among tissues. Dysfunction appears when mutant load exceeds a tissue-specific threshold, "
            "so severity can vary despite the same named variant."
        ),
        rationales=(
            "Correct: heteroplasmy and threshold effects account for variable organ involvement and severity.",
            "Incorrect: mitochondrial DNA is not located on the X chromosome.",
            "Incorrect: human mitochondrial DNA is overwhelmingly maternally inherited, not controlled by paternal imprinting.",
            "Incorrect: the variability reflects mutant-load distribution, not a tumor-suppressor-style second hit.",
        ),
        evidence="biochem-mitochondrial",
        difficulty="0.55",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pharmacology-absolute-bioavailability",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_PK_TOPIC,
        concept=_PHARM_PK_CONCEPT,
        objective=_PHARM_PK_OBJECTIVE,
        stem=(
            "Equal 100-mg doses of a drug produce an oral area under the concentration-time curve of "
            "60 mg.h/L and an intravenous area of 120 mg.h/L. Assuming linear kinetics, what is the "
            "drug's absolute oral bioavailability?"
        ),
        options=("25%", "50%", "100%", "200%"),
        correct=1,
        explanation=(
            "For equal doses, absolute bioavailability is oral AUC divided by intravenous AUC. Thus, "
            "F = 60/120 = 0.50, or 50%. Intravenous administration is the reference because the entire "
            "dose reaches systemic circulation."
        ),
        rationales=(
            "Incorrect: 25% would require an oral AUC one quarter of the intravenous AUC.",
            "Correct: the dose-normalized AUC ratio is 60/120 = 0.50.",
            "Incorrect: 100% would require equal oral and intravenous dose-normalized AUCs.",
            "Incorrect: oral bioavailability cannot be inferred by inverting the AUC ratio to 200% here.",
        ),
        evidence="pharm-pharmacokinetics",
        difficulty="0.45",
        seconds=60,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-time-to-steady-state",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_PK_TOPIC,
        concept=_PHARM_PK_CONCEPT,
        objective=_PHARM_PK_OBJECTIVE,
        stem=(
            "A drug with first-order elimination has a half-life of 6 hours and is started by constant "
            "intravenous infusion without a loading dose. Approximately how long will it take to exceed "
            "90% of the eventual steady-state concentration?"
        ),
        options=("6 hours", "12 hours", "24 hours", "36 hours"),
        correct=2,
        explanation=(
            "During constant infusion, the fraction of steady state reached after n half-lives is "
            "1 - (1/2)^n. After four half-lives, the concentration is 93.75% of steady state. Four times "
            "6 hours is 24 hours."
        ),
        rationales=(
            "Incorrect: after one half-life the concentration is only 50% of steady state.",
            "Incorrect: after two half-lives the concentration is 75% of steady state.",
            "Correct: four half-lives gives 93.75%, so 24 hours exceeds 90%.",
            "Incorrect: six half-lives approaches 98.4%, but waiting 36 hours is not necessary to exceed 90%.",
        ),
        evidence="pharm-steady-state",
        difficulty="0.51",
        seconds=70,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-partial-agonist-displacement",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_MECH_TOPIC,
        concept=_PHARM_MECH_CONCEPT,
        objective=_PHARM_MECH_OBJECTIVE,
        stem=(
            "A receptor partial agonist is added while a full agonist is producing a near-maximal "
            "response at the same receptor. The measured response falls. Which property best explains "
            "this result?"
        ),
        options=(
            "The partial agonist increases the number of spare receptors",
            "The partial agonist irreversibly destroys unoccupied receptors",
            "The partial agonist accelerates synthesis of the full agonist",
            "The partial agonist occupies receptors but has lower intrinsic efficacy",
        ),
        correct=3,
        explanation=(
            "A partial agonist binds the same receptor but produces less effect per occupied receptor "
            "than a full agonist. In the presence of the full agonist it competes for occupancy, so "
            "replacing full-agonist binding with lower-efficacy signaling reduces the net response."
        ),
        rationales=(
            "Incorrect: changing spare-receptor number is not the acute competitive mechanism described.",
            "Incorrect: partial agonism does not imply irreversible receptor destruction.",
            "Incorrect: accelerating full-agonist synthesis would tend to oppose, not explain, the fall in response.",
            "Correct: shared receptor occupancy combined with lower intrinsic efficacy makes the partial agonist functionally antagonistic in this setting.",
        ),
        evidence="pharm-pharmacodynamics",
        difficulty="0.58",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pharmacology-organophosphate-muscarinic-antidote",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_ANTIDOTE_TOPIC,
        concept=_PHARM_ANTIDOTE_CONCEPT,
        objective=_PHARM_ANTIDOTE_OBJECTIVE,
        stem=(
            "A farm worker arrives after insecticide exposure with miosis, profuse bronchial "
            "secretions, wheeze, bradycardia, fasciculations, and weakness. Which drug should be "
            "titrated immediately to reverse the life-threatening muscarinic manifestations?"
        ),
        options=("Atropine", "Pralidoxime", "Physostigmine", "Glycopyrrolate only"),
        correct=0,
        explanation=(
            "Atropine competitively blocks muscarinic acetylcholine receptors and is rapidly titrated "
            "to drying of pulmonary secretions and improved ventilation. Pralidoxime is also indicated "
            "early to reactivate acetylcholinesterase and address nicotinic weakness, but it does not "
            "replace immediate atropinization for bronchorrhea and bradycardia."
        ),
        rationales=(
            "Correct: atropine directly antagonizes the muscarinic effects threatening ventilation and circulation.",
            "Incorrect as the single best immediate answer: pralidoxime complements atropine and is especially important for nicotinic toxicity.",
            "Incorrect: physostigmine inhibits acetylcholinesterase and would worsen cholinergic excess.",
            "Incorrect: glycopyrrolate has peripheral antimuscarinic activity but atropine is the standard rapidly titrated antidote in systemic organophosphate poisoning.",
        ),
        evidence="pharm-organophosphate",
        difficulty="0.46",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-delayed-acetaminophen-nac",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_ANTIDOTE_TOPIC,
        concept=_PHARM_ANTIDOTE_CONCEPT,
        objective=_PHARM_ANTIDOTE_OBJECTIVE,
        stem=(
            "A patient reports a single potentially toxic acetaminophen ingestion 10 hours ago. The "
            "acetaminophen concentration will not be available for another 2 hours. What is the most "
            "appropriate immediate pharmacologic action?"
        ),
        options=(
            "Wait for the concentration before treating",
            "Start N-acetylcysteine while awaiting the concentration",
            "Give activated charcoal as the only treatment",
            "Administer fomepizole as routine monotherapy",
        ),
        correct=1,
        explanation=(
            "N-acetylcysteine is most effective when started within 8 hours, but benefit persists after "
            "that window. When a potentially toxic ingestion occurred more than 8 hours earlier and a "
            "level will be delayed, treatment should begin empirically rather than allowing additional "
            "NAPQI-mediated injury while awaiting results."
        ),
        rationales=(
            "Incorrect: delaying therapy further can reduce protection when the reported dose is potentially toxic.",
            "Correct: empiric N-acetylcysteine is indicated after a delayed presentation while definitive testing is pending.",
            "Incorrect: charcoal is time-sensitive and does not replenish glutathione or neutralize NAPQI after this delay.",
            "Incorrect: fomepizole is not routine replacement monotherapy for N-acetylcysteine in acetaminophen poisoning.",
        ),
        evidence="pharm-acetaminophen",
        difficulty="0.62",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-hit-nonheparin-anticoagulation",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_ANTICOAG_TOPIC,
        concept=_PHARM_ANTICOAG_CONCEPT,
        objective=_PHARM_ANTICOAG_OBJECTIVE,
        stem=(
            "On day 7 of unfractionated heparin therapy, a patient's platelet count falls by 60% and "
            "ultrasound shows a new proximal deep-vein thrombosis. Which treatment is most appropriate "
            "while confirmatory testing is arranged?"
        ),
        options=(
            "Continue heparin and transfuse platelets",
            "Stop heparin and begin warfarin alone immediately",
            "Stop all heparin and begin a non-heparin anticoagulant such as argatroban",
            "Stop anticoagulation until the platelet count normalizes",
        ),
        correct=2,
        explanation=(
            "The timing, magnitude of platelet fall, and new thrombosis strongly suggest immune "
            "heparin-induced thrombocytopenia. All heparin exposure should stop and therapeutic "
            "non-heparin anticoagulation should begin because the disorder is markedly prothrombotic. "
            "Warfarin is deferred until platelet recovery because early monotherapy can worsen "
            "microvascular thrombosis."
        ),
        rationales=(
            "Incorrect: continued heparin drives the immune process, and routine platelet transfusion may add thrombotic risk.",
            "Incorrect: early warfarin monotherapy can cause rapid protein-C depletion and venous limb gangrene.",
            "Correct: immediate heparin cessation plus a non-heparin anticoagulant treats the ongoing thrombotic risk.",
            "Incorrect: simply withholding anticoagulation leaves a high risk of new or progressive thrombosis.",
        ),
        evidence="pharm-hit",
        difficulty="0.64",
        seconds=80,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pharmacology-ace-inhibitor-cough",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_MECH_TOPIC,
        concept=_PHARM_MECH_CONCEPT,
        objective=_PHARM_MECH_OBJECTIVE,
        stem=(
            "Three weeks after starting enalapril, a patient develops a persistent dry cough without "
            "fever, wheeze, or radiographic abnormality. Accumulation of which mediator most directly "
            "accounts for this adverse effect?"
        ),
        options=("Angiotensin II", "Aldosterone", "Renin", "Bradykinin"),
        correct=3,
        explanation=(
            "Angiotensin-converting enzyme is also kininase II, which degrades bradykinin and related "
            "peptides in the lung. ACE inhibition reduces that degradation, allowing bradykinin to "
            "accumulate and irritate airway sensory pathways. Angiotensin-receptor blockers do not "
            "inhibit bradykinin breakdown and are less likely to cause cough."
        ),
        rationales=(
            "Incorrect: ACE inhibition reduces formation of angiotensin II.",
            "Incorrect: aldosterone generally falls with ACE inhibition and does not cause the characteristic cough.",
            "Incorrect: renin may rise through loss of feedback, but it is not the airway-irritating mediator.",
            "Correct: impaired bradykinin degradation is the principal mechanism of ACE-inhibitor cough.",
        ),
        evidence="pharm-ace-inhibitor",
        difficulty="0.42",
        seconds=55,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pharmacology-gentamicin-renal-decline",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_RENAL_TOPIC,
        concept=_PHARM_RENAL_CONCEPT,
        objective=_PHARM_RENAL_OBJECTIVE,
        stem=(
            "A patient receiving gentamicin develops an acute fall in glomerular filtration rate. "
            "Cultures still require aminoglycoside therapy. Which change best addresses the expected "
            "pharmacokinetic consequence?"
        ),
        options=(
            "Lengthen the dosing interval or reduce dosing using measured concentrations",
            "Increase each dose because tissue penetration will fall",
            "Shorten the interval to prevent a low peak concentration",
            "Add probenecid to increase tubular exposure",
        ),
        correct=0,
        explanation=(
            "Aminoglycosides are eliminated predominantly by glomerular filtration. Reduced renal "
            "clearance prolongs half-life and promotes accumulation, especially high trough exposure "
            "associated with nephrotoxicity. Dose or interval should therefore be adjusted using renal "
            "function and measured drug concentrations while preserving an effective peak."
        ),
        rationales=(
            "Correct: concentration-guided interval extension or dose reduction compensates for reduced clearance.",
            "Incorrect: empirically increasing the dose worsens accumulation and toxicity risk.",
            "Incorrect: a shorter interval raises trough exposure when elimination is already impaired.",
            "Incorrect: increasing renal exposure is undesirable in aminoglycoside-associated nephrotoxicity.",
        ),
        evidence="pharm-aminoglycoside",
        difficulty="0.56",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-warfarin-tmp-smx-interaction",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_ANTICOAG_TOPIC,
        concept=_PHARM_ANTICOAG_CONCEPT,
        objective=_PHARM_ANTICOAG_OBJECTIVE,
        stem=(
            "A patient stable on warfarin develops an unexpectedly high INR several days after "
            "starting trimethoprim-sulfamethoxazole. Which mechanism most directly increases the "
            "anticoagulant effect?"
        ),
        options=(
            "Induction of CYP2C9 metabolism of S-warfarin",
            "Inhibition of CYP2C9 metabolism of S-warfarin",
            "Activation of vitamin K epoxide reductase",
            "Increased hepatic synthesis of factor II",
        ),
        correct=1,
        explanation=(
            "S-warfarin is the more potent enantiomer and is substantially metabolized by CYP2C9. "
            "Trimethoprim-sulfamethoxazole can inhibit this pathway, increasing warfarin exposure and "
            "the INR; altered intestinal vitamin K production may add to the interaction. Close INR "
            "monitoring and dose adjustment are therefore needed."
        ),
        rationales=(
            "Incorrect: enzyme induction would accelerate clearance and tend to lower the INR.",
            "Correct: reduced CYP2C9 clearance raises active S-warfarin exposure.",
            "Incorrect: activating vitamin K recycling would oppose warfarin and lower the INR.",
            "Incorrect: increased clotting-factor synthesis would reduce, not amplify, anticoagulation.",
        ),
        evidence="pharm-warfarin",
        difficulty="0.59",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-sulfonylurea-octreotide",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_RESCUE_TOPIC,
        concept=_PHARM_RESCUE_CONCEPT,
        objective=_PHARM_RESCUE_OBJECTIVE,
        stem=(
            "A child accidentally ingests a sulfonylurea. Despite intravenous dextrose, symptomatic "
            "hypoglycemia recurs repeatedly with inappropriately high insulin and C-peptide. Which drug "
            "best prevents further insulin release?"
        ),
        options=("Glucagon infusion", "Diazoxide only after discharge", "Octreotide", "Metformin"),
        correct=2,
        explanation=(
            "Dextrose corrects glucose transiently but can stimulate additional insulin release from "
            "sulfonylurea-sensitized beta cells. Octreotide, a somatostatin analogue, suppresses insulin "
            "secretion and is used with dextrose to prevent recurrent hypoglycemia. Observation remains "
            "necessary because sulfonylurea effects may be prolonged."
        ),
        rationales=(
            "Incorrect: glucagon can transiently raise glucose but may also stimulate insulin and does not reliably prevent recurrence.",
            "Incorrect: delayed outpatient treatment is unsafe in recurrent symptomatic poisoning.",
            "Correct: octreotide inhibits beta-cell insulin release and interrupts the dextrose-insulin recurrence cycle.",
            "Incorrect: metformin lowers hepatic glucose output and has no rescue role here.",
        ),
        evidence="pharm-sulfonylurea",
        difficulty="0.67",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pharmacology-bupivacaine-lipid-rescue",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_RESCUE_TOPIC,
        concept=_PHARM_RESCUE_CONCEPT,
        objective=_PHARM_RESCUE_OBJECTIVE,
        stem=(
            "Soon after a bupivacaine peripheral nerve block, a patient develops circumoral numbness, "
            "a seizure, hypotension, and a wide-complex ventricular arrhythmia. Standard airway and "
            "resuscitation measures are begun. Which specific therapy should be given promptly?"
        ),
        options=(
            "Intravenous sodium nitroprusside",
            "Oral activated charcoal",
            "Intramuscular glucagon",
            "Intravenous lipid emulsion",
        ),
        correct=3,
        explanation=(
            "This is local-anesthetic systemic toxicity, with early neurologic excitation followed by "
            "cardiovascular sodium-channel blockade. Intravenous lipid emulsion is a specific rescue "
            "therapy and should be initiated early alongside modified resuscitation. It helps sequester "
            "lipophilic anesthetic and supports myocardial energy handling and contractility."
        ),
        rationales=(
            "Incorrect: a potent vasodilator would worsen hypotension and does not treat local-anesthetic toxicity.",
            "Incorrect: the drug was injected, and charcoal cannot address rapid systemic toxicity.",
            "Incorrect: glucagon is useful in selected beta-blocker toxicity, not the standard specific rescue for bupivacaine toxicity.",
            "Correct: lipid emulsion is central to the treatment checklist for severe local-anesthetic systemic toxicity.",
        ),
        evidence="pharm-local-anesthetic",
        difficulty="0.64",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pharmacology-vancomycin-acute-kidney-injury",
        subject="pharmacology",
        domain=_GENERAL_PHARMACOLOGY,
        topic=_PHARM_RENAL_TOPIC,
        concept=_PHARM_RENAL_CONCEPT,
        objective=_PHARM_RENAL_OBJECTIVE,
        stem=(
            "A patient receiving intermittent intravenous vancomycin develops acute kidney injury. A "
            "pre-dose concentration is markedly above target, but treatment for a susceptible serious "
            "gram-positive infection must continue. Which principle should guide the next dose?"
        ),
        options=(
            "Withhold or extend the interval and redose using measured exposure and renal function",
            "Give the scheduled dose because vancomycin is eliminated hepatically",
            "Double the dose to overcome reduced glomerular filtration",
            "Switch to oral vancomycin to maintain systemic concentrations",
        ),
        correct=0,
        explanation=(
            "Systemic vancomycin is eliminated primarily by the kidneys, so acute loss of filtration "
            "reduces clearance and raises exposure. A supratherapeutic pre-dose concentration supports "
            "withholding or extending the interval and redosing from measured concentration trends plus "
            "evolving renal function. Oral vancomycin has poor systemic bioavailability."
        ),
        rationales=(
            "Correct: exposure-guided interval extension or temporary withholding prevents further accumulation while allowing rational redosing.",
            "Incorrect: vancomycin is predominantly renally eliminated, not cleared by hepatic metabolism.",
            "Incorrect: doubling the dose would worsen excessive exposure and nephrotoxicity risk.",
            "Incorrect: oral vancomycin acts mainly within the gut and does not substitute for systemic therapy.",
        ),
        evidence="pharm-vancomycin",
        difficulty="0.58",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pathology-apoptotic-cell-morphology",
        subject="pathology",
        domain=_CYTOLOGY,
        topic=_PATH_CELL_INJURY_TOPIC,
        concept=_PATH_CELL_INJURY_CONCEPT,
        objective=_PATH_CELL_INJURY_OBJECTIVE,
        stem=(
            "A biopsy after withdrawal of a growth signal shows scattered shrunken cells with dense "
            "eosinophilic cytoplasm, fragmented chromatin, membrane-bound bodies, and no surrounding "
            "neutrophilic response. Which process is occurring?"
        ),
        options=("Coagulative necrosis", "Apoptosis", "Pyroptosis", "Liquefactive necrosis"),
        correct=1,
        explanation=(
            "Apoptosis is programmed, caspase-mediated cell death. Cells shrink, chromatin condenses "
            "and fragments, and membrane-bound apoptotic bodies are rapidly phagocytosed. Preservation "
            "of membrane integrity and efficient clearance explain the absence of a prominent "
            "inflammatory response."
        ),
        rationales=(
            "Incorrect: coagulative necrosis affects contiguous tissue, preserves ghost outlines initially, and elicits inflammation.",
            "Correct: isolated cell shrinkage, apoptotic bodies, and little inflammation are defining features.",
            "Incorrect: pyroptosis is lytic, inflammasome-linked cell death that releases inflammatory contents.",
            "Incorrect: liquefactive necrosis produces enzymatic digestion and tissue cavitation rather than discrete membrane-bound bodies.",
        ),
        evidence="path-apoptosis",
        difficulty="0.44",
        seconds=60,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pathology-leukocyte-rolling-selectins",
        subject="pathology",
        domain=_CYTOLOGY,
        topic=_PATH_CELL_INJURY_TOPIC,
        concept=_PATH_CELL_INJURY_CONCEPT,
        objective=_PATH_CELL_INJURY_OBJECTIVE,
        stem=(
            "In an inflamed postcapillary venule, neutrophils form transient low-affinity contacts and "
            "roll along activated endothelium before firm adhesion. Which adhesion-molecule family is "
            "most directly responsible for this rolling step?"
        ),
        options=("Integrins", "Cadherins", "Selectins", "Immunoglobulin heavy chains"),
        correct=2,
        explanation=(
            "Endothelial E- and P-selectin bind sialylated carbohydrate ligands on leukocytes to form "
            "weak, rapidly reversible contacts that produce rolling. Chemokine signaling then activates "
            "leukocyte integrins, enabling firm adhesion to ICAM and VCAM before transmigration."
        ),
        rationales=(
            "Incorrect: activated integrins mediate firm adhesion after chemokine signaling, not the initial rolling interaction.",
            "Incorrect: cadherins primarily mediate stable cell-cell junctions and are not the key rolling molecules.",
            "Correct: selectin-carbohydrate interactions are weak and reversible, producing leukocyte rolling.",
            "Incorrect: antibody heavy chains are not endothelial adhesion molecules in leukocyte recruitment.",
        ),
        evidence="path-inflammation",
        difficulty="0.48",
        seconds=60,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pathology-iron-deficiency-indices",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_HEME_TOPIC,
        concept=_PATH_HEME_CONCEPT,
        objective=_PATH_HEME_OBJECTIVE,
        stem=(
            "A patient with chronic occult blood loss has microcytosis and an increased red-cell "
            "distribution width. Which iron-study pattern is most likely before treatment?"
        ),
        options=(
            "High ferritin, low TIBC, high transferrin saturation",
            "Normal ferritin, normal TIBC, normal transferrin saturation",
            "High ferritin, high TIBC, high transferrin saturation",
            "Low ferritin, high TIBC, low transferrin saturation",
        ),
        correct=3,
        explanation=(
            "Absolute iron deficiency depletes storage iron, lowering ferritin. The liver increases "
            "transferrin production, raising total iron-binding capacity, while limited serum iron "
            "lowers transferrin saturation. This contrasts with inflammatory iron restriction, in which "
            "ferritin is usually preserved or increased and TIBC is low."
        ),
        rationales=(
            "Incorrect: high ferritin and low TIBC fit inflammatory iron sequestration better than absolute deficiency.",
            "Incorrect: normal indices do not support depleted stores in established blood-loss iron deficiency.",
            "Incorrect: simultaneous high stores and high saturation indicate iron excess rather than deficiency.",
            "Correct: low storage iron, compensatory increased transferrin, and low saturation form the classic pattern.",
        ),
        evidence="path-iron",
        difficulty="0.47",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-minimal-change-foot-effacement",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_RENAL_TOPIC,
        concept=_PATH_RENAL_CONCEPT,
        objective=_PATH_RENAL_OBJECTIVE,
        stem=(
            "A 5-year-old develops periorbital edema and selective albuminuria after an upper "
            "respiratory illness. Complement is normal. Light microscopy is essentially normal and "
            "immunofluorescence is negative. What is expected on electron microscopy?"
        ),
        options=(
            "Diffuse podocyte foot-process effacement",
            "Subepithelial immune-complex humps",
            "Subendothelial wire-loop deposits",
            "Splitting of the glomerular basement membrane",
        ),
        correct=0,
        explanation=(
            "The presentation is typical of childhood minimal change disease. The defining "
            "ultrastructural lesion is diffuse effacement of podocyte foot processes, while light "
            "microscopy and immunofluorescence show little or no abnormality. The altered podocyte "
            "barrier permits heavy, often albumin-selective proteinuria."
        ),
        rationales=(
            "Correct: diffuse foot-process effacement is the characteristic electron-microscopic finding.",
            "Incorrect: subepithelial humps are characteristic of infection-related glomerulonephritis.",
            "Incorrect: wire-loop subendothelial deposits suggest proliferative lupus nephritis.",
            "Incorrect: basement-membrane splitting is associated with disorders such as Alport syndrome, not minimal change disease.",
        ),
        evidence="path-minimal-change",
        difficulty="0.49",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-fap-apc-driver",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_MOLECULAR_TOPIC,
        concept=_PATH_MOLECULAR_CONCEPT,
        objective=_PATH_MOLECULAR_OBJECTIVE,
        stem=(
            "A teenager has hundreds of colorectal adenomas and a parent who required colectomy for "
            "the same condition. Loss of function of which gene is the initiating inherited event in "
            "the conventional adenoma-carcinoma pathway?"
        ),
        options=("KRAS", "APC", "TP53", "BRAF"),
        correct=1,
        explanation=(
            "Familial adenomatous polyposis is caused by a germline pathogenic variant in the APC "
            "tumor-suppressor gene. Loss of the remaining functional allele dysregulates beta-catenin "
            "and initiates widespread adenoma formation. KRAS activation and TP53 loss generally occur "
            "later during progression in the conventional sequence."
        ),
        rationales=(
            "Incorrect: KRAS activation is a later growth-promoting event, not the inherited initiating defect in FAP.",
            "Correct: germline APC loss followed by a somatic second hit initiates numerous colorectal adenomas.",
            "Incorrect: TP53 loss is associated with later transition toward invasive carcinoma.",
            "Incorrect: BRAF is more associated with the serrated pathway than classic APC-associated FAP.",
        ),
        evidence="path-cancer-genetics",
        difficulty="0.53",
        seconds=65,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pathology-her2-amplification",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_MOLECULAR_TOPIC,
        concept=_PATH_MOLECULAR_CONCEPT,
        objective=_PATH_MOLECULAR_OBJECTIVE,
        stem=(
            "An invasive breast carcinoma shows uniform intense circumferential HER2 membrane staining "
            "and clustered ERBB2 signals on in-situ hybridization. Which molecular alteration best "
            "explains these findings?"
        ),
        options=(
            "Biallelic deletion of ERBB2",
            "Promoter methylation of ERBB2",
            "Amplification of the ERBB2 locus",
            "A germline truncating variant in BRCA1",
        ),
        correct=2,
        explanation=(
            "HER2 is encoded by ERBB2. Strong complete membrane overexpression accompanied by clustered "
            "gene signals reflects ERBB2 amplification, which drives increased receptor abundance and "
            "identifies a therapeutically actionable breast-cancer subgroup. BRCA1 status does not "
            "itself produce this paired protein-and-gene pattern."
        ),
        rationales=(
            "Incorrect: gene deletion would reduce copy number and protein expression.",
            "Incorrect: promoter methylation generally suppresses transcription rather than producing strong overexpression.",
            "Correct: clustered ERBB2 copies and strong membrane protein expression are concordant evidence of amplification.",
            "Incorrect: BRCA1 loss predisposes to breast cancer but does not specifically explain ERBB2 copy clusters.",
        ),
        evidence="path-breast-biomarkers",
        difficulty="0.55",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-papillary-thyroid-morphology",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_MORPH_TOPIC,
        concept=_PATH_MORPH_CONCEPT,
        objective=_PATH_MORPH_OBJECTIVE,
        stem=(
            "A thyroid nodule is composed of branching papillae with fibrovascular cores. Tumor nuclei "
            "are optically clear, overlap one another, and contain grooves and intranuclear cytoplasmic "
            "inclusions. Which diagnosis is most likely?"
        ),
        options=(
            "Follicular thyroid carcinoma",
            "Medullary thyroid carcinoma",
            "Anaplastic thyroid carcinoma",
            "Papillary thyroid carcinoma",
        ),
        correct=3,
        explanation=(
            "Papillary thyroid carcinoma is defined by its characteristic nuclear features, including "
            "clearing, crowding, grooves, and intranuclear cytoplasmic pseudoinclusions; papillary "
            "architecture may support the diagnosis. It commonly spreads through lymphatics to cervical "
            "nodes."
        ),
        rationales=(
            "Incorrect: follicular carcinoma is diagnosed by capsular or vascular invasion and usually lacks classic papillary-type nuclei.",
            "Incorrect: medullary carcinoma shows neuroendocrine cells and stromal amyloid derived from calcitonin.",
            "Incorrect: anaplastic carcinoma is a highly pleomorphic undifferentiated malignancy in older adults.",
            "Correct: papillae plus the defining clear, grooved, pseudoinclusion-bearing nuclei establish papillary carcinoma.",
        ),
        evidence="path-thyroid",
        difficulty="0.43",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-classical-hodgkin-immunophenotype",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_MORPH_TOPIC,
        concept=_PATH_MORPH_CONCEPT,
        objective=_PATH_MORPH_OBJECTIVE,
        stem=(
            "A painless cervical lymph node contains scattered large binucleate cells with prominent "
            "eosinophilic nucleoli in a mixed inflammatory background. The large cells express CD15 and "
            "CD30 with weak PAX5. Which diagnosis is most likely?"
        ),
        options=(
            "Classical Hodgkin lymphoma",
            "Burkitt lymphoma",
            "Follicular lymphoma",
            "Mantle-cell lymphoma",
        ),
        correct=0,
        explanation=(
            "The large Reed-Sternberg-type cells, mixed reactive background, and CD15/CD30-positive, "
            "weak B-cell program are characteristic of classical Hodgkin lymphoma. The neoplastic cells "
            "are sparse relative to the cytokine-recruited inflammatory population."
        ),
        rationales=(
            "Correct: the morphology and CD15-positive, CD30-positive, weak-PAX5 phenotype are classic.",
            "Incorrect: Burkitt lymphoma is a monomorphic high-grade B-cell proliferation with MYC rearrangement and a starry-sky pattern.",
            "Incorrect: follicular lymphoma forms neoplastic follicles and commonly carries BCL2 rearrangement.",
            "Incorrect: mantle-cell lymphoma consists of small to intermediate B cells with cyclin D1 overexpression.",
        ),
        evidence="path-hodgkin",
        difficulty="0.54",
        seconds=70,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-granuloma-ifn-gamma",
        subject="pathology",
        domain=_CYTOLOGY,
        topic=_PATH_CELL_INJURY_TOPIC,
        concept=_PATH_CELL_INJURY_CONCEPT,
        objective=_PATH_CELL_INJURY_OBJECTIVE,
        stem=(
            "A chronic pulmonary lesion contains aggregates of epithelioid macrophages and Langhans-"
            "type giant cells around central caseous material. Which cytokine is most important for "
            "classical macrophage activation and maintenance of this response?"
        ),
        options=(
            "Interleukin-4",
            "Interferon-gamma",
            "Interleukin-10",
            "Transforming growth factor-beta",
        ),
        correct=1,
        explanation=(
            "Persistent intracellular antigen promotes a Th1 response. Th1-derived interferon-gamma "
            "classically activates macrophages, enhancing microbicidal function and supporting their "
            "transformation into epithelioid cells and giant cells within granulomas. TNF also helps "
            "maintain granuloma organization."
        ),
        rationales=(
            "Incorrect: interleukin-4 promotes Th2 responses and alternative macrophage activation.",
            "Correct: interferon-gamma is the principal Th1 signal for classical macrophage activation.",
            "Incorrect: interleukin-10 is anti-inflammatory and suppresses macrophage and Th1 activity.",
            "Incorrect: TGF-beta promotes regulation and fibrosis but is not the primary classical activation signal.",
        ),
        evidence="path-granuloma",
        difficulty="0.52",
        seconds=65,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pathology-amyloid-congo-red",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_RENAL_TOPIC,
        concept=_PATH_RENAL_CONCEPT,
        objective=_PATH_RENAL_OBJECTIVE,
        stem=(
            "A patient with nephrotic-range proteinuria has amorphous extracellular mesangial and "
            "vascular deposits on biopsy. Which finding would most specifically support that the "
            "deposits are amyloid?"
        ),
        options=(
            "Subepithelial spikes on Jones methenamine-silver stain",
            "Linear IgG staining along the basement membrane",
            "Apple-green birefringence after Congo-red staining",
            "Granular C3 staining confined to the mesangium",
        ),
        correct=2,
        explanation=(
            "Amyloid fibrils share a beta-pleated-sheet configuration that binds Congo red and produces "
            "apple-green birefringence under polarized light. The finding distinguishes amyloid from "
            "other eosinophilic extracellular deposits; typing the fibril protein is then needed to "
            "define the amyloidosis subtype."
        ),
        rationales=(
            "Incorrect: subepithelial basement-membrane spikes on Jones silver stain suggest membranous nephropathy rather than amyloid.",
            "Incorrect: linear IgG is characteristic of anti-basement-membrane antibody disease.",
            "Correct: Congo-red positivity with apple-green birefringence is the defining histochemical feature.",
            "Incorrect: granular mesangial C3 indicates immune or complement deposition and is not specific for amyloid.",
        ),
        evidence="path-amyloid",
        difficulty="0.40",
        seconds=55,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="pathology-dic-consumption-pattern",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_HEME_TOPIC,
        concept=_PATH_HEME_CONCEPT,
        objective=_PATH_HEME_OBJECTIVE,
        stem=(
            "A patient with septic shock develops oozing from venipuncture sites and acral ischemia. "
            "Which laboratory combination most strongly supports disseminated intravascular "
            "coagulation?"
        ),
        options=(
            "Normal platelets, shortened PT, high fibrinogen, low D-dimer",
            "High platelets, normal PT, high fibrinogen, high haptoglobin",
            "Low platelets, normal PT, normal fibrinogen, absent fibrin products",
            "Low platelets, prolonged PT and aPTT, low fibrinogen, high D-dimer",
        ),
        correct=3,
        explanation=(
            "DIC causes systemic thrombin generation, widespread fibrin deposition, and consumption of "
            "platelets and coagulation factors. Accordingly, platelets and fibrinogen fall, PT and often "
            "aPTT prolong, and fibrin degradation raises D-dimer. Simultaneous microvascular thrombosis "
            "and bleeding explain the apparently paradoxical presentation. This is the classic full "
            "pattern, but early or sepsis-associated DIC may initially have a normal PT or aPTT and "
            "normal or elevated fibrinogen because fibrinogen is an acute-phase reactant; serial trends "
            "and clinical context therefore remain important."
        ),
        rationales=(
            "Incorrect: every direction listed is opposite to a consumption coagulopathy.",
            "Incorrect: thrombocytosis and preserved clotting times do not support DIC.",
            "Incorrect: isolated thrombocytopenia without coagulation-factor consumption or fibrinolysis suggests another process.",
            "Correct: this is the characteristic combined consumption-and-fibrinolysis pattern.",
        ),
        evidence="path-dic",
        difficulty="0.47",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="pathology-abo-acute-hemolysis",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_HEME_TOPIC,
        concept=_PATH_HEME_CONCEPT,
        objective=_PATH_HEME_OBJECTIVE,
        stem=(
            "Minutes after an incompatible red-cell transfusion begins, a patient develops fever, "
            "flank pain, hypotension, and hemoglobinuria. Which mechanism most directly causes the "
            "rapid intravascular hemolysis?"
        ),
        options=(
            "Preformed recipient IgM activates complement on donor erythrocytes",
            "Donor T cells attack recipient tissues",
            "Recipient IgE triggers mast-cell degranulation without red-cell destruction",
            "Delayed splenic removal of erythrocytes coated by newly formed IgG",
        ),
        correct=0,
        explanation=(
            "ABO-incompatible transfusion exposes donor red cells to pre-existing recipient isohemagglutinins, "
            "predominantly IgM. Efficient complement activation causes rapid intravascular lysis, releasing "
            "free hemoglobin and provoking shock, renal injury, and potentially DIC."
        ),
        rationales=(
            "Correct: preformed IgM and complement explain the onset within minutes and intravascular hemoglobin release.",
            "Incorrect: donor T-cell attack produces transfusion-associated graft-versus-host disease days to weeks later.",
            "Incorrect: an allergic reaction may be immediate but does not explain hemoglobinuria from red-cell lysis.",
            "Incorrect: this describes a delayed extravascular hemolytic reaction rather than acute ABO incompatibility.",
        ),
        evidence="path-transfusion",
        difficulty="0.58",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="pathology-bilateral-retinoblastoma-germline",
        subject="pathology",
        domain=_PATH_ANATOMY,
        topic=_PATH_MOLECULAR_TOPIC,
        concept=_PATH_MOLECULAR_CONCEPT,
        objective=_PATH_MOLECULAR_OBJECTIVE,
        stem=(
            "An infant has bilateral multifocal retinoblastoma. Under the two-hit model, which event "
            "most likely occurred first?"
        ),
        options=(
            "Somatic activating mutation of both MYC alleles in one retinal cell",
            "A germline loss-of-function variant in one RB1 allele",
            "Germline amplification of both RB1 alleles",
            "Somatic inactivation of one APC allele in each retina",
        ),
        correct=1,
        explanation=(
            "Bilateral, multifocal, early-onset retinoblastoma strongly suggests a heritable RB1 "
            "predisposition. One nonfunctional RB1 allele is present in the germline, so independent "
            "somatic loss of the remaining allele can occur in multiple retinal cells, producing "
            "multiple tumors."
        ),
        rationales=(
            "Incorrect: retinoblastoma follows loss of a tumor suppressor, not biallelic MYC activation in one clone.",
            "Correct: a germline first hit leaves every retinal cell one somatic RB1 event away from tumor initiation.",
            "Incorrect: RB1 amplification would not remove its cell-cycle checkpoint function.",
            "Incorrect: APC is central to colorectal tumorigenesis, not the defining retinoblastoma predisposition gene.",
        ),
        evidence="path-retinoblastoma",
        difficulty="0.55",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-staph-aureus-phenotype",
        subject="microbiology",
        domain=_GENERAL_MICROBIOLOGY,
        topic=_MICRO_PHENOTYPE_TOPIC,
        concept=_MICRO_PHENOTYPE_CONCEPT,
        objective=_MICRO_PHENOTYPE_OBJECTIVE,
        stem=(
            "Purulent material from a rapidly progressive skin abscess shows gram-positive cocci in "
            "clusters. The isolate is catalase positive and causes plasma to clot. Which organism is "
            "most likely?"
        ),
        options=(
            "Streptococcus pyogenes",
            "Staphylococcus epidermidis",
            "Staphylococcus aureus",
            "Enterococcus faecalis",
        ),
        correct=2,
        explanation=(
            "Clustered gram-positive cocci that are catalase positive belong to the staphylococci. "
            "Coagulase positivity distinguishes Staphylococcus aureus from common coagulase-negative "
            "staphylococci. Its pyogenic virulence factors make abscess formation a characteristic "
            "presentation."
        ),
        rationales=(
            "Incorrect: S. pyogenes forms chains or pairs, is catalase negative, and is not coagulase positive.",
            "Incorrect: S. epidermidis is catalase positive but coagulase negative and is strongly associated with prosthetic-device biofilms.",
            "Correct: the cluster morphology plus catalase and coagulase positivity is the classic identification pattern.",
            "Incorrect: enterococci are catalase negative or weakly pseudocatalase positive and do not fit the coagulase-positive cluster phenotype.",
        ),
        evidence="micro-staphylococcus",
        difficulty="0.39",
        seconds=55,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-mycobacterial-acid-fast-wall",
        subject="microbiology",
        domain=_GENERAL_MICROBIOLOGY,
        topic=_MICRO_PATHOGENESIS_TOPIC,
        concept=_MICRO_PATHOGENESIS_CONCEPT,
        objective=_MICRO_PATHOGENESIS_OBJECTIVE,
        stem=(
            "A pulmonary isolate retains carbol fuchsin despite acid-alcohol decolorization. Which "
            "cell-envelope component most directly accounts for this staining behavior?"
        ),
        options=("Lipoteichoic acid", "Porin-rich outer membrane", "Ergosterol", "Mycolic acids"),
        correct=3,
        explanation=(
            "Mycobacteria possess a lipid-rich envelope containing long-chain mycolic acids linked to "
            "an arabinogalactan-peptidoglycan core. This waxy hydrophobic layer strongly retains the "
            "primary dye after heating or detergent-assisted penetration, producing acid-fastness."
        ),
        rationales=(
            "Incorrect: lipoteichoic acid is a feature of ordinary gram-positive envelopes and does not produce acid-fastness.",
            "Incorrect: gram-negative outer-membrane porins facilitate solute passage and do not account for carbol-fuchsin retention.",
            "Incorrect: ergosterol is a fungal membrane sterol.",
            "Correct: envelope mycolic acids create the waxy barrier responsible for acid-fast staining.",
        ),
        evidence="micro-mycobacterial-wall",
        difficulty="0.38",
        seconds=50,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    q(
        slug="microbiology-listeria-elderly-meningitis",
        subject="microbiology",
        domain=_GENERAL_MICROBIOLOGY,
        topic=_MICRO_PHENOTYPE_TOPIC,
        concept=_MICRO_PHENOTYPE_CONCEPT,
        objective=_MICRO_PHENOTYPE_OBJECTIVE,
        stem=(
            "An older adult receiving prolonged glucocorticoid therapy develops meningitis after "
            "eating refrigerated ready-to-eat meat. CSF culture grows a small gram-positive rod that "
            "shows tumbling motility. Which organism is the most likely cause?"
        ),
        options=(
            "Listeria monocytogenes",
            "Corynebacterium diphtheriae",
            "Bacillus anthracis",
            "Erysipelothrix rhusiopathiae",
        ),
        correct=0,
        explanation=(
            "Listeria monocytogenes is a foodborne facultative intracellular gram-positive rod that can "
            "multiply at refrigeration temperatures. It causes invasive disease, including meningitis, "
            "especially in neonates, older adults, pregnant people, and those with impaired cell-mediated "
            "immunity. Tumbling motility is a useful laboratory clue."
        ),
        rationales=(
            "Correct: the food exposure, high-risk host, meningitis, and tumbling motility converge on Listeria.",
            "Incorrect: C. diphtheriae causes toxin-mediated pharyngitis and has metachromatic granules rather than this meningitis phenotype.",
            "Incorrect: B. anthracis is a large nonmotile spore-forming rod associated with animal products and characteristic anthrax syndromes.",
            "Incorrect: Erysipelothrix is a nonmotile occupational pathogen causing erysipeloid and does not fit the foodborne meningitis pattern.",
        ),
        evidence="micro-listeria",
        difficulty="0.47",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-pseudomonas-burn-wound",
        subject="microbiology",
        domain=_GENERAL_MICROBIOLOGY,
        topic=_MICRO_PHENOTYPE_TOPIC,
        concept=_MICRO_PHENOTYPE_CONCEPT,
        objective=_MICRO_PHENOTYPE_OBJECTIVE,
        stem=(
            "A patient with extensive burns develops septic shock. Wound drainage has a blue-green "
            "color, and culture grows an oxidase-positive non-lactose-fermenting gram-negative rod with "
            "a grape-like odor. Which organism is most likely?"
        ),
        options=(
            "Klebsiella pneumoniae",
            "Pseudomonas aeruginosa",
            "Escherichia coli",
            "Acinetobacter baumannii",
        ),
        correct=1,
        explanation=(
            "Pseudomonas aeruginosa is an oxidase-positive, nonfermenting gram-negative rod that thrives "
            "in moist environments and is a major invasive pathogen in burn wounds. Pyocyanin and "
            "pyoverdine contribute blue-green pigment, while volatile compounds produce the characteristic "
            "odor."
        ),
        rationales=(
            "Incorrect: Klebsiella is an oxidase-negative lactose fermenter with a prominent capsule.",
            "Correct: burn-wound invasion plus oxidase positivity, nonfermentation, pigment, and odor identify Pseudomonas.",
            "Incorrect: E. coli usually ferments lactose and lacks the characteristic pigments and odor.",
            "Incorrect: Acinetobacter is oxidase negative and does not characteristically produce blue-green pigment.",
        ),
        evidence="micro-pseudomonas",
        difficulty="0.42",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-cdiff-toxin-b-rho",
        subject="microbiology",
        domain=_GENERAL_MICROBIOLOGY,
        topic=_MICRO_PATHOGENESIS_TOPIC,
        concept=_MICRO_PATHOGENESIS_CONCEPT,
        objective=_MICRO_PATHOGENESIS_OBJECTIVE,
        stem=(
            "After clindamycin therapy, a hospitalized patient develops profuse diarrhea and colonic "
            "pseudomembranes. The principal cytotoxic virulence factor disrupts the actin cytoskeleton "
            "by glucosylating which targets?"
        ),
        options=(
            "Elongation factor-2",
            "The 28S ribosomal RNA",
            "Rho-family GTPases",
            "Gs-alpha regulatory proteins",
        ),
        correct=2,
        explanation=(
            "Clostridioides difficile toxin B is a glucosyltransferase that inactivates Rho-family "
            "GTPases. Loss of Rho-regulated cytoskeletal integrity disrupts tight junctions, rounds and "
            "kills epithelial cells, and promotes colitis. Antibiotic-mediated loss of colonization "
            "resistance permits toxin-producing organisms to expand."
        ),
        rationales=(
            "Incorrect: ADP-ribosylation of elongation factor-2 is used by diphtheria toxin and exotoxin A.",
            "Incorrect: Shiga toxins damage 28S rRNA and inhibit the 60S ribosomal subunit.",
            "Correct: toxin-mediated glucosylation of Rho GTPases collapses epithelial cytoskeletal and barrier function.",
            "Incorrect: persistent Gs-alpha activation is the mechanism of cholera toxin.",
        ),
        evidence="micro-cdiff",
        difficulty="0.61",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="microbiology-hepatitis-b-window-period",
        subject="microbiology",
        domain=_IMMUNOLOGY,
        topic=_MICRO_IMMUNE_TOPIC,
        concept=_MICRO_IMMUNE_CONCEPT,
        objective=_MICRO_IMMUNE_OBJECTIVE,
        stem=(
            "A patient recovering from acute hepatitis B is tested during the interval after HBsAg has "
            "disappeared but before anti-HBs is detectable. Which marker is most useful for identifying "
            "infection during this window period?"
        ),
        options=("HBeAg alone", "Anti-HBs IgG", "HBsAg", "IgM anti-HBc"),
        correct=3,
        explanation=(
            "During the serologic window, surface antigen has fallen below detection and protective "
            "surface antibody has not yet appeared. IgM antibody to the hepatitis B core antigen remains "
            "detectable and indicates recent acute infection. Core antigen itself is not measured in "
            "routine serum panels."
        ),
        rationales=(
            "Incorrect: HBeAg reflects active replication but may already be absent and is not the defining window marker.",
            "Incorrect: anti-HBs is absent by definition during the window interval.",
            "Incorrect: HBsAg has already disappeared in the scenario.",
            "Correct: IgM anti-HBc bridges the interval between loss of HBsAg and appearance of anti-HBs.",
        ),
        evidence="micro-hepatitis-b",
        difficulty="0.52",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-serum-sickness-type-three",
        subject="microbiology",
        domain=_IMMUNOLOGY,
        topic=_MICRO_IMMUNE_TOPIC,
        concept=_MICRO_IMMUNE_CONCEPT,
        objective=_MICRO_IMMUNE_OBJECTIVE,
        stem=(
            "Ten days after receiving a heterologous antivenom, a patient develops fever, urticaria, "
            "arthralgia, proteinuria, and low serum C3 and C4. Which immune mechanism best explains this "
            "syndrome?"
        ),
        options=(
            "Circulating antigen-antibody complexes deposit and activate complement",
            "IgE cross-linking causes immediate mast-cell degranulation",
            "Cytotoxic T cells directly lyse renal tubular cells",
            "IgG binds a fixed cell-surface antigen and triggers receptor blockade",
        ),
        correct=0,
        explanation=(
            "Serum sickness is a systemic type III hypersensitivity reaction. Antibodies form soluble "
            "complexes with persisting foreign proteins; complexes deposit in vessels, glomeruli, and "
            "joints and activate complement. Complement consumption explains the low C3 and C4."
        ),
        rationales=(
            "Correct: delayed systemic symptoms, glomerular involvement, and hypocomplementemia indicate immune-complex disease.",
            "Incorrect: IgE-mediated type I reactions occur within minutes and do not characteristically consume complement.",
            "Incorrect: direct T-cell cytotoxicity is a type IV mechanism and does not explain circulating complexes.",
            "Incorrect: antibody against fixed cellular targets describes a type II reaction, not serum sickness.",
        ),
        evidence="micro-hypersensitivity",
        difficulty="0.55",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="microbiology-terminal-complement-neisseria",
        subject="microbiology",
        domain=_IMMUNOLOGY,
        topic=_MICRO_DEFICIENCY_TOPIC,
        concept=_MICRO_DEFICIENCY_CONCEPT,
        objective=_MICRO_DEFICIENCY_OBJECTIVE,
        stem=(
            "A young adult has a second episode of invasive meningococcal infection. Immunoglobulin "
            "levels and neutrophil function are normal. Deficiency of which immune component should be "
            "suspected?"
        ),
        options=(
            "C1 esterase inhibitor",
            "Terminal complement components C5-C9",
            "C3 only",
            "Mannose-binding lectin only",
        ),
        correct=1,
        explanation=(
            "C5b through C9 assemble the membrane-attack complex. Deficiency of any terminal component "
            "markedly increases susceptibility to recurrent invasive Neisseria because serum cannot "
            "efficiently lyse these gram-negative diplococci despite otherwise intact antibody and "
            "phagocyte function."
        ),
        rationales=(
            "Incorrect: C1-esterase-inhibitor deficiency causes bradykinin-mediated hereditary angioedema.",
            "Correct: failure to form the membrane-attack complex creates the classic recurrent Neisseria susceptibility.",
            "Incorrect: C3 deficiency causes broad severe pyogenic infection and impaired opsonization, not the particularly selective pattern described.",
            "Incorrect: lectin-pathway deficiency can affect childhood infection risk but is not the classic explanation for recurrent invasive meningococcal disease.",
        ),
        evidence="micro-complement",
        difficulty="0.48",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-digeorge-t-cell-defect",
        subject="microbiology",
        domain=_IMMUNOLOGY,
        topic=_MICRO_DEFICIENCY_TOPIC,
        concept=_MICRO_DEFICIENCY_CONCEPT,
        objective=_MICRO_DEFICIENCY_OBJECTIVE,
        stem=(
            "An infant with conotruncal heart disease has hypocalcemic seizures, an absent thymic "
            "shadow, and markedly reduced circulating T cells with preserved B-cell numbers. Which "
            "underlying abnormality is most likely?"
        ),
        options=(
            "BTK pathogenic variant",
            "Adenosine-deaminase deficiency",
            "22q11.2 deletion affecting pharyngeal-pouch development",
            "NADPH-oxidase deficiency",
        ),
        correct=2,
        explanation=(
            "DiGeorge syndrome commonly results from a 22q11.2 deletion and abnormal development of the "
            "third and fourth pharyngeal pouches. Thymic hypoplasia produces T-cell deficiency, while "
            "parathyroid hypoplasia causes hypocalcemia. Conotruncal cardiac defects provide another "
            "developmental clue."
        ),
        rationales=(
            "Incorrect: BTK deficiency causes absent mature B cells and very low immunoglobulins, with preserved T-cell numbers.",
            "Incorrect: ADA deficiency causes severe combined immunodeficiency affecting both cellular and humoral immunity.",
            "Correct: the cardiac, parathyroid, and thymic constellation is characteristic of 22q11.2 deletion syndrome.",
            "Incorrect: NADPH-oxidase deficiency impairs phagocyte killing but does not cause thymic aplasia or hypocalcemia.",
        ),
        evidence="micro-digeorge",
        difficulty="0.49",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-falciparum-cytoadherence",
        subject="microbiology",
        domain=_PARASITOLOGY,
        topic=_MICRO_PARASITE_TOPIC,
        concept=_MICRO_PARASITE_CONCEPT,
        objective=_MICRO_PARASITE_OBJECTIVE,
        stem=(
            "A traveler with Plasmodium falciparum malaria develops confusion, lactic acidosis, and "
            "acute kidney injury despite relatively few mature trophozoites on the peripheral smear. "
            "Which mechanism best explains severe organ dysfunction?"
        ),
        options=(
            "Dormant hypnozoites repeatedly rupture hepatocytes",
            "Schizonts obstruct the lymphatic circulation",
            "Only uninfected erythrocytes adhere to splenic macrophages",
            "Parasitized erythrocytes cytoadhere and sequester in small vessels",
        ),
        correct=3,
        explanation=(
            "Falciparum-infected erythrocytes express adhesive proteins such as PfEMP1 on surface knobs. "
            "Binding to endothelium and other erythrocytes causes microvascular sequestration, impaired "
            "perfusion, and severe cerebral, renal, and metabolic disease. Sequestration also explains "
            "why peripheral parasitemia can underestimate the mature parasite burden."
        ),
        rationales=(
            "Incorrect: persistent hepatic hypnozoites occur in P. vivax and P. ovale, not P. falciparum.",
            "Incorrect: severe falciparum disease reflects blood microvascular sequestration, not lymphatic obstruction.",
            "Incorrect: infected, rather than only uninfected, erythrocytes acquire the key adhesive phenotype.",
            "Correct: cytoadherence and sequestration directly cause microvascular organ injury and hide mature forms from peripheral blood.",
        ),
        evidence="micro-malaria",
        difficulty="0.66",
        seconds=75,
        cognitive=CognitiveLevel.REASONING,
    ),
    q(
        slug="microbiology-amebic-liver-abscess",
        subject="microbiology",
        domain=_PARASITOLOGY,
        topic=_MICRO_PARASITE_TOPIC,
        concept=_MICRO_PARASITE_CONCEPT,
        objective=_MICRO_PARASITE_OBJECTIVE,
        stem=(
            "A patient with dysentery develops fever and a tender right-upper-quadrant mass. Colonic "
            "biopsy shows flask-shaped ulcers, and trophozoites contain ingested erythrocytes. Which "
            "organism is responsible?"
        ),
        options=(
            "Entamoeba histolytica",
            "Giardia duodenalis",
            "Cryptosporidium species",
            "Balantidium coli",
        ),
        correct=0,
        explanation=(
            "Entamoeba histolytica invades colonic mucosa, creating flask-shaped ulcers and bloody "
            "diarrhea. Trophozoites containing ingested erythrocytes are highly characteristic. Portal "
            "spread can seed the liver and produce an amebic abscess, commonly in the right lobe."
        ),
        rationales=(
            "Correct: invasive colitis, erythrophagocytic trophozoites, and liver abscess form the classic triad.",
            "Incorrect: Giardia is a noninvasive small-bowel parasite causing malabsorption and greasy diarrhea.",
            "Incorrect: Cryptosporidium causes watery diarrhea, especially in immunocompromised hosts, without flask-shaped ulcers.",
            "Incorrect: Balantidium can cause colitis but the erythrophagocytic trophozoite and hepatic spread strongly favor E. histolytica.",
        ),
        evidence="micro-amebiasis",
        difficulty="0.48",
        seconds=65,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    q(
        slug="microbiology-neurocysticercosis-larvae",
        subject="microbiology",
        domain=_PARASITOLOGY,
        topic=_MICRO_PARASITE_TOPIC,
        concept=_MICRO_PARASITE_CONCEPT,
        objective=_MICRO_PARASITE_OBJECTIVE,
        stem=(
            "A patient from an endemic region presents with new-onset seizures. Brain imaging shows "
            "multiple parenchymal cysts at different stages, including one with an eccentric scolex. "
            "Which form of which parasite caused the tissue infection?"
        ),
        options=(
            "Adult Echinococcus granulosus",
            "Larval Taenia solium",
            "Adult Taenia saginata",
            "Larval Diphyllobothrium latum",
        ),
        correct=1,
        explanation=(
            "Neurocysticercosis results when a person ingests Taenia solium eggs and larvae disseminate "
            "to the central nervous system. A cyst with an eccentric scolex is highly characteristic. "
            "This tissue infection differs from intestinal taeniasis acquired by eating undercooked "
            "pork containing cysticerci."
        ),
        rationales=(
            "Incorrect: Echinococcus larvae, not adults, form large hydatid cysts and have a different imaging pattern.",
            "Correct: disseminated T. solium larvae form cysticerci in brain tissue and commonly present with seizures.",
            "Incorrect: adult T. saginata remains in the intestine and does not cause human cysticercosis.",
            "Incorrect: D. latum is an intestinal fish tapeworm associated with vitamin B12 deficiency, not cerebral cysts.",
        ),
        evidence="micro-cysticercosis",
        difficulty="0.46",
        seconds=60,
        cognitive=CognitiveLevel.APPLICATION,
    ),
)


_TARGETS: dict[str, tuple[str, str, str]] = {
    "anatomy-pterion-epidural-vessel": (
        "anat-middle-meningeal-pterion-epidural",
        "Middle meningeal artery injury at the pterion",
        "Identify anterior middle meningeal artery injury from a pterion fracture and arterial epidural hematoma.",
    ),
    "anatomy-humeral-shaft-radial-lesion": (
        "anat-radial-nerve-spiral-groove-localization",
        "Radial nerve lesion at the spiral groove",
        "Localize a radial nerve lesion to the humeral spiral groove from its motor and sensory deficits.",
    ),
    "anatomy-thyroid-surgery-hoarseness": (
        "anat-recurrent-laryngeal-thyroid-surgery-injury",
        "Recurrent laryngeal nerve injury during thyroid surgery",
        "Recognize recurrent laryngeal nerve injury after thyroid surgery from vocal-fold paralysis.",
    ),
    "anatomy-tracheal-epithelium-clearance": (
        "histology-tracheal-mucociliary-epithelium",
        "Ciliated tracheal epithelium and mucociliary clearance",
        "Relate loss of ciliated pseudostratified columnar epithelium to impaired airway particle clearance.",
    ),
    "anatomy-glomerular-podocyte": (
        "renal-histology-podocyte-slit-diaphragm",
        "Podocyte foot processes and slit diaphragms",
        "Identify podocytes from their interdigitating foot processes and filtration slit diaphragms.",
    ),
    "anatomy-hirschsprung-neural-crest": (
        "embryology-neural-crest-enteric-ganglia",
        "Neural crest migration in enteric ganglion formation",
        "Explain Hirschsprung disease as failed neural crest migration into distal bowel enteric plexuses.",
    ),
    "anatomy-midgut-malrotation-axis": (
        "embryology-midgut-rotation-sma",
        "Midgut rotation around the superior mesenteric artery",
        "State the normal 270-degree counterclockwise midgut rotation around the superior mesenteric artery.",
    ),
    "physiology-hemorrhage-baroreflex": (
        "phys-arterial-baroreflex-acute-hemorrhage",
        "Arterial baroreceptor response to acute hemorrhage",
        "Predict baroreceptor firing and autonomic output immediately after an acute fall in arterial pressure.",
    ),
    "physiology-winters-formula": (
        "phys-winters-formula-metabolic-acidosis",
        "Winter's formula for metabolic acidosis",
        "Use Winter's formula to determine whether respiratory compensation for metabolic acidosis is appropriate.",
    ),
    "physiology-renal-clearance-calculation": (
        "phys-renal-clearance-uxv-px",
        "Renal clearance calculation using UxV/Px",
        "Calculate renal clearance from urine concentration, plasma concentration, and urine flow.",
    ),
    "physiology-afterload-pressure-volume": (
        "phys-afterload-acute-pv-loop",
        "Immediate pressure-volume response to increased afterload",
        "Predict the immediate ventricular pressure-volume change caused by an isolated increase in afterload.",
    ),
    "physiology-right-shift-exercise": (
        "phys-bohr-effect-exercising-tissue",
        "Right shift of the oxygen-hemoglobin curve in exercise",
        "Relate heat, acidosis, and carbon dioxide in active tissue to reduced hemoglobin oxygen affinity.",
    ),
    "physiology-emphysema-dynamic-compression": (
        "phys-emphysema-equal-pressure-point-collapse",
        "Dynamic airway compression in emphysema",
        "Explain expiratory flow limitation in emphysema using reduced elastic recoil and early airway collapse.",
    ),
    "physiology-primary-aldosteronism-feedback": (
        "phys-primary-aldosteronism-renin-feedback",
        "Renin suppression in primary aldosteronism",
        "Predict suppressed renin and angiotensin II during autonomous aldosterone secretion and sodium expansion.",
    ),
    "biochemistry-competitive-inhibition-kinetics": (
        "biochem-competitive-inhibition-km-vmax",
        "Competitive inhibition effects on Km and Vmax",
        "Recognize increased apparent Km with unchanged Vmax in reversible competitive inhibition.",
    ),
    "biochemistry-otc-deficiency-pattern": (
        "biochem-otc-deficiency-orotic-acid",
        "Ornithine transcarbamylase deficiency pattern",
        "Identify OTC deficiency from neonatal hyperammonemia, low citrulline, and increased urinary orotic acid.",
    ),
    "biochemistry-g6pd-nadph-defense": (
        "biochem-g6pd-nadph-glutathione",
        "G6PD-derived NADPH in erythrocyte antioxidant defense",
        "Connect oxidant hemolysis in G6PD deficiency to inadequate NADPH and reduced glutathione regeneration.",
    ),
    "biochemistry-b12-methylmalonic-marker": (
        "biochem-b12-methylmalonic-acid",
        "Methylmalonic acid as a vitamin B12 deficiency marker",
        "Distinguish vitamin B12 deficiency from folate deficiency using methylmalonic acid and neurologic findings.",
    ),
    "biochemistry-pah-bh4-cofactor": (
        "biochem-bh4-phenylalanine-hydroxylase",
        "Tetrahydrobiopterin in phenylalanine hydroxylation",
        "Identify tetrahydrobiopterin as the required cofactor for phenylalanine hydroxylase.",
    ),
    "biochemistry-huntington-paternal-anticipation": (
        "genetics-huntington-paternal-anticipation",
        "Paternal CAG expansion and Huntington anticipation",
        "Explain earlier-onset Huntington disease in offspring by germline CAG-repeat expansion, especially paternally.",
    ),
    "biochemistry-mitochondrial-heteroplasmy": (
        "genetics-mitochondrial-heteroplasmy-threshold",
        "Mitochondrial heteroplasmy and threshold effects",
        "Explain variable mitochondrial disease severity by tissue heteroplasmy and the bioenergetic threshold effect.",
    ),
    "pharmacology-absolute-bioavailability": (
        "pharm-absolute-oral-bioavailability",
        "Absolute oral bioavailability from dose-normalized AUC",
        "Calculate absolute oral bioavailability by comparing dose-normalized oral and intravenous AUC.",
    ),
    "pharmacology-time-to-steady-state": (
        "pharm-half-life-time-steady-state",
        "Half-life determines time to steady state",
        "Estimate time to a specified fraction of steady state from the drug elimination half-life.",
    ),
    "pharmacology-partial-agonist-displacement": (
        "pharm-partial-agonist-full-agonist",
        "Partial agonist displacement of a full agonist",
        "Explain why a receptor partial agonist lowers response when it displaces a full agonist.",
    ),
    "pharmacology-organophosphate-muscarinic-antidote": (
        "pharm-atropine-muscarinic-organophosphate",
        "Atropine for life-threatening muscarinic organophosphate effects",
        "Select and titrate atropine to reverse bronchorrhea and bronchospasm in organophosphate poisoning.",
    ),
    "pharmacology-delayed-acetaminophen-nac": (
        "pharm-early-nac-acetaminophen-overdose",
        "Immediate N-acetylcysteine when acetaminophen results are delayed",
        "Start N-acetylcysteine without awaiting a delayed level after a potentially toxic acetaminophen ingestion.",
    ),
    "pharmacology-hit-nonheparin-anticoagulation": (
        "pharm-hit-stop-heparin-nonheparin",
        "Non-heparin anticoagulation for suspected HIT with thrombosis",
        "Stop all heparin and start therapeutic non-heparin anticoagulation when HIT with thrombosis is suspected.",
    ),
    "pharmacology-ace-inhibitor-cough": (
        "pharm-ace-inhibitor-bradykinin-cough",
        "Bradykinin-mediated ACE inhibitor cough",
        "Attribute a new dry cough during ACE inhibitor therapy to impaired bradykinin degradation.",
    ),
    "pharmacology-gentamicin-renal-decline": (
        "pharm-gentamicin-renal-clearance-dosing",
        "Gentamicin dose-interval adjustment in renal impairment",
        "Adjust aminoglycoside dosing and monitoring when reduced renal clearance prolongs elimination.",
    ),
    "pharmacology-warfarin-tmp-smx-interaction": (
        "pharm-tmpsmx-warfarin-inr-interaction",
        "Trimethoprim-sulfamethoxazole potentiation of warfarin",
        "Explain a high INR after trimethoprim-sulfamethoxazole by reduced S-warfarin metabolism and related effects.",
    ),
    "pharmacology-sulfonylurea-octreotide": (
        "pharm-octreotide-sulfonylurea-hypoglycemia",
        "Octreotide for recurrent sulfonylurea hypoglycemia",
        "Use octreotide to suppress recurrent insulin release after sulfonylurea poisoning.",
    ),
    "pharmacology-bupivacaine-lipid-rescue": (
        "pharm-lipid-emulsion-bupivacaine-toxicity",
        "Intravenous lipid emulsion for local anesthetic systemic toxicity",
        "Recognize severe bupivacaine systemic toxicity and add intravenous lipid emulsion to resuscitation.",
    ),
    "pharmacology-vancomycin-acute-kidney-injury": (
        "pharm-vancomycin-aki-dose-by-level",
        "Vancomycin redosing by concentration during acute kidney injury",
        "Withhold and individualize vancomycin redosing by measured exposure when clearance acutely falls.",
    ),
    "pathology-apoptotic-cell-morphology": (
        "path-apoptosis-morphology-no-inflammation",
        "Morphology of apoptosis without inflammation",
        "Identify apoptosis from cell shrinkage, chromatin fragmentation, apoptotic bodies, and absent inflammation.",
    ),
    "pathology-leukocyte-rolling-selectins": (
        "path-selectin-mediated-leukocyte-rolling",
        "Selectin-mediated leukocyte rolling",
        "Assign transient leukocyte-endothelial rolling in acute inflammation to selectin interactions.",
    ),
    "pathology-iron-deficiency-indices": (
        "path-iron-deficiency-ferritin-tibc",
        "Iron-study pattern of iron deficiency",
        "Recognize iron deficiency by low ferritin and serum iron with increased total iron-binding capacity.",
    ),
    "pathology-minimal-change-foot-effacement": (
        "path-minimal-change-foot-process-effacement",
        "Podocyte foot-process effacement in minimal change disease",
        "Select diffuse podocyte foot-process effacement as the ultrastructural lesion in minimal change disease.",
    ),
    "pathology-fap-apc-driver": (
        "path-apc-fap-adenoma-carcinoma",
        "APC loss in familial adenomatous polyposis",
        "Identify inherited APC loss as the initiating event in familial adenomatous polyposis.",
    ),
    "pathology-her2-amplification": (
        "path-her2-erbb2-amplification",
        "ERBB2 amplification in HER2-positive breast cancer",
        "Interpret strong HER2 membrane staining and clustered ERBB2 signals as gene amplification.",
    ),
    "pathology-papillary-thyroid-morphology": (
        "path-papillary-thyroid-nuclear-features",
        "Nuclear features of papillary thyroid carcinoma",
        "Diagnose papillary thyroid carcinoma from nuclear clearing, grooves, and intranuclear inclusions.",
    ),
    "pathology-classical-hodgkin-immunophenotype": (
        "path-classical-hodgkin-cd15-cd30",
        "Classical Hodgkin lymphoma CD15/CD30 phenotype",
        "Identify classical Hodgkin lymphoma from Reed-Sternberg morphology and CD15/CD30 with weak PAX5.",
    ),
    "pathology-granuloma-ifn-gamma": (
        "path-ifngamma-macrophage-granuloma",
        "Interferon-gamma activation of macrophages in granulomas",
        "Select interferon-gamma as the key Th1 cytokine for classical macrophage activation in granulomas.",
    ),
    "pathology-amyloid-congo-red": (
        "path-amyloid-congo-red-birefringence",
        "Congo-red birefringence of amyloid",
        "Confirm amyloid by Congo-red binding with apple-green birefringence under polarized light.",
    ),
    "pathology-dic-consumption-pattern": (
        "path-dic-consumption-coagulopathy-labs",
        "Consumption-coagulopathy laboratory pattern in DIC",
        "Recognize DIC from thrombocytopenia, prolonged clotting times, low fibrinogen, and increased D-dimer.",
    ),
    "pathology-abo-acute-hemolysis": (
        "path-abo-acute-intravascular-hemolysis",
        "Complement-mediated acute ABO transfusion hemolysis",
        "Explain immediate incompatible-transfusion hemolysis by preformed IgM and complement activation.",
    ),
    "pathology-bilateral-retinoblastoma-germline": (
        "path-germline-rb1-first-hit",
        "Germline RB1 first hit in bilateral retinoblastoma",
        "Apply the two-hit model to identify an inherited germline RB1 mutation in bilateral multifocal disease.",
    ),
    "microbiology-staph-aureus-phenotype": (
        "micro-staph-aureus-coagulase-clusters",
        "Coagulase-positive Staphylococcus aureus phenotype",
        "Identify Staphylococcus aureus from clustered gram-positive cocci with catalase and coagulase positivity.",
    ),
    "microbiology-mycobacterial-acid-fast-wall": (
        "micro-mycobacterial-mycolic-acid-acidfast",
        "Mycolic acids and acid-fast staining",
        "Relate the lipid-rich mycolic-acid envelope of mycobacteria to retention of carbol fuchsin.",
    ),
    "microbiology-listeria-elderly-meningitis": (
        "micro-listeria-meningitis-risk-tumbling",
        "Listeria meningitis in an at-risk host",
        "Identify Listeria monocytogenes meningitis from food exposure, risk state, and tumbling motility.",
    ),
    "microbiology-pseudomonas-burn-wound": (
        "micro-pseudomonas-burn-oxidase-pigment",
        "Pseudomonas aeruginosa burn-wound infection phenotype",
        "Identify Pseudomonas aeruginosa from a burn infection with oxidase positivity, pigment, and characteristic odor.",
    ),
    "microbiology-cdiff-toxin-b-rho": (
        "micro-cdiff-toxin-b-rho-gtpase",
        "C. difficile toxin B glucosylation of Rho GTPases",
        "Identify Rho-family GTPases as toxin B targets responsible for actin disruption in C. difficile colitis.",
    ),
    "microbiology-hepatitis-b-window-period": (
        "micro-hbv-window-anti-hbc-igm",
        "IgM anti-HBc in the hepatitis B window period",
        "Select IgM antibody to hepatitis B core antigen as the diagnostic marker during the serologic window.",
    ),
    "microbiology-serum-sickness-type-three": (
        "immunology-type-iii-serum-sickness",
        "Immune-complex type III hypersensitivity in serum sickness",
        "Recognize serum sickness as circulating immune-complex deposition with complement consumption.",
    ),
    "microbiology-terminal-complement-neisseria": (
        "immunology-terminal-complement-neisseria",
        "Terminal complement deficiency and recurrent Neisseria",
        "Infer C5-C9 membrane-attack-complex deficiency from recurrent invasive Neisseria infection.",
    ),
    "microbiology-digeorge-t-cell-defect": (
        "immunology-digeorge-thymic-aplasia-22q11",
        "DiGeorge thymic aplasia from failed pharyngeal-pouch development",
        "Recognize DiGeorge syndrome from conotruncal disease, hypocalcemia, thymic aplasia, and T-cell deficiency.",
    ),
    "microbiology-falciparum-cytoadherence": (
        "micro-falciparum-pfemp1-cytoadherence",
        "PfEMP1-mediated falciparum cytoadherence",
        "Explain severe falciparum malaria by infected-erythrocyte sequestration and endothelial cytoadherence.",
    ),
    "microbiology-amebic-liver-abscess": (
        "micro-entamoeba-liver-abscess-erythrophagocytosis",
        "Entamoeba histolytica invasive colitis and liver abscess",
        "Identify Entamoeba histolytica from flask-shaped ulcers, erythrophagocytosis, and hepatic spread.",
    ),
    "microbiology-neurocysticercosis-larvae": (
        "micro-taenia-solium-larval-neurocysticercosis",
        "Larval Taenia solium neurocysticercosis",
        "Distinguish tissue cysticercosis caused by larval Taenia solium from adult intestinal tapeworm infection.",
    ),
}

if set(_TARGETS) != {question.slug for question in _QUESTIONS}:
    raise ValueError(
        "The preclinical concept target map must cover every original item exactly once"
    )

if len({target[0] for target in _TARGETS.values()}) != len(_TARGETS):
    raise ValueError("Every preclinical original must have a unique primary concept code")

QUESTIONS: tuple[QuestionSpec, ...] = tuple(
    retarget_question(
        question,
        concept_code=_TARGETS[question.slug][0],
        concept_name=_TARGETS[question.slug][1],
        learning_objective=_TARGETS[question.slug][2],
    )
    for question in _QUESTIONS
)

__all__ = ("EVIDENCE", "QUESTIONS")

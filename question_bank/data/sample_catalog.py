from __future__ import annotations

from collections.abc import Iterator
from typing import Any

SOURCE = {
    "external_id": "ORIGINAL-SAMPLE-CATALOG-SOURCE-PLACEHOLDER",
    "title": "Original Sample Catalog — Source Verification Placeholder",
    "source_type": "INTERNAL",
    "provenance": "ORIGINAL",
    "citation": (
        "Original editorial demonstration content; a clinician must attach and verify an "
        "authoritative edition, section, and page before approval."
    ),
    "publisher": "NEET-PG Prep AI editorial demonstration",
    "license_name": "Internal original-content development use",
    "rights_holder": "NEET-PG Prep AI",
    "rights_notes": "Original draft examples; rights and medical reviews pending.",
    "rights_status": "PENDING",
    "approval_status": "PENDING",
}


SAMPLE_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "subject": "anatomy",
        "stem": (
            "A patient develops an epidural hematoma after a fracture at the pterion. "
            "Which vessel is most likely injured?"
        ),
        "options": (
            "Middle meningeal artery",
            "Anterior cerebral artery",
            "Superior sagittal sinus",
            "Superficial temporal vein",
        ),
        "correct": 0,
        "explanation": (
            "The pterion overlies the anterior branch of the middle meningeal artery. A "
            "fracture here can tear the vessel and produce an epidural collection."
        ),
        "citation": "Editorial placeholder: verify against an approved clinical anatomy source.",
    },
    {
        "subject": "physiology",
        "stem": (
            "Which change shifts the oxyhemoglobin dissociation curve to the right in "
            "systemic tissues?"
        ),
        "options": (
            "Increased 2,3-bisphosphoglycerate",
            "Decreased temperature",
            "Decreased hydrogen ion concentration",
            "Fetal hemoglobin predominance",
        ),
        "correct": 0,
        "explanation": (
            "Increased 2,3-bisphosphoglycerate lowers hemoglobin's oxygen affinity and "
            "supports oxygen unloading, producing a right shift."
        ),
        "citation": "Editorial placeholder: verify against an approved physiology source.",
    },
    {
        "subject": "biochemistry",
        "stem": "Which enzyme catalyzes the principal rate-limiting step of glycolysis?",
        "options": (
            "Phosphofructokinase-1",
            "Hexokinase",
            "Aldolase",
            "Pyruvate kinase",
        ),
        "correct": 0,
        "explanation": (
            "Phosphofructokinase-1 converts fructose-6-phosphate to "
            "fructose-1,6-bisphosphate and is the major regulated, rate-limiting step."
        ),
        "citation": "Editorial placeholder: verify against an approved biochemistry source.",
    },
    {
        "subject": "pharmacology",
        "stem": (
            "In organophosphate poisoning, which drug directly treats excessive muscarinic "
            "effects such as bronchorrhea and bradycardia?"
        ),
        "options": ("Atropine", "Pralidoxime", "Diazepam", "Neostigmine"),
        "correct": 0,
        "explanation": (
            "Atropine competitively blocks muscarinic receptors and is titrated to control "
            "life-threatening secretions and other muscarinic manifestations."
        ),
        "citation": "Editorial placeholder: verify against an approved pharmacology source.",
    },
    {
        "subject": "pathology",
        "stem": "Which cell is classically associated with classical Hodgkin lymphoma?",
        "options": (
            "Reed-Sternberg cell",
            "Signet-ring cell",
            "Touton giant cell",
            "Aschoff cell",
        ),
        "correct": 0,
        "explanation": (
            "Classical Hodgkin lymphoma contains diagnostic Reed-Sternberg cells in an "
            "appropriate inflammatory background."
        ),
        "citation": "Editorial placeholder: verify against an approved pathology source.",
    },
    {
        "subject": "microbiology",
        "stem": (
            "The acid-fast property of Mycobacterium species is primarily related to which "
            "cell-wall component?"
        ),
        "options": ("Mycolic acids", "Lipopolysaccharide", "Teichoic acid", "Ergosterol"),
        "correct": 0,
        "explanation": (
            "The lipid-rich mycobacterial wall contains long-chain mycolic acids that retain "
            "carbol fuchsin despite acid-alcohol decolorization."
        ),
        "citation": "Editorial placeholder: verify against an approved microbiology source.",
    },
    {
        "subject": "forensic-medicine",
        "stem": "Rigor mortis develops chiefly because muscle fibers become depleted of what?",
        "options": ("ATP", "Calcium", "Actin", "Myoglobin"),
        "correct": 0,
        "explanation": (
            "After death, ATP production ceases. Without ATP, actin-myosin cross-bridges "
            "cannot detach, producing transient postmortem rigidity."
        ),
        "citation": "Editorial placeholder: verify against an approved forensic medicine source.",
    },
    {
        "subject": "community-medicine",
        "stem": "Which expression calculates the sensitivity of a diagnostic test?",
        "options": (
            "True positives divided by true positives plus false negatives",
            "True negatives divided by true negatives plus false positives",
            "True positives divided by all positive test results",
            "True negatives divided by all negative test results",
        ),
        "correct": 0,
        "explanation": (
            "Sensitivity is the probability of a positive result among people who truly have "
            "the condition: TP/(TP+FN)."
        ),
        "citation": "Editorial placeholder: verify against an approved epidemiology source.",
    },
    {
        "subject": "general-medicine",
        "stem": "Which electrocardiographic finding is characteristic of early hyperkalemia?",
        "options": (
            "Tall peaked T waves",
            "Prominent U waves",
            "Isolated prolonged QT interval",
            "Saw-tooth atrial activity",
        ),
        "correct": 0,
        "explanation": (
            "Hyperkalemia commonly first accelerates ventricular repolarization, producing "
            "narrow, tall, peaked T waves before more severe conduction changes develop."
        ),
        "citation": "Editorial placeholder: verify against an approved internal medicine source.",
    },
    {
        "subject": "pediatrics",
        "stem": (
            "A child with tetralogy of Fallot instinctively squats during a cyanotic episode. "
            "What is the main immediate physiologic effect?"
        ),
        "options": (
            "Increased systemic vascular resistance",
            "Decreased pulmonary vascular resistance only",
            "Reduced venous oxygen content",
            "Increased right-to-left shunting",
        ),
        "correct": 0,
        "explanation": (
            "Squatting raises systemic vascular resistance, reducing the right-to-left shunt "
            "and directing more right ventricular output toward the pulmonary circulation."
        ),
        "citation": "Editorial placeholder: verify against an approved pediatrics source.",
    },
    {
        "subject": "psychiatry",
        "stem": (
            "Long-term lithium therapy requires periodic monitoring of which pair of organ "
            "systems because of common clinically important adverse effects?"
        ),
        "options": (
            "Renal and thyroid",
            "Pulmonary and retinal",
            "Pancreatic and cochlear",
            "Splenic and skeletal muscle",
        ),
        "correct": 0,
        "explanation": (
            "Lithium can impair renal concentrating ability and cause hypothyroidism, so "
            "kidney and thyroid function are monitored during long-term treatment."
        ),
        "citation": "Editorial placeholder: verify against an approved psychiatry source.",
    },
    {
        "subject": "dermatology",
        "stem": "A positive Nikolsky sign is classically associated with which disorder?",
        "options": (
            "Pemphigus vulgaris",
            "Dermatitis herpetiformis",
            "Erythema nodosum",
            "Tinea corporis",
        ),
        "correct": 0,
        "explanation": (
            "Pemphigus vulgaris causes intraepidermal acantholysis, so gentle lateral pressure "
            "can separate the superficial epidermis and produce a positive Nikolsky sign."
        ),
        "citation": "Editorial placeholder: verify against an approved dermatology source.",
    },
    {
        "subject": "general-surgery",
        "stem": (
            "A patient has painless progressive jaundice and a palpable, nontender gallbladder. "
            "Which cause is most concerning?"
        ),
        "options": (
            "Malignant distal biliary obstruction",
            "Acute calculous cholecystitis",
            "Isolated hemolysis",
            "Gilbert syndrome",
        ),
        "correct": 0,
        "explanation": (
            "Courvoisier's sign suggests gradually progressive distal obstruction, commonly "
            "from malignancy such as a pancreatic-head tumor, rather than chronic gallstones."
        ),
        "citation": "Editorial placeholder: verify against an approved surgery source.",
    },
    {
        "subject": "ophthalmology",
        "stem": (
            "Severe ocular pain, halos, nausea, a cloudy cornea, and a fixed mid-dilated pupil "
            "most strongly suggest which diagnosis?"
        ),
        "options": (
            "Acute angle-closure glaucoma",
            "Open-angle glaucoma",
            "Central retinal artery occlusion",
            "Simple conjunctivitis",
        ),
        "correct": 0,
        "explanation": (
            "Acute angle closure abruptly raises intraocular pressure and classically causes a "
            "painful red eye, corneal edema, systemic symptoms, and a mid-dilated pupil."
        ),
        "citation": "Editorial placeholder: verify against an approved ophthalmology source.",
    },
    {
        "subject": "ent",
        "stem": (
            "In unilateral conductive hearing loss, where does the Weber test usually lateralize?"
        ),
        "options": (
            "Toward the affected ear",
            "Toward the unaffected ear",
            "Equally to both ears in every case",
            "Away from both ears",
        ),
        "correct": 0,
        "explanation": (
            "Bone-conducted sound lateralizes to the ear with conductive loss, partly because "
            "ambient masking is reduced and ossicular transmission differs."
        ),
        "citation": "Editorial placeholder: verify against an approved otorhinolaryngology source.",
    },
    {
        "subject": "obstetrics-gynaecology",
        "stem": "What is the most common cause of primary postpartum hemorrhage?",
        "options": (
            "Uterine atony",
            "Retained placental tissue",
            "Genital tract trauma",
            "Maternal coagulation disorder",
        ),
        "correct": 0,
        "explanation": (
            "Failure of the uterus to contract effectively after delivery is the commonest "
            "cause of primary postpartum hemorrhage."
        ),
        "citation": "Editorial placeholder: verify against an approved obstetrics source.",
    },
    {
        "subject": "orthopedics",
        "stem": (
            "Which finding is an important early clue to acute compartment syndrome in an "
            "injured limb?"
        ),
        "options": (
            "Pain worsened by passive stretch",
            "Absent pulse as the first change",
            "Fixed joint ankylosis",
            "Immediate muscle atrophy",
        ),
        "correct": 0,
        "explanation": (
            "Severe pain out of proportion to injury and pain on passive stretch can precede "
            "late findings such as pulselessness and permanent neurologic deficit."
        ),
        "citation": "Editorial placeholder: verify against an approved orthopedics source.",
    },
    {
        "subject": "anaesthesiology",
        "stem": "Which drug is the specific treatment for malignant hyperthermia?",
        "options": ("Dantrolene", "Naloxone", "Flumazenil", "Neostigmine"),
        "correct": 0,
        "explanation": (
            "Dantrolene reduces calcium release from skeletal-muscle sarcoplasmic reticulum "
            "and is central to the emergency treatment of malignant hyperthermia."
        ),
        "citation": "Editorial placeholder: verify against an approved anaesthesiology source.",
    },
    {
        "subject": "radiodiagnosis",
        "stem": "Which imaging modality does not use ionizing radiation?",
        "options": ("Ultrasonography", "Computed tomography", "Fluoroscopy", "Plain radiography"),
        "correct": 0,
        "explanation": (
            "Ultrasonography forms images using reflected high-frequency sound waves. The "
            "other listed modalities use ionizing x-rays."
        ),
        "citation": "Editorial placeholder: verify against an approved radiology source.",
    },
)


def sample_records() -> Iterator[dict[str, Any]]:
    labels = ("A", "B", "C", "D")
    for entry in SAMPLE_CATALOG:
        subject = entry["subject"]
        options = [
            {
                "label": label,
                "text": text,
                "is_correct": index == entry["correct"],
                "rationale": (
                    "Review the approved explanation and cited source after editorial approval."
                ),
            }
            for index, (label, text) in enumerate(zip(labels, entry["options"], strict=True))
        ]
        yield {
            "external_id": f"SAMPLE-ORIGINAL-{subject}",
            "title": f"Original editorial sample: {subject}",
            "status": "DRAFT",
            "stem": entry["stem"],
            "explanation": entry["explanation"],
            "source": SOURCE,
            "source_citation": entry["citation"],
            "difficulty": "0.400",
            "estimated_seconds": 60,
            "rights_holder": "NEET-PG Prep AI",
            "license_name": "Internal original-content development use",
            "rights_notes": "Original demonstration draft; review pending.",
            "options": options,
            "concepts": [
                {
                    "code": f"{subject}-core-foundations",
                    "role": "PRIMARY",
                    "weight": "1.000",
                }
            ],
        }

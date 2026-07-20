from __future__ import annotations

import hashlib
import json
import re
import struct
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlparse

from question_bank.data.neetpg_mock_v1.catalog import SUBJECT_ALLOCATIONS
from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    EvidenceSpec,
    QuestionSpec,
    QuestionStyle,
    TaxonomySpec,
    evidence,
)

CATALOG_RELEASE_ID = "2026-I1"
CATALOG_VERSION = f"neetpg-original-image-candidates-{CATALOG_RELEASE_ID.casefold()}"
CATALOG_MANIFEST_SCHEMA = "neetpg-original-image-candidate-manifest-v1"
EXPECTED_CATALOG_MANIFEST_SHA256 = (
    "7bb02ec111066eff30238a5f10ecde2338a260da740977a2fcada335f5696b00"
)
SOURCE_EXTERNAL_ID = f"ORIGINAL-NEETPG-IMAGE-{CATALOG_RELEASE_ID}"
EXTERNAL_ID_PREFIX = f"NEETPG-IMAGE-{CATALOG_RELEASE_ID}-"
EXPECTED_ASSETS = 8
ITEMS_PER_ASSET = 3
EXPECTED_ITEMS = EXPECTED_ASSETS * ITEMS_PER_ASSET
EXAM_QUESTION_COUNT = 180
MEDIA_ROOT = Path(__file__).resolve().parents[2] / "media" / "original"

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_ASSET_KEY_PATTERN = re.compile(r"^neetpg-image-v1/[a-z0-9]+(?:-[a-z0-9]+)*\.png$")
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PROHIBITED_ORIGIN_PHRASES = (
    "actual neet pg question",
    "actual neet-pg question",
    "memory based question",
    "memory-based question",
    "recalled exam",
    "recalled question",
    "previous year question",
    "prior year question",
    "pyq",
    "clinician reviewed",
    "clinician-reviewed",
    "independently reviewed",
)
_LEARNER_CONTENT_LEAKAGE_PHRASES = (
    "review candidate",
    "review-pending",
    "seed slug",
    "seed question",
    "test fixture",
    "qa fixture",
    "placeholder",
    "lorem ipsum",
    "internal authoring",
    "generated question",
)


class CatalogValidationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ImageAssetSpec:
    asset_key: str
    alt_text: str
    caption: str
    width: int
    height: int
    sha256: str
    kind: str = "IMAGE"
    mime_type: str = "image/png"
    provenance: str = "ORIGINAL_SYNTHETIC"
    generation_mode: str = "BUILT_IN_IMAGEGEN"
    review_status: str = "PENDING"


@dataclass(frozen=True, slots=True)
class ImageQuestionSpec:
    question: QuestionSpec
    asset: ImageAssetSpec
    asset_question_number: int
    why_code: str
    why_label: str
    why_detail: str


@dataclass(frozen=True, slots=True)
class DistractorSpec:
    text: str
    rationale: str


ASSETS: tuple[ImageAssetSpec, ...] = (
    ImageAssetSpec(
        asset_key="neetpg-image-v1/radiology-epidural-hematoma.png",
        alt_text=(
            "Synthetic axial non-contrast head CT with a large right-sided biconvex hyperdense "
            "extra-axial collection, ventricular compression, and leftward midline shift."
        ),
        caption="Original synthetic educational non-contrast head CT; no patient data.",
        width=1402,
        height=1122,
        sha256="b3bde4e344107ee204b704323802fd875228f86080ae36ad293b86cd1b574eda",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/radiology-rml-silhouette.png",
        alt_text=(
            "Synthetic frontal chest radiograph with focal air-space opacity in the right mid to "
            "lower medial lung that obscures the right heart border while the right diaphragm remains visible."
        ),
        caption="Original synthetic educational frontal chest radiograph; no patient data.",
        width=1137,
        height=1383,
        sha256="1e94f3070e1602935bc840691bc3da3512dff3fdad378f031e41a2d040774713",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/pathology-papillary-thyroid.png",
        alt_text=(
            "Synthetic H and E-style microscopic field with branching papillae, fibrovascular "
            "cores, crowded pale nuclei, nuclear grooves, and occasional intranuclear inclusions."
        ),
        caption="Original synthetic educational histology field; not a patient specimen.",
        width=1536,
        height=1024,
        sha256="dcf46e898059ccee1d5f4e2e3382758a8ed7f65d418fe20717bec22fa5823069",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/pathology-hodgkin.png",
        alt_text=(
            "Synthetic H and E-style lymph-node field containing a prominent binucleate giant "
            "cell with large eosinophilic nucleoli in a mixed inflammatory background."
        ),
        caption="Original synthetic educational histology field; not a patient specimen.",
        width=1448,
        height=1086,
        sha256="227b367e59c400b7780a6f434af704a8cf4092fe1ea99166f59d3b7abfcb851a",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/dermatology-plaque-psoriasis.png",
        alt_text=(
            "Synthetic clinical close-up of an extensor elbow with a sharply demarcated "
            "erythematous plaque covered by adherent silvery-white scale."
        ),
        caption="Original synthetic educational dermatology image; no real patient or identifier.",
        width=1536,
        height=1024,
        sha256="99bc15b05d3adde2e9d171dfd3def7027994f7e6410afd34715e181d0a35d0c8",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/dermatology-herpes-zoster.png",
        alt_text=(
            "Synthetic clinical close-up of grouped clear vesicles on an erythematous base in a "
            "unilateral band across one side of the trunk."
        ),
        caption="Original synthetic educational dermatology image; no real patient or identifier.",
        width=1536,
        height=1024,
        sha256="4d862961930b7fe3ab756b8379fe8739c1a4ba2039d02e70c7dfc0753a7035a1",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/instrument-macintosh-laryngoscope.png",
        alt_text=(
            "Synthetic isolated stainless-steel airway instrument with a textured handle, light "
            "source, and broad curved blade."
        ),
        caption="Original synthetic educational instrument image.",
        width=1536,
        height=1024,
        sha256="9f63c0259a339516ef3cc5344402f7e683c52876658e677c7be27062d98b6de4",
    ),
    ImageAssetSpec(
        asset_key="neetpg-image-v1/instrument-direct-ophthalmoscope.png",
        alt_text=(
            "Synthetic isolated black handheld ocular examination instrument with a viewing "
            "aperture, illumination head, focusing wheel, and battery handle."
        ),
        caption="Original synthetic educational instrument image.",
        width=1024,
        height=1536,
        sha256="85ab0eab49c7884b8b6f3bf058380acf8d90d08e7a2360ba8946a679d3eff25f",
    ),
)

EVIDENCE: tuple[EvidenceSpec, ...] = (
    evidence(
        "image-epidural-hematoma",
        "Neuroanatomy, Middle Meningeal Arteries",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK519545/",
        "Structure and Function; Clinical Significance: epidural hematoma, pterion, and middle meningeal artery",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-rml-silhouette",
        "Chest Roentgenography for Pulmonary Evaluation",
        "NCBI Bookshelf / Clinical Methods",
        "https://www.ncbi.nlm.nih.gov/books/NBK370/",
        "Localization of pulmonary opacities by the silhouette sign and lobar anatomy",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-papillary-thyroid",
        "Papillary Thyroid Carcinoma",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK536943/",
        "Histopathology: papillary architecture, diagnostic nuclear morphology, and lymphatic spread",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-hodgkin",
        "Hodgkin Lymphoma",
        "NCBI Bookshelf / StatPearls Publishing",
        "https://www.ncbi.nlm.nih.gov/books/NBK499969/",
        "Histopathology and immunophenotype of classical Hodgkin lymphoma",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-plaque-psoriasis",
        "Psoriasis: assessment and management (CG153)",
        "National Institute for Health and Care Excellence",
        "https://www.nice.org.uk/guidance/cg153",
        "Recognition and assessment of chronic plaque psoriasis; characteristic plaque distribution",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-herpes-zoster",
        "Clinical Overview of Shingles (Herpes Zoster)",
        "US Centers for Disease Control and Prevention",
        "https://www.cdc.gov/shingles/hcp/clinical-overview/index.html",
        "Clinical features, dermatomal distribution, latency, reactivation, and complications",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-macintosh-laryngoscope",
        "All India Difficult Airway Association 2025 Guidelines for unanticipated difficult airway in adults",
        "All India Difficult Airway Association / Indian Journal of Anaesthesia",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC12643155/",
        "Direct laryngoscopy, pre-oxygenation, attempt limitation, and preservation of oxygenation",
        verified_on="2026-07-17",
    ),
    evidence(
        "image-direct-ophthalmoscope",
        "Ophthalmoscopy",
        "Merck Manual Professional Edition",
        "https://www.merckmanuals.com/professional/eye-disorders/approach-to-the-ophthalmologic-patient/ophthalmoscopy",
        "Direct ophthalmoscope technique, focusing lenses, red reflex, optic disc, and fundus examination",
        verified_on="2026-07-17",
    ),
)

_SUBJECT_ESTIMATES = dict(SUBJECT_ALLOCATIONS)


def _d(text: str, rationale: str) -> DistractorSpec:
    return DistractorSpec(text=text, rationale=rationale)


def _build_item(
    *,
    position: int,
    suffix: str,
    subject: str,
    taxonomy: TaxonomySpec,
    asset: ImageAssetSpec,
    asset_question_number: int,
    stem: str,
    correct_answer: str,
    correct_rationale: str,
    distractors: tuple[DistractorSpec, DistractorSpec, DistractorSpec],
    explanation: str,
    evidence_key: str,
    difficulty: str,
    seconds: int,
    style: QuestionStyle = QuestionStyle.DATA_INTERPRETATION,
    cognitive: CognitiveLevel = CognitiveLevel.APPLICATION,
    why_code: str = "ORIGINAL_IMAGE_PATTERN_RECOGNITION",
    why_label: str = "Original image-based pattern recognition",
    why_detail: str = (
        "Selected to measure interpretation of a high-yield visual finding and application of that "
        "finding to a single best answer."
    ),
) -> ImageQuestionSpec:
    target_correct_index = (position - 1) % 4
    choices: list[tuple[str, str]] = [(item.text, item.rationale) for item in distractors]
    choices.insert(target_correct_index, (correct_answer, correct_rationale))
    options, rationales = zip(*choices, strict=True)
    question = QuestionSpec(
        slug=f"image-v1-{position:03d}-{suffix}",
        subject_code=subject,
        taxonomy=taxonomy,
        stem=stem,
        options=(options[0], options[1], options[2], options[3]),
        correct_index=target_correct_index,
        explanation=explanation,
        rationales=(rationales[0], rationales[1], rationales[2], rationales[3]),
        evidence_key=evidence_key,
        difficulty=Decimal(difficulty),
        estimated_seconds=seconds,
        style=style,
        cognitive_level=cognitive,
    )
    return ImageQuestionSpec(
        question=question,
        asset=asset,
        asset_question_number=asset_question_number,
        why_code=why_code,
        why_label=why_label,
        why_detail=why_detail,
    )


RAD_EPIDURAL = TaxonomySpec(
    domain_code="general-radiodiagnosis",
    domain_name="General Radiodiagnosis",
    topic_code="rad-neuro-trauma",
    topic_name="Neurotrauma imaging",
    concept_code="rad-neuro-trauma-epidural",
    concept_name="Epidural hematoma on non-contrast CT",
    learning_objective=(
        "Recognize an acute epidural hematoma, explain its suture-limited biconvex shape, and identify "
        "the typical middle meningeal arterial source."
    ),
)
RAD_RML = TaxonomySpec(
    domain_code="general-radiodiagnosis",
    domain_name="General Radiodiagnosis",
    topic_code="rad-thoracic-localization",
    topic_name="Thoracic opacity localization",
    concept_code="rad-thoracic-rml-silhouette",
    concept_name="Right-middle-lobe opacity and the silhouette sign",
    learning_objective=(
        "Localize a right-middle-lobe air-space opacity using loss of the right cardiac border and "
        "predict its corresponding lateral-radiograph position."
    ),
)
PATH_PTC = TaxonomySpec(
    domain_code="pathological-anatomy",
    domain_name="Pathological Anatomy",
    topic_code="pathology-tumor-morphology",
    topic_name="Diagnostic tumor morphology",
    concept_code="path-papillary-thyroid-nuclear-features",
    concept_name="Nuclear features of papillary thyroid carcinoma",
    learning_objective=(
        "Diagnose papillary thyroid carcinoma from nuclear clearing, grooves, and intranuclear inclusions."
    ),
)
PATH_HODGKIN = TaxonomySpec(
    domain_code="pathological-anatomy",
    domain_name="Pathological Anatomy",
    topic_code="pathology-tumor-morphology",
    topic_name="Diagnostic tumor morphology",
    concept_code="path-classical-hodgkin-cd15-cd30",
    concept_name="Classical Hodgkin lymphoma CD15/CD30 phenotype",
    learning_objective=(
        "Identify classical Hodgkin lymphoma from Reed-Sternberg morphology and CD15/CD30 with weak PAX5."
    ),
)
DERM_PSORIASIS = TaxonomySpec(
    domain_code="general-dermatology",
    domain_name="General Dermatology",
    topic_code="derm-papulosquamous-disorders",
    topic_name="Papulosquamous disorders",
    concept_code="derm-chronic-plaque-psoriasis",
    concept_name="Chronic plaque psoriasis",
    learning_objective=(
        "Identify chronic plaque psoriasis from extensor plaques with silvery scale and relate the "
        "clinical morphology to Auspitz sign and characteristic epidermal histology."
    ),
)
DERM_ZOSTER = TaxonomySpec(
    domain_code="general-dermatology",
    domain_name="General Dermatology",
    topic_code="derm-viral-eruptions",
    topic_name="Viral skin eruptions",
    concept_code="derm-herpes-zoster-dermatomal",
    concept_name="Dermatomal herpes zoster",
    learning_objective=(
        "Recognize localized herpes zoster from unilateral grouped vesicles and explain its sensory-"
        "ganglion latency and dermatomal distribution."
    ),
)
ANAES_LARYNGOSCOPE = TaxonomySpec(
    domain_code="general-anaesthesiology",
    domain_name="General Anaesthesiology",
    topic_code="anaes-airway-instruments",
    topic_name="Airway instruments",
    concept_code="anaes-macintosh-direct-laryngoscope",
    concept_name="Macintosh direct laryngoscope",
    learning_objective=(
        "Identify a Macintosh laryngoscope, place its curved-blade tip in the vallecula, and preserve "
        "oxygenation while limiting repeated intubation attempts."
    ),
)
OPHTH_DIRECT = TaxonomySpec(
    domain_code="general-ophthalmology",
    domain_name="General Ophthalmology",
    topic_code="ophth-fundus-instruments",
    topic_name="Fundus examination instruments",
    concept_code="ophth-direct-ophthalmoscope",
    concept_name="Direct ophthalmoscope optics and use",
    learning_objective=(
        "Identify a direct ophthalmoscope and apply its optical, focusing, red-reflex, optic-disc, "
        "and fundus-examination properties."
    ),
)


QUESTIONS: tuple[ImageQuestionSpec, ...] = (
    _build_item(
        position=1,
        suffix="epidural-identification",
        subject="radiodiagnosis",
        taxonomy=RAD_EPIDURAL,
        asset=ASSETS[0],
        asset_question_number=1,
        stem=(
            "After a temporal head injury and a lucid interval, the patient's consciousness worsens. "
            "The displayed non-contrast CT is obtained. Which diagnosis best explains the image?"
        ),
        correct_answer="Acute epidural hematoma",
        correct_rationale=(
            "The hyperdense, biconvex extra-axial collection with mass effect is the classic acute "
            "CT appearance of an epidural hematoma."
        ),
        distractors=(
            _d(
                "Acute subdural hematoma",
                "A typical acute subdural hematoma is crescentic and spreads along the cerebral convexity rather than forming this lentiform collection.",
            ),
            _d(
                "Subarachnoid hemorrhage",
                "Subarachnoid blood outlines sulci and basal cisterns instead of producing a discrete biconvex extra-axial mass.",
            ),
            _d(
                "Hemorrhagic cerebral contusion",
                "A contusion is intraparenchymal, often heterogeneous and frontal or temporal, rather than a sharply marginated extra-axial lens.",
            ),
        ),
        explanation=(
            "The synthetic CT shows a large hyperdense lentiform extra-axial collection, compression "
            "of the adjacent hemisphere and ventricle, and contralateral midline shift. Acute epidural "
            "blood separates dura from the inner table but is usually limited at sutures where dura is "
            "firmly attached. In the stated temporal-trauma setting, the presentation and morphology are "
            "most consistent with an epidural hematoma requiring urgent neurosurgical assessment."
        ),
        evidence_key="image-epidural-hematoma",
        difficulty="0.34",
        seconds=60,
    ),
    _build_item(
        position=2,
        suffix="epidural-shape",
        subject="radiodiagnosis",
        taxonomy=RAD_EPIDURAL,
        asset=ASSETS[0],
        asset_question_number=2,
        stem=(
            "The extra-axial collection in the displayed CT has a lentiform contour and is sharply "
            "bounded. Which anatomical relationship best explains this shape?"
        ),
        correct_answer="Firm dural attachment at cranial sutures limits the spread of epidural blood",
        correct_rationale=(
            "Epidural blood dissects between skull and dura but usually cannot pass the tight dural "
            "attachments at sutures, producing a biconvex boundary."
        ),
        distractors=(
            _d(
                "Bridging veins freely cross sutures but stop at the falx",
                "Bridging-vein injury classically produces a crescentic subdural collection; it does not explain this suture-limited lens.",
            ),
            _d(
                "Blood is confined within one cortical gyrus by the pia mater",
                "The collection is extra-axial rather than confined to a gyrus or the subpial compartment.",
            ),
            _d(
                "Cerebrospinal fluid pressure molds all extra-axial hemorrhage into a biconvex lens",
                "Extra-axial shape depends primarily on compartment anatomy; subdural blood is usually crescentic despite the same CSF environment.",
            ),
        ),
        explanation=(
            "An epidural collection lies between the calvarium and dura. The dura adheres strongly at "
            "suture lines, so accumulating blood remains locally bounded and expands inward, creating a "
            "lentiform or biconvex contour. A subdural collection occupies the potential space between "
            "dura and arachnoid and can spread more widely along the convexity, producing a crescentic shape."
        ),
        evidence_key="image-epidural-hematoma",
        difficulty="0.48",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    _build_item(
        position=3,
        suffix="epidural-vessel",
        subject="radiodiagnosis",
        taxonomy=RAD_EPIDURAL,
        asset=ASSETS[0],
        asset_question_number=3,
        stem=(
            "A fracture through the pterion accompanies the displayed acute collection. Which vessel "
            "is the most likely source of the hemorrhage?"
        ),
        correct_answer="Anterior division of the middle meningeal artery",
        correct_rationale=(
            "The anterior middle meningeal artery runs against the inner table beneath the pterion and "
            "is the classic arterial source of a temporal epidural hematoma."
        ),
        distractors=(
            _d(
                "Superior sagittal sinus",
                "This midline dural venous sinus is not the structure classically vulnerable beneath a lateral pterion fracture.",
            ),
            _d(
                "Cortical bridging veins",
                "Tearing of bridging veins is the usual mechanism of subdural rather than temporal epidural hemorrhage.",
            ),
            _d(
                "Lenticulostriate arteries",
                "These deep perforators produce intraparenchymal basal-ganglia hemorrhage, not a suture-limited extra-axial lens.",
            ),
        ),
        explanation=(
            "The anterior division of the middle meningeal artery is closely applied to the inner "
            "surface of the temporal bone at the pterion. A fracture can tear the artery, allowing rapid "
            "arterial accumulation between bone and dura. The expanding collection compresses the brain "
            "and can cause a lucid interval followed by abrupt neurological deterioration."
        ),
        evidence_key="image-epidural-hematoma",
        difficulty="0.39",
        seconds=60,
    ),
    _build_item(
        position=4,
        suffix="rml-localization",
        subject="radiodiagnosis",
        taxonomy=RAD_RML,
        asset=ASSETS[1],
        asset_question_number=1,
        stem=(
            "A febrile patient with productive cough has the displayed frontal chest radiograph. "
            "Which lobe is most likely affected by the focal air-space opacity?"
        ),
        correct_answer="Right middle lobe",
        correct_rationale=(
            "Loss of the right cardiac border with preservation of the right hemidiaphragm localizes "
            "air-space disease to the right middle lobe."
        ),
        distractors=(
            _d(
                "Right lower lobe",
                "Right-lower-lobe disease more characteristically obscures the right hemidiaphragm on the frontal view.",
            ),
            _d(
                "Left upper lobe",
                "A left-upper-lobe or lingular opacity would affect left-sided interfaces rather than the right heart border.",
            ),
            _d(
                "Right upper lobe",
                "Right-upper-lobe consolidation usually lies above the minor fissure and does not selectively erase the lower right cardiac border.",
            ),
        ),
        explanation=(
            "The silhouette sign localizes an opacity when it contacts and erases the border of a "
            "structure with the same radiographic density. The right middle lobe lies beside the right "
            "atrium, so middle-lobe consolidation obscures the right cardiac border. Because the lower "
            "lobe remains aerated between the lesion and diaphragm, the right hemidiaphragm stays visible."
        ),
        evidence_key="image-rml-silhouette",
        difficulty="0.37",
        seconds=65,
    ),
    _build_item(
        position=5,
        suffix="rml-silhouette-mechanism",
        subject="radiodiagnosis",
        taxonomy=RAD_RML,
        asset=ASSETS[1],
        asset_question_number=2,
        stem=(
            "In the displayed radiograph, the opacity removes the normally visible right heart border. "
            "What does this silhouette sign specifically indicate?"
        ),
        correct_answer="The opacity is in direct anatomical contact with the right atrial border",
        correct_rationale=(
            "Two adjacent structures of similar radiographic density lose their interface; the medial "
            "right middle lobe directly abuts the right atrium."
        ),
        distractors=(
            _d(
                "The cardiac silhouette is enlarged by a pericardial effusion",
                "Pericardial fluid can enlarge the overall cardiac contour but does not explain a focal adjacent air-space opacity selectively erasing one border.",
            ),
            _d(
                "The opacity must lie posterior to the heart without touching it",
                "A lesion separated from the heart by aerated lung preserves the cardiac interface rather than obscuring it.",
            ),
            _d(
                "The opacity contains air of the same density as the normal lung",
                "Air-space opacity is denser than normal lung; border loss occurs because it matches adjacent soft-tissue density, not air density.",
            ),
        ),
        explanation=(
            "A visible radiographic edge requires adjacent tissues of different density. When air in "
            "the medial right middle lobe is replaced by fluid or inflammatory material, that lobe and "
            "the right atrium have similar soft-tissue density. Their shared border disappears, indicating "
            "anatomical contact and thereby localizing the opacity."
        ),
        evidence_key="image-rml-silhouette",
        difficulty="0.51",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    _build_item(
        position=6,
        suffix="rml-lateral-view",
        subject="radiodiagnosis",
        taxonomy=RAD_RML,
        asset=ASSETS[1],
        asset_question_number=3,
        stem=(
            "A lateral chest radiograph is requested to confirm the lobar localization inferred from "
            "the displayed frontal image. Which lateral-view pattern is most expected?"
        ),
        correct_answer="A triangular anterior opacity bounded by the minor and major fissures",
        correct_rationale=(
            "The right middle lobe lies anteriorly between the horizontal minor fissure and oblique "
            "major fissure, so consolidation assumes this wedge-like lateral position."
        ),
        distractors=(
            _d(
                "A posterior basal opacity below the major fissure",
                "That position is typical of lower-lobe disease rather than a right-middle-lobe opacity.",
            ),
            _d(
                "An apical opacity entirely above the minor fissure",
                "An opacity confined above the minor fissure localizes to the right upper lobe.",
            ),
            _d(
                "A retrosternal hyperlucent space with flattened diaphragms",
                "This describes hyperinflation rather than a focal middle-lobe air-space process.",
            ),
        ),
        explanation=(
            "On the lateral view, the right middle lobe occupies an anterior wedge between the minor "
            "fissure superiorly and the major fissure posteriorly. Consolidation therefore creates a "
            "triangular anterior opacity. The paired views reinforce the frontal silhouette-sign "
            "localization and distinguish middle-lobe disease from posterior lower-lobe disease."
        ),
        evidence_key="image-rml-silhouette",
        difficulty="0.58",
        seconds=75,
    ),
    _build_item(
        position=7,
        suffix="ptc-identification",
        subject="pathology",
        taxonomy=PATH_PTC,
        asset=ASSETS[2],
        asset_question_number=1,
        stem=(
            "A thyroid nodule yields the displayed synthetic histology field. Which diagnosis is most "
            "strongly supported by the papillary architecture and nuclear appearance?"
        ),
        correct_answer="Papillary thyroid carcinoma",
        correct_rationale=(
            "Branching papillae with fibrovascular cores plus crowded clear nuclei, grooves, and "
            "pseudoinclusions are defining features of papillary thyroid carcinoma."
        ),
        distractors=(
            _d(
                "Follicular thyroid carcinoma",
                "Follicular carcinoma is defined by capsular or vascular invasion and usually lacks the characteristic papillary-type nuclei shown here.",
            ),
            _d(
                "Medullary thyroid carcinoma",
                "Medullary carcinoma shows neuroendocrine cells and stromal amyloid rather than branching papillae with papillary-type nuclei.",
            ),
            _d(
                "Anaplastic thyroid carcinoma",
                "Anaplastic carcinoma is an undifferentiated pleomorphic tumor, not this orderly papillary epithelial proliferation.",
            ),
        ),
        explanation=(
            "Papillary thyroid carcinoma is diagnosed primarily by its nuclear morphology: enlargement "
            "and overlap, optical clearing, longitudinal grooves, and intranuclear cytoplasmic "
            "pseudoinclusions. Papillae with fibrovascular cores support the diagnosis but are not required "
            "in every variant. These features distinguish it from follicular, medullary, and anaplastic tumors."
        ),
        evidence_key="image-papillary-thyroid",
        difficulty="0.36",
        seconds=60,
    ),
    _build_item(
        position=8,
        suffix="ptc-nuclear-feature",
        subject="pathology",
        taxonomy=PATH_PTC,
        asset=ASSETS[2],
        asset_question_number=2,
        stem=(
            "The displayed thyroid micrograph suggests a papillary-pattern neoplasm. Which finding "
            "provides the most diagnosis-defining evidence rather than merely supporting architecture?"
        ),
        correct_answer="Nuclear clearing with grooves and intranuclear cytoplasmic pseudoinclusions",
        correct_rationale=(
            "Papillary thyroid carcinoma is defined by its characteristic nuclear constellation, even "
            "when papillae are inconspicuous or absent in a variant."
        ),
        distractors=(
            _d(
                "Capsular invasion by uniform follicles without papillary-type nuclei",
                "Capsular or vascular invasion establishes follicular carcinoma and points away from the nuclear pattern in this image.",
            ),
            _d(
                "Amyloid deposition surrounding calcitonin-positive cells",
                "This is the characteristic morphology and product of medullary thyroid carcinoma.",
            ),
            _d(
                "Marked pleomorphism with atypical mitoses and tumor necrosis",
                "These findings suggest anaplastic or another high-grade carcinoma, not differentiated papillary thyroid carcinoma.",
            ),
        ),
        explanation=(
            "Papillary architecture can occur in several lesions, so the decisive finding is the "
            "papillary-thyroid nuclear phenotype: clear or ground-glass chromatin, crowding, grooves, "
            "and intranuclear cytoplasmic inclusions. Follicular carcinoma instead requires capsular or "
            "vascular invasion, while medullary carcinoma has neuroendocrine morphology and amyloid."
        ),
        evidence_key="image-papillary-thyroid",
        difficulty="0.53",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    _build_item(
        position=9,
        suffix="ptc-spread",
        subject="pathology",
        taxonomy=PATH_PTC,
        asset=ASSETS[2],
        asset_question_number=3,
        stem=(
            "After identifying the neoplasm represented by the displayed thyroid micrograph, which "
            "pattern of spread is most characteristic?"
        ),
        correct_answer="Lymphatic spread to regional cervical lymph nodes",
        correct_rationale=(
            "Papillary thyroid carcinoma characteristically spreads through lymphatics and may present "
            "with cervical nodal metastases despite an indolent primary tumor."
        ),
        distractors=(
            _d(
                "Predominantly hematogenous spread to bone without nodal disease",
                "Hematogenous spread, especially to bone and lung, is more characteristic of follicular thyroid carcinoma.",
            ),
            _d(
                "Transcoelomic dissemination throughout the peritoneum",
                "The thyroid has no direct peritoneal surface relationship, and this is not the expected route for papillary carcinoma.",
            ),
            _d(
                "Perineural spread along the facial nerve",
                "Facial-nerve perineural spread is not a characteristic dissemination pattern of papillary thyroid carcinoma.",
            ),
        ),
        explanation=(
            "Papillary thyroid carcinoma favors lymphatic dissemination to central and lateral cervical "
            "nodes. Nodal involvement is common and does not necessarily imply the same prognosis as "
            "distant hematogenous metastasis. Follicular carcinoma, in contrast, more often invades "
            "vessels and spreads hematogenously to bone or lung."
        ),
        evidence_key="image-papillary-thyroid",
        difficulty="0.44",
        seconds=60,
    ),
    _build_item(
        position=10,
        suffix="hodgkin-cell",
        subject="pathology",
        taxonomy=PATH_HODGKIN,
        asset=ASSETS[3],
        asset_question_number=1,
        stem=(
            "The displayed lymph-node field contains a large binucleate cell with two prominent "
            "eosinophilic nucleoli. What is this characteristic cell?"
        ),
        correct_answer="Reed-Sternberg cell",
        correct_rationale=(
            "A large binucleate or bilobed cell with mirror-image prominent nucleoli produces the "
            "classic owl-eye appearance of a Reed-Sternberg cell."
        ),
        distractors=(
            _d(
                "Touton giant cell",
                "Touton cells have a ring of nuclei surrounding eosinophilic cytoplasm and foamy peripheral cytoplasm, usually in xanthomatous lesions.",
            ),
            _d(
                "Langhans giant cell",
                "Langhans cells contain many nuclei arranged peripherally in a horseshoe pattern within granulomas.",
            ),
            _d(
                "Megakaryocyte",
                "Megakaryocytes have a multilobulated nucleus and normally reside in marrow rather than as owl-eye cells in a lymph-node inflammatory background.",
            ),
        ),
        explanation=(
            "The large cell has abundant cytoplasm and two mirror-image nuclei, each containing a large "
            "eosinophilic nucleolus with perinucleolar clearing. This owl-eye morphology is characteristic "
            "of a classic Reed-Sternberg cell. Diagnosis still requires the appropriate tissue background "
            "and immunophenotype because Reed-Sternberg-like cells can occur in other conditions."
        ),
        evidence_key="image-hodgkin",
        difficulty="0.31",
        seconds=55,
    ),
    _build_item(
        position=11,
        suffix="hodgkin-phenotype",
        subject="pathology",
        taxonomy=PATH_HODGKIN,
        asset=ASSETS[3],
        asset_question_number=2,
        stem=(
            "Classical Hodgkin lymphoma is suspected from the displayed morphology. Which "
            "immunophenotypic profile most strongly supports that diagnosis?"
        ),
        correct_answer="CD30 positive, CD15 often positive, with weak PAX5 expression",
        correct_rationale=(
            "Classical Reed-Sternberg cells are strongly CD30 positive, frequently CD15 positive, and "
            "retain only weak expression of the B-cell transcription factor PAX5."
        ),
        distractors=(
            _d(
                "CD20 strong, BCL6 positive, CD30 negative",
                "This strong mature B-cell phenotype is not the usual profile of classical Reed-Sternberg cells.",
            ),
            _d(
                "Cyclin D1 positive with an IGH-CCND1 rearrangement",
                "Cyclin D1 overexpression and IGH-CCND1 rearrangement support mantle-cell lymphoma.",
            ),
            _d(
                "Myeloperoxidase positive with cytoplasmic Auer rods",
                "These are markers and morphology of myeloid differentiation rather than classical Hodgkin lymphoma.",
            ),
        ),
        explanation=(
            "Classical Hodgkin Reed-Sternberg cells typically express CD30 strongly and CD15 in most "
            "cases, while PAX5 is weak because the cells have lost much of the mature B-cell program. "
            "Strong diffuse B-cell markers suggest another lymphoma, cyclin D1 suggests mantle-cell "
            "lymphoma, and myeloperoxidase indicates myeloid lineage."
        ),
        evidence_key="image-hodgkin",
        difficulty="0.52",
        seconds=65,
    ),
    _build_item(
        position=12,
        suffix="hodgkin-background",
        subject="pathology",
        taxonomy=PATH_HODGKIN,
        asset=ASSETS[3],
        asset_question_number=3,
        stem=(
            "In a biopsy with the displayed Reed-Sternberg morphology, which statement best describes "
            "the cellular composition of classical Hodgkin lymphoma?"
        ),
        correct_answer="Neoplastic cells are sparse within a cytokine-rich reactive inflammatory background",
        correct_rationale=(
            "Reed-Sternberg cells usually form only a small fraction of the mass; recruited lymphocytes, "
            "eosinophils, plasma cells, histiocytes, and stromal cells constitute most of the lesion."
        ),
        distractors=(
            _d(
                "Nearly every cell is a monomorphic neoplastic lymphoblast",
                "A monomorphic sheet of blasts suggests an acute leukemia or aggressive non-Hodgkin lymphoma, not the mixed Hodgkin background.",
            ),
            _d(
                "The lesion consists entirely of non-neoplastic granulomas without malignant cells",
                "Granulomas can occur, but classical Hodgkin lymphoma requires identifiable neoplastic Reed-Sternberg cells in context.",
            ),
            _d(
                "The dominant cells are metastatic epithelial cells forming cohesive glands",
                "Cohesive gland-forming epithelial cells support metastatic adenocarcinoma rather than Hodgkin lymphoma.",
            ),
        ),
        explanation=(
            "Classical Hodgkin lymphoma is unusual because the malignant Reed-Sternberg cells are often "
            "rare. Their cytokines and chemokines recruit a large reactive population of T lymphocytes, "
            "eosinophils, histiocytes, plasma cells, and fibroblasts. Correct interpretation therefore "
            "combines the sparse diagnostic cells, mixed background, architecture, and immunophenotype."
        ),
        evidence_key="image-hodgkin",
        difficulty="0.57",
        seconds=70,
        cognitive=CognitiveLevel.REASONING,
    ),
    _build_item(
        position=13,
        suffix="psoriasis-identification",
        subject="dermatology",
        taxonomy=DERM_PSORIASIS,
        asset=ASSETS[4],
        asset_question_number=1,
        stem=(
            "The displayed extensor-elbow lesion is chronic, sharply demarcated, and covered by "
            "adherent silvery-white scale. Which diagnosis is most likely?"
        ),
        correct_answer="Chronic plaque psoriasis",
        correct_rationale=(
            "A well-demarcated erythematous plaque with silvery scale on an extensor surface is the "
            "classic morphology and distribution of chronic plaque psoriasis."
        ),
        distractors=(
            _d(
                "Atopic dermatitis",
                "Adult atopic dermatitis is usually intensely pruritic and flexural, often with lichenification rather than this extensor silvery plaque.",
            ),
            _d(
                "Tinea corporis",
                "Tinea more often has an annular advancing scaly edge with central clearing rather than uniformly thick silvery scale.",
            ),
            _d(
                "Lichen planus",
                "Lichen planus produces pruritic purple polygonal flat-topped papules, often with Wickham striae, not this plaque morphology.",
            ),
        ),
        explanation=(
            "Chronic plaque psoriasis produces sharply marginated erythematous plaques with adherent "
            "micaceous or silvery scale, commonly on extensor elbows and knees, scalp, and lumbosacral "
            "area. Distribution and surface change distinguish it from flexural eczematous dermatitis, "
            "annular dermatophyte infection, and the violaceous papules of lichen planus."
        ),
        evidence_key="image-plaque-psoriasis",
        difficulty="0.30",
        seconds=55,
    ),
    _build_item(
        position=14,
        suffix="psoriasis-auspitz",
        subject="dermatology",
        taxonomy=DERM_PSORIASIS,
        asset=ASSETS[4],
        asset_question_number=2,
        stem=(
            "If the scale over the displayed lesion is gently removed, which classic bedside finding "
            "may appear because capillaries lie close to the thinned suprapapillary epidermis?"
        ),
        correct_answer="Multiple pinpoint bleeding spots (Auspitz sign)",
        correct_rationale=(
            "Removing psoriatic scale can expose dilated papillary capillaries beneath thin "
            "suprapapillary plates, creating pinpoint bleeding called Auspitz sign."
        ),
        distractors=(
            _d(
                "A moist, beefy-red base with peripheral satellite pustules",
                "This pattern suggests candidal intertrigo rather than a classic sign elicited from plaque psoriasis.",
            ),
            _d(
                "A positive Nikolsky sign with broad epidermal detachment",
                "Nikolsky sign reflects superficial epidermal separation in blistering or toxin-mediated disorders, not routine plaque psoriasis.",
            ),
            _d(
                "Central clearing with an advancing vesicular border",
                "An advancing annular border and central clearing favor dermatophytosis rather than scale removal from psoriasis.",
            ),
        ),
        explanation=(
            "Psoriatic epidermis shows regular acanthosis with elongated rete ridges and thinning over "
            "dermal papillae. Dilated capillaries approach the surface beneath these thin suprapapillary "
            "plates. Removing adherent scale may therefore produce multiple pinpoint bleeding sites, "
            "the Auspitz sign. It is supportive but not required for diagnosis."
        ),
        evidence_key="image-plaque-psoriasis",
        difficulty="0.42",
        seconds=60,
    ),
    _build_item(
        position=15,
        suffix="psoriasis-histology",
        subject="dermatology",
        taxonomy=DERM_PSORIASIS,
        asset=ASSETS[4],
        asset_question_number=3,
        stem=(
            "A punch biopsy is taken from the displayed plaque. Which histopathological combination "
            "would best support the clinical diagnosis?"
        ),
        correct_answer="Regular acanthosis, parakeratosis, and neutrophils in the stratum corneum",
        correct_rationale=(
            "Psoriasis classically combines psoriasiform epidermal hyperplasia with parakeratosis and "
            "Munro microabscesses formed by neutrophils in the stratum corneum."
        ),
        distractors=(
            _d(
                "Suprabasal acantholysis with a row of tombstone basal cells",
                "This is characteristic of pemphigus vulgaris rather than chronic plaque psoriasis.",
            ),
            _d(
                "Subepidermal blister with linear basement-membrane IgG",
                "This pattern supports bullous pemphigoid, a blistering disorder unlike the displayed scaly plaque.",
            ),
            _d(
                "Full-thickness keratinocyte atypia with disordered maturation",
                "This suggests squamous intraepidermal neoplasia rather than inflammatory plaque psoriasis.",
            ),
        ),
        explanation=(
            "The expected psoriatic pattern includes regular acanthosis with elongated rete ridges, "
            "parakeratosis, diminished granular layer, thinning over dermal papillae, and dilated "
            "papillary vessels. Neutrophils within the stratum corneum form Munro microabscesses; "
            "neutrophils in the epidermis can form spongiform pustules of Kogoj."
        ),
        evidence_key="image-plaque-psoriasis",
        difficulty="0.53",
        seconds=70,
    ),
    _build_item(
        position=16,
        suffix="zoster-identification",
        subject="dermatology",
        taxonomy=DERM_ZOSTER,
        asset=ASSETS[5],
        asset_question_number=1,
        stem=(
            "A patient reports burning pain followed by the unilateral grouped vesicles shown in the "
            "displayed truncal image. Which diagnosis is most likely?"
        ),
        correct_answer="Herpes zoster",
        correct_rationale=(
            "Painful grouped vesicles on an erythematous base confined to a unilateral dermatomal band "
            "are characteristic of herpes zoster."
        ),
        distractors=(
            _d(
                "Herpes simplex labialis",
                "Herpes simplex commonly recurs at oral or genital sites and does not usually produce this broad unilateral truncal dermatome.",
            ),
            _d(
                "Bullous impetigo",
                "Bullous impetigo produces superficial flaccid bullae and erosions, often without a painful dermatomal distribution.",
            ),
            _d(
                "Allergic contact dermatitis",
                "Contact dermatitis follows exposure geometry and is intensely pruritic; it is not typically a painful grouped-vesicle dermatome.",
            ),
        ),
        explanation=(
            "Herpes zoster results from reactivation of latent varicella-zoster virus in a sensory "
            "ganglion. Prodromal pain or dysesthesia is followed by grouped vesicles on an erythematous "
            "base in the corresponding unilateral dermatome. The typical localized eruption respects "
            "the midline and evolves through pustulation, crusting, and healing."
        ),
        evidence_key="image-herpes-zoster",
        difficulty="0.29",
        seconds=55,
    ),
    _build_item(
        position=17,
        suffix="zoster-latency",
        subject="dermatology",
        taxonomy=DERM_ZOSTER,
        asset=ASSETS[5],
        asset_question_number=2,
        stem=(
            "The displayed eruption reflects reactivation after childhood varicella. Where had the "
            "virus remained latent before this episode?"
        ),
        correct_answer="Sensory dorsal-root or cranial-nerve ganglia",
        correct_rationale=(
            "Varicella-zoster virus establishes lifelong latency in sensory ganglion neurons and "
            "reactivates along the supplied dermatome."
        ),
        distractors=(
            _d(
                "Hepatocyte nuclei",
                "Varicella-zoster latency is neuronal rather than a persistent latent infection of hepatocytes.",
            ),
            _d(
                "Bone-marrow megakaryocytes",
                "Megakaryocytes are not the reservoir that explains reactivation along a sensory dermatome.",
            ),
            _d(
                "Stratum-corneum keratinocytes",
                "The superficial epidermis is shed and cannot provide lifelong latency; ganglion neurons are the durable reservoir.",
            ),
        ),
        explanation=(
            "After primary varicella, viral genomes persist in sensory dorsal-root ganglia or cranial-"
            "nerve ganglia. Declining cell-mediated immune control, age, or immunosuppression can permit "
            "reactivation. Virus then travels along the sensory nerve to skin, producing pain and a "
            "vesicular eruption in the ganglion's dermatome."
        ),
        evidence_key="image-herpes-zoster",
        difficulty="0.38",
        seconds=55,
    ),
    _build_item(
        position=18,
        suffix="zoster-distribution",
        subject="dermatology",
        taxonomy=DERM_ZOSTER,
        asset=ASSETS[5],
        asset_question_number=3,
        stem=(
            "Which mechanism best explains why the localized eruption in the displayed image forms a "
            "unilateral band that usually does not cross the midline?"
        ),
        correct_answer="Reactivation in one sensory ganglion distributes virus along its corresponding dermatome",
        correct_rationale=(
            "A localized ganglion and its unilateral sensory-nerve territory determine the classic "
            "dermatomal band of herpes zoster."
        ),
        distractors=(
            _d(
                "Hematogenous spread selects only skin exposed to sunlight",
                "Sunlight distribution does not define the painful unilateral dermatome, and localized zoster is not shaped by selective hematogenous seeding.",
            ),
            _d(
                "A contact allergen touches exactly one thoracic nerve root",
                "External contact geometry can be unilateral but does not map reproducibly to a single sensory dermatome or explain zoster pain.",
            ),
            _d(
                "A fungal hypha advances centrifugally from one central inoculation point",
                "Dermatophytes produce annular advancing borders rather than grouped vesicles distributed along a nerve territory.",
            ),
        ),
        explanation=(
            "Each dorsal-root or cranial sensory ganglion supplies a defined cutaneous territory. "
            "Reactivation within one ganglion and centrifugal viral transport along its sensory axons "
            "produce a unilateral dermatomal band. Localized zoster therefore usually respects the "
            "midline, although disseminated or multidermatomal disease can occur in immunocompromised patients."
        ),
        evidence_key="image-herpes-zoster",
        difficulty="0.49",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _build_item(
        position=19,
        suffix="macintosh-identification",
        subject="anaesthesiology",
        taxonomy=ANAES_LARYNGOSCOPE,
        asset=ASSETS[6],
        asset_question_number=1,
        stem=(
            "Which airway instrument is represented by the displayed curved illuminated blade and handle?"
        ),
        correct_answer="Macintosh direct laryngoscope",
        correct_rationale=(
            "The broad curved blade attached to an illuminated handle is the characteristic Macintosh "
            "direct laryngoscope configuration."
        ),
        distractors=(
            _d(
                "Miller straight-blade laryngoscope",
                "A Miller blade is straight and is advanced to lift the epiglottis directly rather than using this curved Macintosh profile.",
            ),
            _d(
                "Magill intubating forceps",
                "Magill forceps are angled grasping forceps used in the oropharynx, not an illuminated viewing blade and handle.",
            ),
            _d(
                "Guedel oropharyngeal airway",
                "A Guedel airway is a curved plastic airway adjunct without a light, viewing blade, or battery handle.",
            ),
        ),
        explanation=(
            "The instrument is a Macintosh direct laryngoscope. Its curved blade is inserted along the "
            "right side of the tongue and used to displace the tongue leftward. The distal tip is placed "
            "in the vallecula so forward and upward force tensions the hyoepiglottic ligament and lifts "
            "the epiglottis indirectly, exposing the laryngeal inlet."
        ),
        evidence_key="image-macintosh-laryngoscope",
        difficulty="0.27",
        seconds=50,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.RECALL,
        why_code="ORIGINAL_INSTRUMENT_IDENTIFICATION",
        why_label="Original instrument identification",
        why_detail=(
            "Selected to test recognition and safe use of a high-yield airway instrument with an "
            "original synthetic asset; medical and item-writing review remain pending."
        ),
    ),
    _build_item(
        position=20,
        suffix="macintosh-vallecula",
        subject="anaesthesiology",
        taxonomy=ANAES_LARYNGOSCOPE,
        asset=ASSETS[6],
        asset_question_number=2,
        stem=(
            "During conventional use of the displayed curved blade in an adult, where should its tip "
            "be positioned to expose the glottis?"
        ),
        correct_answer="In the vallecula to lift the epiglottis indirectly",
        correct_rationale=(
            "The Macintosh tip sits in the vallecula and tensions the hyoepiglottic ligament, elevating "
            "the epiglottis without directly pinning it."
        ),
        distractors=(
            _d(
                "Beyond the vocal cords inside the trachea",
                "The laryngoscope visualizes the cords; advancing its blade through the glottis would traumatize the airway and obstruct tube passage.",
            ),
            _d(
                "Directly under the tongue without entering the oropharynx",
                "A superficial oral position cannot displace the tongue or transmit lift to the epiglottis for a laryngeal view.",
            ),
            _d(
                "Behind the posterior pharyngeal wall to lever against the cervical spine",
                "The posterior wall and teeth must not be used as leverage; this risks tissue, dental, and cervical injury.",
            ),
        ),
        explanation=(
            "For a Macintosh blade, the tip is advanced into the vallecula. Lifting along the axis of "
            "the handle tensions the hyoepiglottic ligament, indirectly elevating the epiglottis and "
            "improving the line of sight to the glottis. A straight Miller blade is instead used to lift "
            "the epiglottis directly. Teeth should never be used as a fulcrum."
        ),
        evidence_key="image-macintosh-laryngoscope",
        difficulty="0.39",
        seconds=55,
        why_code="ORIGINAL_INSTRUMENT_APPLICATION",
        why_label="Original instrument technique check",
        why_detail=(
            "Selected to measure correct technique for a high-yield airway instrument with an original "
            "synthetic asset; medical and item-writing review remain pending."
        ),
    ),
    _build_item(
        position=21,
        suffix="macintosh-safety",
        subject="anaesthesiology",
        taxonomy=ANAES_LARYNGOSCOPE,
        asset=ASSETS[6],
        asset_question_number=3,
        stem=(
            "Two optimized attempts with the displayed instrument have failed, but mask ventilation is "
            "effective. What is the safest immediate priority?"
        ),
        correct_answer="Stop repeated identical attempts, re-oxygenate, call for help, and advance the airway plan",
        correct_rationale=(
            "Oxygenation takes priority; repeated traumatic attempts worsen edema and bleeding, so the "
            "team should re-oxygenate and move through a predefined rescue strategy."
        ),
        distractors=(
            _d(
                "Continue identical direct laryngoscopy until the tube passes",
                "Repeated unchanged attempts reduce success, consume oxygen reserve, and increase airway trauma.",
            ),
            _d(
                "Withhold ventilation so gastric insufflation cannot occur",
                "When ventilation is effective, intentionally withholding oxygen creates avoidable hypoxemia and does not solve the failed intubation.",
            ),
            _d(
                "Use the patient's incisors as a fulcrum for greater lifting force",
                "Dental leverage risks tooth and soft-tissue injury and does not represent safe laryngoscope technique.",
            ),
        ),
        explanation=(
            "After failed attempts, the immediate goal is preservation of oxygenation rather than "
            "persistence with the same maneuver. Effective mask ventilation should be used to restore "
            "oxygen reserve while help is summoned, positioning and equipment are reassessed, and the "
            "team advances to an alternative device or rescue step. Attempt limits reduce trauma and "
            "prevent progression to a cannot-intubate, cannot-oxygenate emergency."
        ),
        evidence_key="image-macintosh-laryngoscope",
        difficulty="0.55",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
        cognitive=CognitiveLevel.REASONING,
        why_code="ORIGINAL_INSTRUMENT_SAFETY",
        why_label="Original instrument safety application",
        why_detail=(
            "Selected to measure safe escalation after use of a high-yield airway instrument with an "
            "original synthetic asset; medical and item-writing review remain pending."
        ),
    ),
    _build_item(
        position=22,
        suffix="ophthalmoscope-identification",
        subject="ophthalmology",
        taxonomy=OPHTH_DIRECT,
        asset=ASSETS[7],
        asset_question_number=1,
        stem="Which ophthalmic examination instrument is shown in the displayed image?",
        correct_answer="Direct ophthalmoscope",
        correct_rationale=(
            "The coaxial viewing aperture, illumination head, focusing-lens wheel, and handheld battery "
            "handle identify a direct ophthalmoscope."
        ),
        distractors=(
            _d(
                "Retinoscope",
                "A retinoscope projects a streak or spot to assess the retinal reflex during refraction and has a different illumination head.",
            ),
            _d(
                "Slit-lamp biomicroscope",
                "A slit lamp is a table-mounted binocular microscope with a controllable slit beam, not this handheld monocular instrument.",
            ),
            _d(
                "Applanation tonometer",
                "An applanation tonometer measures intraocular pressure by flattening the cornea and does not contain this fundus-viewing head.",
            ),
        ),
        explanation=(
            "A direct ophthalmoscope combines a coaxial light and monocular viewing aperture so the "
            "examiner can inspect the red reflex, optic disc, retinal vessels, macula, and accessible "
            "fundus. Its lens wheel changes dioptric power to focus through examiner and patient refractive "
            "error and at different ocular depths."
        ),
        evidence_key="image-direct-ophthalmoscope",
        difficulty="0.24",
        seconds=45,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.RECALL,
        why_code="ORIGINAL_INSTRUMENT_IDENTIFICATION",
        why_label="Original instrument identification",
        why_detail=(
            "Selected to test recognition of a high-yield ophthalmic instrument with an original "
            "synthetic asset; medical and item-writing review remain pending."
        ),
    ),
    _build_item(
        position=23,
        suffix="ophthalmoscope-optics",
        subject="ophthalmology",
        taxonomy=OPHTH_DIRECT,
        asset=ASSETS[7],
        asset_question_number=2,
        stem=(
            "Which description best matches the fundus image produced when the displayed instrument is "
            "used in an emmetropic examiner and patient?"
        ),
        correct_answer="An upright virtual magnified monocular image with a relatively narrow field",
        correct_rationale=(
            "Direct ophthalmoscopy gives an erect virtual image with substantial angular magnification, "
            "but a narrow field and no stereopsis because viewing is monocular."
        ),
        distractors=(
            _d(
                "An inverted real stereoscopic image with a wide field",
                "This description fits indirect binocular ophthalmoscopy, not the monocular direct instrument shown.",
            ),
            _d(
                "A life-size corneal image without access to the retina",
                "The instrument is specifically designed for fundus viewing and produces magnification rather than a life-size corneal-only image.",
            ),
            _d(
                "A cross-sectional optical-coherence tomogram of the macula",
                "Optical coherence tomography requires a separate scanning platform and is not produced by direct ophthalmoscopy.",
            ),
        ),
        explanation=(
            "Direct ophthalmoscopy provides an upright, virtual, highly magnified monocular view of a "
            "small fundus area. The exact magnification depends on refractive state but is often described "
            "as about fifteen-fold in emmetropia. Indirect binocular ophthalmoscopy instead provides an "
            "inverted real image, stereopsis, and a wider field with lower magnification."
        ),
        evidence_key="image-direct-ophthalmoscope",
        difficulty="0.51",
        seconds=65,
        cognitive=CognitiveLevel.UNDERSTANDING,
        why_code="ORIGINAL_INSTRUMENT_OPTICS",
        why_label="Original instrument optics check",
        why_detail=(
            "Selected to measure optical understanding of a high-yield ophthalmic instrument with an "
            "original synthetic asset; medical and item-writing review remain pending."
        ),
    ),
    _build_item(
        position=24,
        suffix="ophthalmoscope-lens-wheel",
        subject="ophthalmology",
        taxonomy=OPHTH_DIRECT,
        asset=ASSETS[7],
        asset_question_number=3,
        stem=(
            "What is the principal purpose of the numbered focusing-lens wheel on the displayed "
            "ophthalmoscope?"
        ),
        correct_answer="To change dioptric power and compensate for refractive error while focusing ocular structures",
        correct_rationale=(
            "The lens wheel introduces plus or minus lenses so the examiner can obtain a focused view "
            "despite examiner or patient refractive error and can focus at different depths."
        ),
        distractors=(
            _d(
                "To measure intraocular pressure by corneal applanation",
                "Pressure measurement requires tonometry; changing ophthalmoscope lenses does not flatten the cornea or quantify pressure.",
            ),
            _d(
                "To widen the pupil pharmacologically during the examination",
                "Pupil dilation requires a mydriatic drug; the mechanical lens wheel cannot change pupil size.",
            ),
            _d(
                "To create a slit beam for anterior-segment microscopy",
                "A slit beam is generated by a slit-lamp illumination system, not by the focusing wheel of a direct ophthalmoscope.",
            ),
        ),
        explanation=(
            "The rotating wheel places lenses of different dioptric power into the optical path. The "
            "examiner selects plus or minus power to neutralize refractive error and bring the red reflex, "
            "optic disc, retinal vessels, or more anterior structures into focus. It does not measure "
            "pressure, dilate the pupil, or substitute for slit-lamp biomicroscopy."
        ),
        evidence_key="image-direct-ophthalmoscope",
        difficulty="0.43",
        seconds=60,
        why_code="ORIGINAL_INSTRUMENT_APPLICATION",
        why_label="Original instrument technique check",
        why_detail=(
            "Selected to measure correct operation of a high-yield ophthalmic instrument with an "
            "original synthetic asset; medical and item-writing review remain pending."
        ),
    ),
)


def external_id(candidate: ImageQuestionSpec) -> str:
    return f"{EXTERNAL_ID_PREFIX}{candidate.question.slug}"


def evidence_by_key() -> dict[str, EvidenceSpec]:
    resolved: dict[str, EvidenceSpec] = {}
    for entry in EVIDENCE:
        existing = resolved.get(entry.key)
        if existing is not None and existing != entry:
            raise CatalogValidationError(
                f"Evidence key {entry.key!r} has conflicting registry definitions."
            )
        resolved[entry.key] = entry
    return resolved


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def _asset_payload(asset: ImageAssetSpec) -> dict[str, object]:
    return {
        "asset_key": asset.asset_key,
        "kind": asset.kind,
        "alt_text": asset.alt_text,
        "caption": asset.caption,
        "width": asset.width,
        "height": asset.height,
        "mime_type": asset.mime_type,
        "sha256": asset.sha256,
        "provenance": asset.provenance,
        "generation_mode": asset.generation_mode,
        "review_status": asset.review_status,
    }


def _source_payload() -> dict[str, object]:
    return {
        "external_id": SOURCE_EXTERNAL_ID,
        "title": "Original synthetic NEET-PG image-question candidates I1",
        "source_type": "INTERNAL",
        "provenance": "ORIGINAL",
        "citation": (
            "Twenty-four independently authored questions paired with eight original synthetic "
            "educational assets generated using the built-in image-generation capability. No patient "
            "record, examination recall, or third-party image was used. All human reviews remain pending."
        ),
        "publisher": "NEET-PG Prep AI editorial workspace",
        "publication_year": 2026,
        "license_name": "Internal original-content review licence",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": (
            "Original synthetic assets and original draft questions; excluded from learner delivery "
            "until medical, item-writing, source, rights, and calibration gates are completed."
        ),
        "rights_status": "PENDING",
        "approval_status": "PENDING",
    }


def _why_asked_payload(candidate: ImageQuestionSpec) -> dict[str, object]:
    estimate = _SUBJECT_ESTIMATES[candidate.question.subject_code]
    return {
        "code": candidate.why_code,
        "label": candidate.why_label,
        "detail": candidate.why_detail,
        "weightage": {
            "estimated_subject_questions": estimate,
            "exam_questions": EXAM_QUESTION_COUNT,
            "confidence": "LOW",
            "is_official": False,
        },
    }


def _question_record_unvalidated(
    candidate: ImageQuestionSpec,
    reference: EvidenceSpec,
) -> dict[str, object]:
    question = candidate.question
    labels = ("A", "B", "C", "D")
    return {
        "external_id": external_id(candidate),
        "title": (
            f"Review-pending original image candidate: {question.subject_code} / "
            f"{question.taxonomy.concept_name} / {candidate.asset_question_number}"
        ),
        "development_only": False,
        "status": "DRAFT",
        "stem": question.stem,
        "explanation": question.explanation,
        "source": _source_payload(),
        "source_citation": (
            f"{reference.title}. {reference.publisher}. {reference.locator}. "
            f"{reference.url} (evidence checked {reference.verified_on})."
        ),
        "evidence_citations": [
            {
                "title": reference.title,
                "publisher": reference.publisher,
                "url": reference.url,
                "locator": reference.locator,
                "verified_on": reference.verified_on,
            }
        ],
        "media_assets": [_asset_payload(candidate.asset)],
        "question_style": question.style.value,
        "cognitive_level": question.cognitive_level.value,
        "difficulty": format(question.difficulty, "f"),
        "estimated_seconds": question.estimated_seconds,
        "rights_holder": "NEET-PG Prep AI",
        "license_name": "Internal original-content review licence",
        "rights_notes": (
            "Review-pending original synthetic image candidate; no serving, clinician-review, "
            "item-review, source-review, rights-review, or psychometric-readiness claim is made."
        ),
        "options": [
            {
                "label": label,
                "text": option,
                "is_correct": option_index == question.correct_index,
                "rationale": question.rationales[option_index],
            }
            for option_index, (label, option) in enumerate(
                zip(labels, question.options, strict=True)
            )
        ],
        "concepts": [
            {
                "code": question.taxonomy.concept_code,
                "role": "PRIMARY",
                "weight": "1.000",
            }
        ],
        "catalog_metadata": {
            "release": CATALOG_RELEASE_ID,
            "asset_key": candidate.asset.asset_key,
            "asset_question_number": candidate.asset_question_number,
            "asset_origin": "ORIGINAL_SYNTHETIC",
            "why_asked": _why_asked_payload(candidate),
        },
    }


def _png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) != 24 or header[:8] != _PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise CatalogValidationError(f"Asset {path} is not a valid PNG with an IHDR header.")
    return struct.unpack(">II", header[16:24])


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _manifest_payload_unvalidated() -> dict[str, object]:
    references = evidence_by_key()
    return {
        "schema": CATALOG_MANIFEST_SCHEMA,
        "catalog_release_id": CATALOG_RELEASE_ID,
        "catalog_version": CATALOG_VERSION,
        "source_external_id": SOURCE_EXTERNAL_ID,
        "external_id_prefix": EXTERNAL_ID_PREFIX,
        "source": _source_payload(),
        "assets": [_asset_payload(asset) for asset in ASSETS],
        "questions": [
            {
                "slug": candidate.question.slug,
                "subject_code": candidate.question.subject_code,
                "taxonomy": {
                    "domain_code": candidate.question.taxonomy.domain_code,
                    "domain_name": candidate.question.taxonomy.domain_name,
                    "topic_code": candidate.question.taxonomy.topic_code,
                    "topic_name": candidate.question.taxonomy.topic_name,
                    "concept_code": candidate.question.taxonomy.concept_code,
                    "concept_name": candidate.question.taxonomy.concept_name,
                    "learning_objective": candidate.question.taxonomy.learning_objective,
                },
                "stem": candidate.question.stem,
                "options": list(candidate.question.options),
                "correct_index": candidate.question.correct_index,
                "explanation": candidate.question.explanation,
                "rationales": list(candidate.question.rationales),
                "evidence_key": candidate.question.evidence_key,
                "difficulty": format(candidate.question.difficulty, "f"),
                "estimated_seconds": candidate.question.estimated_seconds,
                "style": candidate.question.style.value,
                "cognitive_level": candidate.question.cognitive_level.value,
                "asset_key": candidate.asset.asset_key,
                "asset_question_number": candidate.asset_question_number,
                "why_asked": _why_asked_payload(candidate),
            }
            for candidate in QUESTIONS
        ],
        "evidence": [
            {
                "key": entry.key,
                "title": entry.title,
                "publisher": entry.publisher,
                "url": entry.url,
                "locator": entry.locator,
                "verified_on": entry.verified_on,
            }
            for entry in EVIDENCE
        ],
        "records": [
            _question_record_unvalidated(
                candidate,
                references[candidate.question.evidence_key],
            )
            for candidate in QUESTIONS
        ],
    }


def _manifest_digest_unvalidated() -> str:
    canonical = json.dumps(
        _manifest_payload_unvalidated(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _has_complete_taxonomy(question: QuestionSpec) -> bool:
    taxonomy = question.taxonomy
    return all(
        value.strip()
        for value in (
            question.subject_code,
            taxonomy.domain_code,
            taxonomy.domain_name,
            taxonomy.topic_code,
            taxonomy.topic_name,
            taxonomy.concept_code,
            taxonomy.concept_name,
            taxonomy.learning_objective,
        )
    )


def _has_complete_why_asked(candidate: ImageQuestionSpec) -> bool:
    return (
        bool(
            candidate.why_code.strip()
            and candidate.why_label.strip()
            and candidate.why_detail.strip()
        )
        and candidate.question.subject_code in _SUBJECT_ESTIMATES
        and _SUBJECT_ESTIMATES[candidate.question.subject_code] > 0
    )


def _learner_content_has_no_authoring_leakage(candidate: ImageQuestionSpec) -> bool:
    question = candidate.question
    learner_content = _normalized(
        " ".join(
            (
                question.stem,
                question.explanation,
                *question.options,
                *question.rationales,
                candidate.why_label,
                candidate.why_detail,
            )
        )
    )
    return not any(phrase in learner_content for phrase in _LEARNER_CONTENT_LEAKAGE_PHRASES)


def content_quality_summary() -> Mapping[str, int]:
    """Return content-completeness receipts without exposing learner question material."""

    references = evidence_by_key()
    return {
        "total_items": len(QUESTIONS),
        "items_with_exactly_one_keyed_answer": sum(
            0 <= candidate.question.correct_index < len(candidate.question.options)
            and len(candidate.question.options) == 4
            for candidate in QUESTIONS
        ),
        "items_with_complete_learner_explanation": sum(
            len(candidate.question.explanation.strip()) >= 180 for candidate in QUESTIONS
        ),
        "items_with_four_option_specific_rationales": sum(
            len(candidate.question.rationales) == 4
            and all(len(rationale.strip()) >= 45 for rationale in candidate.question.rationales)
            and len({_normalized(rationale) for rationale in candidate.question.rationales}) == 4
            for candidate in QUESTIONS
        ),
        "items_with_evidence_citations": sum(
            candidate.question.evidence_key in references
            and bool(references[candidate.question.evidence_key].title.strip())
            and bool(references[candidate.question.evidence_key].publisher.strip())
            and bool(references[candidate.question.evidence_key].locator.strip())
            and bool(references[candidate.question.evidence_key].url.strip())
            for candidate in QUESTIONS
        ),
        "items_with_complete_taxonomy": sum(
            _has_complete_taxonomy(candidate.question) for candidate in QUESTIONS
        ),
        "items_with_complete_why_asked_metadata": sum(
            _has_complete_why_asked(candidate) for candidate in QUESTIONS
        ),
        "items_without_placeholder_or_authoring_leakage": sum(
            _learner_content_has_no_authoring_leakage(candidate) for candidate in QUESTIONS
        ),
    }


def validate_catalog(*, verify_manifest: bool = True) -> None:
    errors: list[str] = []
    expected_identities = {
        "CATALOG_VERSION": f"neetpg-original-image-candidates-{CATALOG_RELEASE_ID.casefold()}",
        "SOURCE_EXTERNAL_ID": f"ORIGINAL-NEETPG-IMAGE-{CATALOG_RELEASE_ID}",
        "EXTERNAL_ID_PREFIX": f"NEETPG-IMAGE-{CATALOG_RELEASE_ID}-",
    }
    actual_identities = {
        "CATALOG_VERSION": CATALOG_VERSION,
        "SOURCE_EXTERNAL_ID": SOURCE_EXTERNAL_ID,
        "EXTERNAL_ID_PREFIX": EXTERNAL_ID_PREFIX,
    }
    for name, expected in expected_identities.items():
        if actual_identities[name] != expected:
            errors.append(f"{name} does not match release {CATALOG_RELEASE_ID!r}")

    if len(ASSETS) != EXPECTED_ASSETS:
        errors.append(f"Expected {EXPECTED_ASSETS} assets; found {len(ASSETS)}")
    if len(QUESTIONS) != EXPECTED_ITEMS:
        errors.append(f"Expected {EXPECTED_ITEMS} questions; found {len(QUESTIONS)}")

    asset_keys: set[str] = set()
    for asset in ASSETS:
        if not _ASSET_KEY_PATTERN.fullmatch(asset.asset_key) or asset.asset_key in asset_keys:
            errors.append(f"{asset.asset_key}: invalid or duplicate asset key")
        asset_keys.add(asset.asset_key)
        if asset.kind != "IMAGE" or asset.mime_type != "image/png":
            errors.append(f"{asset.asset_key}: only PNG IMAGE assets are supported in this release")
        if asset.provenance != "ORIGINAL_SYNTHETIC":
            errors.append(f"{asset.asset_key}: provenance must remain ORIGINAL_SYNTHETIC")
        if asset.generation_mode != "BUILT_IN_IMAGEGEN":
            errors.append(f"{asset.asset_key}: generation mode must remain BUILT_IN_IMAGEGEN")
        if asset.review_status != "PENDING":
            errors.append(f"{asset.asset_key}: review status must remain PENDING")
        if len(asset.alt_text.strip()) < 40 or len(asset.caption.strip()) < 20:
            errors.append(f"{asset.asset_key}: accessible alt text and caption are required")
        if not re.fullmatch(r"[0-9a-f]{64}", asset.sha256):
            errors.append(f"{asset.asset_key}: sha256 must be lowercase hexadecimal")
        path = MEDIA_ROOT / asset.asset_key
        try:
            resolved = path.resolve(strict=True)
        except FileNotFoundError:
            errors.append(f"{asset.asset_key}: asset file is missing")
            continue
        try:
            resolved.relative_to(MEDIA_ROOT.resolve(strict=True))
        except ValueError:
            errors.append(f"{asset.asset_key}: asset path escapes the governed media root")
            continue
        try:
            dimensions = _png_dimensions(resolved)
        except (CatalogValidationError, OSError) as exc:
            errors.append(str(exc))
            continue
        if dimensions != (asset.width, asset.height):
            errors.append(
                f"{asset.asset_key}: dimensions changed; expected "
                f"{asset.width}x{asset.height}, found {dimensions[0]}x{dimensions[1]}"
            )
        if _file_sha256(resolved) != asset.sha256:
            errors.append(f"{asset.asset_key}: file sha256 does not match the pinned asset record")

    references = evidence_by_key()
    slugs: set[str] = set()
    stems: set[str] = set()
    option_sets: set[tuple[str, ...]] = set()
    asset_questions: Counter[str] = Counter()
    asset_sequences: dict[str, set[int]] = {}
    concept_definitions: dict[str, tuple[str, TaxonomySpec]] = {}
    topic_definitions: dict[tuple[str, str], tuple[str, str]] = {}
    domain_definitions: dict[tuple[str, str], str] = {}
    for index, candidate in enumerate(QUESTIONS):
        question = candidate.question
        expected_prefix = f"image-v1-{index + 1:03d}-"
        if not question.slug.startswith(expected_prefix):
            errors.append(f"Question {index + 1} must use slug prefix {expected_prefix!r}")
        if not _SLUG_PATTERN.fullmatch(question.slug) or question.slug in slugs:
            errors.append(f"{question.slug}: invalid or duplicate slug")
        slugs.add(question.slug)
        if len(external_id(candidate)) > 120:
            errors.append(f"{question.slug}: generated external ID exceeds 120 characters")
        normalized_stem = _normalized(question.stem)
        if len(normalized_stem) < 35 or normalized_stem in stems:
            errors.append(f"{question.slug}: stem is too short or duplicated")
        stems.add(normalized_stem)
        if len(question.explanation.strip()) < 180:
            errors.append(f"{question.slug}: an in-depth explanation is required")
        if not _has_complete_taxonomy(question):
            errors.append(
                f"{question.slug}: complete subject/domain/topic/concept taxonomy is required"
            )
        if len(question.options) != 4 or len(question.rationales) != 4:
            errors.append(f"{question.slug}: exactly four options and rationales are required")
            continue
        normalized_options = tuple(sorted(_normalized(option) for option in question.options))
        if len(set(normalized_options)) != 4:
            errors.append(f"{question.slug}: option texts must be unique")
        if normalized_options in option_sets:
            errors.append(f"{question.slug}: complete option set is duplicated")
        option_sets.add(normalized_options)
        if any(len(rationale.strip()) < 45 for rationale in question.rationales):
            errors.append(f"{question.slug}: every option requires a specific rationale")
        if len({_normalized(rationale) for rationale in question.rationales}) != 4:
            errors.append(
                f"{question.slug}: option rationales must be distinct and option-specific"
            )
        if not 0 <= question.correct_index < 4:
            errors.append(f"{question.slug}: exactly one in-range answer key is required")
        if question.correct_index != index % 4:
            errors.append(f"{question.slug}: expected balanced correct index {index % 4}")
        if not Decimal("0") <= question.difficulty <= Decimal("1"):
            errors.append(f"{question.slug}: difficulty must be from 0 to 1")
        if not 30 <= question.estimated_seconds <= 300:
            errors.append(f"{question.slug}: estimated time must be from 30 to 300 seconds")
        if not isinstance(question.style, QuestionStyle):
            errors.append(f"{question.slug}: unsupported question style")
        if not isinstance(question.cognitive_level, CognitiveLevel):
            errors.append(f"{question.slug}: unsupported cognitive level")
        if candidate.asset not in ASSETS:
            errors.append(f"{question.slug}: asset is not in the pinned asset registry")
        asset_questions[candidate.asset.asset_key] += 1
        asset_sequences.setdefault(candidate.asset.asset_key, set()).add(
            candidate.asset_question_number
        )
        if candidate.asset.review_status != "PENDING":
            errors.append(f"{question.slug}: media review status must remain PENDING")
        if question.evidence_key not in references:
            errors.append(f"{question.slug}: unknown evidence key {question.evidence_key!r}")
        if question.subject_code not in _SUBJECT_ESTIMATES:
            errors.append(f"{question.slug}: unknown current NEET-PG subject code")
        taxonomy = question.taxonomy
        concept_definition = (question.subject_code, taxonomy)
        previous_concept = concept_definitions.setdefault(
            taxonomy.concept_code,
            concept_definition,
        )
        if previous_concept != concept_definition:
            errors.append(f"{question.slug}: conflicting definition for concept code")
        topic_key = (question.subject_code, taxonomy.topic_code)
        topic_definition = (taxonomy.topic_name, taxonomy.domain_code)
        if topic_definitions.setdefault(topic_key, topic_definition) != topic_definition:
            errors.append(f"{question.slug}: conflicting definition for topic code")
        domain_key = (question.subject_code, taxonomy.domain_code)
        if domain_definitions.setdefault(domain_key, taxonomy.domain_name) != taxonomy.domain_name:
            errors.append(f"{question.slug}: conflicting definition for domain code")
        for code_name, code in (
            ("domain", taxonomy.domain_code),
            ("topic", taxonomy.topic_code),
            ("concept", taxonomy.concept_code),
        ):
            if not _SLUG_PATTERN.fullmatch(code):
                errors.append(f"{question.slug}: invalid {code_name} code {code!r}")
        if not taxonomy.learning_objective.strip():
            errors.append(f"{question.slug}: learning objective is empty")
        why = _why_asked_payload(candidate)
        if not _has_complete_why_asked(candidate):
            errors.append(
                f"{question.slug}: complete learner-facing why-asked metadata is required"
            )
        weightage = why["weightage"]
        if not isinstance(weightage, dict):
            errors.append(f"{question.slug}: why-asked weightage payload is malformed")
        elif weightage["is_official"] is not False or weightage["confidence"] != "LOW":
            errors.append(
                f"{question.slug}: weightage must remain explicitly low-confidence/non-official"
            )
        source_text = " ".join(
            (question.stem, question.explanation, *question.options, *question.rationales)
        ).casefold()
        if any(phrase in source_text for phrase in _PROHIBITED_ORIGIN_PHRASES):
            errors.append(f"{question.slug}: prohibited origin or review wording")
        if not _learner_content_has_no_authoring_leakage(candidate):
            errors.append(f"{question.slug}: placeholder or internal-authoring wording leaked")

    for left_index, left in enumerate(QUESTIONS):
        for right in QUESTIONS[left_index + 1 :]:
            similarity = SequenceMatcher(
                None,
                _normalized(left.question.stem),
                _normalized(right.question.stem),
                autojunk=False,
            ).ratio()
            if similarity >= 0.88:
                errors.append(
                    f"{left.question.slug} and {right.question.slug}: stems are near duplicates"
                )

    expected_asset_questions = Counter({asset.asset_key: ITEMS_PER_ASSET for asset in ASSETS})
    if asset_questions != expected_asset_questions:
        errors.append(
            f"Every asset must have exactly {ITEMS_PER_ASSET} questions: {dict(asset_questions)}"
        )
    for asset_key, numbers in asset_sequences.items():
        if numbers != set(range(1, ITEMS_PER_ASSET + 1)):
            errors.append(f"{asset_key}: asset question sequence is incomplete")
    if len(concept_definitions) != EXPECTED_ASSETS:
        errors.append(
            f"Expected one exact concept mapping per asset; found {len(concept_definitions)} concepts"
        )
    if Counter(question.question.correct_index for question in QUESTIONS) != Counter(
        {0: 6, 1: 6, 2: 6, 3: 6}
    ):
        errors.append("Correct-answer positions are not exactly balanced")
    used_evidence = {candidate.question.evidence_key for candidate in QUESTIONS}
    if used_evidence != set(references):
        errors.append("Evidence registry and question usage must reconcile exactly")
    for entry in references.values():
        parsed = urlparse(entry.url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"Evidence {entry.key!r}: a direct HTTPS URL is required")
        if not entry.title.strip() or not entry.publisher.strip() or not entry.locator.strip():
            errors.append(f"Evidence {entry.key!r}: complete citation metadata is required")
        try:
            date.fromisoformat(entry.verified_on)
        except ValueError:
            errors.append(f"Evidence {entry.key!r}: verified_on must be ISO 8601")

    if not errors and verify_manifest:
        actual_manifest = _manifest_digest_unvalidated()
        if actual_manifest != EXPECTED_CATALOG_MANIFEST_SHA256:
            errors.append(
                "Catalog manifest changed without a coordinated release bump: "
                f"expected {EXPECTED_CATALOG_MANIFEST_SHA256}, found {actual_manifest}."
            )
    if errors:
        preview = "\n- ".join(errors[:40])
        remainder = f"\n... and {len(errors) - 40} more" if len(errors) > 40 else ""
        raise CatalogValidationError(
            f"Original image candidate catalog validation failed:\n- {preview}{remainder}"
        )


def catalog_manifest_digest() -> str:
    validate_catalog()
    return _manifest_digest_unvalidated()


def question_records() -> Iterator[dict[str, object]]:
    validate_catalog()
    references = evidence_by_key()
    for candidate in QUESTIONS:
        yield _question_record_unvalidated(
            candidate,
            references[candidate.question.evidence_key],
        )


def taxonomy_definitions() -> tuple[tuple[str, TaxonomySpec], ...]:
    validate_catalog()
    definitions: dict[str, tuple[str, TaxonomySpec]] = {}
    for candidate in QUESTIONS:
        question = candidate.question
        definitions.setdefault(
            question.taxonomy.concept_code,
            (question.subject_code, question.taxonomy),
        )
    return tuple(definitions[code] for code in sorted(definitions))


def catalog_summary() -> Mapping[str, object]:
    validate_catalog()
    return {
        "catalog_version": CATALOG_VERSION,
        "manifest_sha256": catalog_manifest_digest(),
        "items": len(QUESTIONS),
        "assets": len(ASSETS),
        "items_per_asset": ITEMS_PER_ASSET,
        "subjects": dict(Counter(candidate.question.subject_code for candidate in QUESTIONS)),
        "concepts": len({candidate.question.taxonomy.concept_code for candidate in QUESTIONS}),
        "evidence_sources": len(evidence_by_key()),
        "answer_positions": dict(
            Counter(candidate.question.correct_index for candidate in QUESTIONS)
        ),
        "styles": dict(Counter(candidate.question.style.value for candidate in QUESTIONS)),
        "cognitive_levels": dict(
            Counter(candidate.question.cognitive_level.value for candidate in QUESTIONS)
        ),
        "content_quality": dict(content_quality_summary()),
        "governance": {
            "status": "DRAFT",
            "learner_visible": False,
            "human_reviews": "PENDING",
            "media_reviews": "PENDING",
            "included_in_personal_510": False,
            "asset_provenance": "ORIGINAL_SYNTHETIC",
            "generation_mode": "BUILT_IN_IMAGEGEN",
            "weightage_basis": (
                "LOW-confidence editorial estimate; not an official NBEMS allocation"
            ),
        },
    }


def unpinned_manifest_digest_for_release_authoring() -> str:
    if EXPECTED_CATALOG_MANIFEST_SHA256 != "UPDATE_AFTER_AUTHORING":
        raise CatalogValidationError("The image-candidate manifest is already pinned.")
    validate_catalog(verify_manifest=False)
    return _manifest_digest_unvalidated()


def with_replaced_question(
    candidate: ImageQuestionSpec,
    question: QuestionSpec,
) -> ImageQuestionSpec:
    return replace(candidate, question=question)

from __future__ import annotations

from .schema import (
    CognitiveLevel,
    QuestionSpec,
    QuestionStyle,
    companion_q,
)
from .surgery_allied import QUESTIONS as ORIGINAL_QUESTIONS


def _companion(
    *,
    position: int,
    stem: str,
    correct_answer: str,
    correct_rationale: str,
    distractors: tuple[tuple[str, str], tuple[str, str], tuple[str, str]],
    explanation: str,
    difficulty: str,
    seconds: int | None = None,
    style: QuestionStyle | None = None,
    cognitive: CognitiveLevel | None = None,
) -> QuestionSpec:
    """Build one independently authored retest with a mechanically rotated key."""

    original_index = position - 117
    if original_index < 0 or original_index >= len(ORIGINAL_QUESTIONS):
        raise ValueError(f"Companion position {position} is outside the surgery/allied block")
    original = ORIGINAL_QUESTIONS[original_index]
    correct_index = (original.correct_index + 1) % 4
    choices = list(distractors)
    choices.insert(correct_index, (correct_answer, correct_rationale))
    if len({answer for answer, _rationale in choices}) != 4:
        raise ValueError(f"Companion position {position} has duplicate answer options")

    return companion_q(
        original=original,
        slug=f"mock-v2-{position}",
        stem=stem,
        options=(choices[0][0], choices[1][0], choices[2][0], choices[3][0]),
        correct=correct_index,
        explanation=explanation,
        rationales=(
            choices[0][1],
            choices[1][1],
            choices[2][1],
            choices[3][1],
        ),
        difficulty=difficulty,
        seconds=seconds,
        style=style,
        cognitive=cognitive,
    )


QUESTIONS: tuple[QuestionSpec, ...] = (
    _companion(
        position=117,
        stem=(
            "During a football match, a player falls through a glass panel and sustains a "
            "long calf wound. Blood is pooling steadily, but the wound is fully visible and "
            "contains no embedded glass. While another responder calls for transport, which "
            "local action should the first aider perform immediately?"
        ),
        correct_answer="Press a folded clean pad firmly and continuously onto the wound",
        correct_rationale=(
            "Sustained pressure directly compresses injured vessels and is the immediate first-line "
            "measure for an accessible external bleed without an impaled object."
        ),
        distractors=(
            (
                "Sweep a finger through the wound to search for a retracted artery",
                "Blind exploration can disrupt clotting, injure tissue, and worsen haemorrhage.",
            ),
            (
                "Hold the leg above the heart without touching the bleeding site",
                "Elevation alone does not provide reliable vessel compression and must not replace direct pressure.",
            ),
            (
                "Wait for a blood-pressure measurement before attempting local control",
                "Visible bleeding should be controlled immediately while assessment and transport proceed in parallel.",
            ),
        ),
        explanation=(
            "For a visible compressible wound, firm uninterrupted pressure is the fastest safe first "
            "step. A pad can be added over soaked material without repeatedly lifting it to inspect the "
            "wound. Escalation such as packing or a tourniquet is reserved for bleeding that remains "
            "life-threatening despite an appropriate first manoeuvre."
        ),
        difficulty="0.25",
        seconds=50,
    ),
    _companion(
        position=118,
        stem=(
            "A railway worker has a mangled upper arm with life-threatening haemorrhage. Firm "
            "pressure and tight wound packing by a trained paramedic have not slowed the blood loss. "
            "Which next action offers the most reliable rapid limb-haemorrhage control?"
        ),
        correct_answer="Apply a tourniquet on intact upper-arm tissue proximal to the wound and note the time",
        correct_rationale=(
            "A proximal tourniquet is indicated when severe extremity bleeding persists despite pressure "
            "and packing; its application time must be documented for subsequent care."
        ),
        distractors=(
            (
                "Place a narrow cord inside the wound around any structure that appears vascular",
                "Blindly ligating structures within a mangled wound risks major nerve and vessel injury.",
            ),
            (
                "Continue ineffective pressure until the patient loses a central pulse",
                "Waiting for cardiac arrest permits preventable exsanguination when a tourniquet is already indicated.",
            ),
            (
                "Apply the tourniquet across the open wound so it is closest to the bleeding point",
                "A tourniquet must compress intact tissue proximal to the injury, not cross disrupted tissue.",
            ),
        ),
        explanation=(
            "Uncontrolled life-threatening limb bleeding after properly applied pressure and packing "
            "requires prompt tourniquet escalation. It is placed proximal to the injury, tightened until "
            "bleeding stops, secured, and visibly time-labelled; repeated loosening during transport can "
            "restart haemorrhage."
        ),
        difficulty="0.34",
        seconds=55,
    ),
    _companion(
        position=119,
        stem=(
            "A child is anaesthetized for laparoscopic appendicectomy. The scrub nurse asks the team to "
            "pause before incision; they state the child's identity and procedure, anticipate blood loss, "
            "review equipment concerns, and confirm that prophylaxis was given. Which WHO checklist stage "
            "is this?"
        ),
        correct_answer="Time Out",
        correct_rationale=(
            "Time Out is the multidisciplinary verbal verification immediately before skin incision."
        ),
        distractors=(
            (
                "Sign In",
                "Sign In occurs before induction of anaesthesia and focuses on identity, consent, site, airway, allergy, and blood-loss risk.",
            ),
            (
                "Sign Out",
                "Sign Out occurs before the patient leaves theatre and includes counts, specimen labelling, and recovery concerns.",
            ),
            (
                "Postoperative ward handover",
                "Ward handover is important but is not one of the three operative checklist pauses described here.",
            ),
        ),
        explanation=(
            "The timing is decisive: this is a whole-team pause after induction and before incision. During "
            "Time Out, members confirm the patient, procedure and site, introduce themselves, review critical "
            "events and imaging, and check antibiotic prophylaxis. Sign In and Sign Out occur at different "
            "transitions."
        ),
        difficulty="0.22",
        seconds=45,
        style=QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _companion(
        position=120,
        stem=(
            "Before anaesthesia for a below-knee amputation, the awake patient points to the left leg, "
            "whereas the consent form and theatre board name the right leg. Both limbs have vascular "
            "disease. What should the anaesthetic and surgical teams do next?"
        ),
        correct_answer="Halt the list and reconcile identity, consent, indication, side, and site marking before induction",
        correct_rationale=(
            "An unresolved laterality conflict is a stop event; every source must be reconciled before anaesthesia begins."
        ),
        distractors=(
            (
                "Induce anaesthesia, then decide the side after reviewing both legs in theatre",
                "Anaesthesia must not proceed while a wrong-site discrepancy remains unresolved.",
            ),
            (
                "Use the side written on the consent because written documents always override the patient",
                "A conflicting consent may itself be erroneous and cannot be accepted without reconciliation.",
            ),
            (
                "Mark both legs and allow the operating surgeon to choose immediately before incision",
                "Marking both sides defeats the safety barrier and does not establish valid procedure-specific consent.",
            ),
        ),
        explanation=(
            "The discrepancy must trigger an immediate stop during Sign In. The team should re-establish the "
            "correct patient, indication, procedure and side using the patient, clinical record, imaging, "
            "consent, list and responsible surgeon, then obtain or correct the site mark and documentation. "
            "Time Out is a final check, not a mechanism for carrying an unresolved conflict past induction."
        ),
        difficulty="0.20",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=121,
        stem=(
            "A woman is in the anaesthetic room for elective mesh repair of an incisional hernia. The "
            "operation meets the local indication for prophylaxis, and no infection is present. When should "
            "the prescribed intravenous prophylactic antibiotic be administered?"
        ),
        correct_answer="During induction, before the skin incision",
        correct_rationale=(
            "Administration at induction achieves effective tissue concentrations when bacterial contamination can begin at incision."
        ),
        distractors=(
            (
                "After the wound has been closed",
                "A post-closure first dose cannot protect tissue during incision and intraoperative contamination.",
            ),
            (
                "Only after a postoperative temperature exceeds 38 degrees Celsius",
                "Treating a suspected postoperative infection is different from indicated peri-incision prophylaxis.",
            ),
            (
                "Twenty-four hours before surgery with no perioperative dose",
                "A remote dose will not reliably provide adequate drug concentration at the operative site during incision.",
            ),
        ),
        explanation=(
            "Surgical prophylaxis is timed to ensure active drug in tissue at incision; for standard "
            "intravenous agents this is usually achieved by dosing during induction. Agent selection and any "
            "special infusion timing follow the procedure, allergy history and local antimicrobial policy."
        ),
        difficulty="0.24",
        seconds=45,
    ),
    _companion(
        position=122,
        stem=(
            "A sarcoma resection has continued for six hours. The prophylactic cephalosporin was correctly "
            "given at induction, but more than two recommended redosing intervals have elapsed and estimated "
            "blood loss is 1.8 litres. There is no established infection. What should be done now?"
        ),
        correct_answer="Give the protocol-specified intraoperative repeat prophylactic dose",
        correct_rationale=(
            "Prolonged duration and substantial blood loss can reduce effective concentrations and are indications for interval-based redosing."
        ),
        distractors=(
            (
                "Do nothing because prophylaxis can never be repeated",
                "Guidance allows repeat prophylaxis when an operation exceeds the agent's effective interval or major blood loss occurs.",
            ),
            (
                "Convert automatically to seven days of broad-spectrum treatment",
                "Duration alone does not establish infection or justify a routine postoperative treatment course.",
            ),
            (
                "Wait for a wound swab result before restoring intraoperative prophylaxis",
                "Redosing is driven by pharmacokinetic coverage during surgery, not by a later surveillance culture.",
            ),
        ),
        explanation=(
            "The purpose of redosing is to maintain prophylactic tissue exposure during a long or haemorrhagic "
            "operation. The repeat dose and interval must follow the chosen drug and local protocol. This is "
            "still prophylaxis; it does not imply infection or mandate prolonged postoperative antibiotics."
        ),
        difficulty="0.35",
        seconds=55,
    ),
    _companion(
        position=123,
        stem=(
            "A 38-year-old has recurrent attacks of epigastric and right subcostal pain after fatty meals. "
            "Ultrasound shows gallbladder calculi without wall thickening or bile-duct dilatation; liver tests "
            "are normal between attacks. She is fit and wants to prevent recurrence. What should be recommended?"
        ),
        correct_answer="Planned laparoscopic cholecystectomy",
        correct_rationale=(
            "Recurrent typical biliary pain with gallbladder stones is symptomatic gallstone disease for which laparoscopic cholecystectomy is definitive treatment."
        ),
        distractors=(
            (
                "Annual ultrasound surveillance without offering surgery",
                "Observation alone leaves a fit symptomatic patient at risk of recurrent pain and complications.",
            ),
            (
                "Routine ERCP to clear a normal-calibre common bile duct",
                "ERCP is not a treatment for uncomplicated gallbladder stones without evidence of ductal stones or obstruction.",
            ),
            (
                "Indefinite proton-pump inhibitor therapy as definitive gallstone treatment",
                "Acid suppression does not remove gallstones or prevent biliary colic.",
            ),
        ),
        explanation=(
            "The history and ultrasound establish uncomplicated symptomatic gallbladder stones. Elective "
            "laparoscopic cholecystectomy removes the source and is offered to a fit patient. Duct intervention "
            "is reserved for evidence of common-bile-duct disease, and symptom-free intervals do not make the "
            "stones asymptomatic."
        ),
        difficulty="0.27",
        seconds=55,
    ),
    _companion(
        position=124,
        stem=(
            "A 51-year-old admitted yesterday has fever, Murphy tenderness, gallstones, and ultrasound wall "
            "thickening. Intravenous fluid, analgesia, and antibiotics have stabilized her, and she has no "
            "organ failure or anaesthetic contraindication. Which definitive plan is preferred?"
        ),
        correct_answer="Laparoscopic cholecystectomy during the early period, within one week of diagnosis",
        correct_rationale=(
            "A fit patient with acute calculous cholecystitis should be offered early laparoscopic cholecystectomy rather than routine delayed surgery."
        ),
        distractors=(
            (
                "Discharge after antibiotics and permanently avoid cholecystectomy",
                "Clinical improvement does not remove the diseased gallbladder or prevent recurrent attacks.",
            ),
            (
                "Delay every case for at least three months before considering surgery",
                "Routine prolonged delay is not preferred when early surgery is feasible and the patient is fit.",
            ),
            (
                "Perform ERCP alone despite no biochemical or imaging evidence of duct obstruction",
                "ERCP treats ductal pathology and is not definitive therapy for uncomplicated gallbladder cholecystitis.",
            ),
        ),
        explanation=(
            "Once immediate supportive care is underway and no contraindication exists, early laparoscopic "
            "cholecystectomy within one week of diagnosis provides definitive source treatment during the index "
            "illness. Delaying routinely exposes the patient to recurrent cholecystitis and readmission."
        ),
        difficulty="0.31",
        seconds=55,
    ),
    _companion(
        position=125,
        stem=(
            "A man with gallstone pancreatitis has systemic inflammation and interstitial oedema on imaging. "
            "Blood cultures are negative, there is no gas in a collection, no cholangitis, and no other "
            "infective focus. Which antimicrobial plan is most appropriate on admission?"
        ),
        correct_answer="Withhold antibiotics unless evidence of infection emerges",
        correct_rationale=(
            "Antibiotics do not prevent infectious complications in acute pancreatitis and are reserved for established or strongly suspected infection."
        ),
        distractors=(
            (
                "Start meropenem solely because inflammatory markers are raised",
                "Sterile pancreatic inflammation can markedly raise inflammatory markers without bacterial infection.",
            ),
            (
                "Give fluconazole to prevent future fungal necrosis",
                "Routine antifungal prophylaxis has no role in otherwise sterile acute pancreatitis.",
            ),
            (
                "Continue broad-spectrum antibiotics until pancreatic enzymes normalize",
                "Enzyme normalization neither indicates infection nor determines antimicrobial duration.",
            ),
        ),
        explanation=(
            "Acute pancreatitis is commonly sterile even when systemic inflammation is pronounced. Routine "
            "prophylactic antimicrobials do not prevent infected necrosis and add toxicity and resistance. "
            "Antibiotics are started for a defined infection such as cholangitis, pneumonia, bacteremia, or "
            "infected pancreatic necrosis."
        ),
        difficulty="0.33",
        seconds=55,
    ),
    _companion(
        position=126,
        stem=(
            "On day 2 of severe acute pancreatitis, a patient remains unable to eat because of ileus-like "
            "nausea, but bowel sounds and distal passage are present and imaging shows no obstruction. Oral "
            "intake will not meet requirements. Which nutritional route should be established?"
        ),
        correct_answer="Enteral tube feeding, started within 72 hours",
        correct_rationale=(
            "When oral intake is inadequate but the gut is usable, early enteral feeding is preferred to parenteral nutrition."
        ),
        distractors=(
            (
                "No nutrition until serum lipase has returned to the reference range",
                "Pancreatic-enzyme normalization is not a prerequisite for feeding and prolonged starvation is harmful.",
            ),
            (
                "Immediate total parenteral nutrition despite a functional gastrointestinal tract",
                "Parenteral nutrition is reserved for situations in which enteral intake is contraindicated or cannot meet needs.",
            ),
            (
                "Use intravenous 5% dextrose as the sole nutritional support for the first week",
                "Maintenance glucose does not provide adequate protein or energy and is not a substitute for enteral nutrition.",
            ),
        ),
        explanation=(
            "Nutrition should not be withheld to 'rest' the pancreas. If normal oral intake cannot be achieved, "
            "enteral tube feeding is initiated within 72 hours when the gastrointestinal tract is functional. "
            "Parenteral nutrition is a fallback when enteral delivery is impossible or insufficient."
        ),
        difficulty="0.31",
        seconds=55,
    ),
    _companion(
        position=127,
        stem=(
            "A stable adult three days after colectomy has haemoglobin 72 g/L and reports fatigue. There is no "
            "ongoing bleeding, myocardial ischaemia, or long-term transfusion dependence. The team is deciding "
            "whether to transfuse. Which strategy is most consistent with restrictive practice?"
        ),
        correct_answer="Use a threshold near 70 g/L while incorporating symptoms and the clinical context",
        correct_rationale=(
            "Around 70 g/L is the restrictive threshold for most stable adults outside major haemorrhage, acute coronary syndrome, or chronic transfusion programmes."
        ),
        distractors=(
            (
                "Use an automatic postoperative transfusion trigger of 90 g/L regardless of symptoms",
                "Routine postoperative status does not create a universal 90 g/L trigger in a stable non-bleeding adult.",
            ),
            (
                "Withhold transfusion until haemoglobin is below 60 g/L regardless of symptoms or trajectory",
                "A fixed 60 g/L floor is more restrictive than the recommended approach and improperly removes clinical judgment.",
            ),
            (
                "Transfuse to a haemoglobin target above 110 g/L before reassessing fatigue",
                "That routine target is substantially more liberal than the recommended 70-to-90 g/L post-transfusion range.",
            ),
        ),
        explanation=(
            "For a stable non-bleeding adult without an excluded special circumstance, a restrictive threshold "
            "near 70 g/L limits unnecessary exposure while allowing clinical judgment. Symptoms, trajectory, "
            "comorbidity and haemodynamic state still matter; the number is not an isolated automatic order."
        ),
        difficulty="0.35",
        seconds=60,
    ),
    _companion(
        position=128,
        stem=(
            "A haemodynamically stable 63-year-old with postoperative anaemia meets the agreed red-cell "
            "transfusion threshold. There is no active haemorrhage and no chronic transfusion protocol. Which "
            "prescription best limits avoidable transfusion?"
        ),
        correct_answer="Give one unit, then reassess symptoms, observations, and haemoglobin before ordering another",
        correct_rationale=(
            "Single-unit transfusion followed by clinical and laboratory reassessment is recommended for stable non-bleeding adults."
        ),
        distractors=(
            (
                "Order two units now because red cells must always be prescribed in pairs",
                "Routine paired-unit prescribing can expose a patient who responds to one unit to unnecessary transfusion.",
            ),
            (
                "Order four units and review only after the final unit",
                "Large automatic orders bypass reassessment and increase circulatory and other transfusion risks.",
            ),
            (
                "Give one unit every morning until discharge without repeat haemoglobin testing",
                "Further units require a fresh indication based on response, not an automatic schedule.",
            ),
        ),
        explanation=(
            "One unit is administered, then the need for another is reconsidered using the patient's symptoms, "
            "haemodynamics and post-transfusion haemoglobin. This patient-blood-management approach reduces "
            "overtransfusion while preserving access to additional units when the target has not been met."
        ),
        difficulty="0.24",
        seconds=50,
    ),
    _companion(
        position=129,
        stem=(
            "In recovery after hemithyroidectomy, a patient suddenly develops a tense expanding neck, "
            "difficulty breathing, agitation, and inspiratory noise. Calling the anaesthetic team has begun, "
            "but oxygenation is worsening. What bedside action cannot wait for imaging or theatre transfer?"
        ),
        correct_answer="Open the wound immediately and evacuate the compressive haematoma",
        correct_rationale=(
            "A rapidly expanding thyroid-bed haematoma with airway compromise requires immediate bedside wound release and evacuation."
        ),
        distractors=(
            (
                "Apply a tighter circumferential neck dressing",
                "External compression increases the threat from a closed-space haematoma and can worsen airway obstruction.",
            ),
            (
                "Obtain a contrast CT before disturbing the incision",
                "Imaging introduces a dangerous delay when the diagnosis is clinical and airway compromise is evolving.",
            ),
            (
                "Give a bronchodilator and observe for response",
                "Bronchospasm treatment does not relieve mechanical tracheal compression from a neck haematoma.",
            ),
        ),
        explanation=(
            "Post-thyroidectomy neck swelling plus respiratory deterioration is a time-critical compressive "
            "haematoma. The wound is opened using the emergency bedside evacuation sequence while help, oxygen, "
            "airway management, resuscitation and definitive haemostasis proceed. A scan or transfer must not "
            "delay decompression."
        ),
        difficulty="0.26",
        seconds=45,
    ),
    _companion(
        position=130,
        stem=(
            "Ninety minutes after total thyroidectomy, a nurse notices repeated swallowing, new anxiety, "
            "subtle neck asymmetry, and a muffled voice. Respiratory rate is 20/min and saturation is 99% on "
            "room air. What is the safest interpretation?"
        ),
        correct_answer="These are warning features of an evolving compressive neck haematoma requiring immediate assessment",
        correct_rationale=(
            "Early thyroid-haematoma signs can precede hypoxaemia; normal saturation does not exclude an evolving airway threat."
        ),
        distractors=(
            (
                "Normal saturation rules out a clinically important thyroid-bed haematoma",
                "Oxygen saturation can remain normal until late despite progressive upper-airway compression.",
            ),
            (
                "The findings are diagnostic of hypocalcaemia and need only an oral calcium dose",
                "Hypocalcaemia causes neuromuscular symptoms, not focal neck fullness with voice change and repeated swallowing.",
            ),
            (
                "Reassurance and routine review the next morning are sufficient",
                "Delay risks sudden airway deterioration from a potentially expanding collection.",
            ),
        ),
        explanation=(
            "Recognition relies on a cluster of subtle postoperative changes, including discomfort or tightness, "
            "swelling, anxiety, dysphagia or repeated swallowing, altered voice and tachypnoea. Desaturation is a "
            "late sign. The patient needs immediate senior surgical and anaesthetic review with emergency "
            "equipment ready."
        ),
        difficulty="0.39",
        seconds=55,
    ),
    _companion(
        position=131,
        stem=(
            "A 57-year-old presents with unilateral nipple retraction and a 2-cm irregular mass. The clinic is "
            "planning a single coordinated diagnostic visit. Which set supplies all three complementary arms "
            "of a standard breast triple assessment?"
        ),
        correct_answer="Focused clinical examination, diagnostic breast imaging, and core or other needle pathology",
        correct_rationale=(
            "Triple assessment integrates clinical findings, appropriate imaging, and tissue/cellular sampling for pathology."
        ),
        distractors=(
            (
                "Mammography, chest CT, and bone scintigraphy",
                "These are imaging/staging studies and omit independent clinical and pathological assessment.",
            ),
            (
                "Inspection, palpation, and axillary palpation",
                "These are all components of the clinical arm rather than three complementary modalities.",
            ),
            (
                "Serum CA 15-3, liver enzymes, and a full blood count",
                "Blood tests do not constitute triple assessment of a new breast lesion.",
            ),
        ),
        explanation=(
            "A suspicious breast lesion is evaluated using three independent but concordant information streams: "
            "clinical history/examination, age-appropriate targeted imaging, and representative needle sampling "
            "for pathology. Staging tests or tumour markers neither replace these components nor establish a "
            "local tissue diagnosis."
        ),
        difficulty="0.23",
        seconds=50,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _companion(
        position=132,
        stem=(
            "A 61-year-old has bloody nipple discharge and an irregular retroareolar lesion categorized as "
            "highly suspicious on imaging. Ultrasound-guided core biopsy retrieves only normal duct tissue, and "
            "the radiologist states that the target may have been missed. What is the appropriate response?"
        ),
        correct_answer="Discuss the discordance in the multidisciplinary team and obtain repeat representative tissue",
        correct_rationale=(
            "Suspicious clinical/imaging findings cannot be closed by a nonrepresentative benign sample; concordance must be restored with further sampling."
        ),
        distractors=(
            (
                "Discharge the patient because every benign biopsy overrides imaging",
                "A likely missed target makes the benign result nonrepresentative and unsafe for reassurance.",
            ),
            (
                "Begin definitive chemotherapy without any representative diagnostic tissue",
                "Treatment should not be initiated solely from discordant suspicion when a definitive tissue diagnosis can be pursued.",
            ),
            (
                "Repeat a serum tumour marker and ignore the lesion if it is normal",
                "Serum markers cannot resolve imaging-pathology discordance in a localized breast lesion.",
            ),
        ),
        explanation=(
            "Triple assessment is reliable only when its components are mutually consistent and the biopsy is "
            "representative. A suspicious lesion with a likely missed benign core requires multidisciplinary "
            "correlation and further sampling, using repeat image-guided core, vacuum-assisted biopsy, or surgical "
            "diagnosis as appropriate."
        ),
        difficulty="0.43",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=133,
        stem=(
            "A 74-year-old with iron-deficiency anaemia develops four days of obstipation, progressive "
            "abdominal distension, and vomiting. Examination suggests distal large-bowel obstruction, but "
            "there is no rigidity or shock. Which investigation should be obtained now to locate the transition, "
            "identify a tumour, and assess for ischaemia or perforation?"
        ),
        correct_answer="Contrast-enhanced CT of the abdomen and pelvis",
        correct_rationale=(
            "Contrast CT rapidly defines obstruction level and cause while showing local tumour extent and urgent complications."
        ),
        distractors=(
            (
                "Faecal immunochemical testing",
                "A screening stool test cannot define an established acute obstruction or its complications.",
            ),
            (
                "Full oral bowel preparation followed by elective colonoscopy as the first study",
                "Preparation may be unsafe in complete obstruction and colonoscopy does not provide the same immediate cross-sectional assessment.",
            ),
            (
                "An unprepared barium enema before cross-sectional imaging",
                "Contrast enema is not the preferred comprehensive first study when CT can assess cause, level, perforation, and extra-colonic disease.",
            ),
        ),
        explanation=(
            "In a stable patient with suspected malignant large-bowel obstruction, contrast-enhanced CT of "
            "the abdomen and pelvis is the key immediate planning investigation. It establishes the transition "
            "point and likely cause and detects perforation, ischaemia, abscess, nodal disease, and distant "
            "findings that alter urgent management."
        ),
        difficulty="0.30",
        seconds=55,
    ),
    _companion(
        position=134,
        stem=(
            "While awaiting treatment for an obstructing descending-colon cancer, a patient becomes febrile "
            "and hypotensive with sudden generalized abdominal pain. The abdomen is board-like, lactate is "
            "rising, and CT demonstrates free gas with faecal contamination. What is the immediate management "
            "pathway?"
        ),
        correct_answer="Resuscitation and broad-spectrum antibiotics followed by emergency operative source control",
        correct_rationale=(
            "Perforation with generalized peritonitis and sepsis requires simultaneous stabilization, antimicrobial therapy, and urgent surgical source control."
        ),
        distractors=(
            (
                "Arrange outpatient staging MRI before treating the abdominal sepsis",
                "Completion staging must not delay life-saving treatment of perforation and septic shock.",
            ),
            (
                "Administer an oral bowel-cleansing preparation for colonoscopy",
                "Bowel preparation and endoscopy are unsafe and irrelevant in free perforation with peritonitis.",
            ),
            (
                "Observe for 24 hours on intravenous fluid without antibiotics or surgery",
                "Faecal peritonitis cannot be controlled by fluid alone and delay greatly increases mortality.",
            ),
        ),
        explanation=(
            "The priority has changed from planned cancer work-up to a perforated colorectal emergency. Large-bore "
            "access, resuscitation, laboratory and blood-product preparation, broad enteric antimicrobial coverage, "
            "and immediate surgical involvement occur together, followed by definitive operative source control "
            "appropriate to physiology and contamination."
        ),
        difficulty="0.24",
        seconds=50,
    ),
    _companion(
        position=135,
        stem=(
            "A 66-year-old with presumed sigmoid diverticulitis remains febrile after initial therapy and now "
            "has localized guarding and a tender pelvic fullness. White-cell count and C-reactive protein are "
            "increasing. Which test best determines whether a drainable collection has formed?"
        ),
        correct_answer="Contrast-enhanced CT of the abdomen and pelvis",
        correct_rationale=(
            "CT confirms complicated diverticulitis, measures an abscess, maps its location, and helps determine whether drainage is feasible."
        ),
        distractors=(
            (
                "Immediate diagnostic colonoscopy through the inflamed sigmoid colon",
                "Acute instrumentation may increase perforation risk and does not map an extra-luminal abscess as safely as CT.",
            ),
            (
                "Repeat inflammatory markers without imaging",
                "Laboratory trends suggest ongoing inflammation but cannot show collection size or a safe drainage route.",
            ),
            (
                "Plain abdominal radiography alone",
                "A radiograph may show obstruction or free gas but is insensitive for defining a localized diverticular abscess.",
            ),
        ),
        explanation=(
            "Persistent fever, a mass and worsening inflammatory markers raise concern for complicated "
            "diverticulitis. Contrast CT is used to confirm and stage the complication, including abscess size, "
            "anatomical relationships, perforation and obstruction, and it supplies the information needed for "
            "antibiotic, drainage, or surgical planning."
        ),
        difficulty="0.27",
        seconds=50,
    ),
    _companion(
        position=136,
        stem=(
            "CT in a stable patient with acute diverticulitis shows a 6.5-cm pericolic abscess. There is no "
            "diffuse peritonitis, and interventional radiology confirms a safe access window. Which initial "
            "management best addresses this complication?"
        ),
        correct_answer="Intravenous antibiotics and image-guided percutaneous drainage",
        correct_rationale=(
            "A sizeable safely accessible diverticular abscess in a stable patient is managed with antimicrobial therapy plus percutaneous source control."
        ),
        distractors=(
            (
                "Oral analgesia alone with immediate discharge",
                "A large abscess requires infection treatment and source-control assessment, not symptom treatment alone.",
            ),
            (
                "Continue intravenous antibiotics alone without asking whether the large collection can be drained",
                "Antibiotics are necessary, but a safely accessible 6.5-cm abscess also needs percutaneous source-control planning.",
            ),
            (
                "Mandatory emergency colectomy solely because any abscess is present",
                "A stable localized, accessible abscess can often be controlled initially without emergency resection.",
            ),
        ),
        explanation=(
            "The collection is large enough to merit drainage consideration and has a safe percutaneous route. "
            "Intravenous antibiotics treat surrounding infection while catheter drainage provides source "
            "control. Failure to improve, inaccessible collection, generalized peritonitis, or deterioration "
            "would prompt surgical reassessment."
        ),
        difficulty="0.32",
        seconds=55,
    ),
    _companion(
        position=137,
        stem=(
            "A 55-year-old with a strong family history has suspicious optic-disc cupping on routine review. "
            "Which set of tests provides the complete case-finding information needed to evaluate chronic "
            "open-angle glaucoma rather than relying on pressure alone?"
        ),
        correct_answer=(
            "Goldmann applanation tonometry, central corneal thickness, gonioscopy, optic-nerve assessment, and standard visual fields"
        ),
        correct_rationale=(
            "These measurements integrate pressure accuracy, angle anatomy, structural damage, and functional loss."
        ),
        distractors=(
            (
                "Distance acuity, Ishihara colour plates, and a Schirmer test",
                "These assess other visual and ocular-surface functions but do not constitute glaucoma case finding.",
            ),
            (
                "A single air-puff pressure measurement with no disc or field examination",
                "One noncontact pressure value cannot diagnose glaucoma or identify structural and functional damage.",
            ),
            (
                "Optic-disc OCT alone without measuring pressure, angle, corneal thickness, or visual fields",
                "A structural scan can contribute but cannot replace the complete pressure-angle-structure-function assessment.",
            ),
        ),
        explanation=(
            "Glaucoma assessment is multidimensional. Applanation pressure is interpreted with corneal thickness; "
            "gonioscopy defines whether the angle is open; optic-nerve evaluation identifies structural injury; "
            "and standard automated perimetry tests function. No isolated pressure value separates ocular "
            "hypertension from glaucomatous optic neuropathy."
        ),
        difficulty="0.41",
        seconds=65,
    ),
    _companion(
        position=138,
        stem=(
            "At a pharmacy screening booth, an asymptomatic 44-year-old records 27 mmHg in the right eye on "
            "one noncontact tonometer reading. The left is 18 mmHg, and no optic-disc or field test has been "
            "performed. What conclusion is justified?"
        ),
        correct_answer="The reading needs proper repeat pressure measurement and a full glaucoma assessment before diagnosis",
        correct_rationale=(
            "An isolated air-puff value is insufficient; repeat applanation and structural, functional, angle, and corneal assessment are required."
        ),
        distractors=(
            (
                "The patient definitively has chronic open-angle glaucoma",
                "Glaucoma requires evidence-based assessment beyond one screening pressure value.",
            ),
            (
                "The result is meaningless because glaucoma always causes severe pain",
                "Chronic open-angle glaucoma is commonly asymptomatic; an abnormal screening result merits evaluation.",
            ),
            (
                "Immediate trabeculectomy should be booked without confirmation",
                "Irreversible surgery cannot be based on an unconfirmed screening measurement without diagnosis and treatment assessment.",
            ),
        ),
        explanation=(
            "Noncontact tonometry is a screening signal, not a stand-alone diagnosis. The pressure should be "
            "rechecked with Goldmann applanation and interpreted alongside central corneal thickness, gonioscopy, "
            "optic-nerve findings and visual fields. The finding should neither be dismissed nor converted directly "
            "into a disease label."
        ),
        difficulty="0.36",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=139,
        stem=(
            "A 59-year-old with diabetes has fine new vessels on the optic disc and elsewhere on fluorescein "
            "angiography. There is no macular oedema requiring separate treatment and no tractional detachment. "
            "Which intervention treats the proliferative process?"
        ),
        correct_answer="Panretinal laser photocoagulation",
        correct_rationale=(
            "Panretinal photocoagulation reduces the ischaemic drive for neovascularization and the risk of severe visual loss in proliferative retinopathy."
        ),
        distractors=(
            (
                "Observation until the first vitreous haemorrhage",
                "Waiting allows fragile new vessels to bleed or progress to fibrovascular traction.",
            ),
            (
                "Topical timolol as the only retinal treatment",
                "An intraocular-pressure drop does not ablate ischaemic retina or regress diabetic neovascularization.",
            ),
            (
                "Routine intravitreal anti-VEGF monotherapy instead of feasible panretinal laser",
                "Anti-VEGF has selected adjunctive or temporary roles, but it does not routinely replace feasible first-line panretinal photocoagulation for newly diagnosed proliferative disease.",
            ),
        ),
        explanation=(
            "Disc or retinal neovascularization defines proliferative diabetic retinopathy. Prompt panretinal "
            "laser treats the peripheral ischaemic drive and reduces major haemorrhagic and tractional outcomes. "
            "Anti-VEGF can be used in selected adjunctive or temporary circumstances, but it does not routinely "
            "replace feasible first-line panretinal treatment in this presentation."
        ),
        difficulty="0.28",
        seconds=50,
    ),
    _companion(
        position=140,
        stem=(
            "A patient with type 2 diabetes reports increasing difficulty reading. OCT demonstrates fluid "
            "involving the foveal centre and central thickness of 455 micrometres. Visual acuity is impaired, "
            "and ocular injection is acceptable. Which treatment should be discussed first for the macular lesion?"
        ),
        correct_answer="Intravitreal anti-VEGF therapy",
        correct_rationale=(
            "Vision-impairing centre-involving diabetic macular oedema meeting thickness criteria is generally treated with intravitreal anti-VEGF."
        ),
        distractors=(
            (
                "Panretinal photocoagulation directed only at the far peripheral retina",
                "Peripheral panretinal laser treats proliferative retinopathy and is not the primary treatment for centre-involving oedema.",
            ),
            (
                "Macular laser as routine sole first treatment at this central thickness",
                "For visually impaired centre-involving oedema with central retinal thickness at least 400 micrometres, anti-VEGF is offered rather than routine laser-only first treatment.",
            ),
            (
                "No eye treatment because improved glucose control immediately resolves every case",
                "Systemic risk-factor control is essential but does not replace indicated ocular therapy for sight-threatening oedema.",
            ),
        ),
        explanation=(
            "The clinically important data are impaired central vision and OCT-confirmed centre involvement. "
            "Intravitreal anti-VEGF reduces leakage and can improve or stabilize vision. Glycaemic, blood-pressure "
            "and renal risk management continue in parallel, but they are not substitutes for timely retinal "
            "treatment."
        ),
        difficulty="0.32",
        seconds=55,
    ),
    _companion(
        position=141,
        stem=(
            "In a trachoma-endemic village, an older woman has scarred upper tarsal conjunctiva, inward turning "
            "of the lid, and eyelashes abrading the cornea. Which programme action directly removes the ongoing "
            "mechanical threat to her cornea?"
        ),
        correct_answer="Offer surgery for trachomatous trichiasis",
        correct_rationale=(
            "The S component corrects the in-turned lid/lash position and prevents continued corneal trauma."
        ),
        distractors=(
            (
                "Facial washing advice as the only intervention",
                "Cleanliness helps reduce transmission but does not correct established entropion and trichiasis.",
            ),
            (
                "Community latrine construction as the only intervention",
                "Environmental improvement addresses transmission risk rather than the patient's current lash trauma.",
            ),
            (
                "Spectacles to improve refraction",
                "Spectacles cannot reposition the eyelid or prevent lashes from scratching the cornea.",
            ),
        ),
        explanation=(
            "SAFE assigns different interventions to active transmission and late scarring. Established "
            "trichiasis is an anatomic consequence in which lashes damage the cornea; surgery corrects the lid "
            "position. Antibiotics, facial cleanliness, and environmental measures remain population-control "
            "tools but do not replace trichiasis surgery."
        ),
        difficulty="0.24",
        seconds=45,
    ),
    _companion(
        position=142,
        stem=(
            "A district survey finds a high prevalence of trachomatous inflammation-follicular among children. "
            "The programme is choosing the SAFE action that directly reduces ocular Chlamydia infection in "
            "affected children and the community. Which component is required?"
        ),
        correct_answer="Antibiotic administration according to the trachoma-control strategy",
        correct_rationale=(
            "The A component treats ocular Chlamydia infection; programme delivery may be individual or community-wide according to prevalence guidance."
        ),
        distractors=(
            (
                "Eyelid surgery for every child with follicles",
                "Surgery treats trichiasis from late scarring, not uncomplicated active follicular infection.",
            ),
            (
                "Spectacle distribution as antimicrobial treatment",
                "Refraction does not eradicate Chlamydia or interrupt infection transmission.",
            ),
            (
                "Environmental improvement alone with no antibiotic component",
                "Environmental measures reduce transmission conditions but do not directly treat established ocular infection.",
            ),
        ),
        explanation=(
            "Active follicular disease reflects current ocular Chlamydia transmission. The antibiotic arm of "
            "SAFE directly treats infection, while facial cleanliness and environmental improvement reduce "
            "re-exposure and spread. Surgery is reserved for the late blinding complication of trichiasis."
        ),
        difficulty="0.25",
        seconds=45,
    ),
    _companion(
        position=143,
        stem=(
            "A 63-year-old notices profound hearing loss in one ear while eating breakfast. It developed over "
            "two hours. Otoscopy shows a clear canal and normal tympanic membrane, and there was no trauma. "
            "What disposition is appropriate from primary care?"
        ),
        correct_answer="Arrange immediate specialist or emergency assessment within 24 hours",
        correct_rationale=(
            "Sudden unexplained hearing loss developing within three days and not explained by outer or middle-ear disease is an otologic emergency."
        ),
        distractors=(
            (
                "Book routine audiology in twelve weeks",
                "Routine delay can miss the time-sensitive assessment and treatment window for sudden sensorineural loss.",
            ),
            (
                "Reassure because urgent hearing disorders always produce visible otoscopy abnormalities",
                "Sensorineural loss commonly presents with a normal canal and tympanic membrane.",
            ),
            (
                "Wait for ear discharge before referring",
                "Discharge would suggest a different process and is not required for urgent referral.",
            ),
        ),
        explanation=(
            "The onset over hours, marked unilateral deficit and lack of a conductive explanation make sudden "
            "sensorineural hearing loss likely. The patient needs immediate ENT or emergency assessment, ideally "
            "within 24 hours, rather than a routine community test-and-wait pathway."
        ),
        difficulty="0.28",
        seconds=50,
    ),
    _companion(
        position=144,
        stem=(
            "A 39-year-old reports that hearing in the right ear suddenly fell over one day, 18 days ago. She "
            "expected recovery and presents only now. Wax and middle-ear effusion are absent. How should the "
            "three-week delay affect referral?"
        ),
        correct_answer="It still requires immediate assessment because the sudden loss occurred within the previous 30 days",
        correct_rationale=(
            "A sudden loss that developed over no more than three days and occurred within the past 30 days retains immediate-referral status."
        ),
        distractors=(
            (
                "Refer routinely because any presentation after 72 hours loses urgency",
                "The referral criterion considers an event within the previous 30 days, not only presentation during the first 72 hours.",
            ),
            (
                "Wait until the deficit has lasted three months before arranging assessment",
                "Further delay can forfeit time-sensitive diagnostic and treatment opportunities.",
            ),
            (
                "Treat as otitis externa despite a normal canal and no pain",
                "The examination does not support an external-ear cause for the abrupt hearing deficit.",
            ),
        ),
        explanation=(
            "Referral urgency is based on the speed of loss and how recently it occurred. Hearing that fell over "
            "three days or less within the preceding 30 days, without an external- or middle-ear explanation, "
            "requires immediate assessment even when the patient waited more than a few days to seek help."
        ),
        difficulty="0.38",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=145,
        stem=(
            "A patient says the right ear feels blocked after recurrent otitis media. With a 512-Hz fork, bone "
            "conduction is louder than air conduction on the right, air remains louder on the left, and Weber "
            "is heard in the right ear. What does this combination localize?"
        ),
        correct_answer="Conductive hearing loss in the right ear",
        correct_rationale=(
            "A negative Rinne on the right plus Weber lateralization to that ear is the classic right conductive pattern."
        ),
        distractors=(
            (
                "Sensorineural hearing loss in the right ear",
                "Right sensorineural loss usually preserves a positive Rinne and sends Weber to the better left ear.",
            ),
            (
                "Conductive hearing loss in the left ear",
                "The left Rinne is positive and Weber does not lateralize left.",
            ),
            (
                "Normal symmetric hearing",
                "A negative right Rinne and a lateralized Weber are not symmetric normal findings.",
            ),
        ),
        explanation=(
            "Conductive impairment attenuates ambient input while bone-delivered sound remains relatively "
            "prominent, producing bone greater than air on the affected side. Weber also lateralizes toward a "
            "conductive deficit. Both tests therefore point to the right ear in this case."
        ),
        difficulty="0.34",
        seconds=55,
    ),
    _companion(
        position=146,
        stem=(
            "After acoustic trauma, a musician has poorer hearing on the right. Rinne is positive in each ear, "
            "but Weber lateralizes clearly to the left. Assuming unilateral loss, which lesion pattern is most "
            "consistent with these findings?"
        ),
        correct_answer="Right-sided sensorineural hearing loss",
        correct_rationale=(
            "Sensorineural loss generally leaves Rinne positive while Weber lateralizes away from the affected ear to the better ear."
        ),
        distractors=(
            (
                "Right-sided conductive hearing loss",
                "A substantial right conductive loss would tend to make right Rinne negative and Weber louder on the right.",
            ),
            (
                "Left-sided sensorineural hearing loss",
                "Weber would lateralize to the better right ear if the left cochlea or nerve were impaired.",
            ),
            (
                "Bilateral symmetric conductive hearing loss",
                "The unilateral Weber finding and bilateral positive Rinne tests do not support symmetric conductive disease.",
            ),
        ),
        explanation=(
            "Air conduction remains better than bone conduction in uncomplicated sensorineural loss, so Rinne "
            "stays positive. Weber is perceived more strongly by the better cochlea, here the left. The paired "
            "result therefore localizes a sensorineural deficit to the right."
        ),
        difficulty="0.38",
        seconds=55,
    ),
    _companion(
        position=147,
        stem=(
            "A 22-year-old develops a steady anterior nosebleed during an examination. He is alert, stable, "
            "and has no major trauma. Which instruction should the invigilator give while arranging further "
            "help if bleeding persists?"
        ),
        correct_answer="Sit leaning forward and pinch the soft nasal alae continuously for 10 minutes",
        correct_rationale=(
            "Forward posture limits swallowed blood, and uninterrupted compression of the soft nose tamponades the usual anterior source."
        ),
        distractors=(
            (
                "Lie supine and tilt the head backward",
                "This encourages blood to run into the pharynx and does not control the bleeding point.",
            ),
            (
                "Pinch only the hard bony bridge for one minute",
                "The bony bridge cannot compress the anterior septal source, and one minute is too brief.",
            ),
            (
                "Blow the nose forcefully every 30 seconds to remove clot",
                "Repeated blowing disrupts clot formation and can prolong bleeding.",
            ),
        ),
        explanation=(
            "Initial first aid for uncomplicated anterior epistaxis is simple but technique-dependent: the "
            "patient sits forward, breathes through the mouth, and pinches the compressible soft portion of the "
            "nose without releasing it for 10 minutes. Persistent or unstable bleeding then follows the "
            "appropriate escalation pathway."
        ),
        difficulty="0.20",
        seconds=45,
    ),
    _companion(
        position=148,
        stem=(
            "A parent says ten minutes of pressure did not stop a child's anterior nosebleed. Observation shows "
            "that the child is looking upward, squeezing between the eyes, and letting go every few seconds to "
            "spit. Which correction is most important before declaring compression unsuccessful?"
        ),
        correct_answer="Lean the child forward and hold uninterrupted pressure on the soft lower nose",
        correct_rationale=(
            "The demonstrated posture and compression site are wrong; sustained soft-ala pressure is needed to tamponade the anterior septum."
        ),
        distractors=(
            (
                "Continue pinching the bony bridge but press more lightly",
                "Changing force at the wrong anatomic site will not compress the usual anterior source.",
            ),
            (
                "Tilt farther backward so the blood is swallowed",
                "Backward tilt obscures ongoing blood loss and promotes aspiration or nausea without aiding haemostasis.",
            ),
            (
                "Release the nose every five seconds to check whether a clot has formed",
                "Frequent release prevents stable tamponade and repeatedly disrupts early clot formation.",
            ),
        ),
        explanation=(
            "A trial counts only if technique is correct. The head remains forward and the soft alae are compressed "
            "against the septum continuously for the full interval. Pinching the nasal bones, leaning backward, or "
            "checking repeatedly explains apparent failure and should be corrected before escalation in a stable child."
        ),
        difficulty="0.25",
        seconds=45,
    ),
    _companion(
        position=149,
        stem=(
            "At 35 weeks, a woman has blood pressure 166/112 mmHg, proteinuria, right-upper-quadrant pain, "
            "and flashing lights in her vision. Acute blood-pressure treatment and delivery planning have begun. "
            "She has not convulsed. Which medication is added specifically for seizure prophylaxis?"
        ),
        correct_answer="Magnesium sulfate",
        correct_rationale=(
            "Severe pre-eclampsia with neurologic and hepatic warning features warrants magnesium sulfate to reduce the risk of eclampsia."
        ),
        distractors=(
            (
                "Phenytoin as routine prophylaxis",
                "Phenytoin is not the preferred routine agent for preventing eclampsia in severe pre-eclampsia.",
            ),
            (
                "Ergometrine",
                "Ergometrine is a uterotonic that can worsen hypertension and does not prevent eclamptic seizures.",
            ),
            (
                "Labetalol alone without magnesium sulfate",
                "Labetalol treats severe blood pressure but does not provide the indicated anticonvulsant prophylaxis.",
            ),
        ),
        explanation=(
            "The severe blood pressure and visual and upper-abdominal symptoms identify a high-risk pre-eclamptic "
            "presentation. Magnesium sulfate is given to prevent eclamptic seizure while hypertension, maternal "
            "stabilization, fetal assessment, fluid balance and timely delivery are managed concurrently. It is "
            "not itself the definitive antihypertensive or delivery treatment."
        ),
        difficulty="0.28",
        seconds=50,
    ),
    _companion(
        position=150,
        stem=(
            "A labouring patient with pre-eclampsia suddenly has a generalized convulsion. The seizure ends "
            "while the team positions her safely, supports airway and breathing, and calls senior obstetric and "
            "anaesthetic help. Which anticonvulsant regimen should now be initiated first line?"
        ),
        correct_answer="A magnesium sulfate loading dose followed by maintenance therapy",
        correct_rationale=(
            "Magnesium sulfate is the preferred first-line anticonvulsant for treating eclampsia and preventing recurrence."
        ),
        distractors=(
            (
                "Routine phenytoin loading in preference to magnesium sulfate",
                "Phenytoin is less effective than magnesium sulfate for routine eclampsia treatment.",
            ),
            (
                "Oral sodium valproate as the sole acute treatment",
                "Oral dosing is unsuitable for an acute obstetric convulsion and valproate is not first-line eclampsia therapy.",
            ),
            (
                "No anticonvulsant because the first seizure stopped spontaneously",
                "Without magnesium treatment, recurrent eclamptic seizures remain a major maternal and fetal threat.",
            ),
        ),
        explanation=(
            "Once immediate airway and safety measures are in progress, magnesium sulfate is loaded and then "
            "continued according to the obstetric regimen, with respiratory rate, reflexes, urine output and "
            "clinical status monitored. Blood-pressure control and delivery planning proceed in parallel; "
            "magnesium is not replaced by routine phenytoin or observation."
        ),
        difficulty="0.22",
        seconds=45,
    ),
    _companion(
        position=151,
        stem=(
            "Five minutes after delivery of twins, blood rapidly fills the under-buttock drape. The placenta is "
            "complete, the uterus is large and soft, and maternal pulse is rising. Which response should begin "
            "without waiting to see whether the bleeding settles?"
        ),
        correct_answer=(
            "Activate help and resuscitation while giving uterine massage, a uterotonic, early tranexamic acid, and assessing causes"
        ),
        correct_rationale=(
            "Atonic postpartum haemorrhage requires a concurrent first-response bundle rather than serial delayed interventions."
        ),
        distractors=(
            (
                "Send the mother alone for ultrasound before starting treatment",
                "Transfer delays resuscitation and uterine treatment in an actively bleeding patient.",
            ),
            (
                "Observe for an hour because a soft postpartum uterus is expected",
                "A boggy enlarged uterus with brisk blood loss indicates atony, not normal involution.",
            ),
            (
                "Wait for the haemoglobin result before obtaining access or uterotonic medication",
                "Initial haemoglobin can lag behind acute loss and treatment must be driven by clinical haemorrhage.",
            ),
        ),
        explanation=(
            "The soft enlarged uterus identifies atony as the leading cause, but the response remains broad and "
            "simultaneous: summon the haemorrhage team, quantify loss, resuscitate, massage the uterus, administer "
            "an appropriate uterotonic, give early tranexamic acid, and examine for retained tissue, trauma and "
            "coagulopathy. Waiting for tests or completing one step before the next wastes critical time."
        ),
        difficulty="0.25",
        seconds=50,
    ),
    _companion(
        position=152,
        stem=(
            "A woman develops postpartum haemorrhage 90 minutes after caesarean birth. Uterotonics, uterine "
            "massage, intravenous access, fluid and blood preparation, and examination for trauma are underway. "
            "Which haemostatic adjunct should be incorporated now?"
        ),
        correct_answer="Intravenous tranexamic acid given as soon as possible, within three hours of birth",
        correct_rationale=(
            "Early intravenous tranexamic acid is recommended as part of the PPH treatment bundle when given within three hours of birth."
        ),
        distractors=(
            (
                "Delay tranexamic acid until the next day",
                "The mortality benefit is time-dependent and treatment should not be postponed beyond the early window.",
            ),
            (
                "Stop uterotonics and use tranexamic acid as the only intervention",
                "Tranexamic acid is an adjunct and does not correct uterine atony or replace resuscitation and cause-directed treatment.",
            ),
            (
                "Give oral iron as the immediate haemostatic treatment",
                "Iron may help later anaemia recovery but cannot arrest active postpartum bleeding.",
            ),
        ),
        explanation=(
            "Tranexamic acid inhibits fibrinolysis and is added early to the established PPH response, regardless "
            "of whether the major source is atony or trauma, unless contraindicated. It should be administered "
            "as soon as possible and no later than three hours after birth; it complements rather than replaces "
            "uterotonics, resuscitation and source control."
        ),
        difficulty="0.27",
        seconds=50,
    ),
    _companion(
        position=153,
        stem=(
            "A community health worker confirms an uncomplicated intrauterine pregnancy at seven weeks. The "
            "woman has no symptoms and asks when the first scheduled contact in the WHO antenatal model should "
            "occur. Which appointment plan is appropriate?"
        ),
        correct_answer="Book the first antenatal contact in the first trimester, no later than 12 weeks",
        correct_rationale=(
            "The WHO positive-pregnancy-experience model places the first routine contact during the first trimester by 12 weeks."
        ),
        distractors=(
            (
                "Defer the first contact until 20 weeks",
                "Waiting until mid-pregnancy misses early risk assessment, counselling, testing, and preventive interventions.",
            ),
            (
                "Schedule the first contact at 28 weeks",
                "A third-trimester first visit is far later than the recommended first-trimester contact.",
            ),
            (
                "Arrange no routine contact unless a complication develops",
                "Antenatal care is preventive and scheduled even in an apparently low-risk pregnancy.",
            ),
        ),
        explanation=(
            "The first contact is planned by 12 weeks so gestational dating, baseline maternal assessment, "
            "screening, supplementation, preventive care, counselling and individualized follow-up can begin "
            "early. Being asymptomatic does not justify deferring entry into antenatal care."
        ),
        difficulty="0.18",
        seconds=40,
        cognitive=CognitiveLevel.RECALL,
    ),
    _companion(
        position=154,
        stem=(
            "A health system currently offers four routine antenatal visits to uncomplicated pregnancies and is "
            "aligning its schedule with the WHO positive-pregnancy-experience recommendation. What minimum total "
            "number of planned contacts should replace that model?"
        ),
        correct_answer="Eight contacts",
        correct_rationale=(
            "WHO recommends an eight-contact model to improve surveillance and the experience of care."
        ),
        distractors=(
            (
                "Five contacts",
                "Five is not the recommended WHO minimum schedule in the current model.",
            ),
            (
                "Six contacts",
                "Six remains below the recommended eight-contact pathway.",
            ),
            (
                "Twelve contacts for every uncomplicated pregnancy",
                "More contacts may be individualized, but twelve is not the standard minimum being tested.",
            ),
        ),
        explanation=(
            "The WHO model moved from the older focused four-visit schedule to at least eight contacts. The aim "
            "is not simply a number: additional planned encounters improve opportunities for detecting risk, "
            "delivering preventive interventions, communicating warning signs and supporting a positive "
            "pregnancy experience."
        ),
        difficulty="0.16",
        seconds=35,
        style=QuestionStyle.DIRECT,
        cognitive=CognitiveLevel.RECALL,
    ),
    _companion(
        position=155,
        stem=(
            "Under an NHM antenatal clinic protocol, a woman had a normal single-step gestational-diabetes test "
            "at 11 weeks. She attends again at 25 weeks and has no symptoms. Which screening action is required "
            "now despite the earlier negative result?"
        ),
        correct_answer="Repeat a 75-g oral glucose load and measure plasma glucose at two hours",
        correct_rationale=(
            "The Government of India pathway repeats the single-step 75-g two-hour test at 24 to 28 weeks after an earlier negative test."
        ),
        distractors=(
            (
                "Use HbA1c alone and omit glucose loading",
                "HbA1c alone is not the specified NHM gestational-diabetes screening method at this visit.",
            ),
            (
                "Perform a 100-g three-hour OGTT only after a separate 50-g challenge",
                "That two-step pathway is not the single-step Government of India protocol described.",
            ),
            (
                "Do not retest because a normal first-trimester result excludes later GDM",
                "Pregnancy-related insulin resistance increases later, so a negative early test does not remove the 24-to-28-week repeat.",
            ),
        ),
        explanation=(
            "NHM uses a single 75-g oral glucose challenge with a two-hour plasma glucose measurement. If the "
            "initial antenatal test is negative, it is repeated at 24 to 28 weeks, with the protocol's minimum "
            "interval observed. The companion scenario tests the repeat decision rather than simply recognizing "
            "the glucose dose."
        ),
        difficulty="0.36",
        seconds=55,
    ),
    _companion(
        position=156,
        stem=(
            "Before discharge after delivery, a woman whose gestational diabetes was controlled with insulin "
            "asks when she should be checked for persistent dysglycaemia under the NHM pathway. Which order "
            "should be placed?"
        ),
        correct_answer="A 75-g oral glucose tolerance test at six weeks postpartum",
        correct_rationale=(
            "The Government of India/NHM guideline specifies a 75-g OGTT at six weeks after birth following GDM."
        ),
        distractors=(
            (
                "HbA1c alone on the day after delivery",
                "Immediate HbA1c alone is not the specified early postpartum test and reflects preceding months of glycaemia.",
            ),
            (
                "No test unless diabetes symptoms occur",
                "Prior GDM confers substantial future diabetes risk even when the woman is asymptomatic.",
            ),
            (
                "A fasting glucose alone five years later",
                "This delays the guideline-specified early postpartum assessment and may miss persistent disease.",
            ),
        ),
        explanation=(
            "Glucose often normalizes after placental delivery, but GDM identifies a high-risk metabolic group. "
            "The NHM pathway therefore calls for a 75-g OGTT at six weeks postpartum to detect persistent "
            "abnormality and to anchor longer-term prevention and surveillance."
        ),
        difficulty="0.32",
        seconds=50,
    ),
    _companion(
        position=157,
        stem=(
            "A patient with a positive pregnancy test collapses at home. In the emergency department she is "
            "pale, pulse 132/min, blood pressure 72/40 mmHg, and has diffuse guarding. Point-of-care ultrasound "
            "shows a large haemoperitoneum and no intrauterine gestational sac. What should happen next?"
        ),
        correct_answer="Resuscitation with immediate operative management for presumed ruptured ectopic pregnancy",
        correct_rationale=(
            "Shock and haemoperitoneum in early pregnancy indicate a ruptured ectopic emergency requiring urgent surgery while resuscitation proceeds."
        ),
        distractors=(
            (
                "Outpatient serial hCG measurements over the next week",
                "Serial observation is unsafe in haemodynamic collapse with active intra-abdominal bleeding.",
            ),
            (
                "Single-dose methotrexate as definitive management despite shock",
                "Medical treatment is inappropriate when rupture and cardiovascular instability require immediate source control.",
            ),
            (
                "Delay intervention until a formal scan identifies the exact tubal segment",
                "Anatomical precision from further imaging must not delay surgery in a crashing patient with haemoperitoneum.",
            ),
        ),
        explanation=(
            "The combination of early pregnancy, circulatory shock, peritonism and free intraperitoneal fluid is "
            "a ruptured ectopic pregnancy until proved otherwise. Blood-product activation, intravenous access, "
            "resuscitation, anaesthetic and gynaecologic mobilization, and urgent operative haemorrhage control "
            "must occur in parallel."
        ),
        difficulty="0.22",
        seconds=45,
    ),
    _companion(
        position=158,
        stem=(
            "A reliable patient has a 20-mm left tubal ectopic pregnancy without embryonic cardiac activity. "
            "She is haemodynamically stable, has no pain, and serum hCG is 620 IU/L. She has immediate access to "
            "emergency care and accepts repeated testing. Which management option may be discussed?"
        ),
        correct_answer="Expectant management with protocol-based serial hCG follow-up and clear emergency precautions",
        correct_rationale=(
            "A stable pain-free reliable patient with a small nonviable ectopic and low hCG can be offered monitored expectant management."
        ),
        distractors=(
            (
                "No follow-up because low hCG guarantees resolution",
                "Rupture can occur during follow-up, so serial biochemical review and safety-netting are mandatory.",
            ),
            (
                "Emergency hysterectomy for every tubal ectopic pregnancy",
                "This stable low-risk presentation does not mandate radical emergency surgery.",
            ),
            (
                "Blind uterine curettage as treatment for the tubal mass",
                "Uterine curettage does not remove a confirmed extrauterine tubal pregnancy.",
            ),
        ),
        explanation=(
            "Expectant care is a structured pathway, not abandonment. Eligibility includes clinical stability, "
            "absence of significant pain, a small ectopic without heartbeat, sufficiently low hCG and the ability "
            "to return reliably. Serial hCG and symptom review continue until resolution, with immediate access "
            "for worsening pain, dizziness or bleeding."
        ),
        difficulty="0.40",
        seconds=65,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=159,
        stem=(
            "At 31+1 weeks, a patient has ruptured membranes and regular contractions. The obstetric team judges "
            "birth likely within 48 hours. Which maternal medication course is given primarily to reduce neonatal "
            "respiratory morbidity by accelerating lung maturation?"
        ),
        correct_answer="Antenatal corticosteroids",
        correct_rationale=(
            "Antenatal corticosteroids accelerate fetal lung maturation when preterm birth is likely."
        ),
        distractors=(
            (
                "Magnesium sulfate solely for lung maturation",
                "Magnesium at very preterm gestations is used for fetal neuroprotection, not surfactant maturation.",
            ),
            (
                "Nifedipine solely to mature fetal lungs",
                "Nifedipine may be used for short-term tocolysis but does not provide the corticosteroid maturational effect.",
            ),
            (
                "Maternal broad-spectrum antibiotics solely to mature the lungs",
                "Antibiotics may have infection-specific indications but do not accelerate fetal lung maturation.",
            ),
        ),
        explanation=(
            "Antenatal corticosteroids given when early birth is probable reduce respiratory distress and other "
            "preterm complications by promoting fetal organ maturation. Tocolysis may create time for the course "
            "in selected patients, magnesium has a separate neuroprotective target, and membrane status guides "
            "antibiotic decisions."
        ),
        difficulty="0.21",
        seconds=45,
    ),
    _companion(
        position=160,
        stem=(
            "A patient at 29+0 weeks has cervical dilatation of 7 cm and frequent contractions; birth is expected "
            "within hours. Corticosteroid and infection decisions have been addressed. Which additional infusion "
            "is offered chiefly to protect the fetal brain?"
        ),
        correct_answer="Intravenous magnesium sulfate",
        correct_rationale=(
            "Maternal magnesium sulfate is offered when very preterm birth is imminent for fetal neuroprotection."
        ),
        distractors=(
            (
                "A second simultaneous full corticosteroid course for neuroprotection",
                "Corticosteroids target fetal maturation and are not substituted for magnesium's neuroprotective role.",
            ),
            (
                "Oxytocin infusion to postpone birth",
                "Oxytocin augments labour and does not provide fetal neuroprotection.",
            ),
            (
                "Nifedipine continued solely for fetal neuroprotection",
                "Nifedipine is a tocolytic in selected circumstances and does not replace magnesium's fetal neuroprotective effect.",
            ),
        ),
        explanation=(
            "At this very preterm gestation with birth expected within 24 hours, maternal intravenous magnesium "
            "sulfate is offered for fetal neuroprotection, reducing the risk of cerebral palsy. It has a distinct "
            "purpose from antenatal corticosteroids and does not function as routine labour augmentation or "
            "definitive tocolysis."
        ),
        difficulty="0.24",
        seconds=45,
    ),
    _companion(
        position=161,
        stem=(
            "At 30 weeks, a woman arrives with a second episode of painless fresh vaginal bleeding. Her uterus "
            "is soft, fetal heart activity is present, and no scan report documenting placental location is "
            "available. Which planned examination should be cancelled until praevia is excluded?"
        ),
        correct_answer="Digital vaginal examination",
        correct_rationale=(
            "Digital examination can disrupt a placenta over or near the cervical os and provoke catastrophic haemorrhage."
        ),
        distractors=(
            (
                "Maternal blood-pressure measurement",
                "Blood pressure is essential to assess haemodynamic impact and hypertensive disease.",
            ),
            (
                "Gentle abdominal examination",
                "Careful abdominal assessment provides useful fetal and uterine information without entering the cervix.",
            ),
            (
                "External fetal-heart monitoring",
                "Fetal assessment is appropriate and does not mechanically disturb a low placenta.",
            ),
        ),
        explanation=(
            "Painless antepartum bleeding must raise placenta praevia until localization is known. A digital "
            "vaginal examination may shear placental tissue at the os and trigger massive haemorrhage, so it is "
            "withheld. Maternal stabilization, fetal assessment and ultrasound localization proceed promptly."
        ),
        difficulty="0.19",
        seconds=40,
    ),
    _companion(
        position=162,
        stem=(
            "A transabdominal scan at 32 weeks suggests that the placental edge is close to the internal os, but "
            "the maternal bladder and fetal head make the distance uncertain. Which next study provides the most "
            "accurate and safe localization?"
        ),
        correct_answer="Transvaginal ultrasound by an appropriately trained practitioner",
        correct_rationale=(
            "Transvaginal sonography safely and accurately measures the placental edge relative to the internal cervical os."
        ),
        distractors=(
            (
                "Digital palpation of the placental edge through the cervix",
                "Digital examination can provoke severe bleeding and is not a localization technique.",
            ),
            (
                "Plain pelvic radiography",
                "Radiography does not reliably show the placenta or its relationship to the internal os.",
            ),
            (
                "No reassessment because a low placenta cannot migrate relative to the lower uterine segment",
                "Placental relationship can change as the lower segment develops, so scheduled reassessment is important.",
            ),
        ),
        explanation=(
            "Transvaginal ultrasound brings the probe close to the cervix without digitally traversing it and is "
            "more precise than transabdominal imaging for edge-to-os distance. When performed correctly it is safe "
            "even in suspected praevia and guides later delivery planning."
        ),
        difficulty="0.25",
        seconds=45,
    ),
    _companion(
        position=163,
        stem=(
            "A 40-year-old has heavy predictable menses, a normal pelvic examination, and ultrasound showing no "
            "fibroid, adenomyosis, or cavity abnormality. She wants highly effective treatment and contraception "
            "and has no contraindication to intrauterine use. What should be offered first?"
        ),
        correct_answer="A levonorgestrel-releasing intrauterine system",
        correct_rationale=(
            "The LNG-IUS is generally first-line for heavy menstrual bleeding without identified pathology or a cavity-distorting lesion."
        ),
        distractors=(
            (
                "Immediate hysterectomy without discussing medical treatment",
                "Major surgery is not first-line for uncomplicated HMB when effective reversible treatment is acceptable.",
            ),
            (
                "Tranexamic acid during menses as the preferred first choice despite her contraception goal",
                "Tranexamic acid is a valid non-hormonal alternative if the LNG-IUS is declined or unsuitable, but it does not provide the requested contraception and is not the guideline's first offer here.",
            ),
            (
                "Endometrial ablation before discussing future fertility or alternatives",
                "Ablation is not the first offered treatment here and requires explicit fertility counselling.",
            ),
        ),
        explanation=(
            "With no important structural pathology and no current fertility goal, the LNG-IUS provides local "
            "progestogenic endometrial suppression, strong bleeding reduction and contraception. Counselling "
            "includes expected early irregular bleeding and time to benefit; alternatives are considered if it "
            "is declined or unsuitable."
        ),
        difficulty="0.24",
        seconds=50,
    ),
    _companion(
        position=164,
        stem=(
            "A patient with heavy regular periods has no significant structural pathology. She declines hormonal "
            "and intrauterine treatment because she is trying to conceive and requests tablets used only on heavy "
            "bleeding days. She has no history of thrombosis. Which option fits best?"
        ),
        correct_answer="Tranexamic acid during menstruation",
        correct_rationale=(
            "Tranexamic acid is an effective non-hormonal episodic treatment for heavy menstrual bleeding when no contraindication exists."
        ),
        distractors=(
            (
                "Continuous combined hormonal contraception",
                "This conflicts with the request to avoid hormones while attempting conception.",
            ),
            (
                "A levonorgestrel-releasing intrauterine system",
                "Although effective for heavy menstrual bleeding, this is both hormonal and contraceptive and directly conflicts with her stated fertility preference.",
            ),
            (
                "Cyclical oral progestogen",
                "A progestogen is a recognized hormonal option, but it does not satisfy her explicit request for non-hormonal treatment used only on heavy days.",
            ),
        ),
        explanation=(
            "Tranexamic acid reduces fibrinolysis in menstrual blood and can be taken only during bleeding, so it "
            "matches a non-hormonal fertility-preserving preference. Contraindications and thrombotic history must "
            "be reviewed. NSAIDs are another non-hormonal option in selected patients but are not represented by "
            "the distractors."
        ),
        difficulty="0.23",
        seconds=45,
    ),
    _companion(
        position=165,
        stem=(
            "A 30-year-old has progressively painful menstruation, deep dyspareunia, and cyclical pain on "
            "defecation. Pelvic examination and a high-quality transvaginal ultrasound show no abnormality. "
            "Which conclusion should guide the next consultation?"
        ),
        correct_answer="Endometriosis remains possible, so symptom management and further assessment should continue",
        correct_rationale=(
            "Normal examination and ultrasound do not exclude superficial or otherwise occult endometriosis when symptoms remain typical."
        ),
        distractors=(
            (
                "Normal ultrasound definitively excludes endometriosis",
                "Ultrasound can miss superficial disease and a negative scan does not overrule a compatible clinical history.",
            ),
            (
                "The symptom pattern proves chronic pelvic infection and requires indefinite antibiotics",
                "Cyclical symptoms are compatible with endometriosis, and there is no evidence supporting prolonged antimicrobial therapy.",
            ),
            (
                "No further clinical review is needed unless an ovarian cyst appears",
                "Persistent impactful symptoms warrant treatment and reassessment even without an endometrioma.",
            ),
        ),
        explanation=(
            "Transvaginal ultrasound is useful for endometriomas and deep disease but cannot detect all "
            "endometriosis. A strongly cyclical symptom cluster therefore remains clinically meaningful. The "
            "patient should receive appropriate analgesic or hormonal options, safety-netting, and referral or "
            "further evaluation according to severity, fertility goals and response."
        ),
        difficulty="0.33",
        seconds=55,
    ),
    _companion(
        position=166,
        stem=(
            "A 24-year-old with clinically suspected endometriosis still has disabling cyclical pelvic pain after "
            "an adequate NSAID trial. Imaging is normal, pregnancy is not desired this year, and she has no "
            "contraindication to estrogen or progestogen. Which therapeutic step is reasonable now?"
        ),
        correct_answer="Offer combined hormonal contraception or a progestogen while evaluation continues",
        correct_rationale=(
            "Empiric hormonal suppression is appropriate for suspected endometriosis when pregnancy is not currently desired."
        ),
        distractors=(
            (
                "Withhold symptom treatment until laparoscopy provides histology",
                "Treatment need not be delayed for surgical confirmation when the clinical picture is compatible.",
            ),
            (
                "Begin ovulation induction despite no current fertility goal",
                "Ovulation induction does not treat pain and conflicts with her stated reproductive plan.",
            ),
            (
                "Use long-term opioid monotherapy as first-line disease treatment",
                "Chronic opioids neither suppress endometriosis nor represent preferred first-line pain management.",
            ),
        ),
        explanation=(
            "Combined hormonal contraception or a progestogen can suppress cyclical activity and reduce pain; "
            "normal imaging does not prevent an empiric trial. Choice is individualized to contraindications, "
            "bleeding preferences and contraception needs. Persistent, severe, fertility-related or treatment-"
            "resistant symptoms prompt specialist evaluation."
        ),
        difficulty="0.32",
        seconds=55,
    ),
    _companion(
        position=167,
        stem=(
            "A 79-year-old is admitted at 18:00 on Friday with a radiographically confirmed hip fracture. "
            "Analgesia and fluids are adequate, and review identifies no correctable condition that makes "
            "anaesthesia unsafe. What operative timing should the service target?"
        ),
        correct_answer="Surgery on the day of admission or the following day",
        correct_rationale=(
            "Hip-fracture surgery should occur on admission day or the next day unless a specific reversible medical problem requires urgent correction."
        ),
        distractors=(
            (
                "Delay until the next routine weekday operating list",
                "Administrative scheduling is not a valid reason to postpone timely hip-fracture surgery.",
            ),
            (
                "Target the second calendar day after admission because weekend cases may routinely wait 48 hours",
                "The target is the admission day or the following day; routine weekend delay into the second day after admission is not supported.",
            ),
            (
                "Wait until every chronic laboratory value is in the reference range",
                "Only clinically important correctable problems that alter immediate safety justify brief optimization; perfection causes harmful delay.",
            ),
        ),
        explanation=(
            "The target is surgery on the day of admission or the next day, supported by prompt analgesia, "
            "assessment and correction of specific reversible issues. Weekend arrival, stable chronic disease, or "
            "pursuit of idealized test results should not create avoidable immobilization and its associated "
            "delirium, pressure, pulmonary and thrombotic harms."
        ),
        difficulty="0.24",
        seconds=50,
    ),
    _companion(
        position=168,
        stem=(
            "An 86-year-old with a hip fracture remains in severe pain during repositioning despite paracetamol. "
            "Small opioid doses cause hypoventilation and confusion. Surgery is scheduled for the next morning. "
            "Which additional analgesic intervention is appropriate?"
        ),
        correct_answer="An appropriately trained clinician should offer a regional nerve block without delaying surgery",
        correct_rationale=(
            "A nerve block can improve hip-fracture analgesia and reduce opioid burden but is an adjunct, not a reason to postpone definitive surgery."
        ),
        distractors=(
            (
                "Stop all analgesia so pain can be used to monitor the fracture",
                "Untreated pain worsens distress, delirium, respiratory effort, and care participation.",
            ),
            (
                "Use the block as definitive treatment and cancel surgery",
                "A nerve block treats pain temporarily but does not stabilize or replace treatment of the fracture.",
            ),
            (
                "Give a routine NSAID to every frail hip-fracture patient regardless of renal risk",
                "NICE does not recommend NSAIDs for hip-fracture analgesia; universal use would also ignore substantial renal and gastrointestinal risk.",
            ),
        ),
        explanation=(
            "Regional analgesia, such as a fascia-iliaca or femoral-region block delivered by trained staff, can "
            "improve comfort and reduce opioid toxicity. It sits within multimodal care and must be organized "
            "without delaying the day-of-admission or next-day surgical target."
        ),
        difficulty="0.30",
        seconds=55,
    ),
    _companion(
        position=169,
        stem=(
            "A cyclist reaches the emergency department 25 minutes after a displaced radius-ulna fracture. A "
            "3-cm wound directly communicates with the fracture, and neurovascular assessment is documented. "
            "Which prescription should be executed immediately while alignment and transfer planning continue?"
        ),
        correct_answer="Intravenous prophylactic antibiotics according to the open-fracture protocol",
        correct_rationale=(
            "Open-fracture antibiotics are time-critical and should be administered as soon as possible rather than awaiting theatre or cultures."
        ),
        distractors=(
            (
                "Wait for deep cultures taken at definitive fixation",
                "Delaying prophylaxis for cultures allows early bacterial proliferation in a contaminated injury.",
            ),
            (
                "Apply topical antibiotic ointment as the sole antimicrobial treatment",
                "Topical treatment does not provide adequate tissue prophylaxis for a fracture communicating with the environment.",
            ),
            (
                "Defer all antibiotics until after surgical debridement",
                "Debridement is essential, but intravenous prophylaxis must begin before theatre as soon as the open fracture is recognized.",
            ),
        ),
        explanation=(
            "Communication between wound and fracture makes this an open fracture regardless of wound size. "
            "Protocol-selected intravenous antibiotics are given immediately, alongside haemorrhage control, "
            "neurovascular documentation, gentle realignment/splintage, sterile coverage, tetanus assessment, and "
            "urgent orthoplastic planning."
        ),
        difficulty="0.25",
        seconds=50,
    ),
    _companion(
        position=170,
        stem=(
            "A patient with an open ankle fracture has received intravenous antibiotics, and the limb has been "
            "realigned and splinted. One wound photograph is stored. Formal debridement will occur in the operating "
            "room. Which emergency-department wound plan minimizes further contamination and disturbance?"
        ),
        correct_answer="Cover once with saline-soaked sterile gauze under an occlusive film and leave it closed until theatre",
        correct_rationale=(
            "Sterile saline-moistened occlusive coverage protects the wound, and repeated opening or manipulation before formal debridement should be avoided."
        ),
        distractors=(
            (
                "Probe repeatedly to map the fracture with a finger",
                "Repeated exploration introduces contamination and can injure exposed neurovascular structures.",
            ),
            (
                "Perform high-pressure lavage in the emergency bay",
                "Formal irrigation and debridement belong in the controlled operative pathway rather than an improvised cubicle procedure.",
            ),
            (
                "Leave the wound open to air for continuous inspection",
                "Exposure increases environmental contamination and repeated disturbance without improving definitive care.",
            ),
        ),
        explanation=(
            "After a single necessary assessment and image, the wound is protected with saline-soaked sterile "
            "gauze and an occlusive layer. The dressing stays intact until formal operative debridement unless a "
            "new urgent clinical reason requires review. Antibiotics, alignment, splintage, neurovascular checks "
            "and transfer occur without repeated wound handling."
        ),
        difficulty="0.35",
        seconds=55,
    ),
    _companion(
        position=171,
        stem=(
            "Four hours after intramedullary fixation of a tibial fracture, a patient develops rapidly escalating "
            "pain despite analgesia. The calf is tense and passive great-toe extension is exquisitely painful. "
            "Dorsalis pedis pulse and capillary refill remain normal. What diagnosis must be assumed?"
        ),
        correct_answer="Acute compartment syndrome",
        correct_rationale=(
            "Disproportionate escalating pain, a tense compartment, and pain on passive stretch are early key findings; normal pulses do not exclude the diagnosis."
        ),
        distractors=(
            (
                "Routine postoperative pain because distal perfusion is present",
                "Arterial pulses can persist until late because compartment pressure may threaten microcirculation and nerves first.",
            ),
            (
                "Chronic exertional compartment syndrome",
                "Chronic exertional symptoms are activity-linked and resolve with rest, unlike this acute post-traumatic progression.",
            ),
            (
                "Superficial wound cellulitis",
                "Cellulitis does not typically produce immediate tense-compartment physiology and marked pain with passive stretch.",
            ),
        ),
        explanation=(
            "This is a clinical emergency. Pain out of proportion and with passive stretch plus a tense compartment "
            "are more sensitive early clues than pulselessness, which is late and may never appear. Constrictive "
            "dressings are released, the limb kept at heart level, senior surgical help summoned, and decompression "
            "is not delayed for false reassurance from palpable pulses."
        ),
        difficulty="0.31",
        seconds=50,
    ),
    _companion(
        position=172,
        stem=(
            "After a prolonged forearm entrapment injury, a patient has severe stretch pain, wooden compartments, "
            "and progressive finger paraesthesia. Acute compartment syndrome is clinically established after "
            "external constriction is removed. Which intervention prevents ongoing muscle and nerve ischaemia?"
        ),
        correct_answer="Urgent complete fasciotomy of every involved compartment",
        correct_rationale=(
            "Definitive treatment is immediate full-length surgical release of all affected compartments."
        ),
        distractors=(
            (
                "Observe until the radial pulse disappears",
                "Waiting for pulselessness permits irreversible necrosis; pulses are commonly present early.",
            ),
            (
                "Elevate the limb well above the heart overnight",
                "High elevation can further reduce arterial perfusion and does not decompress the closed fascial spaces.",
            ),
            (
                "Inject local corticosteroid into the compartments",
                "Injection adds volume to a closed space and does not release dangerous tissue pressure.",
            ),
        ),
        explanation=(
            "Once the syndrome is clinically convincing, treatment is surgical rather than observational. Every "
            "involved compartment is fully opened without delay and nonviable tissue assessed, because partial or "
            "late release leaves ongoing ischaemia. Pressure measurement is reserved for uncertain or unreliable "
            "examinations and must not delay a clear case."
        ),
        difficulty="0.24",
        seconds=45,
    ),
    _companion(
        position=173,
        stem=(
            "A septic patient with a body mass index of 42 requires rapid-sequence induction. He is tachypnoeic "
            "and expected to desaturate quickly during laryngoscopy. Before induction drugs are injected, which "
            "preparation most directly increases his oxygen reservoir?"
        ),
        correct_answer="Preoxygenate effectively with a well-sealed mask and high inspired oxygen",
        correct_rationale=(
            "Effective preoxygenation replaces alveolar nitrogen with oxygen and extends the interval before critical desaturation during apnoea."
        ),
        distractors=(
            (
                "Allow several minutes of room-air breathing",
                "Room air does not denitrogenate the functional residual capacity or maximize the oxygen store.",
            ),
            (
                "Administer a sedative first and begin oxygen only after respiratory effort stops",
                "Starting after apnoea forfeits the opportunity to build reserve and can precipitate rapid hypoxaemia.",
            ),
            (
                "Rely on nasal oxygen started only after laryngoscopy, without mask preoxygenation",
                "Apnoeic oxygen can be an adjunct, but starting it after induction cannot replace building a pre-induction oxygen reservoir.",
            ),
        ),
        explanation=(
            "A tight interface, high inspired oxygen and sufficient effective ventilation denitrogenate the lungs "
            "before apnoea. Positioning and apnoeic oxygenation may add benefit, but they do not replace good "
            "preoxygenation. In obesity, sepsis and lung disease the reserve is reduced, making technique and mask "
            "seal especially important."
        ),
        difficulty="0.27",
        seconds=50,
    ),
    _companion(
        position=174,
        stem=(
            "After induction for bowel obstruction, first-pass direct laryngoscopy and a second optimized video "
            "attempt both fail. Two-person mask ventilation produces good chest rise and saturation is 98%. Which "
            "next principle best prevents progression to a cannot-oxygenate emergency?"
        ),
        correct_answer="Stop repetitive attempts, call for help, and maintain oxygenation with mask or a supraglottic airway",
        correct_rationale=(
            "When ventilation remains possible, oxygenation takes priority and repeated traumatic laryngoscopy should be limited while the rescue plan advances."
        ),
        distractors=(
            (
                "Repeat identical laryngoscopy continuously while saturation is normal",
                "Repeated attempts cause swelling, bleeding and worsening conditions that can convert easy ventilation into failure.",
            ),
            (
                "Remove the mask and wait for desaturation to prove the airway is difficult",
                "Deliberately interrupting effective ventilation creates preventable hypoxaemia.",
            ),
            (
                "Proceed immediately to front-of-neck access despite reliable mask ventilation",
                "Emergency front-of-neck access is reserved for failure to oxygenate, not failed intubation with effective rescue ventilation.",
            ),
        ),
        explanation=(
            "Failed intubation is not synonymous with failed oxygenation. The team limits further attempts, summons "
            "experienced help, uses the method that currently ventilates effectively, and considers a supraglottic "
            "airway and wake-up or alternate plan. Preserving oxygenation and avoiding attempt-related airway trauma "
            "are the immediate priorities."
        ),
        difficulty="0.34",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=175,
        stem=(
            "Three minutes after spinal anaesthesia for caesarean delivery, a woman reports nausea and dizziness. "
            "Blood pressure falls from 126/74 to 64/34 mmHg, pulse is 50/min, and she can still speak in full "
            "sentences. What immediate bundle is appropriate?"
        ),
        correct_answer=(
            "Call for help, give oxygen, displace the uterus leftward, administer a vasopressor, and optimize intravenous fluid"
        ),
        correct_rationale=(
            "Severe spinal-induced hypotension with bradycardia requires immediate circulatory support and relief of aortocaval compression."
        ),
        distractors=(
            (
                "Sit her upright and disconnect the intravenous line",
                "Upright positioning and loss of access can worsen venous return and delay treatment.",
            ),
            (
                "Observe until loss of consciousness before intervening",
                "Profound hypotension threatens maternal and uteroplacental perfusion and must be treated immediately.",
            ),
            (
                "Inject another full intrathecal anaesthetic dose",
                "Additional neuraxial drug would intensify sympathetic and potentially respiratory blockade.",
            ),
        ),
        explanation=(
            "Spinal sympathetic block and gravid uterine compression can sharply reduce venous return and vascular "
            "tone. Immediate care includes help, monitoring, oxygen, left uterine displacement, a prompt appropriate "
            "vasopressor and judicious intravenous fluid; significant bradycardia is treated according to severity. "
            "Continued assessment watches for progression to a high block."
        ),
        difficulty="0.38",
        seconds=60,
    ),
    _companion(
        position=176,
        stem=(
            "Shortly after a spinal top-up, a patient says her arms are tingling, can no longer grip, and then "
            "becomes unable to speak loudly. Respiratory effort is fading and blood pressure remains very low "
            "despite the first vasopressor dose. What is the priority response?"
        ),
        correct_answer="Ventilate with 100% oxygen, secure the airway as required, and continue aggressive circulatory support",
        correct_rationale=(
            "Ascending motor and respiratory impairment indicates a high neuraxial block requiring immediate airway, ventilation, and haemodynamic rescue."
        ),
        distractors=(
            (
                "Ask the patient to stand so the block moves downward",
                "Mobilizing an unstable patient is dangerous and does not reverse an established high block.",
            ),
            (
                "Give further intrathecal local anaesthetic",
                "Additional neuraxial drug would worsen the excessive block.",
            ),
            (
                "Observe without airway equipment because spinal anaesthesia cannot impair ventilation",
                "A high block can paralyze respiratory muscles and cause loss of consciousness and cardiovascular collapse.",
            ),
        ),
        explanation=(
            "Arm weakness, weak voice, declining ventilation and refractory hypotension mark cranial spread beyond "
            "an isolated low spinal sympathectomy. The team calls for full resuscitation, provides positive-pressure "
            "ventilation with 100% oxygen, intubates when required, and supports heart rate and blood pressure until "
            "the block regresses."
        ),
        difficulty="0.30",
        seconds=50,
    ),
    _companion(
        position=177,
        stem=(
            "A patient declines an urgently indicated CT pulmonary angiogram because a workplace poster lists an "
            "annual public radiation dose limit. How should the radiologist explain the protection framework for "
            "this medical exposure?"
        ),
        correct_answer="The examination should be clinically justified and dose-optimized; a fixed public dose limit is not applied to the patient",
        correct_rationale=(
            "Patient medical exposure is governed by justification and optimization because an arbitrary limit could prevent a beneficial investigation."
        ),
        distractors=(
            (
                "Medical exposure needs neither justification nor dose optimization",
                "Every examination must have a benefit-risk justification and use an optimized protocol.",
            ),
            (
                "The scanner should deliver the same dose to every patient regardless of size or indication",
                "Optimization tailors technique to the patient and diagnostic task.",
            ),
            (
                "The public limit applies, so the indicated scan must be cancelled once that number is reached",
                "Applying a fixed limit could deny clinically necessary imaging whose benefit exceeds radiation detriment.",
            ),
        ),
        explanation=(
            "Occupational and public dose limits are not simply transferred to a patient's own beneficial medical "
            "exposure. Instead, the requested scan must answer an appropriate clinical question and the protocol is "
            "optimized so exposure is commensurate with that task. Prior imaging is considered to avoid duplication, "
            "but a justified urgent scan is not rejected because of an arbitrary annual ceiling."
        ),
        difficulty="0.39",
        seconds=60,
        cognitive=CognitiveLevel.UNDERSTANDING,
    ),
    _companion(
        position=178,
        stem=(
            "For paediatric appendicitis CT, protocol A uses the lowest dose but repeated review cannot distinguish "
            "the appendix from bowel noise. Protocol B uses a slightly higher tailored exposure and consistently "
            "answers the clinical question. Which protocol choice reflects optimization?"
        ),
        correct_answer="Use protocol B because it is the lowest exposure that still achieves the required diagnostic quality",
        correct_rationale=(
            "Optimization balances radiation detriment against the image quality necessary for the clinical task, rather than minimizing dose to nondiagnostic levels."
        ),
        distractors=(
            (
                "Use protocol A even though it cannot answer the question",
                "A nondiagnostic scan can miss disease and cause repeat exposure, so numerical minimum alone is not optimized.",
            ),
            (
                "Use the scanner's maximum output for every child",
                "Image quality beyond the diagnostic requirement adds avoidable radiation burden.",
            ),
            (
                "Choose exposure without considering child size or the suspected diagnosis",
                "Patient size and clinical task are core inputs to an optimized protocol.",
            ),
        ),
        explanation=(
            "An optimized examination is fit for purpose at the least exposure reasonably compatible with that "
            "purpose. Protocol A fails the benefit side of the balance and may drive repeat scanning; protocol B "
            "is tailored and diagnostically adequate. Scan length, phases, tube settings and reconstruction should "
            "all be adjusted to the child and question."
        ),
        difficulty="0.35",
        seconds=55,
        cognitive=CognitiveLevel.REASONING,
    ),
    _companion(
        position=179,
        stem=(
            "A 57-year-old develops sudden left hemiplegia and neglect 45 minutes after being seen well. Glucose "
            "is normal and the reperfusion team is ready. Which immediate imaging study answers the first critical "
            "question of whether intracranial haemorrhage is present?"
        ),
        correct_answer="Noncontrast CT of the head",
        correct_rationale=(
            "Noncontrast head CT rapidly detects acute intracranial haemorrhage before thrombolytic or other reperfusion decisions."
        ),
        distractors=(
            (
                "Plain skull radiography",
                "A skull film cannot exclude an intracranial bleed or assess acute ischaemic change.",
            ),
            (
                "Carotid Doppler as the only initial image",
                "Doppler may assess extracranial carotids but does not answer whether the brain contains haemorrhage.",
            ),
            (
                "No imaging until the deficit has persisted for 24 hours",
                "Reperfusion benefit is time-sensitive and immediate brain imaging is essential.",
            ),
        ),
        explanation=(
            "Hyperacute focal deficit activates immediate brain imaging. Noncontrast CT is fast, widely available "
            "and sensitive for clinically important acute haemorrhage, the key contraindication that must be "
            "excluded before thrombolysis. Vascular imaging can follow immediately in the same pathway without "
            "waiting for symptoms to persist."
        ),
        difficulty="0.19",
        seconds=40,
    ),
    _companion(
        position=180,
        stem=(
            "Noncontrast CT in a patient with an NIH Stroke Scale score of 18 excludes haemorrhage. The deficit "
            "suggests a proximal right middle-cerebral-artery occlusion, and endovascular treatment is being "
            "considered. Which next study directly maps the arterial obstruction and access anatomy?"
        ),
        correct_answer="CT angiography of the head and neck",
        correct_rationale=(
            "Head-and-neck CTA rapidly identifies the intracranial large-vessel occlusion and relevant cervical arterial anatomy for thrombectomy planning."
        ),
        distractors=(
            (
                "Diffusion-weighted brain MRI without angiography",
                "Diffusion imaging shows infarcted tissue but does not directly map head-and-neck arterial occlusion without a vascular sequence.",
            ),
            (
                "Carotid duplex alone",
                "Duplex cannot comprehensively define an intracranial middle-cerebral-artery occlusion or the full access route.",
            ),
            (
                "CT perfusion without any angiographic acquisition",
                "Perfusion can estimate tissue physiology but does not replace direct vessel imaging for occlusion localization.",
            ),
        ),
        explanation=(
            "Mechanical-thrombectomy triage requires proof and localization of a treatable large-vessel occlusion. "
            "CTA from the aortic/cervical circulation through the intracranial vessels supplies that map rapidly. "
            "Perfusion or MRI may add tissue-selection information in selected windows, but they do not substitute "
            "for direct angiographic assessment."
        ),
        difficulty="0.28",
        seconds=50,
    ),
)


__all__ = ("QUESTIONS",)

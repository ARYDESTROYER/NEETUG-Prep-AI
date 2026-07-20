from __future__ import annotations

from question_bank.data.neetpg_mock_v1.catalog import MOCK_V1_QUESTIONS
from question_bank.data.neetpg_original_drills_v1.builder import original_drill

QUESTIONS = (
    original_drill(
        original=MOCK_V1_QUESTIONS[116],
        position=117,
        stem=(
            "A cyclist has a deep forearm laceration with brisk visible bleeding. The wound is "
            "fully accessible, and no foreign object is embedded. What should a bystander do first?"
        ),
        answer="Press firmly and continuously directly over the wound",
        answer_rationale=(
            "Accessible external bleeding is initially controlled by uninterrupted focused pressure."
        ),
        distractors=(
            (
                "Raise the arm and observe without touching the wound",
                "Elevation alone is unreliable and delays the local manoeuvre most likely to stop bleeding.",
            ),
            (
                "Probe the wound with forceps to identify the bleeding vessel",
                "Blind exploration can disrupt clot formation and injure adjacent nerves or vessels.",
            ),
            (
                "Apply a tourniquet immediately despite effective pressure being possible",
                "A tourniquet is escalation for life-threatening limb bleeding not controlled by simpler measures.",
            ),
        ),
        explanation=(
            "Firm continuous pressure concentrates force at the bleeding site and promotes tamponade "
            "and clot formation. It should be maintained while help and dressings are arranged; repeated "
            "lifting to inspect the wound can dislodge the developing clot."
        ),
        difficulty="0.40",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[117],
        position=118,
        stem=(
            "A factory worker has pulsatile lower-leg bleeding after machinery trauma. Firm pressure "
            "and wound packing have failed, and shock is developing. What is the best next local step?"
        ),
        answer="Apply a limb tourniquet proximal to the wound and record the time",
        answer_rationale=(
            "A correctly placed, time-documented tourniquet is indicated after failed pressure and packing."
        ),
        distractors=(
            (
                "Continue intermittent pressure checks every minute",
                "Releasing pressure repeatedly permits renewed blood loss in an already unstable patient.",
            ),
            (
                "Place the tourniquet directly across the knee joint",
                "Placement over a joint impairs compression and risks ineffective haemorrhage control.",
            ),
            (
                "Delay further action until the injured artery is identified on CT angiography",
                "Imaging must not postpone immediate control of life-threatening external haemorrhage.",
            ),
        ),
        explanation=(
            "When severe extremity haemorrhage continues despite direct pressure and packing, a commercial "
            "tourniquet should be tightened proximal to the wound, away from a joint, until bleeding stops. "
            "Its application time must be documented for the receiving surgical team."
        ),
        difficulty="0.52",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[118],
        position=119,
        stem=(
            "An anaesthetized patient is positioned for hernia repair. Before the first incision, the "
            "whole theatre team pauses to confirm identity, operation, site, antibiotics, and anticipated risks. "
            "Which checklist phase is being performed?"
        ),
        answer="The WHO checklist Time Out phase",
        answer_rationale=(
            "Time Out is the team-wide verification performed after induction and before skin incision."
        ),
        distractors=(
            (
                "The WHO checklist Sign In phase",
                "Sign In is completed before induction of anaesthesia rather than immediately before incision.",
            ),
            (
                "The WHO checklist Sign Out phase",
                "Sign Out occurs before the patient leaves the operating room and reviews completion details.",
            ),
            (
                "A post-anaesthetic recovery discharge assessment",
                "Recovery discharge assessment is separate from the pre-incision surgical safety pause.",
            ),
        ),
        explanation=(
            "The WHO Surgical Safety Checklist divides work into Sign In before anaesthesia, Time Out before "
            "incision, and Sign Out before leaving theatre. The described multidisciplinary pause occurs at "
            "the incision boundary, so it is Time Out."
        ),
        difficulty="0.38",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[119],
        position=120,
        stem=(
            "Before induction, the consent says left inguinal hernia repair, the operating list says right, "
            "and no site mark is visible. The patient is already sedated. What should the team do?"
        ),
        answer="Stop and reconcile identity, consent, procedure, and site before anaesthesia",
        answer_rationale=(
            "An unresolved laterality discrepancy is a hard stop until all authoritative records agree."
        ),
        distractors=(
            (
                "Induce anaesthesia and resolve the discrepancy while preparing the skin",
                "Progressing removes the patient's participation and crosses a safety barrier with uncertainty unresolved.",
            ),
            (
                "Follow the operating list because it was printed most recently",
                "Recency does not make one conflicting document authoritative or establish correct laterality.",
            ),
            (
                "Ask one team member to choose the more symptomatic side",
                "An informal choice cannot replace reconciliation of consent, patient identity, and intended procedure.",
            ),
        ),
        explanation=(
            "Sign In must not be completed while patient, procedure, consent, list, or site-mark data conflict. "
            "The team should pause, regain reliable source information and patient participation if possible, "
            "correct the documentation, and only then proceed."
        ),
        difficulty="0.49",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[120],
        position=121,
        stem=(
            "A patient is about to undergo elective colorectal resection for which intravenous prophylaxis "
            "is indicated. Incision is expected 20 minutes after induction. When should the first dose be given?"
        ),
        answer="During induction so effective tissue levels are present at incision",
        answer_rationale=(
            "Pre-incision administration aligns peak antimicrobial exposure with bacterial inoculation."
        ),
        distractors=(
            (
                "The evening before surgery as the only dose",
                "A remote dose may not provide adequate tissue concentrations when the incision is made.",
            ),
            (
                "Only after the wound has been closed",
                "Post-closure administration misses the period when operative contamination occurs.",
            ),
            (
                "Only if fever develops in the recovery unit",
                "Prophylaxis prevents surgical-site infection and is not contingent on postoperative fever.",
            ),
        ),
        explanation=(
            "For operations requiring antimicrobial prophylaxis, intravenous dosing at induction usually places "
            "active drug in serum and tissues before incision. Choice and exact timing depend on the procedure "
            "and agent, but administration after contamination has occurred is too late for prophylaxis."
        ),
        difficulty="0.44",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[121],
        position=122,
        stem=(
            "A bowel operation has lasted five hours. The prophylactic antibiotic's recommended redosing "
            "interval has elapsed and blood loss has been substantial. What is the appropriate action now?"
        ),
        answer="Repeat the prophylactic antibiotic dose intraoperatively",
        answer_rationale=(
            "Elapsed dosing interval and major blood loss can reduce protective tissue concentrations."
        ),
        distractors=(
            (
                "Wait until a wound culture becomes positive",
                "Redosing maintains prophylaxis during surgery and is not treatment triggered by culture results.",
            ),
            (
                "Start a seven-day postoperative antibiotic course instead",
                "Prolonged postoperative exposure does not replace timely intraoperative prophylactic concentrations.",
            ),
            (
                "Do nothing because one induction dose is always sufficient",
                "Long duration and major blood loss are recognized reasons that a single dose may be inadequate.",
            ),
        ),
        explanation=(
            "Intraoperative redosing is used when an operation outlasts the drug-specific dosing interval or when "
            "major blood loss is likely to remove circulating antimicrobial. This preserves effective exposure "
            "throughout the contamination period without defaulting to unnecessary prolonged postoperative therapy."
        ),
        difficulty="0.57",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[122],
        position=123,
        stem=(
            "A fit adult has three episodes of postprandial right-upper-quadrant pain, each lasting under two hours. "
            "Ultrasound shows gallbladder stones without duct dilatation or inflammation. What definitive management is appropriate?"
        ),
        answer="Offer elective laparoscopic cholecystectomy",
        answer_rationale=(
            "Recurrent uncomplicated biliary colic from gallbladder stones merits elective definitive removal."
        ),
        distractors=(
            (
                "Observe indefinitely because all gallstones are asymptomatic",
                "Repeated characteristic pain makes these stones symptomatic rather than incidental findings.",
            ),
            (
                "Perform emergency common-bile-duct exploration",
                "There is no evidence of ductal obstruction, cholangitis, or a duct stone requiring exploration.",
            ),
            (
                "Prescribe antibiotics after every fatty meal",
                "Uncomplicated biliary colic is mechanical and has no established infection for antibiotics to treat.",
            ),
        ),
        explanation=(
            "Recurrent typical biliary pain with gallbladder calculi is symptomatic gallstone disease. In a fit "
            "patient without acute inflammation or ductal disease, elective laparoscopic cholecystectomy prevents "
            "further attacks and complications while avoiding an unjustified emergency duct procedure."
        ),
        difficulty="0.48",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[123],
        position=124,
        stem=(
            "A woman admitted yesterday with acute calculous cholecystitis is now haemodynamically stable after "
            "analgesia, fluids, and indicated antibiotics. She is fit for surgery. What timing is preferred for cholecystectomy?"
        ),
        answer="Laparoscopic cholecystectomy during the early admission, within one week of diagnosis",
        answer_rationale=(
            "A stabilized fit patient benefits from early definitive surgery rather than delayed recurrence risk."
        ),
        distractors=(
            (
                "Delay surgery routinely for at least three months",
                "Routine interval delay exposes the patient to recurrent attacks and readmission without a stated reason.",
            ),
            (
                "Avoid surgery permanently after symptoms improve",
                "Clinical improvement does not remove the gallbladder stones or future complication risk.",
            ),
            (
                "Operate only if jaundice develops",
                "Acute cholecystitis itself is an indication for early definitive management in a fit patient.",
            ),
        ),
        explanation=(
            "Once acute calculous cholecystitis is stabilized and the patient can tolerate surgery, early laparoscopic "
            "cholecystectomy during the index episode, generally within a week of diagnosis, shortens the unresolved "
            "disease interval and avoids recurrent inflammation while waiting."
        ),
        difficulty="0.55",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[124],
        position=125,
        stem=(
            "CT in a patient with severe acute pancreatitis shows necrosis but no gas. Cultures are negative, and "
            "there is no pneumonia, cholangitis, or other infection. Which antimicrobial plan is best?"
        ),
        answer="Withhold antibiotics while monitoring for evidence of infection",
        answer_rationale=(
            "Sterile pancreatic necrosis does not benefit from routine prophylactic antimicrobial treatment."
        ),
        distractors=(
            (
                "Give broad-spectrum antibiotics solely because necrosis is present",
                "Necrosis can remain sterile, and prophylaxis does not establish benefit in that setting.",
            ),
            (
                "Begin antifungal therapy to prevent future candidiasis",
                "Preventive antifungal exposure lacks an infection target and adds toxicity and selection pressure.",
            ),
            (
                "Treat elevated inflammatory markers as proof of bacterial sepsis",
                "Pancreatitis itself causes systemic inflammation, so biomarkers alone do not prove infection.",
            ),
        ),
        explanation=(
            "Acute pancreatitis commonly produces fever, leukocytosis, and systemic inflammation without infection. "
            "Antibiotics are reserved for infected necrosis or another demonstrated infection; using them routinely "
            "for sterile necrosis exposes the patient to adverse effects and resistant organisms without clear benefit."
        ),
        difficulty="0.62",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[125],
        position=126,
        stem=(
            "A patient with predicted severe pancreatitis cannot meet requirements orally 48 hours after admission. "
            "The bowel is functioning and there is no obstruction. What nutritional strategy is preferred?"
        ),
        answer="Start enteral tube feeding within the first 72 hours",
        answer_rationale=(
            "A functioning gastrointestinal tract should be used early when oral intake is inadequate."
        ),
        distractors=(
            (
                "Keep the patient fasting until pancreatic enzymes normalize",
                "Prolonged fasting worsens nutritional deficit and is not required for enzyme normalization.",
            ),
            (
                "Use total parenteral nutrition as the automatic first choice",
                "Parenteral nutrition is less appropriate when enteral delivery is feasible through a functioning gut.",
            ),
            (
                "Delay all nutrition for seven days to rest the pancreas",
                "The concept of complete pancreatic rest does not outweigh the benefits of early enteral support.",
            ),
        ),
        explanation=(
            "Early enteral nutrition supports gut integrity and is preferred to routine parenteral nutrition in severe "
            "pancreatitis when oral intake is insufficient. Nasogastric or post-pyloric delivery can be selected by "
            "tolerance and local protocol, ideally beginning within 72 hours."
        ),
        difficulty="0.54",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[126],
        position=127,
        stem=(
            "A stable postoperative adult has haemoglobin 68 g/L. There is no active bleeding, acute coronary "
            "syndrome, chronic transfusion programme, or hypoxic symptom attributable to anaemia. Which plan best fits a restrictive strategy?"
        ),
        answer="Consider red-cell transfusion at the approximately 70 g/L threshold",
        answer_rationale=(
            "About 70 g/L is the restrictive threshold for stable adults without specified exceptions."
        ),
        distractors=(
            (
                "Transfuse whenever haemoglobin falls below 120 g/L",
                "This liberal threshold would expose many stable patients to transfusion without expected benefit.",
            ),
            (
                "Never transfuse unless haemoglobin is below 30 g/L",
                "Such an extreme threshold delays treatment well beyond accepted restrictive practice.",
            ),
            (
                "Use the platelet count rather than haemoglobin to make this decision",
                "Platelet count addresses haemostatic cell deficiency, not red-cell oxygen-carrying capacity.",
            ),
        ),
        explanation=(
            "For a stable adult without major haemorrhage, acute coronary syndrome, or a chronic transfusion need, "
            "a restrictive red-cell threshold near 70 g/L is commonly used. The result is interpreted with symptoms "
            "and clinical context rather than applying a more liberal threshold automatically."
        ),
        difficulty="0.59",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[127],
        position=128,
        stem=(
            "A non-bleeding ward patient with symptomatic anaemia is stable and a transfusion decision has been made. "
            "There is no protocol requiring exchange or massive transfusion. What prescription minimizes unnecessary exposure?"
        ),
        answer="Give one red-cell unit, then reassess symptoms and haemoglobin",
        answer_rationale=(
            "Single-unit transfusion followed by reassessment limits avoidable additional units."
        ),
        distractors=(
            (
                "Prescribe four units before checking the response",
                "A fixed multi-unit order may overshoot the clinical need in a stable non-bleeding adult.",
            ),
            (
                "Infuse one platelet unit as the treatment for anaemia",
                "Platelets do not correct deficient red-cell mass or improve haemoglobin concentration.",
            ),
            (
                "Repeat red-cell units until haemoglobin exceeds 150 g/L",
                "Targeting an unnecessarily high concentration increases transfusion-associated risk.",
            ),
        ),
        explanation=(
            "In a stable adult who is not actively bleeding, one red-cell unit should be administered and its clinical "
            "and laboratory effect reviewed before another is ordered. This patient-blood-management approach treats "
            "the indication while reducing volume overload and other dose-related transfusion hazards."
        ),
        difficulty="0.46",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[128],
        position=129,
        stem=(
            "Thirty minutes after thyroidectomy, a patient develops a rapidly enlarging tense neck swelling, stridor, "
            "and increasing respiratory distress. While airway help is summoned, what immediate wound action is required?"
        ),
        answer="Open the thyroid wound immediately and evacuate the compressing haematoma",
        answer_rationale=(
            "Urgent release of the wound relieves life-threatening airway compression without waiting for theatre."
        ),
        distractors=(
            (
                "Send the patient for CT before disturbing the dressing",
                "Imaging delays decompression while an expanding haematoma can cause complete airway obstruction.",
            ),
            (
                "Apply a tighter circumferential neck dressing",
                "Additional external compression can worsen airway compromise rather than evacuate the collection.",
            ),
            (
                "Observe for one hour because oxygen saturation is still measurable",
                "Desaturation is a late sign and observation risks losing a rapidly narrowing airway.",
            ),
        ),
        explanation=(
            "A compressive thyroid-bed haematoma is a time-critical postoperative emergency. The wound must be opened "
            "at once and clot released while anaesthetic and surgical rescue proceeds; transfer or imaging should not "
            "delay decompression when airway compromise is already evolving."
        ),
        difficulty="0.71",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[129],
        position=130,
        stem=(
            "Two hours after thyroid surgery, a patient reports neck pressure and difficulty swallowing. The voice is "
            "newly hoarse, the patient is restless, and the neck looks fuller, but oxygen saturation remains 98%. What is the safest interpretation?"
        ),
        answer="Assume an evolving compressive neck haematoma and assess urgently",
        answer_rationale=(
            "Pressure, swelling, voice change, and agitation may precede late oxygen desaturation."
        ),
        distractors=(
            (
                "Exclude haematoma because oxygen saturation is normal",
                "Normal saturation does not exclude early mechanical airway compression after thyroid surgery.",
            ),
            (
                "Attribute all findings to expected intubation discomfort",
                "The combined progressive neck and voice findings exceed routine isolated throat irritation.",
            ),
            (
                "Wait for visible bleeding through the dressing before escalating",
                "A deep collection may compress the airway without producing external wound bleeding.",
            ),
        ),
        explanation=(
            "Post-thyroidectomy haematoma can first present with neck tightness, dysphagia, swelling, altered voice, "
            "anxiety, or restlessness. Oxygen desaturation and severe stridor may occur late, so the early cluster must "
            "trigger immediate bedside assessment and readiness for decompression."
        ),
        difficulty="0.68",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[130],
        position=131,
        stem=(
            "A 47-year-old woman presents with a new dominant breast lump. Which combination constitutes a complete "
            "triple assessment rather than relying on one reassuring finding?"
        ),
        answer="Clinical examination, appropriate imaging, and representative needle pathology",
        answer_rationale=(
            "Triple assessment integrates clinical, radiologic, and tissue-sampling information."
        ),
        distractors=(
            (
                "Inspection, palpation, and transillumination only",
                "These are clinical manoeuvres and omit both imaging and representative pathology.",
            ),
            (
                "Mammography, chest radiography, and bone scan",
                "This imaging group lacks clinical assessment and tissue diagnosis of the primary lump.",
            ),
            (
                "Serum tumour markers, ultrasound, and empirical antibiotics",
                "Tumour markers and treatment response do not replace representative tissue sampling.",
            ),
        ),
        explanation=(
            "Breast-lump triple assessment requires three independent domains: history and clinical examination, "
            "age-appropriate imaging, and cytologic or histologic sampling that represents the lesion. Concordance "
            "across the three provides far stronger diagnostic confidence than any single component."
        ),
        difficulty="0.43",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[131],
        position=132,
        stem=(
            "A hard irregular breast mass and spiculated imaging are suspicious, but a scant fine-needle sample is "
            "reported as benign adipose tissue. What is the most appropriate next step?"
        ),
        answer="Discuss urgently in the breast team and obtain repeat representative tissue",
        answer_rationale=(
            "Discordant benign sampling is nonrepresentative until the suspicious lesion is adequately sampled."
        ),
        distractors=(
            (
                "Discharge the patient because any benign cytology overrides imaging",
                "A scant benign result cannot negate two suspicious components when sampling may have missed the lesion.",
            ),
            (
                "Repeat clinical examination in five years",
                "Long delay is unsafe when current clinical and imaging findings are concerning for malignancy.",
            ),
            (
                "Start endocrine therapy without establishing a diagnosis",
                "Treatment selection requires representative pathology and receptor information rather than assumption.",
            ),
        ),
        explanation=(
            "Triple assessment must be concordant. Suspicious examination and imaging with a scant benign sample "
            "suggest sampling error, so the case needs multidisciplinary correlation and repeat core or other "
            "representative biopsy rather than false reassurance from a nonrepresentative specimen."
        ),
        difficulty="0.66",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[132],
        position=133,
        stem=(
            "An older adult has progressive distension, constipation, vomiting, and a suspected obstructing left-colon "
            "malignancy. There are no signs of immediate perforation. Which investigation best defines level, cause, and complications?"
        ),
        answer="Contrast-enhanced CT of the abdomen and pelvis",
        answer_rationale=(
            "Cross-sectional contrast imaging maps the obstruction, tumour, spread, and threatened bowel."
        ),
        distractors=(
            (
                "Barium enema before resuscitation",
                "Contrast enema is not the preferred comprehensive first study and may be hazardous if perforation exists.",
            ),
            (
                "Faecal occult blood testing as the sole test",
                "A screening stool test cannot localize or stage an acute mechanical obstruction.",
            ),
            (
                "Plain chest radiography alone",
                "A chest film cannot define the abdominal transition point, obstructing lesion, or local complications.",
            ),
        ),
        explanation=(
            "After initial stabilization, contrast-enhanced abdominal and pelvic CT is the key study for suspected "
            "malignant large-bowel obstruction. It identifies the transition point and cause, assesses ischaemia or "
            "perforation, and provides information on local and distant disease that guides intervention."
        ),
        difficulty="0.58",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[133],
        position=134,
        stem=(
            "A patient with an obstructing sigmoid tumour develops free intraperitoneal air, diffuse rigidity, fever, "
            "and hypotension. What management priority should follow immediate resuscitation?"
        ),
        answer="Broad-spectrum antibiotics and emergency operative source control",
        answer_rationale=(
            "Perforation with generalized peritonitis requires urgent control of contamination and sepsis."
        ),
        distractors=(
            (
                "Schedule an outpatient colonoscopy in six weeks",
                "Elective endoscopy is unsafe and delays treatment of perforation, peritonitis, and shock.",
            ),
            (
                "Give laxatives to clear the obstructed segment",
                "Catharsis can worsen leakage and cannot control a perforated malignant obstruction.",
            ),
            (
                "Use analgesia alone until the tumour stage is known",
                "Complete staging must not delay sepsis treatment and surgical source control in an unstable emergency.",
            ),
        ),
        explanation=(
            "Perforated malignant obstruction with generalized peritonitis is an immediate surgical and sepsis "
            "emergency. Resuscitation, broad-spectrum antimicrobial coverage, and prompt operative control of the "
            "perforation and contamination take precedence over complete elective staging."
        ),
        difficulty="0.73",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[134],
        position=135,
        stem=(
            "A patient treated for acute diverticulitis remains febrile with focal left-lower-quadrant tenderness and "
            "a rising leukocyte count after 48 hours. Which test should be prioritized to look for a drainable complication?"
        ),
        answer="Contrast-enhanced CT of the abdomen and pelvis",
        answer_rationale=(
            "CT best demonstrates a pericolic collection and its size, location, and access route."
        ),
        distractors=(
            (
                "Immediate colonoscopy through the inflamed segment",
                "Acute instrumentation risks perforation and is not the preferred method to diagnose an abscess.",
            ),
            (
                "Abdominal ultrasound as the definitive mapping study",
                "Ultrasound may detect fluid but cannot reliably map deep pelvic collections or a safe drainage route.",
            ),
            (
                "Plain abdominal radiography alone",
                "A radiograph may show obstruction or free air but cannot define and map a drainable abscess.",
            ),
        ),
        explanation=(
            "Persistent systemic and focal findings during diverticulitis raise concern for an abscess or another "
            "complication. Contrast-enhanced CT identifies and measures collections, evaluates surrounding bowel and "
            "peritoneum, and helps determine whether percutaneous drainage is technically safe."
        ),
        difficulty="0.55",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[135],
        position=136,
        stem=(
            "CT shows a 5-cm pelvic abscess complicating diverticulitis. The patient is stable, has no generalized "
            "peritonitis, and interventional radiology confirms a safe access route. What is the best treatment plan?"
        ),
        answer="Intravenous antibiotics plus image-guided percutaneous drainage",
        answer_rationale=(
            "A sizeable accessible abscess in a stable patient is suited to antimicrobial therapy and drainage."
        ),
        distractors=(
            (
                "Oral fibre alone without infection treatment",
                "Dietary fibre neither drains an established collection nor treats its associated infection.",
            ),
            (
                "Routine immediate total colectomy for every localized abscess",
                "Stable localized disease with safe percutaneous access can often be controlled less invasively first.",
            ),
            (
                "Repeated diagnostic colonoscopy until pus drains internally",
                "Colonoscopy is not a drainage technique and acute instrumentation may worsen perforation risk.",
            ),
        ),
        explanation=(
            "A stable patient with a sizeable, safely accessible diverticular abscess should receive intravenous "
            "antibiotics and image-guided percutaneous drainage. Generalized peritonitis, clinical deterioration, or "
            "failure of nonoperative source control would instead prompt urgent surgical management."
        ),
        difficulty="0.63",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[136],
        position=137,
        stem=(
            "A 58-year-old with a strong family history of glaucoma has a suspicious optic disc and borderline "
            "intraocular pressure at screening. Which assessment set is needed to evaluate chronic glaucoma properly?"
        ),
        answer="Applanation pressure, pachymetry, gonioscopy, optic-nerve assessment, and visual fields",
        answer_rationale=(
            "Glaucoma case finding integrates pressure, corneal thickness, angle, structure, and function."
        ),
        distractors=(
            (
                "Visual acuity and colour vision alone",
                "Central acuity and colour testing can remain normal despite important glaucomatous damage.",
            ),
            (
                "One air-puff pressure measurement without disc examination",
                "An isolated noncontact pressure value cannot characterize angle, nerve damage, or field loss.",
            ),
            (
                "Optic-disc photography alone without pressure, angle, thickness, or field testing",
                "A disc image is useful structurally but cannot by itself characterize the full glaucoma risk profile.",
            ),
        ),
        explanation=(
            "Chronic glaucoma assessment is multidimensional: reliable applanation pressure is interpreted with central "
            "corneal thickness, gonioscopy determines angle anatomy, and optic-nerve imaging or examination is paired "
            "with standard automated fields to detect structural and functional injury."
        ),
        difficulty="0.61",
        seconds=95,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[137],
        position=138,
        stem=(
            "An asymptomatic patient records 25 mmHg on a single pharmacy air-puff test. The optic nerve has not been "
            "examined. What should happen before anyone labels the patient as having glaucoma?"
        ),
        answer="Repeat pressure by applanation and complete a glaucoma case-finding assessment",
        answer_rationale=(
            "A single noncontact value requires confirmation and correlation with angle, nerve, and field findings."
        ),
        distractors=(
            (
                "Diagnose glaucoma permanently from this one number",
                "Glaucoma is not established by an unconfirmed isolated pressure measurement without damage assessment.",
            ),
            (
                "Ignore the result because glaucoma always causes early pain",
                "Chronic glaucoma is often asymptomatic, so a raised screening result deserves proper evaluation.",
            ),
            (
                "Start topical anaesthetic drops as long-term pressure treatment",
                "Topical anaesthetics neither lower pressure appropriately nor constitute chronic glaucoma therapy.",
            ),
        ),
        explanation=(
            "Noncontact tonometry is useful for screening but varies with technique and corneal properties. Confirmation "
            "uses repeat applanation measurements and a complete assessment of corneal thickness, angle, optic nerve, "
            "and visual fields before diagnosis or treatment is determined."
        ),
        difficulty="0.52",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[138],
        position=139,
        stem=(
            "Fundus examination in a person with diabetes shows new vessels on the disc and elsewhere, without a "
            "tractional retinal detachment. Which treatment targets the sight-threatening proliferative stage?"
        ),
        answer="Prompt panretinal photocoagulation",
        answer_rationale=(
            "Retinal neovascularization defines proliferative disease for which scatter laser reduces severe visual loss."
        ),
        distractors=(
            (
                "Defer active retinal treatment until vitreous haemorrhage occurs",
                "Waiting for haemorrhage allows active neovascularization to cause preventable visual loss.",
            ),
            (
                "Use focal macular laser to the fovea as the sole treatment",
                "Focal macular laser does not treat the widespread ischaemic drive causing proliferative disease.",
            ),
            (
                "Give one anti-VEGF injection without a continuing retinal-treatment plan",
                "A one-off injection without reliable follow-up is not a substitute for definitive scatter laser here.",
            ),
        ),
        explanation=(
            "Neovascularization at the disc or elsewhere marks proliferative diabetic retinopathy. Panretinal "
            "photocoagulation treats ischaemic peripheral retina and lowers the drive for fragile new vessels, reducing "
            "the risk of vitreous haemorrhage and severe visual loss."
        ),
        difficulty="0.60",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[139],
        position=140,
        stem=(
            "Optical coherence tomography in a patient with diabetes and reduced reading vision shows oedema involving "
            "the centre of the macula with a central thickness of 520 micrometres. Which initial ocular therapy is most "
            "appropriate?"
        ),
        answer="Intravitreal anti-VEGF treatment",
        answer_rationale=(
            "Anti-VEGF therapy is first-line for vision-impairing centre-involving diabetic macular oedema."
        ),
        distractors=(
            (
                "Panretinal laser applied to a normal peripheral retina",
                "Scatter laser is directed at proliferative retinopathy and is not the primary treatment described here.",
            ),
            (
                "Use macular laser alone despite the marked central thickening",
                "For centre-involving oedema this thick, anti-VEGF is preferred over laser as initial therapy.",
            ),
            (
                "Observe for twelve months with systemic risk-factor control alone",
                "Risk-factor control is essential but does not replace indicated treatment for vision-impairing oedema.",
            ),
        ),
        explanation=(
            "Vision-impairing centre-involving diabetic macular oedema results from retinal vascular leakage involving "
            "the foveal region. Intravitreal VEGF inhibition can reduce leakage and improve or stabilize vision; systemic "
            "risk-factor control remains important but does not replace indicated ocular therapy."
        ),
        difficulty="0.58",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[140],
        position=141,
        stem=(
            "A woman from a trachoma-endemic district has upper-lid scarring that turns lashes inward so they scrape "
            "the cornea. Which component of the SAFE strategy directly prevents further mechanical corneal injury?"
        ),
        answer="Surgery for trachomatous trichiasis",
        answer_rationale=(
            "Lid surgery corrects in-turned lashes that are physically abrading the cornea."
        ),
        distractors=(
            (
                "Facial cleanliness alone after trichiasis is established",
                "Cleanliness reduces transmission but does not correct the scarred lid position causing abrasion.",
            ),
            (
                "Environmental improvement as the only intervention",
                "Environmental measures address community transmission rather than existing lash-cornea contact.",
            ),
            (
                "Antibiotics alone to reverse permanent lid scarring",
                "Antibiotics treat active infection but do not mechanically reposition a cicatrized eyelid.",
            ),
        ),
        explanation=(
            "SAFE denotes Surgery, Antibiotics, Facial cleanliness, and Environmental improvement. Once trachomatous "
            "scarring produces trichiasis, surgery is the component that rotates the lashes away from the globe and "
            "prevents continued corneal trauma and blindness."
        ),
        difficulty="0.48",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[141],
        position=142,
        stem=(
            "Several children in an endemic community have active follicular trachoma. In addition to facial cleanliness "
            "and environmental work, which SAFE component addresses ocular Chlamydia transmission?"
        ),
        answer="Antibiotic treatment according to the trachoma programme",
        answer_rationale=(
            "The antibiotic component reduces active ocular Chlamydia infection within affected populations."
        ),
        distractors=(
            (
                "Trichiasis surgery for every child with follicles",
                "Surgery is reserved for the scarring complication with lash inversion, not uncomplicated active follicles.",
            ),
            (
                "Long-term topical corticosteroid monotherapy",
                "Steroids neither eradicate Chlamydia nor constitute the programme's transmission-control component.",
            ),
            (
                "Occlusive patching of both eyes",
                "Patching does not treat infection and can impair function without reducing community transmission.",
            ),
        ),
        explanation=(
            "Active trachoma reflects ocular Chlamydia infection. The A in SAFE is antibiotic treatment, often delivered "
            "through programme-based individual or community strategies, while facial cleanliness and environmental "
            "improvement reduce reinfection and surgery treats established trichiasis."
        ),
        difficulty="0.44",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[142],
        position=143,
        stem=(
            "A 45-year-old awakens with marked hearing loss in one ear that developed overnight. Otoscopy is normal and "
            "there is no wax or middle-ear effusion. What is the appropriate urgency?"
        ),
        answer="Arrange specialist assessment within 24 hours",
        answer_rationale=(
            "Rapid unexplained unilateral loss without a conductive cause is an otologic emergency."
        ),
        distractors=(
            (
                "Reassure and review routinely after three months",
                "Delay can miss the limited treatment window for sudden sensorineural hearing loss.",
            ),
            (
                "Irrigate the normal ear canal repeatedly",
                "There is no obstructing wax, and irrigation does not treat inner-ear hearing loss.",
            ),
            (
                "Wait until both ears are affected before referral",
                "Unilateral sudden loss is sufficient to require urgent assessment and should not be allowed to progress.",
            ),
        ),
        explanation=(
            "Sudden hearing loss developing over hours to a few days, with no external- or middle-ear explanation, may "
            "represent sudden sensorineural loss. It warrants immediate specialist evaluation, generally within 24 hours, "
            "because diagnostic and treatment opportunities are time sensitive."
        ),
        difficulty="0.55",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[143],
        position=144,
        stem=(
            "A patient presents 12 days after hearing in the left ear fell abruptly over one morning. Examination finds "
            "no external- or middle-ear cause. Does the delay make routine referral acceptable?"
        ),
        answer="No; arrange immediate referral because onset was sudden and within the last 30 days",
        answer_rationale=(
            "Presentation remains inside the urgent 30-day window despite not occurring on the same day."
        ),
        distractors=(
            (
                "Yes; all presentations after 48 hours can wait six months",
                "A short presentation delay does not remove the need for urgent specialist assessment.",
            ),
            (
                "Yes; refer only if ear pain becomes severe",
                "Sudden sensorineural loss may be painless, so pain is not the trigger for urgency.",
            ),
            (
                "No; perform repeated ear syringing before any referral",
                "Normal external and middle ears provide no conductive target for irrigation and should not delay referral.",
            ),
        ),
        explanation=(
            "A loss that developed over three days or less and occurred within the preceding 30 days retains immediate "
            "referral priority when no conductive explanation is found. Delayed presentation can reduce treatment "
            "opportunities, making further postponement particularly inappropriate."
        ),
        difficulty="0.64",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[144],
        position=145,
        stem=(
            "During a Weber test, gently occluding the left external auditory canal makes the tone seem louder in "
            "that ear. Which mechanism best explains this occlusion effect?"
        ),
        answer="Reduced ambient masking makes bone-conducted sound more prominent in the occluded ear",
        answer_rationale=(
            "Canal occlusion reduces competing external sound and alters inner-canal sound energy, increasing the "
            "perceived bone-conducted tone."
        ),
        distractors=(
            (
                "Occlusion selectively paralyses the left cochlear hair cells",
                "Temporarily blocking the canal does not injure or switch off cochlear sensory cells.",
            ),
            (
                "The tuning fork begins transmitting sound through the Eustachian tube",
                "Weber sound reaches the cochlea predominantly through skull vibration, not a new Eustachian-tube "
                "route.",
            ),
            (
                "The right auditory nerve is transiently inhibited by pressure",
                "External-canal occlusion does not generate contralateral auditory-nerve inhibition.",
            ),
        ),
        explanation=(
            "Occluding an external auditory canal produces a conductive occlusion effect: bone-conducted energy is "
            "perceived more strongly because less of it escapes and ambient air-conducted masking is reduced. This "
            "demonstrates why Weber tends to lateralize toward an ear with a conductive block; it does not imply acute "
            "cochlear or neural dysfunction."
        ),
        difficulty="0.53",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[145],
        position=146,
        stem=(
            "Rinne testing is positive at both ears, but Weber lateralizes clearly to the left. The patient reports poorer "
            "hearing on the right and otoscopy is normal. Which deficit is most consistent?"
        ),
        answer="Right-sided sensorineural hearing loss",
        answer_rationale=(
            "Weber lateralizes away from a sensorineural lesion while Rinne often remains positive bilaterally."
        ),
        distractors=(
            (
                "Right-sided conductive hearing loss",
                "A substantial right conductive deficit should lateralize Weber right and often make right Rinne negative.",
            ),
            (
                "Left-sided sensorineural hearing loss",
                "A left sensorineural lesion would generally lateralize Weber toward the better right ear.",
            ),
            (
                "Bilateral complete conductive deafness",
                "Bilateral positive Rinne is not compatible with complete bilateral conductive loss.",
            ),
        ),
        explanation=(
            "Sensorineural loss reduces perception of the Weber tone in the affected cochlea or nerve, so sound is heard "
            "more strongly in the better ear. Preserved air-over-bone conduction in both ears with left Weber "
            "lateralization therefore fits right sensorineural hearing loss."
        ),
        difficulty="0.60",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[146],
        position=147,
        stem=(
            "A stable teenager develops spontaneous anterior nasal bleeding. There is no major trauma or airway threat. "
            "Which instruction gives the best immediate first aid?"
        ),
        answer="Sit leaning forward and pinch the soft nasal alae continuously for 10 to 15 minutes",
        answer_rationale=(
            "Forward posture limits swallowing while uninterrupted soft-nose pressure compresses the usual bleeding site."
        ),
        distractors=(
            (
                "Lie flat with the head extended backward",
                "Backward positioning promotes blood swallowing and obscures ongoing posterior flow.",
            ),
            (
                "Pinch the bony nasal bridge for ten seconds",
                "The bony bridge does not compress the anterior septal vessels, and ten seconds is inadequate.",
            ),
            (
                "Release pressure every minute to check for clot formation",
                "Repeated release disrupts tamponade and prevents a stable clot from forming.",
            ),
        ),
        explanation=(
            "For uncomplicated anterior epistaxis, the patient should sit forward, breathe through the mouth, and compress "
            "the soft part of the nose against the septum continuously for 10 to 15 minutes. Pressure should not be "
            "interrupted for repeated inspection during that interval."
        ),
        difficulty="0.39",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[147],
        position=148,
        stem=(
            "A patient says epistaxis first aid failed. He tilted his head backward, squeezed between the eyes, and let go "
            "every 30 seconds. What correction is most important before declaring compression ineffective?"
        ),
        answer="Lean forward and maintain uninterrupted pressure on the soft nose for 10 to 15 minutes",
        answer_rationale=(
            "The original posture, pressure location, and repeated release all prevented effective anterior tamponade."
        ),
        distractors=(
            (
                "Continue pinching the bony bridge but press harder",
                "More force at the wrong anatomical location still fails to compress anterior septal vessels.",
            ),
            (
                "Lie supine and swallow any blood reaching the throat",
                "Swallowed blood causes nausea and conceals continued bleeding rather than controlling it.",
            ),
            (
                "Test the nostril every few seconds by blowing forcefully",
                "Forceful blowing and repeated checks disrupt clot formation and can restart bleeding.",
            ),
        ),
        explanation=(
            "Apparent failure often reflects poor technique. The soft alae, not the bony bridge, must be compressed "
            "continuously against the septum while the patient leans forward. A full 10-to-15-minute interval without "
            "release should be completed before escalating uncomplicated anterior bleeding."
        ),
        difficulty="0.50",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[148],
        position=149,
        stem=(
            "At 34 weeks, a pregnant patient has severe hypertension, proteinuria, persistent headache, visual symptoms, "
            "and brisk reflexes but has not seized. Which drug is indicated specifically to prevent eclampsia?"
        ),
        answer="Magnesium sulfate",
        answer_rationale=(
            "Severe neurologic and hypertensive features justify magnesium prophylaxis against eclamptic seizure."
        ),
        distractors=(
            (
                "Intravenous labetalol alone",
                "Labetalol treats severe hypertension but does not provide anticonvulsant prophylaxis.",
            ),
            (
                "Antenatal corticosteroids alone",
                "Corticosteroids support fetal maturation but do not prevent an eclamptic convulsion.",
            ),
            (
                "Diazepam prophylaxis instead of magnesium sulfate",
                "Routine diazepam is not the preferred prophylaxis when magnesium sulfate can be used.",
            ),
        ),
        explanation=(
            "Severe pre-eclampsia with headache, visual disturbance, or other high-risk features can progress to eclampsia. "
            "Magnesium sulfate is used for seizure prophylaxis alongside blood-pressure management, maternal monitoring, "
            "and an obstetric plan; it is not being selected primarily as an antihypertensive."
        ),
        difficulty="0.52",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[149],
        position=150,
        stem=(
            "A pregnant patient with hypertension and proteinuria has a generalized tonic-clonic seizure. Airway support "
            "and protection from injury are underway. Which anticonvulsant regimen is first line?"
        ),
        answer="A magnesium sulfate loading dose followed by maintenance therapy",
        answer_rationale=(
            "Magnesium sulfate is the preferred treatment to terminate and prevent recurrent eclamptic seizures."
        ),
        distractors=(
            (
                "Intravenous diazepam as the routine first-line loading and maintenance regimen",
                "Benzodiazepines are reserved for selected refractory situations rather than replacing magnesium first line.",
            ),
            (
                "Intravenous phenytoin as the routine first-line regimen",
                "Phenytoin is less effective than magnesium for preventing recurrent eclamptic convulsions.",
            ),
            (
                "Proceed to delivery without giving an anticonvulsant",
                "Delivery is definitive obstetric management but does not replace immediate seizure control with magnesium.",
            ),
        ),
        explanation=(
            "Eclampsia is treated with magnesium sulfate using an accepted loading and maintenance protocol while airway, "
            "ventilation, circulation, hypertension, and delivery planning are addressed. Magnesium is superior to routine "
            "alternative anticonvulsants for preventing recurrent eclamptic convulsions."
        ),
        difficulty="0.56",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[150],
        position=151,
        stem=(
            "Immediately after vaginal birth, brisk bleeding occurs and the uterus is enlarged and boggy. Placental tissue "
            "appears complete. Which response best reflects first-line management of suspected atony?"
        ),
        answer=(
            "Call for help while resuscitation, uterine massage, uterotonics, immediate IV tranexamic acid, and cause "
            "assessment proceed together"
        ),
        answer_rationale=(
            "Postpartum haemorrhage requires a concurrent first-response bundle including early intravenous tranexamic acid."
        ),
        distractors=(
            (
                "Observe blood loss for thirty minutes before intervening",
                "Atonic haemorrhage can become rapidly fatal, so treatment and resuscitation must begin immediately.",
            ),
            (
                "Perform uterine massage alone and postpone intravenous access",
                "Massage is useful but must not replace circulatory resuscitation, uterotonics, and cause evaluation.",
            ),
            (
                "Transfer for imaging before giving a uterotonic",
                "Diagnostic transfer delays bedside haemorrhage control in a clinically evident atonic emergency.",
            ),
        ),
        explanation=(
            "A boggy uterus with heavy postpartum bleeding suggests uterine atony. Effective first response is parallel: "
            "activate help, quantify and resuscitate blood loss, massage the uterus, give uterotonics and intravenous "
            "tranexamic acid, and evaluate the four major cause groups while escalating control if needed."
        ),
        difficulty="0.65",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[151],
        position=152,
        stem=(
            "Postpartum haemorrhage is recognized 20 minutes after delivery. Uterotonics, uterine massage, intravenous "
            "fluids, and cause assessment are underway, but tranexamic acid was inadvertently omitted from the immediate "
            "bundle. There is no contraindication. What should be done now?"
        ),
        answer="Intravenous tranexamic acid as soon as possible",
        answer_rationale=(
            "Treatment within three hours of birth reduces death from bleeding and should not await failure of all other measures."
        ),
        distractors=(
            (
                "Delay tranexamic acid until more than six hours after birth",
                "The mortality benefit is time dependent, and unnecessary delay moves treatment outside the recommended window.",
            ),
            (
                "Give tranexamic acid only if balloon tamponade and surgery both fail",
                "Tranexamic acid belongs in the immediate treatment bundle and should not await invasive-control failure.",
            ),
            (
                "Stop all uterotonic and resuscitative treatment when tranexamic acid is given",
                "Tranexamic acid is an adjunct to, not a replacement for, the full haemorrhage-control bundle.",
            ),
        ),
        explanation=(
            "Tranexamic acid should be administered intravenously as early as possible for postpartum haemorrhage and "
            "within three hours of birth. It works by limiting fibrinolysis and is added to resuscitation, uterotonics, "
            "cause-directed treatment, and escalation of mechanical or operative control."
        ),
        difficulty="0.59",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[152],
        position=153,
        stem=(
            "A healthy person calls after a positive home pregnancy test at five weeks' gestation and asks when the first "
            "routine antenatal contact should occur under the WHO contact model. What is the best advice?"
        ),
        answer="Arrange the first contact in the first trimester, no later than 12 weeks",
        answer_rationale=(
            "Early contact permits timely screening, dating, prevention, counselling, and risk assessment."
        ),
        distractors=(
            (
                "Wait routinely until fetal movements are felt",
                "Quickening occurs too late for first-trimester screening and preventive interventions.",
            ),
            (
                "Schedule the first visit at 28 weeks if no symptoms occur",
                "Deferring to the third trimester misses core early antenatal assessment opportunities.",
            ),
            (
                "Attend only during labour in an uncomplicated pregnancy",
                "Routine antenatal care improves prevention and detection even when the patient feels well.",
            ),
        ),
        explanation=(
            "The first routine antenatal contact should occur during the first trimester and by 12 completed weeks. "
            "This timing supports accurate dating, baseline health and risk assessment, screening, supplementation, "
            "preventive care, and an individualized plan for later contacts."
        ),
        difficulty="0.39",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[153],
        position=154,
        stem=(
            "A clinic is redesigning routine care for uncomplicated pregnancies according to the current WHO antenatal "
            "contact model. What minimum number of planned contacts should its standard schedule contain?"
        ),
        answer="Eight contacts",
        answer_rationale=(
            "The WHO model recommends a minimum of eight contacts for routine antenatal care."
        ),
        distractors=(
            (
                "One contact",
                "A single encounter cannot provide longitudinal screening, prevention, and preparation across gestation.",
            ),
            (
                "Four contacts as the current WHO minimum",
                "Four reflects an older focused-care model rather than the current eight-contact recommendation.",
            ),
            (
                "Twenty monthly contacts for every pregnancy",
                "This is not the standard minimum schedule and ignores gestation-specific contact timing.",
            ),
        ),
        explanation=(
            "WHO recommends at least eight antenatal contacts for an uncomplicated pregnancy, beginning in the first "
            "trimester and increasing in frequency later in gestation. Additional visits are arranged when maternal, "
            "fetal, or social needs make routine scheduling insufficient."
        ),
        difficulty="0.37",
        seconds=50,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[154],
        position=155,
        stem=(
            "A high-risk pregnant patient had a normal Government of India single-step 75-g glucose test at 16 weeks. "
            "She remains asymptomatic. What screening plan is appropriate later in pregnancy?"
        ),
        answer="Repeat the 75-g test with a two-hour plasma glucose at 24 to 28 weeks",
        answer_rationale=(
            "An early negative test does not exclude gestational diabetes developing as insulin resistance rises."
        ),
        distractors=(
            (
                "Do not test again because one early negative result is definitive",
                "Gestational insulin resistance increases with advancing pregnancy, so later disease can emerge.",
            ),
            (
                "Use urine glucose alone at term as the diagnostic test",
                "Urine glucose lacks the reliability and defined plasma threshold of the recommended oral test.",
            ),
            (
                "Repeat the test only after delivery",
                "Postpartum testing cannot identify or manage hyperglycaemia affecting the ongoing pregnancy.",
            ),
        ),
        explanation=(
            "Under the single-step Indian approach, an early negative 75-g oral glucose test in a high-risk patient is "
            "repeated at 24 to 28 weeks, when placental hormone-driven insulin resistance is greater. The two-hour plasma "
            "glucose measurement is used for the specified diagnostic threshold."
        ),
        difficulty="0.62",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[155],
        position=156,
        stem=(
            "A woman whose gestational diabetes was controlled with nutrition delivers without complication. Which test "
            "should be arranged to detect persistent dysglycaemia after pregnancy?"
        ),
        answer="A 75-g oral glucose tolerance test at about six weeks postpartum",
        answer_rationale=(
            "Postpartum OGTT detects diabetes or impaired glucose regulation that fasting assessment alone may miss."
        ),
        distractors=(
            (
                "No further testing if insulin was not used",
                "Gestational diabetes predicts later dysglycaemia regardless of whether treatment required insulin.",
            ),
            (
                "A fetal glucose test instead of maternal follow-up",
                "The requested surveillance concerns persistent maternal glucose intolerance after placental delivery.",
            ),
            (
                "Wait until symptoms of hyperglycaemia develop",
                "Type 2 diabetes and prediabetes may remain asymptomatic, making planned biochemical follow-up necessary.",
            ),
        ),
        explanation=(
            "Gestational diabetes can reveal underlying or future glucose intolerance. A maternal 75-g oral glucose "
            "tolerance test around six weeks postpartum assesses whether glycaemia normalized and identifies those needing "
            "ongoing prevention, treatment, and long-term periodic screening."
        ),
        difficulty="0.55",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[156],
        position=157,
        stem=(
            "A patient with a positive pregnancy test has sudden severe pelvic pain, syncope, blood pressure 78/46 mmHg, "
            "and a large volume of intraperitoneal fluid on bedside ultrasound. What is the definitive next pathway?"
        ),
        answer="Resuscitate immediately and proceed to urgent operative management",
        answer_rationale=(
            "Shock and haemoperitoneum from a suspected ruptured ectopic pregnancy require surgery, not observation."
        ),
        distractors=(
            (
                "Discharge with serial pregnancy tests alone",
                "Outpatient biochemical surveillance is unsafe in a shocked patient with intra-abdominal bleeding.",
            ),
            (
                "Delay intervention for a routine ultrasound next week",
                "Further delay risks exsanguination when rupture and haemodynamic instability are already evident.",
            ),
            (
                "Choose expectant management because the pregnancy location is uncertain",
                "Expectant care requires stability and no significant symptoms, conditions that are absent here.",
            ),
        ),
        explanation=(
            "Haemodynamic collapse, acute pelvic pain, and haemoperitoneum in early pregnancy indicate a ruptured ectopic "
            "pregnancy until proved otherwise. Large-bore access, blood-product preparation, and resuscitation proceed "
            "alongside immediate surgical mobilization for haemorrhage control."
        ),
        difficulty="0.72",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[157],
        position=158,
        stem=(
            "Which patient is the best candidate for protocol-based expectant management of a confirmed tubal ectopic pregnancy?"
        ),
        answer="A stable, pain-free, reliable patient with a small nonviable ectopic and low hCG",
        answer_rationale=(
            "Expectant care requires low immediate rupture risk and dependable serial clinical and biochemical follow-up."
        ),
        distractors=(
            (
                "A patient with guarding, hypotension, and free intraperitoneal fluid",
                "These findings suggest rupture and mandate resuscitation with urgent operative management.",
            ),
            (
                "A patient with severe increasing pain who cannot return for review",
                "Symptoms and inability to comply with surveillance make outpatient expectant care unsafe.",
            ),
            (
                "A patient with a large viable ectopic and rising hCG who refuses monitoring",
                "Viability, greater burden, rising values, and absent follow-up all argue against expectant management.",
            ),
        ),
        explanation=(
            "Expectant management is reserved for carefully selected patients who are haemodynamically stable, pain-free, "
            "reliable for follow-up, and have a small nonviable tubal ectopic with a low hCG concentration. Any worsening "
            "symptom, adverse trend, or follow-up failure requires prompt reassessment and active treatment."
        ),
        difficulty="0.69",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[158],
        position=159,
        stem=(
            "At 29 weeks, regular contractions and cervical change make birth within the next few days likely. There is "
            "no contraindication to treatment. Which maternal medication course improves fetal lung maturity?"
        ),
        answer="Antenatal corticosteroids",
        answer_rationale=(
            "Corticosteroids given before likely early preterm birth accelerate fetal pulmonary maturation."
        ),
        distractors=(
            (
                "Maternal magnesium sulfate as the sole lung-maturation treatment",
                "Magnesium may provide fetal neuroprotection but does not replace antenatal corticosteroids for lung maturity.",
            ),
            (
                "Tocolysis alone without giving corticosteroids",
                "Tocolysis may create time for treatment but does not itself accelerate fetal pulmonary maturation.",
            ),
            (
                "Postpone all fetal-protection treatment until after delivery",
                "The pulmonary benefit depends on maternal administration before the anticipated preterm birth.",
            ),
        ),
        explanation=(
            "When early preterm delivery is likely, an accepted antenatal corticosteroid course reduces complications of "
            "prematurity by accelerating fetal lung maturation. It is given before birth while the team also manages the "
            "cause of preterm labour and plans safe maternal and neonatal care."
        ),
        difficulty="0.45",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[159],
        position=160,
        stem=(
            "A fetus at very preterm gestation is expected to be delivered within hours. Besides corticosteroids when "
            "appropriate, which maternal intravenous treatment is offered specifically for fetal neuroprotection?"
        ),
        answer="Magnesium sulfate",
        answer_rationale=(
            "Maternal magnesium before imminent very preterm birth reduces the risk of neurologic injury such as cerebral palsy."
        ),
        distractors=(
            (
                "Antenatal corticosteroids alone as the specific neuroprotective treatment",
                "Corticosteroids improve fetal maturation but do not replace magnesium for this neuroprotection indication.",
            ),
            (
                "Tocolysis alone until the gestational age advances",
                "Tocolysis is not a substitute for magnesium when very preterm delivery is expected within hours.",
            ),
            (
                "Maternal low-dose aspirin begun during labour",
                "Aspirin begun during labour does not provide the acute fetal neuroprotection expected from magnesium.",
            ),
        ),
        explanation=(
            "Intravenous magnesium sulfate administered to the mother when very preterm birth is imminent provides fetal "
            "neuroprotection and lowers the risk of serious motor neurologic outcome. Eligibility depends on gestational "
            "age, timing, contraindications, and the local protocol, and differs from magnesium used for eclampsia."
        ),
        difficulty="0.57",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[160],
        position=161,
        stem=(
            "At 32 weeks, a patient presents with painless bright-red vaginal bleeding. Placental location is not yet known, "
            "and maternal observations are currently stable. Which examination must be withheld initially?"
        ),
        answer="Digital vaginal examination until placenta praevia has been excluded",
        answer_rationale=(
            "Digital contact can provoke catastrophic bleeding if placental tissue overlies the cervical os."
        ),
        distractors=(
            (
                "Abdominal palpation performed gently",
                "Careful abdominal assessment does not directly disrupt a placenta over the internal os.",
            ),
            (
                "Maternal pulse and blood-pressure measurement",
                "Haemodynamic observations are essential in antepartum bleeding and should not be delayed.",
            ),
            (
                "Ultrasound localization of the placenta",
                "Imaging is the appropriate way to establish placental location before any digital examination.",
            ),
        ),
        explanation=(
            "Painless antepartum bleeding raises concern for placenta praevia. A digital vaginal examination can shear "
            "placenta near or across the internal os and trigger major haemorrhage, so it is avoided until imaging has "
            "excluded this diagnosis while maternal and fetal assessment continues."
        ),
        difficulty="0.55",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[161],
        position=162,
        stem=(
            "A transabdominal scan reports a low placenta but cannot define its relationship to the internal cervical os. "
            "Which imaging approach provides the most accurate localization when performed appropriately?"
        ),
        answer="Transvaginal ultrasound measuring the placental edge from the internal os",
        answer_rationale=(
            "Transvaginal imaging safely provides a direct, precise view of the lower placental edge and cervix."
        ),
        distractors=(
            (
                "Blind digital examination to feel the placental margin",
                "Digital examination can provoke severe haemorrhage and is not a localization method.",
            ),
            (
                "Maternal abdominal radiography",
                "Plain radiography does not show the soft-tissue relationship between placenta and cervical os.",
            ),
            (
                "Repeat symphysis-fundal height measurements",
                "Fundal height assesses uterine size and growth, not the placental edge-to-os distance.",
            ),
        ),
        explanation=(
            "Properly performed transvaginal ultrasound is safe and more accurate than transabdominal imaging for a suspected "
            "low placenta. It directly measures the lower placental edge relative to the internal cervical os, which guides "
            "follow-up, classification, and delivery planning."
        ),
        difficulty="0.50",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[162],
        position=163,
        stem=(
            "A patient with heavy regular periods has no significant cavity distortion, fibroids under 3 cm, or suspected "
            "endometrial disease. She wants effective long-term treatment and accepts intrauterine contraception. What should be offered first?"
        ),
        answer="A levonorgestrel-releasing intrauterine system",
        answer_rationale=(
            "An LNG-IUS is first-line for uncomplicated heavy menstrual bleeding when acceptable to the patient."
        ),
        distractors=(
            (
                "Immediate hysterectomy without discussing less invasive therapy",
                "Major surgery is disproportionate before suitable first-line medical management is considered.",
            ),
            (
                "Copper intrauterine device to reduce menstrual volume",
                "Copper devices may increase bleeding and do not provide the local progestogen effect desired.",
            ),
            (
                "Broad-spectrum antibiotics throughout every menstrual cycle",
                "There is no infection to treat, and antibiotics do not address uncomplicated heavy bleeding.",
            ),
        ),
        explanation=(
            "For heavy menstrual bleeding without important structural pathology, an LNG-IUS is highly effective and offers "
            "contraception when desired. Counselling should cover expected early irregular bleeding, time to benefit, duration, "
            "contraindications, and alternatives if the device is declined or unsuitable."
        ),
        difficulty="0.52",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[163],
        position=164,
        stem=(
            "A patient with heavy menstrual bleeding wants a non-hormonal medicine used only on bleeding days. Structural "
            "disease has been excluded, and she has no thrombotic contraindication. Which option fits her preference?"
        ),
        answer="Tranexamic acid during menstruation",
        answer_rationale=(
            "Antifibrinolytic therapy reduces menstrual blood loss and can be taken episodically during bleeding."
        ),
        distractors=(
            (
                "Continuous combined hormonal contraception despite refusing hormones",
                "This conflicts with the stated preference and is not an episodic non-hormonal treatment.",
            ),
            (
                "Daily antibiotic prophylaxis",
                "Uncomplicated heavy menstrual bleeding is not an infection and will not respond to antibiotics.",
            ),
            (
                "A copper intrauterine device specifically to lighten periods",
                "Copper contraception can worsen menstrual bleeding rather than serve as treatment for it.",
            ),
        ),
        explanation=(
            "Tranexamic acid inhibits fibrinolysis and can reduce menstrual blood loss when taken during bleeding days. It is "
            "a useful non-hormonal, non-contraceptive option after considering contraindications and thrombotic history; "
            "continued symptoms still require reassessment of cause and treatment response."
        ),
        difficulty="0.47",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[164],
        position=165,
        stem=(
            "A patient has years of cyclical pelvic pain and deep dyspareunia. Pelvic examination and transvaginal ultrasound "
            "are normal, but symptoms remain strongly compatible with endometriosis. What is the best interpretation?"
        ),
        answer="Normal examination and ultrasound do not exclude endometriosis",
        answer_rationale=(
            "Superficial or small-volume disease may not be palpable or visible on routine ultrasonography."
        ),
        distractors=(
            (
                "Endometriosis is impossible without an ovarian endometrioma",
                "Disease can involve superficial peritoneal or deep sites without producing an ovarian cyst.",
            ),
            (
                "The pain must be fabricated because imaging is normal",
                "Normal imaging neither disproves the symptoms nor rules out all endometriotic lesions.",
            ),
            (
                "No further symptom management or assessment is justified",
                "Persistent compatible symptoms warrant ongoing clinical management and appropriate referral or evaluation.",
            ),
        ),
        explanation=(
            "A normal pelvic examination and transvaginal ultrasound cannot rule out endometriosis, particularly superficial "
            "disease. A compatible history should still guide analgesia, empiric hormonal treatment when appropriate, and "
            "referral or further diagnostic evaluation when symptoms persist or fertility is affected."
        ),
        difficulty="0.59",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[165],
        position=166,
        stem=(
            "A patient with suspected endometriosis has persistent cyclical pain despite simple analgesia. She is not trying "
            "to conceive and has no contraindication to hormonal therapy. Which empiric option is reasonable?"
        ),
        answer="Offer combined hormonal contraception or a progestogen",
        answer_rationale=(
            "Hormonal suppression is appropriate symptom treatment when pregnancy is not currently desired."
        ),
        distractors=(
            (
                "Withhold all treatment until laparoscopy proves disease",
                "Empiric symptom treatment can begin without requiring surgical confirmation in every patient.",
            ),
            (
                "Give repeated antibiotic courses for cyclical pain",
                "Endometriosis is not a bacterial infection, so antibiotics do not address its hormonal pain mechanism.",
            ),
            (
                "Recommend immediate pregnancy as compulsory therapy",
                "Pregnancy is not a treatment prescription and must never override the patient's reproductive goals.",
            ),
        ),
        explanation=(
            "Combined hormonal contraception or a progestogen can suppress cyclical ovarian and endometrial activity and "
            "reduce suspected endometriosis pain. Treatment choice should reflect contraindications and preference, and "
            "persistent symptoms, red flags, or fertility priorities prompt specialist assessment."
        ),
        difficulty="0.51",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[166],
        position=167,
        stem=(
            "An 82-year-old is admitted Monday morning with a displaced hip fracture. Volume depletion is corrected promptly, "
            "and there is no unstable medical condition. What operative target should the team use?"
        ),
        answer="Perform surgery on the day of admission or the following day",
        answer_rationale=(
            "Early surgery is preferred once specific correctable contraindications have been addressed."
        ),
        distractors=(
            (
                "Delay routinely for two weeks of bed rest",
                "Unnecessary delay increases pain, immobility complications, and length of stay without benefit.",
            ),
            (
                "Wait for radiographic fracture union before operating",
                "A displaced hip fracture will not be managed by awaiting union before fixation or replacement.",
            ),
            (
                "Cancel surgery solely because the patient is older than 80 years",
                "Chronological age alone is not a reason to withhold timely definitive hip-fracture treatment.",
            ),
        ),
        explanation=(
            "Hip-fracture surgery should generally occur on the admission day or the next day. Brief optimization is reserved "
            "for specific reversible problems such as significant volume depletion or uncontrolled illness; routine delay "
            "increases complications from pain and immobility."
        ),
        difficulty="0.50",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[167],
        position=168,
        stem=(
            "A patient awaiting hip-fracture surgery has severe pain and becomes confused after systemic opioids. What analgesic "
            "adjunct may reduce opioid need without changing the planned surgical timing?"
        ),
        answer="An appropriately performed peripheral nerve block",
        answer_rationale=(
            "A regional block can improve analgesia while avoiding delay to definitive fracture surgery."
        ),
        distractors=(
            (
                "Postpone surgery for several days solely to assess the block",
                "Regional analgesia is an adjunct and should not create an avoidable operative delay.",
            ),
            (
                "Immobilize without providing any analgesia",
                "Untreated hip-fracture pain causes distress and can worsen delirium and physiological stress.",
            ),
            (
                "Use repeated deep sedation instead of analgesia",
                "Sedation does not reliably treat nociception and increases respiratory and cognitive risk.",
            ),
        ),
        explanation=(
            "A fascia iliaca or other suitable peripheral nerve block can provide effective hip-fracture analgesia when systemic "
            "agents are inadequate or poorly tolerated. It should be delivered by trained staff with monitoring and must remain "
            "an adjunct rather than a reason to postpone timely surgery."
        ),
        difficulty="0.57",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[168],
        position=169,
        stem=(
            "A motorcyclist has a tibial fracture with a wound communicating with bone. After immediate trauma assessment, "
            "which infection-prevention intervention should be delivered without delay?"
        ),
        answer="Give protocol-appropriate intravenous antibiotics immediately",
        answer_rationale=(
            "Early systemic antibiotic exposure reduces infection risk after open-fracture contamination."
        ),
        distractors=(
            (
                "Wait for deep culture results before the first antibiotic dose",
                "Culture processing delays prophylaxis during the interval when early administration is most valuable.",
            ),
            (
                "Apply topical antibiotics alone without systemic prophylaxis",
                "Topical treatment cannot replace prompt systemic prophylaxis for a contaminated open fracture.",
            ),
            (
                "Delay antibiotics until after definitive fixation several days later",
                "Prophylaxis should begin at recognition and not await theatre or implant placement.",
            ),
        ),
        explanation=(
            "An open long-bone fracture is contaminated from the time of injury. Intravenous antibiotics selected according "
            "to the open-fracture protocol should be administered as soon as possible, alongside trauma care, sterile wound "
            "coverage, tetanus assessment, and timely orthopaedic debridement and stabilization."
        ),
        difficulty="0.46",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[169],
        position=170,
        stem=(
            "After one documented inspection of an open tibial wound in the emergency department, how should it be protected "
            "while the patient awaits operative debridement?"
        ),
        answer="Cover with saline-soaked sterile gauze and an occlusive film",
        answer_rationale=(
            "Sterile moist occlusive coverage protects the wound while minimizing repeated contamination and manipulation."
        ),
        distractors=(
            (
                "Leave the wound uncovered for repeated viewing",
                "Repeated exposure and handling increase contamination and disrupt early wound protection.",
            ),
            (
                "Pack the wound tightly with nonsterile cotton wool",
                "Nonsterile material adds contamination and tight packing may damage exposed tissue.",
            ),
            (
                "Probe the wound repeatedly to test bone depth",
                "Repeated probing adds trauma and contamination without changing the need for formal debridement.",
            ),
        ),
        explanation=(
            "Following a single necessary inspection and documentation, an open-fracture wound should be covered with "
            "saline-soaked sterile gauze under an occlusive film. Repeated emergency-department exposure, irrigation, or "
            "probing should be avoided before controlled operative debridement."
        ),
        difficulty="0.58",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[170],
        position=171,
        stem=(
            "Six hours after a leg crush injury, pain escalates despite analgesia. The calf is tense and passive toe extension "
            "causes marked pain, but dorsalis pedis pulse is palpable. What is the most likely diagnosis?"
        ),
        answer="Acute compartment syndrome",
        answer_rationale=(
            "Disproportionate pain, tense swelling, and pain on passive stretch are early clinical hallmarks despite pulses."
        ),
        distractors=(
            (
                "The condition is excluded because a distal pulse remains",
                "Arterial pulses can persist until late and do not rule out dangerous compartment pressure.",
            ),
            (
                "Simple muscle soreness requiring discharge",
                "Progressive disproportionate pain and passive-stretch pain are not reassuring post-injury soreness.",
            ),
            (
                "Isolated superficial skin abrasion",
                "A skin abrasion does not explain a tense compartment and deep stretch-provoked pain.",
            ),
        ),
        explanation=(
            "Acute compartment syndrome is primarily a clinical diagnosis. Escalating pain out of proportion, a tense "
            "compartment, increasing analgesic requirement, and pain with passive stretch precede paralysis and pulse loss; "
            "waiting for absent pulses risks irreversible muscle and nerve injury."
        ),
        difficulty="0.67",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[171],
        position=172,
        stem=(
            "Acute compartment syndrome is clinically established after a tibial fracture, with progressive neurologic symptoms. "
            "What definitive treatment is required?"
        ),
        answer="Urgent complete fasciotomy of every affected compartment",
        answer_rationale=(
            "Only prompt full fascial decompression relieves tissue pressure and limits irreversible ischaemic injury."
        ),
        distractors=(
            (
                "Elevate markedly above heart level and review tomorrow",
                "Observation and excessive elevation delay decompression while perfusion continues to deteriorate.",
            ),
            (
                "Apply a tighter circumferential cast",
                "Additional external constriction worsens compartment pressure and tissue ischaemia.",
            ),
            (
                "Open only the least painful compartment electively",
                "Incomplete decompression leaves other affected compartments under damaging pressure.",
            ),
        ),
        explanation=(
            "Once acute compartment syndrome is diagnosed, urgent complete fasciotomy is required. All involved compartments "
            "must be adequately released and constrictive dressings removed; analgesia, observation, or partial decompression "
            "cannot prevent time-dependent muscle necrosis and nerve damage."
        ),
        difficulty="0.69",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[172],
        position=173,
        stem=(
            "Before emergency rapid-sequence induction, an obese hypoxaemic patient is still breathing spontaneously. Which "
            "pre-induction action most directly increases oxygen reserve for the apnoeic interval?"
        ),
        answer="Deliver high inspired oxygen through a well-sealed mask",
        answer_rationale=(
            "Effective preoxygenation replaces alveolar nitrogen and increases the oxygen reservoir before apnoea."
        ),
        distractors=(
            (
                "Leave the mask loosely over the face with room air entrainment",
                "A poor seal lowers inspired oxygen and undermines denitrogenation before induction.",
            ),
            (
                "Induce immediately without oxygen because the patient is still conscious",
                "Consciousness does not protect against rapid desaturation after ventilation stops.",
            ),
            (
                "Ask the patient to hold the breath while breathing room air",
                "Room-air breath holding consumes reserve rather than maximizing alveolar oxygen.",
            ),
        ),
        explanation=(
            "Preoxygenation with a tight mask and high inspired oxygen denitrogenates the functional residual capacity and "
            "extends the time before critical desaturation after induction. Positioning and positive pressure may be added "
            "for selected patients, but an effective seal and oxygen delivery are fundamental."
        ),
        difficulty="0.55",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[173],
        position=174,
        stem=(
            "Two laryngoscopy attempts fail during emergency anaesthesia and saturation is falling, although mask ventilation "
            "is possible. What should the team prioritize next?"
        ),
        answer="Stop repeated attempts, call for help, and restore oxygenation with mask or supraglottic ventilation",
        answer_rationale=(
            "Oxygenation takes precedence over persisting with traumatic attempts that consume time and reserve."
        ),
        distractors=(
            (
                "Continue unlimited identical laryngoscopy attempts",
                "Repeated attempts worsen oedema, bleeding, and hypoxaemia while reducing rescue success.",
            ),
            (
                "Ignore saturation until the tracheal tube is placed",
                "Critical hypoxaemia can injure or kill the patient before intubation is achieved.",
            ),
            (
                "Remove all airway equipment and wait for spontaneous recovery",
                "The anaesthetized patient requires active oxygenation and a structured failed-airway plan.",
            ),
        ),
        explanation=(
            "After failed intubation, further attempts should be limited and optimized rather than repeated blindly. Help is "
            "called and oxygenation restored with effective face-mask or supraglottic ventilation while the team follows the "
            "failed-airway pathway and prepares front-of-neck rescue if oxygenation becomes impossible."
        ),
        difficulty="0.72",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[174],
        position=175,
        stem=(
            "Soon after spinal anaesthesia for caesarean birth, blood pressure falls to 62/34 mmHg and heart rate to 42/min. "
            "The patient is nauseated but can still speak. Which immediate response is most appropriate?"
        ),
        answer=(
            "Call for help, give oxygen, displace the uterus left, give atropine and an appropriate vasopressor such as "
            "ephedrine, and administer IV fluid"
        ),
        answer_rationale=(
            "Profound hypotension with bradycardia requires simultaneous venous-return support, atropine, and a suitable pressor."
        ),
        distractors=(
            (
                "Sit the patient upright and wait without treatment",
                "Observation allows profound hypotension to compromise maternal consciousness and uteroplacental perfusion.",
            ),
            (
                "Give a diuretic to reduce circulating volume",
                "Further reduction in preload would aggravate neuraxial vasodilation and hypotension.",
            ),
            (
                "Treat nausea alone and ignore the haemodynamic readings",
                "Nausea may signal severe hypotension and does not replace urgent circulatory correction.",
            ),
        ),
        explanation=(
            "Spinal sympathetic blockade causes vasodilation and reduced venous return, amplified in pregnancy by aortocaval "
            "compression. Immediate management includes help, oxygen, left uterine displacement, judicious fluid, atropine "
            "for this marked bradycardia, and a haemodynamically appropriate vasopressor such as ephedrine."
        ),
        difficulty="0.73",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[175],
        position=176,
        stem=(
            "After spinal anaesthesia, numbness rapidly ascends to the hands, the patient cannot speak clearly, ventilation "
            "becomes weak, and hypotension worsens. What is the management priority?"
        ),
        answer="Support ventilation, secure the airway as needed, and maintain circulation immediately",
        answer_rationale=(
            "An ascending high neuraxial block threatens respiratory muscles and sympathetic circulation simultaneously."
        ),
        distractors=(
            (
                "Wait for the local anaesthetic to wear off without monitoring",
                "Respiratory arrest and cardiovascular collapse can occur before spontaneous regression.",
            ),
            (
                "Encourage walking to lower the block height",
                "Mobilization is unsafe in a profoundly blocked, hypotensive patient with respiratory weakness.",
            ),
            (
                "Give oral fluids as the only treatment",
                "Oral intake is unsafe with impaired ventilation and cannot correct severe sympathetic blockade.",
            ),
        ),
        explanation=(
            "Upper-limb symptoms, weak voice or breathing, and cardiovascular collapse after neuraxial anaesthesia indicate a "
            "high spinal block. Immediate oxygenation and ventilation, early airway control when required, vasopressor and "
            "fluid support, and full resuscitation readiness are essential until the block recedes."
        ),
        difficulty="0.78",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[176],
        position=177,
        stem=(
            "A patient asks why the annual public radiation dose limit is not applied as a fixed cap to a clinically necessary "
            "CT examination. Which explanation is correct?"
        ),
        answer="Patient medical exposure is governed by justification and optimization, not a fixed public dose limit",
        answer_rationale=(
            "A rigid cap could deny beneficial imaging; each exposure instead requires a justified indication and optimized technique."
        ),
        distractors=(
            (
                "Medical imaging has no biological risk and needs no controls",
                "Ionizing radiation carries risk, so justification and optimization remain essential safeguards.",
            ),
            (
                "Every patient may receive an unlimited dose regardless of indication",
                "Absence of a fixed limit does not remove the requirement for clinical benefit and dose optimization.",
            ),
            (
                "The occupational worker limit should automatically cancel all repeat CT scans",
                "Occupational limits address workers, while patient exposures are managed through a different protection framework.",
            ),
        ),
        explanation=(
            "Dose limits used for workers and the public are not applied as fixed caps to a patient's justified medical exposure, "
            "because doing so could prevent needed diagnosis or treatment. The clinician must justify the examination and the "
            "imaging team must optimize it so exposure is proportionate to the clinical objective."
        ),
        difficulty="0.66",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[177],
        position=178,
        stem=(
            "A CT protocol change halves radiation exposure but produces images too noisy to answer whether appendicitis is present. "
            "Which principle should guide the revised protocol?"
        ),
        answer="Use the lowest exposure that still provides diagnostic quality for the clinical task",
        answer_rationale=(
            "Optimization balances dose reduction with enough information to answer the justified question."
        ),
        distractors=(
            (
                "Always choose the lowest numerical dose even when images are nondiagnostic",
                "An unusable study adds exposure without benefit and may force a second examination.",
            ),
            (
                "Always maximize dose because clearer images can never be excessive",
                "Exposure beyond what the clinical task requires adds avoidable radiation risk.",
            ),
            (
                "Ignore patient size and diagnostic indication when selecting parameters",
                "Optimization depends on patient factors, equipment, and the information the examination must provide.",
            ),
        ),
        explanation=(
            "Radiation optimization does not mean minimizing the number at any cost. Technique should be tailored to patient size "
            "and the clinical question so image quality remains sufficient for diagnosis while unnecessary exposure is avoided. "
            "A nondiagnostic low-dose scan can cause delay and repeat exposure."
        ),
        difficulty="0.61",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[178],
        position=179,
        stem=(
            "A patient with a disabling acute focal neurological deficit has no haemorrhage on an immediately obtained "
            "noncontrast head CT, but the scan shows no definite infarct either. Which interpretation is most appropriate?"
        ),
        answer="Early ischaemia can be CT-occult; the scan has still answered the urgent haemorrhage question",
        answer_rationale=(
            "A normal-appearing early CT does not exclude ischaemic stroke, while absence of blood informs the immediate "
            "reperfusion pathway."
        ),
        distractors=(
            (
                "The normal CT excludes both haemorrhagic and ischaemic stroke",
                "Noncontrast CT can remain normal during early cerebral ischaemia and therefore cannot exclude it.",
            ),
            (
                "Reperfusion decisions must always wait until a mature infarct becomes visible on CT",
                "Waiting for a mature CT change would sacrifice time-dependent treatment benefit and is not required.",
            ),
            (
                "The absence of an infarct proves the deficit is a transient ischaemic attack",
                "Persistent disabling deficits can represent ischaemic stroke even when early structural change is not "
                "visible.",
            ),
        ),
        explanation=(
            "The first noncontrast CT in suspected acute stroke is chiefly used to identify haemorrhage and major alternative "
            "diagnoses quickly. Early ischaemic injury may be subtle or invisible, so a normal-appearing scan does not negate a "
            "disabling clinical syndrome. Eligibility decisions then combine the time window, examination, exclusions, and any "
            "additional vascular or perfusion imaging required by the treatment pathway."
        ),
        difficulty="0.48",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[179],
        position=180,
        stem=(
            "After noncontrast CT excludes haemorrhage in a patient with a severe cortical stroke syndrome, the team needs to know "
            "whether a proximal artery is occluded and thrombectomy is feasible. Which study is most useful next?"
        ),
        answer="CT angiography of the head and neck",
        answer_rationale=(
            "CTA rapidly identifies the site of a large-vessel occlusion and relevant arterial anatomy for thrombectomy planning."
        ),
        distractors=(
            (
                "Use noncontrast CT alone with no angiographic study",
                "Noncontrast CT excludes haemorrhage but does not map the arterial occlusion for thrombectomy.",
            ),
            (
                "Use carotid duplex ultrasound as the sole vessel study",
                "Duplex can assess extracranial carotids but cannot map the full intracranial occlusion and access anatomy.",
            ),
            (
                "Delay all vessel imaging until neurological recovery is complete",
                "Thrombectomy benefit is time sensitive, so localization of a treatable occlusion must be prompt.",
            ),
        ),
        explanation=(
            "CT angiography from the aortic arch or neck through the intracranial circulation rapidly localizes a large-vessel "
            "occlusion and shows anatomy relevant to endovascular access. It complements the noncontrast scan and supports urgent "
            "thrombectomy decisions within the applicable clinical and imaging window."
        ),
        difficulty="0.56",
        seconds=75,
    ),
)

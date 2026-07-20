from __future__ import annotations

from .preclinical import QUESTIONS as ORIGINALS
from .schema import CognitiveLevel, QuestionSpec, QuestionStyle, companion_q

Distractor = tuple[str, str]


def _item(
    position: int,
    *,
    stem: str,
    answer: str,
    answer_rationale: str,
    distractors: tuple[Distractor, Distractor, Distractor],
    explanation: str,
    difficulty: str,
    seconds: int | None = None,
    style: QuestionStyle | None = None,
    cognitive: CognitiveLevel | None = None,
) -> QuestionSpec:
    """Build a keyed companion while making the required key rotation explicit."""

    original = ORIGINALS[position - 1]
    correct = (original.correct_index + 1) % 4
    options = [distractor[0] for distractor in distractors]
    rationales = [f"Incorrect: {distractor[1]}" for distractor in distractors]
    options.insert(correct, answer)
    rationales.insert(correct, f"Correct: {answer_rationale}")
    return companion_q(
        original=original,
        slug=f"mock-v2-{position:03d}",
        stem=stem,
        options=(options[0], options[1], options[2], options[3]),
        correct=correct,
        explanation=explanation,
        rationales=(rationales[0], rationales[1], rationales[2], rationales[3]),
        difficulty=difficulty,
        seconds=seconds,
        style=style,
        cognitive=cognitive,
    )


QUESTIONS: tuple[QuestionSpec, ...] = (
    _item(
        1,
        stem=(
            "After a collision, CT shows a rapidly enlarging lens-shaped collection between the "
            "skull and dura beneath the temporal squama. Angiography shows contrast leaking from a "
            "branch of the maxillary artery that entered the cranial cavity through foramen spinosum. "
            "Which vessel is bleeding?"
        ),
        answer="Middle meningeal artery",
        answer_rationale=(
            "The middle meningeal artery is a maxillary-artery branch that enters through foramen "
            "spinosum and is vulnerable where its anterior division crosses the pterion."
        ),
        distractors=(
            (
                "Ophthalmic artery",
                "The ophthalmic artery enters through the optic canal and does not run against the pterion.",
            ),
            (
                "Superior petrosal sinus",
                "This dural venous sinus follows the petrous ridge rather than entering via foramen spinosum.",
            ),
            (
                "Middle cerebral artery",
                "The middle cerebral artery lies in the subarachnoid space and is not a maxillary-artery branch.",
            ),
        ),
        explanation=(
            "The combination of a temporal-region injury, a biconvex epidural collection, and a "
            "maxillary-artery branch traversing foramen spinosum identifies the middle meningeal "
            "artery. Its anterior division lies immediately deep to the pterion; arterial bleeding "
            "there can separate dura from skull and expand quickly."
        ),
        difficulty="0.43",
    ),
    _item(
        2,
        stem=(
            "A person sleeps for several hours with the posterior upper arm compressed over a chair. "
            "On waking, elbow extension is intact, but wrist and finger extension are weak and sensation "
            "is reduced in the dorsal first web space. Where is the lesion most likely located?"
        ),
        answer="Radial nerve within the humeral spiral groove",
        answer_rationale=(
            "A spiral-groove radial lesion occurs distal to the triceps branches but proximal to wrist "
            "and finger extensors and the superficial radial sensory branch."
        ),
        distractors=(
            (
                "Posterior interosseous nerve at the supinator",
                "This motor branch lesion weakens finger extension but preserves cutaneous sensation.",
            ),
            (
                "Axillary nerve at the surgical neck",
                "An axillary lesion impairs deltoid abduction and sensation over the lateral shoulder.",
            ),
            (
                "C7 ventral root",
                "A root lesion would not selectively match the radial sensory territory and may weaken triceps.",
            ),
        ),
        explanation=(
            "Compression against the posterior humerus injures the radial nerve in the spiral groove. "
            "Triceps branches have usually arisen, so elbow extension is spared, whereas branches to "
            "the wrist and finger extensors and dorsal first-web-space sensation remain distal to the "
            "lesion. A posterior interosseous lesion would be purely motor."
        ),
        difficulty="0.51",
    ),
    _item(
        3,
        stem=(
            "Following removal of a large thyroid lobe, a singer develops persistent hoarseness. "
            "Endoscopy demonstrates that the ipsilateral true vocal fold cannot abduct or adduct, "
            "although laryngeal sensation above the fold is preserved. Which nerve was damaged?"
        ),
        answer="Recurrent laryngeal nerve",
        answer_rationale=(
            "The recurrent laryngeal nerve supplies every intrinsic laryngeal muscle except the "
            "cricothyroid and is closely related to the thyroid and inferior thyroid artery."
        ),
        distractors=(
            (
                "External branch of the superior laryngeal nerve",
                "This branch supplies cricothyroid; injury chiefly impairs pitch rather than fixing a fold.",
            ),
            (
                "Internal branch of the superior laryngeal nerve",
                "This branch provides supraglottic sensation, which is preserved in the vignette.",
            ),
            (
                "Hypoglossal nerve",
                "Hypoglossal injury produces tongue weakness, not isolated vocal-fold paralysis.",
            ),
        ),
        explanation=(
            "A recurrent laryngeal nerve lesion paralyzes both the sole abductor, posterior "
            "cricoarytenoid, and the principal adductors of the ipsilateral vocal fold. The nerve "
            "ascends in the tracheoesophageal groove close to the thyroid and can be injured during "
            "lower-pole dissection. Preserved supraglottic sensation excludes the internal superior "
            "laryngeal branch."
        ),
        difficulty="0.47",
    ),
    _item(
        4,
        stem=(
            "Airway epithelial cells obtained from the trachea contain goblet cells and nuclei at "
            "different heights, yet every cell contacts the basement membrane. Which apical structure "
            "normally moves the mucus layer and trapped particulate matter toward the pharynx?"
        ),
        answer="Coordinated motile cilia",
        answer_rationale=(
            "Motile cilia on pseudostratified columnar epithelial cells beat cephalad to propel the "
            "goblet-cell mucus blanket and its trapped particles."
        ),
        distractors=(
            (
                "Keratinized surface plates",
                "Keratin is characteristic of protective squamous surfaces, not normal conducting trachea.",
            ),
            (
                "Brush-border microvilli",
                "Microvilli increase absorptive surface area but do not generate directed mucus transport.",
            ),
            (
                "Stereocilia",
                "Stereocilia are long nonmotile microvilli found in sites such as the epididymis.",
            ),
        ),
        explanation=(
            "Normal trachea is lined by ciliated pseudostratified columnar epithelium with mucus-"
            "secreting goblet cells. The mucus traps inhaled material, and coordinated beating of "
            "apical motile cilia drives the layer toward the pharynx for removal. Squamous metaplasia "
            "or ciliary dysfunction therefore impairs mucociliary clearance."
        ),
        difficulty="0.37",
    ),
    _item(
        5,
        stem=(
            "A mutation in nephrin disrupts the final extracellular junction crossed by filtrate "
            "before entering Bowman space. Which visceral epithelial cell forms the interdigitating "
            "processes on either side of that junction?"
        ),
        answer="Podocyte",
        answer_rationale=(
            "Podocyte pedicels interdigitate around glomerular capillaries, and nephrin-containing slit "
            "diaphragms bridge the filtration slits between them."
        ),
        distractors=(
            (
                "Fenestrated endothelial cell",
                "Endothelium forms the blood-facing layer but does not form nephrin slit diaphragms.",
            ),
            (
                "Intraglomerular mesangial cell",
                "Mesangial cells provide support and matrix and regulate capillary surface area.",
            ),
            (
                "Parietal epithelial cell",
                "Parietal cells line Bowman's capsule but do not cover glomerular capillaries with pedicels.",
            ),
        ),
        explanation=(
            "The visceral layer of Bowman capsule consists of podocytes. Their primary processes give "
            "rise to interdigitating foot processes, or pedicels, separated by filtration slits. "
            "Nephrin and associated proteins form the slit diaphragm, an essential size-selective "
            "component of the glomerular filtration barrier."
        ),
        difficulty="0.45",
    ),
    _item(
        6,
        stem=(
            "A neonate has a narrow distal colon and a massively dilated proximal segment. Suction "
            "biopsy from the rectum lacks both Meissner and Auerbach plexus ganglion cells. Which "
            "developmental failure produced the distal aganglionosis?"
        ),
        answer="Incomplete craniocaudal migration of vagal neural crest cells",
        answer_rationale=(
            "Enteric ganglia derive largely from vagal neural crest cells that migrate caudally; the "
            "distal bowel is affected when migration ends prematurely."
        ),
        distractors=(
            (
                "Failure of endodermal recanalization",
                "Recanalization defects cause atresia or stenosis rather than absent enteric ganglia.",
            ),
            (
                "Persistence of the vitelline duct",
                "A persistent vitelline duct causes Meckel diverticulum or an umbilical-enteric fistula.",
            ),
            (
                "Abnormal partitioning of the cloaca",
                "Cloacal partition defects produce anorectal or urogenital malformations, not this plexus defect.",
            ),
        ),
        explanation=(
            "Hirschsprung disease results when neural crest-derived enteric precursors fail to complete "
            "their craniocaudal migration. Because the rectum is reached last, aganglionosis is distal "
            "and continuous, causing tonic contraction and functional obstruction with proximal "
            "megacolon. Both submucosal and myenteric plexuses are absent."
        ),
        difficulty="0.52",
    ),
    _item(
        7,
        stem=(
            "During weeks 6 through 10, the physiologically herniated midgut loops return to the "
            "abdominal cavity. Relative to a view from the embryo's front, what total normal rotation "
            "occurs around the superior mesenteric artery?"
        ),
        answer="270 degrees counterclockwise",
        answer_rationale=(
            "The midgut makes 90 degrees of counterclockwise rotation during herniation and another "
            "180 degrees during return, totaling 270 degrees around the SMA."
        ),
        distractors=(
            (
                "90 degrees clockwise",
                "Normal initial rotation is counterclockwise and is followed by additional rotation.",
            ),
            (
                "180 degrees counterclockwise",
                "This accounts only for the rotation during return, not the full developmental total.",
            ),
            (
                "360 degrees clockwise",
                "Neither the direction nor the total matches normal midgut development.",
            ),
        ),
        explanation=(
            "The midgut rotates around the superior mesenteric artery, not the inferior mesenteric "
            "artery. Viewed anteriorly, rotation is counterclockwise: 90 degrees during physiologic "
            "herniation and 180 degrees as bowel returns. Failure to complete this 270-degree movement "
            "creates a narrow mesenteric base and predisposes to volvulus."
        ),
        difficulty="0.49",
        style=QuestionStyle.DIRECT,
    ),
    _item(
        8,
        stem=(
            "A patient loses 900 mL of blood within minutes during surgery. Before hormonal or renal "
            "volume restoration occurs, which neural response should be present because carotid sinus "
            "and aortic arch stretch has fallen?"
        ),
        answer="Decreased afferent firing with increased sympathetic vasoconstrictor output",
        answer_rationale=(
            "Reduced stretch lowers glossopharyngeal and vagal baroreceptor firing, disinhibiting "
            "medullary sympathetic output and reducing parasympathetic cardiac activity."
        ),
        distractors=(
            (
                "Increased afferent firing with increased vagal output",
                "That pattern follows increased arterial stretch and would further lower heart rate and pressure.",
            ),
            (
                "Decreased afferent firing with decreased sympathetic output",
                "Lower baroreceptor input increases rather than suppresses sympathetic tone.",
            ),
            (
                "Increased afferent firing with arteriolar vasoconstriction",
                "Acute hemorrhage decreases receptor stretch and firing; the stated afferent change is reversed.",
            ),
        ),
        explanation=(
            "Arterial baroreceptors are stretch receptors. An abrupt fall in pressure reduces carotid "
            "sinus and aortic arch firing through cranial nerves IX and X. The medulla responds with "
            "increased sympathetic and decreased vagal outflow, producing tachycardia, increased "
            "contractility, venoconstriction, and arteriolar vasoconstriction."
        ),
        difficulty="0.48",
    ),
    _item(
        9,
        stem=(
            "A patient with profuse diarrhea has pH 7.30, bicarbonate 16 mmol/L, and arterial PCO2 "
            "31 mm Hg. Winter's formula gives an expected PCO2 of 32 +/- 2 mm Hg. How should the gas "
            "be classified?"
        ),
        answer="Metabolic acidosis with appropriate respiratory compensation",
        answer_rationale=(
            "The measured PCO2 of 31 mm Hg lies within the Winter-predicted interval of 30 to 34 mm Hg."
        ),
        distractors=(
            (
                "Metabolic acidosis with superimposed respiratory acidosis",
                "A superimposed respiratory acidosis requires a PCO2 above the predicted range.",
            ),
            (
                "Metabolic acidosis with superimposed respiratory alkalosis",
                "A superimposed respiratory alkalosis requires a PCO2 below the predicted range.",
            ),
            (
                "Primary respiratory alkalosis with metabolic compensation",
                "The primary disturbance is the low bicarbonate with acidemia, not an initiating low PCO2.",
            ),
        ),
        explanation=(
            "The low pH and bicarbonate establish primary metabolic acidosis. Winter's formula predicts "
            "PCO2 = 1.5 x 16 + 8, or 32 mm Hg, with an acceptable range of 30 to 34. A measured value "
            "of 31 is appropriate compensation, so no additional primary respiratory disorder is "
            "required."
        ),
        difficulty="0.56",
        seconds=75,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        10,
        stem=(
            "A research marker is maintained at 4 mg/dL in plasma. Over a 10-minute sampling interval, "
            "the patient produces 20 mL of urine containing 100 mg/dL of the marker. Using the average "
            "flow during that interval, what clearance should be reported?"
        ),
        answer="50 mL/min",
        answer_rationale=(
            "Urine flow is 20 mL / 10 minutes = 2 mL/min, so UxV/Px is "
            "(100 mg/dL x 2 mL/min) / 4 mg/dL = 50 mL/min."
        ),
        distractors=(
            (
                "25 mL/min",
                "This omits conversion of the 20-mL collection into a 2-mL/min urine flow.",
            ),
            (
                "80 mL/min",
                "This incorrectly treats the ten-minute collection duration as a concentration factor.",
            ),
            (
                "500 mL/min",
                "This uses the entire ten-minute urine volume as though it were the per-minute flow.",
            ),
        ),
        explanation=(
            "Renal clearance is the virtual volume of plasma cleared of a substance per unit time and "
            "is calculated as Cx = Ux x V / Px. The collected volume must first become a flow: "
            "20 mL / 10 minutes = 2 mL/min. Substitution then gives 100 x 2 / 4 = 50 mL/min. The "
            "concentration units cancel, leaving milliliters per minute."
        ),
        difficulty="0.44",
        seconds=70,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    _item(
        11,
        stem=(
            "Phenylephrine abruptly raises aortic pressure for one cardiac cycle in an experimental "
            "heart while venous return and contractility are held constant. Which immediate left-"
            "ventricular change is expected on that beat?"
        ),
        answer="Higher end-systolic pressure, greater end-systolic volume, and lower stroke volume",
        answer_rationale=(
            "Greater afterload requires more pressure before ejection and causes the ventricle to eject "
            "less, leaving a larger end-systolic volume at unchanged preload and inotropy."
        ),
        distractors=(
            (
                "Lower end-systolic pressure, lower end-systolic volume, and higher stroke volume",
                "This resembles a reduction in afterload rather than an acute increase.",
            ),
            (
                "Unchanged end-systolic volume with a larger end-diastolic volume",
                "Preload is fixed for the indexed beat; the immediate change is impaired ejection.",
            ),
            (
                "Higher stroke volume caused by movement of the ESPVR line upward",
                "An upward ESPVR shift implies increased contractility, which was explicitly held constant.",
            ),
        ),
        explanation=(
            "Afterload is the pressure the ventricle must overcome to eject. With a sudden rise in "
            "aortic pressure and unchanged preload and contractility, isovolumetric contraction reaches "
            "a higher pressure, but less blood is ejected. The pressure-volume loop is taller and "
            "narrower, end-systolic volume rises, and stroke volume falls."
        ),
        difficulty="0.58",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        12,
        stem=(
            "Blood enters a working muscle where temperature, hydrogen-ion concentration, and tissue "
            "PCO2 are all elevated. Compared with resting muscle at the same PO2, what happens to "
            "hemoglobin oxygen binding?"
        ),
        answer="Affinity decreases, P50 increases, and oxygen unloading rises",
        answer_rationale=(
            "Heat, acidity, and carbon dioxide stabilize deoxyhemoglobin, shifting the dissociation "
            "curve right and increasing the PO2 required for 50% saturation."
        ),
        distractors=(
            (
                "Affinity increases, P50 falls, and oxygen unloading falls",
                "That left-shift pattern is opposite to the local changes in actively metabolizing tissue.",
            ),
            (
                "Affinity and P50 remain fixed because arterial PO2 is unchanged",
                "Temperature, pH, and carbon dioxide alter affinity independently of the starting arterial PO2.",
            ),
            (
                "Affinity decreases, but P50 also decreases",
                "A decrease in affinity requires a higher, not lower, PO2 for half-saturation.",
            ),
        ),
        explanation=(
            "The Bohr effect and increased temperature promote a right shift of the oxygen-hemoglobin "
            "dissociation curve in exercising tissue. At any given tissue PO2, hemoglobin saturation "
            "is lower and more oxygen is released. P50, the PO2 at 50% saturation, increases when "
            "oxygen affinity decreases."
        ),
        difficulty="0.45",
    ),
    _item(
        13,
        stem=(
            "A patient with emphysema exhales through pursed lips to reduce expiratory airway collapse. "
            "Which underlying mechanical abnormality makes small noncartilaginous airways close early "
            "during an otherwise forceful expiration?"
        ),
        answer="Loss of elastic recoil and radial traction on small airways",
        answer_rationale=(
            "Alveolar-wall destruction reduces recoil pressure and tethering, so airway pressure falls "
            "below pleural pressure earlier along the expiratory path."
        ),
        distractors=(
            (
                "Increased elastic recoil from interstitial collagen deposition",
                "Increased recoil characterizes restrictive fibrosis and tends to support expiratory flow.",
            ),
            (
                "Fixed narrowing of the upper airway during inspiration",
                "The described limitation is dynamic intrathoracic collapse during expiration.",
            ),
            (
                "Excess surfactant causing markedly reduced lung compliance",
                "Surfactant lowers surface tension; this does not explain the emphysematous equal-pressure point.",
            ),
        ),
        explanation=(
            "Emphysema destroys alveolar septa, reducing lung elastic recoil and the radial traction that "
            "normally splints small airways open. During forced expiration, pleural pressure becomes "
            "positive and the equal-pressure point shifts toward vulnerable peripheral airways, which "
            "collapse. Pursed-lip breathing raises downstream airway pressure and delays that collapse."
        ),
        difficulty="0.59",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        14,
        stem=(
            "A patient with an aldosterone-producing adrenal adenoma has hypertension, muscle weakness, "
            "potassium 2.8 mmol/L, and high urinary potassium. After correcting hypokalemia and ensuring "
            "adequate sodium intake, which plasma profile is most likely?"
        ),
        answer="High aldosterone, suppressed renin, and low angiotensin II",
        answer_rationale=(
            "Autonomous aldosterone expands extracellular volume, and renal perfusion plus sodium "
            "retention suppresses renin and therefore angiotensin II."
        ),
        distractors=(
            (
                "High aldosterone, high renin, and high angiotensin II",
                "This pattern indicates secondary renin-driven aldosteronism rather than an adrenal adenoma.",
            ),
            (
                "Low aldosterone, high renin, and high angiotensin II",
                "This pattern may accompany deficient aldosterone action, not autonomous secretion.",
            ),
            (
                "Low aldosterone, suppressed renin, and high angiotensin II",
                "Angiotensin II generally tracks renin; high angiotensin II is inconsistent with suppressed renin.",
            ),
        ),
        explanation=(
            "Primary aldosteronism is aldosterone secretion independent of the renin-angiotensin system. "
            "Sodium retention expands effective arterial volume and suppresses juxtaglomerular renin "
            "release; angiotensin II consequently falls. The resulting high aldosterone-to-renin ratio "
            "is the screening signal, provided potassium and testing conditions are appropriate."
        ),
        difficulty="0.50",
    ),
    _item(
        15,
        stem=(
            "An enzyme is studied with and without a reversible inhibitor. Inhibitor-treated samples "
            "need more substrate to reach half-maximal velocity, but both groups approach the same "
            "maximum velocity at very high substrate concentration. Which kinetic change occurred?"
        ),
        answer="Apparent Km increased while Vmax remained unchanged",
        answer_rationale=(
            "A competitive inhibitor reduces apparent substrate affinity, so more substrate is needed "
            "for half Vmax, but excess substrate can still achieve the original Vmax."
        ),
        distractors=(
            (
                "Apparent Km decreased while Vmax remained unchanged",
                "A lower Km would mean half-maximal velocity is reached at less substrate.",
            ),
            (
                "Apparent Km remained unchanged while Vmax decreased",
                "That classic pattern fits pure noncompetitive inhibition and cannot be overcome by substrate.",
            ),
            (
                "Both apparent Km and Vmax decreased",
                "This pattern does not fit active-site competition with restoration at high substrate.",
            ),
        ),
        explanation=(
            "A reversible competitive inhibitor occupies the enzyme active site and can be displaced by "
            "sufficient substrate. The substrate concentration required to reach half Vmax therefore "
            "increases, giving a higher apparent Km, while the achievable Vmax is unchanged. This is "
            "the defining kinetic signature of competitive inhibition."
        ),
        difficulty="0.46",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        16,
        stem=(
            "A 2-day-old boy becomes lethargic and hyperventilates after feeds. Ammonia is markedly "
            "elevated, blood urea nitrogen is low, plasma citrulline is low, and urine orotic acid is "
            "high. Which urea-cycle defect best accounts for all findings?"
        ),
        answer="Ornithine transcarbamylase deficiency",
        answer_rationale=(
            "OTC deficiency blocks mitochondrial carbamoyl phosphate use; excess carbamoyl phosphate "
            "enters pyrimidine synthesis and raises urinary orotic acid."
        ),
        distractors=(
            (
                "Carbamoyl phosphate synthetase I deficiency",
                "CPS I deficiency causes hyperammonemia but does not supply excess carbamoyl phosphate for orotic acid.",
            ),
            (
                "Argininosuccinate lyase deficiency",
                "This distal defect produces a different amino-acid pattern and is not defined by low citrulline.",
            ),
            (
                "Phenylalanine hydroxylase deficiency",
                "This causes phenylketonuria rather than neonatal hyperammonemia and increased orotic acid.",
            ),
        ),
        explanation=(
            "Ornithine transcarbamylase normally combines carbamoyl phosphate with ornithine to form "
            "citrulline. Its X-linked deficiency causes low citrulline and severe hyperammonemia. "
            "Accumulated mitochondrial carbamoyl phosphate spills into cytosolic pyrimidine synthesis, "
            "producing excess orotic acid, a key distinction from CPS I deficiency."
        ),
        difficulty="0.55",
    ),
    _item(
        17,
        stem=(
            "Two days after eating fava beans, a man develops jaundice and hemoglobinuria. His smear "
            "shows bite cells. Failure to produce enough NADPH in erythrocytes most directly prevents "
            "regeneration of which protective molecule?"
        ),
        answer="Reduced glutathione",
        answer_rationale=(
            "NADPH from the pentose-phosphate pathway allows glutathione reductase to maintain reduced "
            "glutathione, which detoxifies peroxides."
        ),
        distractors=(
            (
                "Methemoglobin",
                "Methemoglobin is oxidized hemoglobin and is not the antioxidant regenerated by NADPH.",
            ),
            (
                "2,3-bisphosphoglycerate",
                "This glycolytic intermediate alters oxygen affinity but does not neutralize oxidants.",
            ),
            (
                "Carbamoyl phosphate",
                "Carbamoyl phosphate participates in urea or pyrimidine metabolism, not red-cell peroxide defense.",
            ),
        ),
        explanation=(
            "Mature erythrocytes rely on glucose-6-phosphate dehydrogenase to generate NADPH because "
            "they lack mitochondria. NADPH keeps glutathione reduced; reduced glutathione detoxifies "
            "hydrogen peroxide and other oxidants. Deficiency permits hemoglobin denaturation into "
            "Heinz bodies, which splenic macrophages remove to create bite cells."
        ),
        difficulty="0.45",
    ),
    _item(
        18,
        stem=(
            "A strict vegan has macro-ovalocytes, hypersegmented neutrophils, numb feet, and impaired "
            "position sense. Which metabolite should be elevated because adenosylcobalamin-dependent "
            "conversion cannot proceed?"
        ),
        answer="Methylmalonic acid",
        answer_rationale=(
            "Vitamin B12 is required for methylmalonyl-CoA mutase, so deficiency raises methylmalonic "
            "acid; folate deficiency does not."
        ),
        distractors=(
            (
                "Homogentisic acid",
                "This accumulates in homogentisate oxidase deficiency and causes alkaptonuria.",
            ),
            (
                "Orotic acid",
                "Orotic acid rises in selected urea-cycle or pyrimidine-pathway disorders, not cobalamin deficiency.",
            ),
            (
                "Vanillylmandelic acid",
                "VMA is a catecholamine metabolite used in evaluation of catecholamine-producing tumors.",
            ),
        ),
        explanation=(
            "Cobalamin is a cofactor for methylmalonyl-CoA mutase, which converts methylmalonyl-CoA to "
            "succinyl-CoA. Deficiency therefore elevates methylmalonic acid. Both folate and B12 "
            "deficiency can elevate homocysteine and produce megaloblastosis, but methylmalonic acid "
            "elevation and neurologic dysfunction favor vitamin B12 deficiency."
        ),
        difficulty="0.42",
    ),
    _item(
        19,
        stem=(
            "A child has hyperphenylalaninemia despite a normal PAH gene. Testing reveals deficient "
            "dihydropteridine reductase activity, preventing regeneration of the reducing cofactor used "
            "by phenylalanine hydroxylase. Which cofactor is deficient?"
        ),
        answer="Tetrahydrobiopterin",
        answer_rationale=(
            "Tetrahydrobiopterin, or BH4, donates reducing equivalents to phenylalanine hydroxylase and "
            "is regenerated by dihydropteridine reductase."
        ),
        distractors=(
            (
                "Pyridoxal phosphate",
                "Vitamin B6 supports transamination and decarboxylation, not PAH hydroxylation.",
            ),
            (
                "Tetrahydrofolate",
                "Folate transfers one-carbon units but is not the PAH reducing cofactor.",
            ),
            (
                "Thiamine pyrophosphate",
                "Thiamine supports oxidative decarboxylation and transketolase reactions.",
            ),
        ),
        explanation=(
            "Phenylalanine hydroxylase converts phenylalanine to tyrosine using tetrahydrobiopterin "
            "(BH4), oxygen, and iron. BH4 is oxidized during the reaction and regenerated through "
            "dihydropteridine reductase. A regeneration defect can therefore produce hyperphenylalaninemia "
            "even when the PAH enzyme itself is structurally normal."
        ),
        difficulty="0.51",
    ),
    _item(
        20,
        stem=(
            "A man with a 43-repeat pathogenic HTT allele develops chorea in middle age. His daughter "
            "inherits a 52-repeat allele and develops symptoms much earlier. Which molecular event "
            "during transmission best explains the age shift?"
        ),
        answer="Expansion of an unstable CAG trinucleotide repeat in the paternal germline",
        answer_rationale=(
            "Huntington anticipation reflects intergenerational CAG expansion, which is particularly "
            "associated with transmission through the father."
        ),
        distractors=(
            (
                "Progressive methylation of the maternal allele",
                "Huntington disease is not caused by maternal imprinting or progressive allele silencing.",
            ),
            (
                "Mitotic loss of the normal chromosome 4 in every neuron",
                "The disorder is autosomal dominant and does not require a tumor-suppressor-style second hit.",
            ),
            (
                "Contraction of the CAG repeat during oogenesis",
                "Contraction would reduce repeat length and would not explain earlier disease in this offspring.",
            ),
        ),
        explanation=(
            "The HTT polyglutamine tract is encoded by an unstable CAG repeat. Repeat expansion during "
            "gametogenesis can create a longer allele in the next generation, and longer pathogenic "
            "repeats generally correlate with earlier onset. Large expansions and pronounced "
            "anticipation are especially associated with paternal transmission."
        ),
        difficulty="0.49",
    ),
    _item(
        21,
        stem=(
            "A woman with a pathogenic mitochondrial variant has two children: one has severe "
            "encephalopathy and the other only exercise intolerance. Both inherited the variant. Which "
            "property best explains their different organ involvement and severity?"
        ),
        answer="Different tissue proportions of mutant and normal mitochondrial genomes",
        answer_rationale=(
            "Replicative segregation creates variable heteroplasmy; symptoms appear when mutant load "
            "exceeds a tissue-specific bioenergetic threshold."
        ),
        distractors=(
            (
                "X-chromosome inactivation in affected sons",
                "Mitochondrial DNA is maternally inherited and is not subject to X inactivation.",
            ),
            (
                "A required somatic second hit in both mitochondrial alleles",
                "Mitochondrial disorders do not follow the classic diploid tumor-suppressor two-hit model.",
            ),
            (
                "Paternal imprinting of the mitochondrial chromosome",
                "Human mitochondrial inheritance is maternal; paternal imprinting does not produce this variability.",
            ),
        ),
        explanation=(
            "Cells can contain mixtures of wild-type and mutant mitochondrial DNA, termed heteroplasmy. "
            "Random replicative segregation changes the mutant fraction among oocytes, children, and "
            "tissues. Clinical dysfunction appears only after mutant load crosses a tissue-specific "
            "energy threshold, accounting for marked variability despite the same named variant."
        ),
        difficulty="0.52",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        22,
        stem=(
            "A drug is given orally as a 200-mg dose and produces an AUC of 80 mg.h/L. A separate "
            "100-mg intravenous dose produces an AUC of 100 mg.h/L in the same patient. Assuming "
            "linear pharmacokinetics, what is its absolute oral bioavailability?"
        ),
        answer="40%",
        answer_rationale=(
            "Dose-normalized absolute bioavailability is (AUC oral x dose IV) / (AUC IV x dose oral), "
            "which equals (80 x 100) / (100 x 200) = 0.40."
        ),
        distractors=(
            (
                "20%",
                "This incorrectly applies an additional twofold dose correction to the oral AUC.",
            ),
            ("50%", "This is the IV-to-oral dose ratio alone and ignores the observed AUC values."),
            (
                "80%",
                "This compares the raw AUCs without correcting for the unequal administered doses.",
            ),
        ),
        explanation=(
            "Absolute bioavailability compares systemic exposure after an extravascular dose with "
            "dose-normalized exposure after intravenous administration. F = (AUCpo/Dosepo) / "
            "(AUCiv/Doseiv) = (80/200) / (100/100) = 0.40, or 40%. Raw AUC comparison alone is invalid "
            "because the oral and intravenous doses differ."
        ),
        difficulty="0.58",
        seconds=80,
        style=QuestionStyle.CALCULATION,
        cognitive=CognitiveLevel.APPLICATION,
    ),
    _item(
        23,
        stem=(
            "A medicine with first-order elimination and an 8-hour half-life is begun by constant "
            "infusion. No loading dose is used. Approximately when will its concentration first reach "
            "87.5% of the eventual steady-state value?"
        ),
        answer="24 hours",
        answer_rationale=(
            "The remaining gap halves each half-life: 50%, 75%, then 87.5% after three half-lives, "
            "which is 3 x 8 = 24 hours."
        ),
        distractors=(
            ("8 hours", "One half-life produces approximately 50%, not 87.5%, of steady state."),
            ("16 hours", "Two half-lives produce approximately 75% of steady state."),
            (
                "40 hours",
                "Five half-lives produce more than 95%; this is later than the stated target.",
            ),
        ),
        explanation=(
            "With first-order elimination, the fraction of the steady-state concentration attained "
            "after n half-lives is 1 - (1/2)^n. At three half-lives the fraction is 1 - 1/8 = 7/8, "
            "or 87.5%. The infusion rate changes the plateau concentration, but the elimination half-"
            "life determines how quickly that plateau is approached."
        ),
        difficulty="0.48",
        seconds=70,
        style=QuestionStyle.CALCULATION,
    ),
    _item(
        24,
        stem=(
            "A patient taking a high-efficacy mu-opioid agonist receives buprenorphine too soon and "
            "develops abrupt withdrawal as the original drug is displaced from receptors. Which "
            "property of buprenorphine explains the fall in receptor-mediated effect?"
        ),
        answer="High receptor affinity but lower intrinsic efficacy than the full agonist",
        answer_rationale=(
            "A partial agonist can occupy receptors avidly yet generate a smaller response per occupied "
            "receptor, reducing net effect when it displaces a full agonist."
        ),
        distractors=(
            (
                "High receptor affinity with zero intrinsic efficacy",
                "That combination describes a high-affinity antagonist; buprenorphine retains partial agonist efficacy.",
            ),
            (
                "Low receptor affinity with efficacy equal to the full agonist",
                "Low affinity would not support avid displacement, and equal efficacy would not lower signaling after occupancy.",
            ),
            (
                "Positive allosteric enhancement of the full agonist",
                "Positive allosteric modulation would increase, rather than abruptly reduce, full-agonist signaling.",
            ),
        ),
        explanation=(
            "Partial agonists have affinity for a receptor but lower intrinsic efficacy than full "
            "agonists. Buprenorphine's high mu-receptor affinity allows it to displace a full agonist; "
            "because each occupied receptor then produces less signaling, the aggregate response can "
            "fall and precipitated withdrawal can occur. In the absence of a full agonist, it still "
            "produces agonist activity."
        ),
        difficulty="0.56",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        25,
        stem=(
            "A pesticide sprayer arrives with pinpoint pupils, copious oral and bronchial secretions, "
            "bradycardia, diarrhea, and muscle fasciculations. Oxygen and airway support are underway. "
            "Which drug should be repeatedly dosed until bronchial secretions and wheeze improve?"
        ),
        answer="Atropine",
        answer_rationale=(
            "Atropine competitively blocks muscarinic acetylcholine receptors and is titrated to the "
            "life-threatening pulmonary muscarinic findings."
        ),
        distractors=(
            (
                "Neostigmine",
                "Additional acetylcholinesterase inhibition would intensify the cholinergic toxidrome.",
            ),
            (
                "Pralidoxime",
                "Pralidoxime is an important adjunct that reactivates acetylcholinesterase, but it is not the drug rapidly titrated to drying of pulmonary secretions.",
            ),
            (
                "Diazepam",
                "A benzodiazepine can control seizures or severe agitation but does not reverse bronchorrhea and bronchospasm.",
            ),
        ),
        explanation=(
            "Organophosphates inhibit acetylcholinesterase and produce muscarinic, nicotinic, and central "
            "toxicity. Atropine rapidly antagonizes muscarinic effects and should be repeated, often in "
            "escalating doses, until bronchorrhea and bronchospasm resolve. Pralidoxime is also important "
            "to reactivate acetylcholinesterase before aging, particularly for nicotinic weakness, but "
            "it does not replace immediate atropinization."
        ),
        difficulty="0.40",
    ),
    _item(
        26,
        stem=(
            "An adult presents 9 hours after intentionally swallowing an uncertain but potentially "
            "toxic quantity of acetaminophen. The laboratory reports that a reliable concentration "
            "will be delayed for 3 hours. What should be done now?"
        ),
        answer="Begin N-acetylcysteine immediately while awaiting the concentration",
        answer_rationale=(
            "When a potentially toxic ingestion presents beyond 8 hours and results are delayed, NAC "
            "should not be postponed because benefit is greatest when started early."
        ),
        distractors=(
            (
                "Wait for the concentration before giving any antidote",
                "Waiting would extend treatment beyond the optimal early window without clinical benefit.",
            ),
            (
                "Give fomepizole alone and discharge after observation",
                "Fomepizole is established therapy for toxic alcohols, not routine monotherapy here.",
            ),
            (
                "Use activated charcoal as the sole treatment at 9 hours",
                "Charcoal this late is not a substitute for NAC after a potentially hepatotoxic ingestion.",
            ),
        ),
        explanation=(
            "N-acetylcysteine replenishes glutathione and supports detoxification of the reactive "
            "acetaminophen metabolite NAPQI. Its protection is strongest when begun within 8 hours, but "
            "it remains useful later. If presentation is after 8 hours and the level cannot be obtained "
            "promptly, treatment should begin empirically and can be reassessed when concentrations and "
            "liver tests return."
        ),
        difficulty="0.47",
    ),
    _item(
        27,
        stem=(
            "Six days after starting heparin, a postoperative patient's platelet count falls from "
            "260,000 to 95,000/microliter and a painful new femoral-vein thrombosis is found. The 4Ts "
            "score is high. Which immediate regimen is most appropriate?"
        ),
        answer="Stop every heparin source and begin therapeutic argatroban",
        answer_rationale=(
            "High-probability HIT with thrombosis requires complete heparin cessation plus prompt "
            "therapeutic anticoagulation using a non-heparin agent such as argatroban."
        ),
        distractors=(
            (
                "Continue heparin until the immunoassay is positive",
                "Ongoing heparin exposure can drive further thrombosis and should not await confirmation.",
            ),
            (
                "Replace unfractionated heparin with low-molecular-weight heparin",
                "HIT antibodies cross-react with heparin products, so LMWH is not a safe substitute.",
            ),
            (
                "Stop heparin and start warfarin alone immediately",
                "Early warfarin monotherapy can worsen thrombosis through rapid protein C depletion.",
            ),
        ),
        explanation=(
            "The timing, greater than 50% platelet fall, and new thrombosis create a high probability of "
            "immune heparin-induced thrombocytopenia. All heparin, including flushes, must stop, but "
            "cessation alone is inadequate because thrombin generation persists. A therapeutic non-"
            "heparin anticoagulant such as argatroban should begin while confirmatory tests are pending; "
            "warfarin is deferred until platelet recovery."
        ),
        difficulty="0.57",
    ),
    _item(
        28,
        stem=(
            "A patient develops a troublesome nonproductive cough after lisinopril. It resolves after "
            "the medicine is replaced by an angiotensin-receptor blocker. Reduced enzymatic degradation "
            "of which peptide most directly contributed to the cough?"
        ),
        answer="Bradykinin",
        answer_rationale=(
            "Angiotensin-converting enzyme, also called kininase II, normally degrades bradykinin; ACE "
            "inhibition allows it to accumulate in the respiratory tract."
        ),
        distractors=(
            (
                "Angiotensin II",
                "ACE inhibition lowers angiotensin II rather than causing it to accumulate.",
            ),
            (
                "Aldosterone",
                "Aldosterone is reduced by RAAS blockade and does not mediate the characteristic dry cough.",
            ),
            (
                "Endothelin-1",
                "Endothelin is a vasoconstrictor but is not the primary kininase-II substrate implicated here.",
            ),
        ),
        explanation=(
            "ACE converts angiotensin I to angiotensin II and also degrades bradykinin and related "
            "peptides. ACE inhibition therefore increases bradykinin signaling, which can irritate "
            "airways and cause a dry cough or, less commonly, angioedema. Angiotensin-receptor blockers "
            "do not inhibit bradykinin breakdown and are less likely to cause this effect."
        ),
        difficulty="0.36",
    ),
    _item(
        29,
        stem=(
            "A patient on gentamicin has a sudden reduction in creatinine clearance. The organism has "
            "no acceptable alternative susceptibility, and measured aminoglycoside concentrations show "
            "slow elimination. Which dosing response best limits accumulation while preserving therapy?"
        ),
        answer="Extend the dosing interval and individualize subsequent doses using measured levels",
        answer_rationale=(
            "Gentamicin is predominantly renally eliminated; reduced clearance prolongs its half-life, "
            "so interval and exposure should be adjusted with concentration monitoring."
        ),
        distractors=(
            (
                "Shorten the interval because renal failure lowers tissue penetration",
                "More frequent dosing would increase accumulation when elimination has slowed.",
            ),
            (
                "Double each dose to induce hepatic metabolism",
                "Gentamicin is not cleared by inducible hepatic metabolism, and doubling worsens toxicity risk.",
            ),
            (
                "Keep the regimen unchanged because aminoglycoside clearance is biliary",
                "Aminoglycosides are chiefly cleared by glomerular filtration, not bile.",
            ),
        ),
        explanation=(
            "Gentamicin is eliminated primarily through glomerular filtration. Acute renal impairment "
            "reduces clearance, prolongs the elimination half-life, and raises the risk of nephrotoxicity "
            "and ototoxicity from accumulation. When therapy must continue, subsequent dosing should be "
            "held or spaced and individualized using renal function and measured concentrations rather "
            "than simply preserving the prior schedule."
        ),
        difficulty="0.55",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        30,
        stem=(
            "A patient whose INR was stable on warfarin is prescribed trimethoprim-sulfamethoxazole for "
            "a urinary infection. Four days later the INR is 6.2. Which pharmacokinetic interaction is "
            "most directly responsible for potentiating the more active warfarin enantiomer?"
        ),
        answer="Inhibition of CYP2C9-mediated S-warfarin metabolism",
        answer_rationale=(
            "Sulfamethoxazole inhibits CYP2C9, decreasing clearance of the more potent S-warfarin "
            "enantiomer and increasing anticoagulant exposure."
        ),
        distractors=(
            (
                "Induction of CYP2C9-mediated S-warfarin metabolism",
                "Enzyme induction would increase clearance and usually reduce rather than raise the INR.",
            ),
            (
                "Increased renal secretion of unchanged warfarin",
                "Warfarin is hepatically metabolized; enhanced renal secretion would not explain accumulation.",
            ),
            (
                "Activation of vitamin K epoxide reductase",
                "Activation of the warfarin target would counter anticoagulation rather than potentiate it.",
            ),
        ),
        explanation=(
            "The S enantiomer contributes substantially to warfarin's anticoagulant effect and is "
            "metabolized mainly by CYP2C9. Trimethoprim-sulfamethoxazole can inhibit this pathway, raising "
            "warfarin exposure and INR; reduced vitamin K production by gut flora may add to the effect. "
            "The combination requires anticipatory dose review and close INR monitoring."
        ),
        difficulty="0.60",
    ),
    _item(
        31,
        stem=(
            "A toddler swallows a grandparent's glipizide. Dextrose corrects the first low glucose, but "
            "hypoglycemia recurs twice with high insulin and C-peptide concentrations. Which adjunct most "
            "directly prevents further episodes?"
        ),
        answer="Octreotide",
        answer_rationale=(
            "The somatostatin analogue suppresses pancreatic insulin secretion and interrupts the cycle "
            "of sulfonylurea-driven insulin release after dextrose."
        ),
        distractors=(
            (
                "Repeated intravenous dextrose boluses without an insulin-suppressing drug",
                "Dextrose corrects glucose transiently but can provoke more insulin release and recurrent hypoglycemia.",
            ),
            (
                "Intramuscular glucagon as the sole preventive therapy",
                "Glucagon can transiently mobilize hepatic glucose but does not stop sulfonylurea-driven insulin release and may stimulate further secretion.",
            ),
            (
                "Hydrocortisone as a specific sulfonylurea antidote",
                "Glucocorticoids are not a specific or reliably rapid means of suppressing sulfonylurea-stimulated insulin secretion.",
            ),
        ),
        explanation=(
            "Sulfonylureas close beta-cell ATP-sensitive potassium channels and drive insulin secretion. "
            "A dextrose bolus corrects glucose transiently but can provide another stimulus for insulin "
            "release, causing rebound hypoglycemia. Octreotide suppresses pancreatic insulin secretion "
            "and, with monitored glucose support, is the specific adjunct for recurrent sulfonylurea "
            "hypoglycemia."
        ),
        difficulty="0.51",
    ),
    _item(
        32,
        stem=(
            "During an epidural test dose, a patient reports metallic taste and tinnitus, then has a "
            "seizure followed by severe hypotension and ventricular arrhythmia. Advanced life support "
            "for suspected bupivacaine systemic toxicity has begun. Which additional treatment is most "
            "specific?"
        ),
        answer="Intravenous 20% lipid emulsion",
        answer_rationale=(
            "Lipid emulsion is recommended early in severe local-anesthetic systemic toxicity and can "
            "sequester lipophilic bupivacaine while supporting cardiovascular recovery."
        ),
        distractors=(
            (
                "Repeated standard 1-mg epinephrine boluses as the specific antidote",
                "Resuscitation may require small epinephrine doses, but large standard boluses can worsen arrhythmia and are not the specific therapy for local-anesthetic toxicity.",
            ),
            (
                "Immediate hemodialysis to clear circulating bupivacaine",
                "Bupivacaine is highly protein bound and lipophilic, so conventional hemodialysis is not an effective rapid antidotal strategy.",
            ),
            (
                "Vasopressin for local-anesthetic-associated cardiovascular collapse",
                "Current local-anesthetic toxicity resuscitation guidance advises avoiding vasopressin because it can impair recovery.",
            ),
        ),
        explanation=(
            "Early neurologic symptoms followed by seizures, cardiovascular collapse, and dysrhythmia "
            "after bupivacaine exposure indicate local-anesthetic systemic toxicity. Airway, seizure, "
            "and modified resuscitation measures remain essential. Intravenous lipid emulsion should be "
            "administered promptly in severe toxicity; highly lipophilic bupivacaine partitions into the "
            "lipid phase and myocardial substrate delivery may also improve."
        ),
        difficulty="0.48",
    ),
    _item(
        33,
        stem=(
            "An ICU patient receiving intermittent vancomycin becomes oliguric. The serum creatinine has "
            "doubled, and a concentration drawn immediately before the planned dose remains markedly "
            "supratherapeutic. The infection still requires vancomycin. What is the safest next step?"
        ),
        answer="Withhold the planned dose, repeat concentrations, and redose only when exposure permits",
        answer_rationale=(
            "Acute kidney injury makes clearance unstable; a high pre-dose concentration demonstrates "
            "residual exposure, so automatic scheduled redosing risks further accumulation."
        ),
        distractors=(
            (
                "Give the full dose early because oliguria lowers tissue concentrations",
                "Oliguria reduces renal elimination and makes accumulation, not underexposure, more likely.",
            ),
            (
                "Double the dose but shorten the infusion to improve killing",
                "Both a larger dose and rapid infusion increase toxicity risk in a patient already overexposed.",
            ),
            (
                "Continue unchanged because vancomycin is eliminated mainly by the liver",
                "Vancomycin clearance is predominantly renal and changes substantially with kidney injury.",
            ),
        ),
        explanation=(
            "Vancomycin is largely cleared by the kidneys. During evolving acute kidney injury, a prior "
            "nomogram or fixed interval may no longer predict exposure. A markedly high pre-dose level "
            "means drug remains in the body, so the next dose should be withheld and concentrations plus "
            "renal trajectory reassessed. Redosing can then be individualized using level- or AUC-guided "
            "monitoring while maintaining necessary antimicrobial therapy."
        ),
        difficulty="0.59",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        34,
        stem=(
            "After removal of a trophic hormone, an involuting gland contains isolated small cells with "
            "condensed chromatin and intact membranes. The cells fragment into bodies that macrophages "
            "remove without a neutrophilic infiltrate. Which form of cell death is this?"
        ),
        answer="Apoptosis",
        answer_rationale=(
            "Programmed caspase-mediated death produces cell shrinkage, chromatin condensation, membrane-"
            "bound apoptotic bodies, and rapid noninflammatory phagocytosis."
        ),
        distractors=(
            (
                "Coagulative necrosis",
                "Coagulative necrosis affects contiguous groups, disrupts membranes, and provokes inflammation.",
            ),
            (
                "Liquefactive necrosis",
                "Liquefaction entails enzymatic tissue digestion and inflammatory debris, not tidy apoptotic bodies.",
            ),
            (
                "Fat necrosis",
                "Fat necrosis features lipase-mediated adipocyte injury and saponification rather than this morphology.",
            ),
        ),
        explanation=(
            "Apoptosis is an energy-dependent, caspase-mediated process that removes individual cells. "
            "Cells shrink, chromatin condenses and fragments, and the intact membrane forms apoptotic "
            "bodies exposing phagocytic signals. Rapid clearance prevents leakage of intracellular "
            "contents, so inflammation is minimal or absent, unlike the membrane disruption of necrosis."
        ),
        difficulty="0.39",
    ),
    _item(
        35,
        stem=(
            "Intravital microscopy of an inflamed venule shows neutrophils repeatedly attaching and "
            "detaching as they move slowly along the endothelial surface. Blocking which molecule family "
            "would most directly abolish this low-affinity rolling phase?"
        ),
        answer="Selectins",
        answer_rationale=(
            "Endothelial E- and P-selectin interactions with leukocyte carbohydrate ligands mediate the "
            "transient tethering responsible for rolling."
        ),
        distractors=(
            (
                "Beta-2 integrins",
                "Activated leukocyte integrins mediate firm adhesion after rolling rather than transient tethering.",
            ),
            (
                "PECAM-1",
                "PECAM-1 participates chiefly in transmigration through endothelial junctions.",
            ),
            (
                "Type IV collagen",
                "Basement-membrane collagen is not the inducible endothelial adhesion family for rolling.",
            ),
        ),
        explanation=(
            "Leukocyte recruitment proceeds through margination, rolling, firm adhesion, and transmigration. "
            "Rolling depends on rapidly forming and breaking selectin-carbohydrate bonds: activated "
            "endothelium expresses E- and P-selectin, while leukocytes carry relevant ligands. Chemokine-"
            "activated beta-2 integrins then bind ICAM molecules for firm adhesion; PECAM-1 helps diapedesis."
        ),
        difficulty="0.46",
    ),
    _item(
        36,
        stem=(
            "A menstruating patient reports pica and fatigue. Hemoglobin is 8.9 g/dL, MCV is 68 fL, and "
            "the blood film is hypochromic with anisopoikilocytosis. Which iron profile most strongly "
            "supports depletion of body iron stores?"
        ),
        answer="Low ferritin, low serum iron, high TIBC, and low transferrin saturation",
        answer_rationale=(
            "Iron deficiency depletes ferritin and circulating iron while hepatic transferrin production "
            "raises TIBC; saturation consequently falls."
        ),
        distractors=(
            (
                "High ferritin, low serum iron, low TIBC, and low saturation",
                "This iron-sequestration pattern is more typical of anemia of chronic inflammation.",
            ),
            (
                "High ferritin, high serum iron, normal TIBC, and high saturation",
                "This suggests iron loading or a sideroblastic process rather than depleted stores.",
            ),
            (
                "Normal ferritin, normal serum iron, normal TIBC, and normal saturation",
                "Normal iron indices with marked microcytosis would prompt consideration of thalassemia trait.",
            ),
        ),
        explanation=(
            "Ferritin reflects iron stores and is typically the earliest routine marker to fall in true "
            "iron deficiency, although inflammation can raise it. Serum iron decreases, the liver "
            "produces more transferrin so TIBC rises, and transferrin saturation becomes low. Chronic "
            "inflammation differs because hepcidin-driven sequestration is accompanied by low TIBC and "
            "normal or increased ferritin."
        ),
        difficulty="0.45",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        37,
        stem=(
            "A child develops edema and heavy selective albuminuria shortly after immunization. Serum "
            "complement is normal; light microscopy shows no important abnormality, and immunofluorescence "
            "shows no deposits. Which ultrastructural lesion is expected?"
        ),
        answer="Diffuse effacement of podocyte foot processes",
        answer_rationale=(
            "Minimal change disease is defined ultrastructurally by widespread podocyte foot-process "
            "effacement despite normal light microscopy and negative immunofluorescence."
        ),
        distractors=(
            (
                "Subepithelial immune deposits with basement-membrane spikes",
                "This is the electron-microscopic pattern of membranous nephropathy.",
            ),
            (
                "Subendothelial deposits with duplication of the capillary wall",
                "This pattern suggests membranoproliferative injury rather than minimal change disease.",
            ),
            (
                "Linear IgG deposition along glomerular basement membranes",
                "Linear staining is an immunofluorescence feature of anti-GBM disease, not this case.",
            ),
        ),
        explanation=(
            "The pediatric steroid-responsive nephrotic presentation, selective albuminuria, normal "
            "complement, bland light microscopy, and negative immunofluorescence identify minimal change "
            "disease. Electron microscopy reveals diffuse fusion or effacement of podocyte foot processes. "
            "The lesion reflects podocyte dysfunction rather than immune-complex deposition."
        ),
        difficulty="0.43",
    ),
    _item(
        38,
        stem=(
            "A 16-year-old with thousands of colorectal adenomas undergoes prophylactic colectomy. The "
            "same phenotype affected the patient's father. Which inherited molecular lesion most likely "
            "initiated beta-catenin dysregulation in the colonic epithelium?"
        ),
        answer="Loss-of-function mutation in APC",
        answer_rationale=(
            "Germline APC loss causes familial adenomatous polyposis and permits beta-catenin accumulation "
            "after loss of the remaining normal allele."
        ),
        distractors=(
            (
                "Activating mutation in RET",
                "RET activation is associated with multiple endocrine neoplasia type 2, not diffuse colonic polyposis.",
            ),
            (
                "Germline mutation in VHL",
                "VHL disease predisposes to clear-cell renal carcinoma and vascular tumors, not FAP.",
            ),
            (
                "BCR::ABL1 fusion",
                "This tyrosine-kinase fusion drives chronic myeloid leukemia rather than colorectal adenomas.",
            ),
        ),
        explanation=(
            "Familial adenomatous polyposis is an autosomal-dominant cancer-predisposition syndrome caused "
            "by a germline loss-of-function APC variant. APC is part of the destruction complex that "
            "restrains beta-catenin. Somatic loss of the remaining allele permits WNT-pathway activation "
            "and initiates conventional adenoma formation, with near-certain colorectal cancer risk "
            "without preventive management."
        ),
        difficulty="0.49",
    ),
    _item(
        39,
        stem=(
            "A breast carcinoma has an immunohistochemistry score of 3+ for complete intense membrane "
            "staining. In-situ hybridization shows numerous ERBB2 signals relative to the chromosome-17 "
            "control probe. Which genomic event is demonstrated?"
        ),
        answer="ERBB2 gene amplification",
        answer_rationale=(
            "An increased ERBB2-to-control signal ratio directly demonstrates extra gene copies, which "
            "drive HER2 protein overexpression at the cell membrane."
        ),
        distractors=(
            (
                "Balanced ERBB2 translocation without copy gain",
                "A balanced rearrangement would not produce clustered excess ERBB2 probe signals.",
            ),
            (
                "Biallelic ERBB2 promoter methylation",
                "Promoter methylation generally reduces expression and would not explain strong membrane staining.",
            ),
            (
                "Deletion of the ERBB2 locus",
                "Deletion would lower signal number and protein expression, the opposite of the findings.",
            ),
        ),
        explanation=(
            "HER2-positive breast cancers commonly contain amplification of ERBB2 on chromosome 17. "
            "Additional gene copies lead to receptor overexpression, seen as uniform intense complete "
            "membrane staining by immunohistochemistry. In-situ hybridization confirms copy-number gain "
            "relative to a chromosome-control probe and can guide HER2-targeted therapy."
        ),
        difficulty="0.47",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        40,
        stem=(
            "A lateral cervical lymph node in a young adult contains metastatic thyroid-type cells and "
            "laminated calcifications. The cells have optically clear overlapping nuclei, longitudinal "
            "grooves, and cytoplasmic pseudoinclusions. What is the primary diagnosis?"
        ),
        answer="Papillary thyroid carcinoma",
        answer_rationale=(
            "Papillary thyroid carcinoma is identified by its characteristic nuclear clearing, grooves, "
            "intranuclear cytoplasmic inclusions, and often psammoma bodies."
        ),
        distractors=(
            (
                "Follicular thyroid carcinoma",
                "Follicular carcinoma is diagnosed by capsular or vascular invasion, not papillary-type nuclei.",
            ),
            (
                "Medullary thyroid carcinoma",
                "Medullary carcinoma arises from C cells and commonly shows calcitonin and stromal amyloid.",
            ),
            (
                "Poorly differentiated thyroid carcinoma",
                "Poorly differentiated carcinoma typically has solid, trabecular, or insular growth and lacks the full classic papillary nuclear constellation.",
            ),
        ),
        explanation=(
            "Papillary thyroid carcinoma is defined primarily by nuclear morphology: optically clear or "
            "'Orphan Annie eye' nuclei, overlap, grooves, and intranuclear cytoplasmic pseudoinclusions. "
            "Psammoma bodies may be present, and lymphatic spread to cervical nodes is common. Follicular "
            "architecture is not required when the diagnostic nuclear features are present."
        ),
        difficulty="0.41",
    ),
    _item(
        41,
        stem=(
            "A young woman with an anterior mediastinal mass has a lymph-node biopsy containing rare "
            "large atypical cells in a polymorphous inflammatory background. The atypical cells are "
            "CD30 positive, CD15 positive, and only weakly PAX5 positive. Which diagnosis fits this "
            "immunophenotype?"
        ),
        answer="Classical Hodgkin lymphoma",
        answer_rationale=(
            "Classical Hodgkin Reed-Sternberg cells characteristically express CD30 and often CD15, with "
            "weak B-cell transcription factor PAX5 expression."
        ),
        distractors=(
            (
                "Nodular lymphocyte-predominant Hodgkin lymphoma",
                "LP cells usually express strong B-cell markers such as CD20 and BCL6 and lack CD15/CD30.",
            ),
            (
                "Anaplastic large-cell lymphoma",
                "This may be CD30 positive but is a T/null-cell neoplasm and does not show the classic weak-PAX5 profile.",
            ),
            (
                "Diffuse large B-cell lymphoma",
                "DLBCL generally retains strong pan-B-cell marker expression rather than the stated phenotype.",
            ),
        ),
        explanation=(
            "Classical Hodgkin lymphoma contains a minority of neoplastic Reed-Sternberg cells amid a "
            "large reactive inflammatory background. Those cells characteristically show strong CD30, "
            "frequent CD15, and dim PAX5 reflecting crippled B-cell identity. A young woman with a "
            "mediastinal mass also fits the common nodular-sclerosis subtype of classical Hodgkin lymphoma."
        ),
        difficulty="0.56",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        42,
        stem=(
            "Macrophages surrounding persistent mycobacterial antigen have become epithelioid histiocytes "
            "and multinucleated giant cells. A nearby Th1 lymphocyte signal maintains their classical "
            "microbicidal activation. Which cytokine provides that signal?"
        ),
        answer="Interferon-gamma",
        answer_rationale=(
            "Th1-derived interferon-gamma is the central signal for classical macrophage activation and "
            "supports organization and persistence of granulomatous inflammation."
        ),
        distractors=(
            (
                "Interleukin-4",
                "IL-4 promotes Th2 differentiation and alternative macrophage activation rather than classical activation.",
            ),
            (
                "Interleukin-10",
                "IL-10 is anti-inflammatory and suppresses macrophage and Th1 responses.",
            ),
            (
                "Interleukin-17",
                "IL-17 is a Th17 effector that chiefly promotes chemokine production and neutrophil recruitment, not classical macrophage activation.",
            ),
        ),
        explanation=(
            "Persistent poorly degradable organisms induce a Th1 response. Macrophage IL-12 promotes Th1 "
            "differentiation, and Th1 cells secrete interferon-gamma, which classically activates "
            "macrophages, enhances killing, and supports conversion into epithelioid cells and giant "
            "cells. TNF also helps maintain granuloma structure, but interferon-gamma is the key classical "
            "activation signal asked for here."
        ),
        difficulty="0.44",
    ),
    _item(
        43,
        stem=(
            "A patient with long-standing plasma-cell dyscrasia develops restrictive cardiomyopathy and "
            "nephrotic proteinuria. Biopsy shows extracellular amorphous eosinophilic material. Which "
            "stain-and-optics combination would specifically establish amyloid?"
        ),
        answer="Congo red positivity with apple-green birefringence under polarized light",
        answer_rationale=(
            "Congo red aligns with the cross-beta-sheet fibrils of amyloid, producing characteristic "
            "apple-green birefringence when examined with polarized light."
        ),
        distractors=(
            (
                "Prussian blue positivity with coarse blue granules",
                "Prussian blue identifies iron or hemosiderin rather than amyloid fibrils.",
            ),
            (
                "Periodic acid-Schiff positivity abolished by diastase",
                "Diastase-sensitive PAS material indicates glycogen, not amyloid.",
            ),
            (
                "Ziehl-Neelsen positivity with red bacilli",
                "Ziehl-Neelsen staining identifies acid-fast organisms, not extracellular protein deposits.",
            ),
        ),
        explanation=(
            "Amyloid consists of misfolded proteins arranged in cross-beta-sheet fibrils. Congo red binds "
            "this ordered structure; under polarized light the aligned dye-fibril complexes show apple-"
            "green birefringence. Routine eosinophilic appearance is not specific because hyaline, collagen, "
            "and other extracellular materials can look similar on hematoxylin-eosin sections."
        ),
        difficulty="0.38",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        44,
        stem=(
            "Soon after placental abruption, a patient develops diffuse oozing, ecchymoses, and renal "
            "ischemia. Which laboratory set best reflects simultaneous systemic coagulation activation "
            "and consumption of platelets and clotting factors?"
        ),
        answer="Low platelets, prolonged PT and aPTT, low fibrinogen, and high D-dimer",
        answer_rationale=(
            "DIC consumes platelets and coagulation factors while secondary fibrinolysis depletes "
            "fibrinogen and raises fibrin-degradation products such as D-dimer."
        ),
        distractors=(
            (
                "Normal platelets, isolated prolonged bleeding time, and normal D-dimer",
                "This does not show systemic fibrin formation or consumption coagulopathy.",
            ),
            (
                "High platelets, shortened PT and aPTT, high fibrinogen, and low D-dimer",
                "Every direction is opposite to the typical consumptive DIC pattern.",
            ),
            (
                "Low platelets with normal PT, normal aPTT, and normal fibrinogen",
                "Isolated platelet consumption may occur in microangiopathy, but it lacks the factor consumption of DIC.",
            ),
        ),
        explanation=(
            "Disseminated intravascular coagulation generates thrombin and fibrin throughout the "
            "microvasculature, causing ischemia while consuming platelets and coagulation factors. PT and "
            "aPTT are commonly prolonged, fibrinogen falls, and fibrinolysis of widespread cross-linked "
            "fibrin produces a high D-dimer. Schistocytes may accompany the mechanical microangiopathic "
            "injury."
        ),
        difficulty="0.50",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        45,
        stem=(
            "An unconscious group-B trauma patient is mistakenly given group-A red cells. Within minutes "
            "the patient becomes hypotensive and passes red-brown urine. Which recipient immune event "
            "drives the immediate intravascular destruction?"
        ),
        answer="Preformed anti-A IgM activates complement on donor erythrocytes",
        answer_rationale=(
            "A group-B recipient's naturally occurring anti-A is predominantly IgM and efficiently "
            "triggers complement, causing rapid intravascular donor-cell lysis."
        ),
        distractors=(
            (
                "An anamnestic anti-Jka response develops and causes delayed splenic clearance",
                "A Kidd-system anamnestic response causes a delayed reaction rather than minute-scale ABO intravascular hemolysis.",
            ),
            (
                "Preformed recipient IgG against a minor antigen causes splenic phagocytosis",
                "IgG-mediated extravascular clearance does not best explain the immediate complement-driven ABO reaction.",
            ),
            (
                "Residual donor anti-B attacks the recipient's own erythrocytes",
                "That would be a donor-antibody minor incompatibility, not the recipient anti-A destruction of transfused group-A cells asked for here.",
            ),
        ),
        explanation=(
            "A group-B recipient already has naturally occurring anti-A, predominantly IgM. Transfused "
            "group-A erythrocytes are immediately coated by anti-A, which efficiently activates "
            "the classical complement cascade and causes intravascular hemolysis. Free hemoglobin, "
            "anaphylatoxins, and inflammatory mediators account for hemoglobinuria, fever, hypotension, "
            "kidney injury, and possible DIC."
        ),
        difficulty="0.47",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        46,
        stem=(
            "A child whose mother had retinoblastoma develops tumors in both eyes at multiple retinal "
            "sites. In the classic two-hit model, which alteration was most likely already present in "
            "the child's constitutional DNA before any retinal tumor arose?"
        ),
        answer="A heterozygous germline loss-of-function variant in RB1",
        answer_rationale=(
            "Heritable bilateral multifocal retinoblastoma begins with one defective RB1 allele in every "
            "cell; independent somatic loss of the normal allele creates multiple tumors."
        ),
        distractors=(
            (
                "Biallelic somatic RB1 loss confined to a single retinal precursor",
                "Two local somatic hits better explain a solitary nonheritable tumor, not bilateral multifocal disease.",
            ),
            (
                "A germline activating mutation in both RB1 alleles",
                "RB1 is a tumor-suppressor gene; disease follows loss of function, not activating variants.",
            ),
            (
                "A retinal-cell-only MYC translocation inherited from the mother",
                "A somatically restricted translocation cannot be inherited as the constitutional first hit described.",
            ),
        ),
        explanation=(
            "RB1 is a tumor-suppressor gene. In heritable retinoblastoma, one inactive allele is inherited "
            "through the germline and is therefore present in constitutional cells. Independent retinal "
            "precursors then lose the remaining functional allele, allowing multiple tumors in both eyes. "
            "Sporadic unilateral disease more often requires two somatic hits in a single retinal lineage."
        ),
        difficulty="0.54",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        47,
        stem=(
            "A postoperative wound produces thick pus. Culture grows golden beta-hemolytic colonies; "
            "microscopy shows gram-positive cocci in clusters, and the organism ferments mannitol. Which "
            "additional test result would confirm the most likely pathogen?"
        ),
        answer="Positive tube coagulase test",
        answer_rationale=(
            "Staphylococcus aureus is catalase positive and coagulase positive; coagulase separates it "
            "from common coagulase-negative staphylococci."
        ),
        distractors=(
            (
                "Optochin sensitivity",
                "Optochin sensitivity helps identify Streptococcus pneumoniae, a lancet-shaped diplococcus.",
            ),
            (
                "Bile-esculin hydrolysis with growth in 6.5% sodium chloride",
                "This combination supports Enterococcus rather than clustered staphylococci.",
            ),
            (
                "Negative catalase test",
                "Staphylococci are catalase positive; a negative result points toward streptococci or enterococci.",
            ),
        ),
        explanation=(
            "Golden pigment, beta hemolysis, mannitol fermentation, and gram-positive cocci in clusters "
            "strongly suggest Staphylococcus aureus. Demonstration of bound or free coagulase supports "
            "that identification and distinguishes S. aureus from most clinically common coagulase-"
            "negative staphylococci. Catalase would also be positive but is shared across the genus."
        ),
        difficulty="0.40",
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    _item(
        48,
        stem=(
            "A sputum organism stains poorly with Gram stain but remains red after carbol fuchsin, heat, "
            "and acid-alcohol treatment. Which envelope constituent creates the waxy low-permeability "
            "barrier responsible for this acid-fast behavior?"
        ),
        answer="Long-chain mycolic acids",
        answer_rationale=(
            "Mycolic acids form a lipid-rich outer layer that retains carbol fuchsin despite acid-alcohol "
            "decolorization and contributes to poor permeability."
        ),
        distractors=(
            (
                "Lipopolysaccharide lipid A",
                "Lipid A is the endotoxin anchor in gram-negative outer membranes, not the acid-fast layer.",
            ),
            (
                "Teichoic acid",
                "Teichoic acids are components of conventional gram-positive walls and do not confer acid fastness.",
            ),
            (
                "Ergosterol",
                "Ergosterol is a fungal membrane sterol rather than a mycobacterial cell-wall lipid.",
            ),
        ),
        explanation=(
            "The mycobacterial envelope contains very long-chain mycolic acids covalently linked through "
            "arabinogalactan to peptidoglycan. This unusually lipid-rich, waxy barrier resists penetration "
            "and, once driven in, prevents acid-alcohol from removing carbol fuchsin. The same envelope "
            "helps explain slow growth and intrinsic resistance to many environmental stresses and drugs."
        ),
        difficulty="0.42",
    ),
    _item(
        49,
        stem=(
            "A pregnant patient develops fever and bacteremia after eating unpasteurized soft cheese; the "
            "newborn subsequently has sepsis and meningitis. Culture reveals a narrow-zone beta-hemolytic "
            "gram-positive rod with tumbling motility. Which organism is responsible?"
        ),
        answer="Listeria monocytogenes",
        answer_rationale=(
            "Listeria is a foodborne facultative intracellular gram-positive rod with tumbling motility "
            "that causes invasive disease in pregnancy, neonates, older adults, and immunocompromised hosts."
        ),
        distractors=(
            (
                "Corynebacterium diphtheriae",
                "C. diphtheriae causes toxin-mediated pharyngitis and is not defined by tumbling motility.",
            ),
            (
                "Bacillus cereus",
                "B. cereus is a spore-forming rod associated mainly with food poisoning and selected wound infections.",
            ),
            (
                "Streptococcus agalactiae",
                "Group B streptococcus causes neonatal sepsis but is a gram-positive coccus, not a motile rod.",
            ),
        ),
        explanation=(
            "Listeria monocytogenes can multiply at refrigerator temperatures and is acquired from foods "
            "such as unpasteurized dairy products and ready-to-eat meats. Pregnancy can produce mild "
            "maternal illness but transplacental or perinatal infection may cause neonatal sepsis and "
            "meningitis. A small gram-positive rod with tumbling motility and narrow beta hemolysis is "
            "characteristic."
        ),
        difficulty="0.39",
    ),
    _item(
        50,
        stem=(
            "Several days after a major thermal injury, a graft bed develops black-green necrotic tissue "
            "and sweet-smelling drainage. Culture yields a motile oxidase-positive gram-negative rod that "
            "grows aerobically and produces blue-green pigment. Which pathogen is most likely?"
        ),
        answer="Pseudomonas aeruginosa",
        answer_rationale=(
            "P. aeruginosa is an oxidase-positive aerobic nonfermenting rod associated with burn wounds, "
            "fruity odor, and pigments including pyocyanin."
        ),
        distractors=(
            (
                "Klebsiella pneumoniae",
                "Klebsiella is an oxidase-negative encapsulated enteric rod and does not produce pyocyanin.",
            ),
            (
                "Escherichia coli",
                "E. coli is an oxidase-negative lactose-fermenting enteric organism without the described pigment.",
            ),
            (
                "Burkholderia cepacia complex",
                "This aerobic nonfermenter may be oxidase positive, but it does not produce the characteristic blue-green pyocyanin described here.",
            ),
        ),
        explanation=(
            "Pseudomonas aeruginosa is a major invasive pathogen in extensive burns because damaged tissue "
            "and impaired barriers permit colonization and bloodstream spread. It is an aerobic, oxidase-"
            "positive, motile nonfermenter and can produce blue-green pyocyanin and a characteristic fruity "
            "or grape-like odor. These combined findings distinguish it from common enteric rods."
        ),
        difficulty="0.41",
    ),
    _item(
        51,
        stem=(
            "Cells exposed to a purified toxin from a patient with antibiotic-associated pseudomembranous "
            "colitis round up because actin stress fibers disappear. The toxin is a glucosyltransferase. "
            "Which intracellular proteins are its critical substrates?"
        ),
        answer="Rho-family small GTPases",
        answer_rationale=(
            "C. difficile toxin B glucosylates and inactivates Rho-family regulatory GTPases, disrupting "
            "actin organization, tight junctions, and cell survival."
        ),
        distractors=(
            (
                "Elongation factor 2",
                "ADP-ribosylation of EF-2 is the mechanism of diphtheria and Pseudomonas exotoxin A.",
            ),
            (
                "Gs-alpha stimulatory protein",
                "Persistent activation of Gs-alpha underlies cholera toxin's cyclic-AMP effect.",
            ),
            (
                "The 28S ribosomal RNA subunit",
                "Damage to 28S rRNA is associated with Shiga toxin, not C. difficile toxin B.",
            ),
        ),
        explanation=(
            "Clostridioides difficile toxin B enters colonocytes and transfers glucose to Rho-family "
            "small GTPases. Inactivation of these molecular switches collapses the actin cytoskeleton, "
            "disrupts epithelial barrier function, and contributes to cell death and inflammation. This "
            "mechanism differs from ADP-ribosylating toxins and from Shiga-family ribosomal injury."
        ),
        difficulty="0.57",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        52,
        stem=(
            "A patient recently had jaundice from acute hepatitis B. Current testing is negative for "
            "HBsAg and anti-HBs, but the clinician suspects the transient serologic window rather than "
            "resolution without evidence. Which antibody should be sought?"
        ),
        answer="IgM antibody to hepatitis B core antigen",
        answer_rationale=(
            "IgM anti-HBc remains detectable during the interval after HBsAg disappears and before anti-HBs "
            "appears, making it the key window-period marker."
        ),
        distractors=(
            (
                "IgG antibody to hepatitis B surface antigen",
                "Anti-HBs is absent by definition during the window and later indicates recovery or vaccination.",
            ),
            (
                "Antibody to hepatitis D antigen alone",
                "Hepatitis D testing does not substitute for the core marker of acute HBV infection.",
            ),
            (
                "IgA antibody to hepatitis B e antigen",
                "This is not the standard marker used to establish acute HBV infection in the window period.",
            ),
        ),
        explanation=(
            "During recovery from acute hepatitis B, circulating HBsAg can become undetectable before "
            "protective anti-HBs reaches a detectable concentration. IgM anti-HBc bridges this window and "
            "supports recent acute infection. Total anti-HBc does not result from vaccination, whereas "
            "isolated anti-HBs can reflect vaccination after the window has passed."
        ),
        difficulty="0.43",
    ),
    _item(
        53,
        stem=(
            "Nine days after receiving equine antithymocyte globulin, a patient develops fever, diffuse "
            "urticarial eruption, arthralgia, hematuria, and reduced C3. Which hypersensitivity mechanism "
            "best explains this delayed systemic illness?"
        ),
        answer="Circulating antigen-antibody immune complexes deposit and activate complement",
        answer_rationale=(
            "Serum sickness is a type III hypersensitivity reaction in which soluble immune complexes "
            "deposit in tissues, consume complement, and recruit inflammatory cells."
        ),
        distractors=(
            (
                "IgE cross-linking causes immediate mast-cell degranulation",
                "Type I hypersensitivity is rapid and does not explain the delayed low-complement syndrome.",
            ),
            (
                "Cytotoxic T lymphocytes directly kill antigen-bearing host cells",
                "This is a type IV cellular mechanism rather than systemic immune-complex disease.",
            ),
            (
                "IgG binds a fixed cell-surface antigen and causes receptor blockade",
                "That type II mechanism targets defined cells or receptors, not soluble complexes in multiple tissues.",
            ),
        ),
        explanation=(
            "Foreign proteins can persist long enough for antibodies to form, generating soluble immune "
            "complexes. Deposition in skin, joints, and glomeruli activates complement and recruits "
            "neutrophils, producing fever, urticaria, arthralgia, and renal findings about one to two weeks "
            "after exposure. Consumption of C3 and C4 supports this type III hypersensitivity mechanism."
        ),
        difficulty="0.52",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        54,
        stem=(
            "A college student has had three episodes of disseminated gonococcal or meningococcal infection. "
            "Neutrophil oxidative burst and quantitative immunoglobulins are normal. Which inherited defect "
            "would most selectively impair killing of these organisms?"
        ),
        answer="Deficiency of a terminal complement component from C5 through C9",
        answer_rationale=(
            "C5b-C9 assemble the membrane attack complex, and terminal pathway deficiency produces a "
            "strong, selective predisposition to recurrent invasive Neisseria infection."
        ),
        distractors=(
            (
                "C1 esterase inhibitor deficiency",
                "This causes hereditary angioedema rather than selective recurrent Neisseria infection.",
            ),
            (
                "NADPH oxidase deficiency",
                "Chronic granulomatous disease causes abnormal oxidative burst and broad catalase-positive infections.",
            ),
            (
                "Selective IgA deficiency",
                "IgA deficiency chiefly affects mucosal defense and does not specifically abolish membrane attack complex.",
            ),
        ),
        explanation=(
            "The terminal complement proteins C5b, C6, C7, C8, and C9 assemble pores in target membranes. "
            "This membrane attack complex is particularly important for serum killing of Neisseria. "
            "Deficiency of any terminal component therefore causes recurrent invasive meningococcal or "
            "gonococcal disease despite otherwise normal immunoglobulin and phagocyte testing."
        ),
        difficulty="0.47",
    ),
    _item(
        55,
        stem=(
            "A newborn with truncus arteriosus develops tetany from hypocalcemia. Chest imaging lacks a "
            "thymic shadow, and flow cytometry shows very few mature T cells. Which developmental lesion "
            "best unifies the findings?"
        ),
        answer="22q11.2 deletion with failed third- and fourth-pharyngeal-pouch development",
        answer_rationale=(
            "DiGeorge syndrome disrupts development of thymus and parathyroids from the pharyngeal pouches "
            "and is associated with conotruncal cardiac abnormalities."
        ),
        distractors=(
            (
                "BTK mutation blocking B-cell maturation",
                "X-linked agammaglobulinemia produces absent B cells but not thymic aplasia or hypocalcemia.",
            ),
            (
                "AIRE mutation causing failed central tolerance",
                "AIRE deficiency causes autoimmune polyendocrine disease rather than absent thymus and conotruncal defects.",
            ),
            (
                "Cystic fibrosis transmembrane conductance regulator deletion",
                "CFTR disease affects epithelial chloride transport and does not cause this developmental triad.",
            ),
        ),
        explanation=(
            "DiGeorge syndrome most often results from a 22q11.2 deletion that disrupts pharyngeal apparatus "
            "development. Thymic hypoplasia causes deficient T-cell maturation, parathyroid hypoplasia "
            "causes hypocalcemia, and abnormal neural crest contributions are associated with conotruncal "
            "cardiac defects. The severity of immune deficiency varies with residual thymic tissue."
        ),
        difficulty="0.45",
    ),
    _item(
        56,
        stem=(
            "A patient with cerebral falciparum malaria has coma and lactic acidosis, yet the peripheral "
            "smear contains mainly ring forms and few mature trophozoites. What allows mature infected "
            "erythrocytes to disappear from peripheral blood while obstructing organ microvessels?"
        ),
        answer="PfEMP1-mediated adhesion of infected erythrocytes to endothelial receptors",
        answer_rationale=(
            "Variant PfEMP1 displayed on knobbed erythrocytes binds receptors such as ICAM-1 and CD36, "
            "causing cytoadherence and sequestration."
        ),
        distractors=(
            (
                "Dormant hypnozoites remain exclusively inside hepatocytes",
                "Hypnozoites are features of P. vivax and P. ovale, not the cause of falciparum sequestration.",
            ),
            (
                "All mature parasites are immediately destroyed by splenic IgA",
                "Mature forms are sequestered in microvessels rather than uniformly cleared by mucosal antibody.",
            ),
            (
                "Merozoites encyst within skeletal muscle fibers",
                "Plasmodium does not form tissue cysts in muscle; merozoites invade erythrocytes.",
            ),
        ),
        explanation=(
            "P. falciparum remodels infected erythrocytes and displays PfEMP1 on surface knobs. PfEMP1 "
            "binds endothelial molecules including CD36 and ICAM-1, leading to sequestration of mature "
            "parasite stages in capillaries and postcapillary venules. Microvascular obstruction and local "
            "inflammation drive cerebral and multiorgan disease while mature trophozoites may be scarce in "
            "peripheral smears."
        ),
        difficulty="0.59",
        cognitive=CognitiveLevel.REASONING,
    ),
    _item(
        57,
        stem=(
            "A traveler develops bloody diarrhea followed weeks later by fever and right-upper-quadrant "
            "pain. Aspiration of a solitary liver lesion yields thick brown material without bacteria. "
            "Stool microscopy previously showed trophozoites containing erythrocytes. Which agent caused "
            "the disease?"
        ),
        answer="Entamoeba histolytica",
        answer_rationale=(
            "E. histolytica trophozoites invade colonic mucosa, can ingest red cells, and reach the liver "
            "through portal blood to form a classically brown amebic abscess."
        ),
        distractors=(
            (
                "Giardia duodenalis",
                "Giardia causes noninvasive malabsorptive diarrhea and does not produce liver abscesses or erythrophagocytosis.",
            ),
            (
                "Balantidium coli",
                "Balantidium is a large ciliated protozoan and is not the classic cause of this hepatic syndrome.",
            ),
            (
                "Cryptosporidium parvum",
                "Cryptosporidium causes watery diarrhea, particularly in immunocompromised hosts, without invasive liver abscess.",
            ),
        ),
        explanation=(
            "Entamoeba histolytica produces invasive colitis with flask-shaped ulcers. Trophozoites "
            "containing ingested erythrocytes are strongly supportive of invasive E. histolytica rather "
            "than a nonpathogenic look-alike. Portal dissemination can create a usually solitary right-"
            "lobe liver abscess with thick brown contents that are often bacteriologically sterile."
        ),
        difficulty="0.44",
    ),
    _item(
        58,
        stem=(
            "A person who does not eat pork develops seizures. MRI reveals several viable parenchymal "
            "cysts, each with an eccentric scolex. Which exposure and parasite stage most directly led "
            "to this central nervous system infection?"
        ),
        answer="Fecal-oral ingestion of Taenia solium eggs followed by larval tissue dissemination",
        answer_rationale=(
            "Humans who ingest T. solium eggs can become intermediate hosts; released larvae disseminate "
            "and form cysticerci in the brain regardless of pork consumption."
        ),
        distractors=(
            (
                "Eating beef containing Taenia saginata cysticerci followed by adult tissue invasion",
                "Beef cysticerci produce an adult intestinal T. saginata tapeworm, not human neurocysticercosis.",
            ),
            (
                "Eating pork containing T. solium cysticerci followed by adult intestinal migration to brain",
                "Pork cysticerci usually produce intestinal adult taeniasis; adults do not migrate into brain tissue.",
            ),
            (
                "Skin penetration by Schistosoma cercariae followed by cerebral hydatid cyst formation",
                "Schistosoma does not form scolex-containing cysticerci or hydatid cysts.",
            ),
        ),
        explanation=(
            "Neurocysticercosis occurs after ingestion of Taenia solium eggs from fecal contamination or "
            "autoinfection. Oncospheres hatch, cross the intestine, and disseminate as larvae that form "
            "cysticerci in tissues including brain. Eating undercooked pork containing cysticerci instead "
            "causes an adult intestinal tapeworm, so neurocysticercosis does not require eating pork."
        ),
        difficulty="0.51",
        cognitive=CognitiveLevel.REASONING,
    ),
)

if len(QUESTIONS) != len(ORIGINALS):
    raise ValueError("The preclinical companion form must pair every original exactly once")

__all__ = ("QUESTIONS",)

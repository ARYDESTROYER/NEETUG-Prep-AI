from __future__ import annotations

from question_bank.data.neetpg_mock_v1.catalog import MOCK_V1_QUESTIONS
from question_bank.data.neetpg_mock_v1.schema import QuestionStyle
from question_bank.data.neetpg_original_drills_v1.builder import original_drill

QUESTIONS = (
    original_drill(
        original=MOCK_V1_QUESTIONS[0],
        position=1,
        stem=(
            "A helmetless cyclist briefly loses consciousness after a lateral temporal impact, "
            "speaks normally for an hour, and then becomes drowsy with an enlarging ipsilateral "
            "pupil. CT shows a biconvex extra-axial collection. Which injured vessel best explains "
            "this sequence?"
        ),
        answer="Anterior division of the middle meningeal artery",
        answer_rationale=(
            "It courses deep to the pterion and can produce a rapidly expanding arterial "
            "epidural hematoma after temporal bone fracture."
        ),
        distractors=(
            (
                "Superficial temporal artery",
                "This vessel lies in the scalp; injury causes external bleeding rather than a "
                "biconvex collection inside the skull.",
            ),
            (
                "Cortical bridging veins",
                "Torn bridging veins produce a crescentic subdural hematoma and typically lack "
                "the classic arterial lucid interval pattern.",
            ),
            (
                "Superior sagittal sinus",
                "This midline venous sinus is not the vessel vulnerable beneath a lateral pterion "
                "fracture.",
            ),
        ),
        explanation=(
            "The pterion overlies the anterior division of the middle meningeal artery. A fracture "
            "there can tear the artery, creating an epidural hematoma that is limited by sutures and "
            "therefore appears biconvex; transient recovery followed by deterioration is a warning "
            "pattern requiring urgent neurosurgical assessment."
        ),
        difficulty="0.52",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[1],
        position=2,
        stem=(
            "After fixation of a midshaft humeral fracture, a patient cannot extend the wrist or "
            "metacarpophalangeal joints and has numbness in the first dorsal web space. Elbow "
            "extension is largely preserved. Where is the most likely neural injury?"
        ),
        answer="Radial nerve within the spiral groove",
        answer_rationale=(
            "A midshaft lesion affects wrist and finger extensors plus superficial radial sensation "
            "while usually sparing most triceps function."
        ),
        distractors=(
            (
                "Posterior cord in the axilla",
                "A proximal posterior-cord lesion would also substantially weaken elbow extension "
                "and affect additional posterior-cord branches.",
            ),
            (
                "Posterior interosseous nerve at the supinator",
                "This motor branch lesion can cause finger-drop but does not explain sensory loss in "
                "the first dorsal web space.",
            ),
            (
                "Ulnar nerve behind the medial epicondyle",
                "An ulnar lesion causes intrinsic-hand weakness and fifth-digit sensory loss, not "
                "wrist-drop with dorsal radial numbness.",
            ),
        ),
        explanation=(
            "The radial nerve accompanies the profunda brachii artery in the spiral groove and is "
            "vulnerable in humeral shaft fractures. A lesion here denervates the wrist and digit "
            "extensors and can involve superficial radial sensation, while branches to much of the "
            "triceps have already arisen proximally."
        ),
        difficulty="0.56",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[2],
        position=3,
        stem=(
            "Following a thyroid lobectomy, a patient develops a breathy voice. Laryngoscopy shows "
            "the ipsilateral vocal fold resting near the paramedian position, and tongue movement is "
            "normal. Which nerve was most likely injured?"
        ),
        answer="Recurrent laryngeal nerve",
        answer_rationale=(
            "It supplies all intrinsic laryngeal muscles except cricothyroid, so unilateral injury "
            "impairs vocal-fold movement and causes postoperative dysphonia."
        ),
        distractors=(
            (
                "External branch of the superior laryngeal nerve",
                "This branch supplies cricothyroid; injury mainly impairs pitch elevation rather "
                "than immobilizing a vocal fold.",
            ),
            (
                "Vagus nerve within the carotid sheath",
                "A proximal vagal lesion would usually impair additional pharyngeal and laryngeal "
                "functions rather than create this isolated postoperative deficit.",
            ),
            (
                "Hypoglossal nerve",
                "Hypoglossal injury produces ipsilateral tongue weakness and deviation, which are "
                "absent here.",
            ),
        ),
        explanation=(
            "The recurrent laryngeal nerve runs close to the inferior thyroid artery and the "
            "tracheoesophageal groove, making it vulnerable during thyroid surgery. Unilateral injury "
            "paralyzes most intrinsic laryngeal muscles and causes hoarseness or a breathy voice; "
            "bilateral injury can threaten the airway."
        ),
        difficulty="0.48",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[3],
        position=4,
        stem=(
            "A child with primary ciliary dyskinesia has recurrent sinus and lower respiratory "
            "infections despite normal mucus production. Which epithelial function is directly "
            "lost from the conducting airway?"
        ),
        answer="Coordinated cephalad movement of mucus by motile cilia",
        answer_rationale=(
            "Tracheal pseudostratified columnar cells use motile apical cilia to propel the mucus "
            "blanket toward the pharynx."
        ),
        distractors=(
            (
                "Absorption through a dense brush border of microvilli",
                "Microvilli increase absorptive area in epithelia such as intestine; they do not "
                "generate mucociliary transport.",
            ),
            (
                "Keratin production by stratified squamous cells",
                "Normal trachea is not lined by keratinized stratified squamous epithelium, and "
                "keratin does not clear inhaled particles.",
            ),
            (
                "Surfactant secretion by type II pneumocytes",
                "Type II pneumocytes act in alveoli, whereas the defect described concerns clearance "
                "within conducting airways.",
            ),
        ),
        explanation=(
            "The trachea is lined by pseudostratified ciliated columnar epithelium with goblet cells. "
            "Mucus traps particles and coordinated ciliary beating moves that layer upward; impaired "
            "axonemal motion therefore causes secretion retention and recurrent airway infection even "
            "when mucus composition is otherwise adequate."
        ),
        difficulty="0.43",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[4],
        position=5,
        stem=(
            "A child develops heavy selective albuminuria from a pathogenic variant affecting "
            "nephrin. Which part of the glomerular filtration barrier is primarily disrupted?"
        ),
        answer="Slit diaphragm between adjacent podocyte foot processes",
        answer_rationale=(
            "Nephrin is a key structural and signaling protein of the filtration slit diaphragm "
            "linking neighboring podocyte processes."
        ),
        distractors=(
            (
                "Fenestrated glomerular endothelium",
                "Endothelial fenestrae help exclude cells, but nephrin is not their defining barrier "
                "protein.",
            ),
            (
                "Type IV collagen network of the basement membrane",
                "Basement-membrane collagen defects produce a different structural nephropathy and "
                "do not directly remove nephrin.",
            ),
            (
                "Contractile apparatus of mesangial cells",
                "Mesangial cells support capillary loops and regulate surface area, but they do not "
                "form the nephrin-containing slit diaphragm.",
            ),
        ),
        explanation=(
            "Podocyte foot processes interdigitate around glomerular capillaries, and the spaces "
            "between them are bridged by slit diaphragms containing nephrin. Disruption of this "
            "protein compromises size-selective filtration and can produce marked albuminuria even "
            "when the endothelium and basement membrane remain intact."
        ),
        difficulty="0.46",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[5],
        position=6,
        stem=(
            "A term newborn has abdominal distension and fails to pass meconium. Rectal biopsy shows "
            "no ganglion cells in either the submucosal or myenteric plexus. Which developmental event "
            "most directly failed?"
        ),
        answer="Craniocaudal migration of neural crest cells into the distal bowel",
        answer_rationale=(
            "Enteric ganglion cells arise from migrating neural crest; incomplete distal colonization "
            "produces congenital aganglionosis."
        ),
        distractors=(
            (
                "Differentiation of foregut endoderm into intestinal epithelium",
                "Endoderm forms mucosal epithelium but not the neurons of the submucosal and myenteric "
                "plexuses.",
            ),
            (
                "Segmentation of paraxial mesoderm into somites",
                "Somites form axial skeleton, skeletal muscle, and dermis rather than the enteric "
                "nervous system.",
            ),
            (
                "Fusion of lateral body folds at the umbilical ring",
                "A body-wall closure defect does not account for isolated absence of distal enteric "
                "ganglion cells.",
            ),
        ),
        explanation=(
            "The enteric nervous system is populated largely by vagal neural crest cells that migrate "
            "along the developing gut in a craniocaudal direction. Failure to reach the distal bowel "
            "leaves an aganglionic, tonically contracted segment with functional obstruction and "
            "proximal dilation."
        ),
        difficulty="0.55",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[6],
        position=7,
        stem=(
            "An infant with bilious vomiting has intestinal malrotation and obstructing peritoneal "
            "bands. Which normal embryologic movement failed to complete?"
        ),
        answer="A 270-degree counterclockwise rotation around the superior mesenteric artery",
        answer_rationale=(
            "The physiologically herniated midgut returns while completing this rotation around its "
            "superior mesenteric arterial axis."
        ),
        distractors=(
            (
                "A 90-degree clockwise rotation around the celiac trunk",
                "Neither the direction, total rotation, nor vascular axis describes normal midgut "
                "development.",
            ),
            (
                "A 180-degree counterclockwise rotation around the inferior mesenteric artery",
                "The inferior mesenteric artery supplies hindgut and is not the axis of midgut "
                "rotation.",
            ),
            (
                "A 360-degree clockwise rotation around the vitelline duct",
                "The vitelline duct is not the rotational axis, and normal rotation is neither full "
                "circle nor clockwise.",
            ),
        ),
        explanation=(
            "During weeks of physiologic herniation and return, the midgut rotates a total of 270 "
            "degrees counterclockwise when viewed from the front, around the superior mesenteric "
            "artery. Incomplete rotation can create a narrow mesenteric base, Ladd bands, obstruction, "
            "and a dangerous predisposition to volvulus."
        ),
        difficulty="0.54",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[7],
        position=8,
        stem=(
            "Minutes after losing a substantial volume of blood, an otherwise healthy adult becomes "
            "tachycardic with cool extremities. Which neural change initiates this rapid compensatory "
            "response?"
        ),
        answer="Reduced carotid-sinus firing with increased sympathetic outflow",
        answer_rationale=(
            "Lower arterial stretch reduces baroreceptor afferent discharge, disinhibiting sympathetic "
            "vasoconstrictor and cardiac drive."
        ),
        distractors=(
            (
                "Increased carotid-sinus firing with vagal withdrawal",
                "Reduced pressure decreases rather than increases stretch-receptor firing; the stated "
                "afferent direction is reversed.",
            ),
            (
                "Increased aortic-arch firing with reduced sympathetic tone",
                "This pattern follows elevated pressure and would worsen hypotension instead of "
                "compensating for hemorrhage.",
            ),
            (
                "Reduced peripheral chemoreceptor firing with increased vagal tone",
                "The immediate pressure response is baroreflex mediated, and increased vagal tone "
                "would not explain tachycardia.",
            ),
        ),
        explanation=(
            "Acute hemorrhage lowers arterial pressure and stretch at carotid-sinus and aortic-arch "
            "baroreceptors. Their afferent firing through cranial nerves IX and X falls, causing the "
            "medulla to increase sympathetic and reduce parasympathetic activity, thereby raising heart "
            "rate, contractility, and systemic vascular resistance."
        ),
        difficulty="0.49",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[8],
        position=9,
        stem=(
            "A patient with diabetic ketoacidosis has bicarbonate 10 mEq/L and measured arterial "
            "PCO2 38 mmHg. Using the expected respiratory compensation, which interpretation is most "
            "accurate?"
        ),
        answer="Metabolic acidosis with an additional respiratory acidosis",
        answer_rationale=(
            "Winter's estimate is about 23 +/- 2 mmHg; a measured PCO2 of 38 is too high and therefore "
            "indicates inadequate ventilation."
        ),
        distractors=(
            (
                "Simple metabolic acidosis with appropriate compensation",
                "Appropriate compensation would lower PCO2 to roughly 21-25 mmHg, not leave it at 38 "
                "mmHg.",
            ),
            (
                "Metabolic acidosis with an additional respiratory alkalosis",
                "A superimposed respiratory alkalosis would drive PCO2 below, rather than above, the "
                "Winter's-formula range.",
            ),
            (
                "Primary respiratory acidosis with renal compensation",
                "The markedly reduced bicarbonate in this acute clinical setting identifies a primary "
                "metabolic acidosis.",
            ),
        ),
        explanation=(
            "For metabolic acidosis, expected PCO2 is approximately 1.5 times bicarbonate plus 8, with "
            "a range of about 2 mmHg. Here that predicts 23 mmHg, so 38 mmHg is substantially higher "
            "than expected and reveals a superimposed respiratory acidosis rather than appropriate "
            "compensation."
        ),
        difficulty="0.67",
        seconds=95,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[9],
        position=10,
        stem=(
            "During a constant infusion of a freely filtered marker, urine concentration is 60 mg/dL, "
            "urine flow is 1.5 mL/min, and plasma concentration is 1.5 mg/dL. What is its calculated "
            "renal clearance?"
        ),
        answer="60 mL/min",
        answer_rationale=(
            "Clearance equals urine concentration multiplied by urine flow and divided by plasma "
            "concentration: 60 x 1.5 / 1.5."
        ),
        distractors=(
            (
                "40 mL/min",
                "This results from dividing urine concentration by urine flow and does not use the "
                "clearance equation correctly.",
            ),
            (
                "90 mL/min",
                "This is the urinary excretion rate before division by plasma concentration, so its "
                "units and meaning are incomplete.",
            ),
            (
                "120 mL/min",
                "This value incorrectly introduces an extra factor of two after the concentration "
                "ratio has already been applied.",
            ),
        ),
        explanation=(
            "Renal clearance is the virtual plasma volume cleared of a substance per unit time and is "
            "calculated as UxV/Px. Substitution gives (60 mg/dL x 1.5 mL/min) / 1.5 mg/dL = 60 mL/min; "
            "consistent concentration units cancel, leaving a volume-per-time result."
        ),
        difficulty="0.50",
        seconds=75,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[10],
        position=11,
        stem=(
            "An experimental increase in aortic pressure occurs during a single left-ventricular beat, "
            "before any change in contractility or preload. Which immediate pressure-volume change is "
            "expected?"
        ),
        answer="Higher end-systolic pressure, greater end-systolic volume, and lower stroke volume",
        answer_rationale=(
            "The ventricle must eject against greater afterload and ends systole with more residual "
            "blood, narrowing the loop on that beat."
        ),
        distractors=(
            (
                "Lower end-systolic pressure, lower end-systolic volume, and higher stroke volume",
                "That pattern reflects reduced afterload or increased contractility, not an acute rise "
                "in aortic pressure.",
            ),
            (
                "Unchanged end-systolic volume with an isolated rise in end-diastolic volume",
                "Preload is specified as unchanged, while acute afterload directly alters end-systolic "
                "emptying.",
            ),
            (
                "Lower end-diastolic pressure with unchanged stroke volume",
                "An isolated acute afterload increase does not initially lower filling pressure or "
                "preserve the ejected volume.",
            ),
        ),
        explanation=(
            "Afterload is the load opposing ventricular ejection. An abrupt increase makes the "
            "ventricle generate more pressure but shorten less at unchanged contractility, so ejection "
            "ends at a larger end-systolic volume and stroke volume falls; subsequent beats may recruit "
            "preload-dependent compensation."
        ),
        difficulty="0.63",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[11],
        position=12,
        stem=(
            "In intensely exercising skeletal muscle, temperature, PCO2, and hydrogen-ion concentration "
            "all rise. What functional change in hemoglobin follows locally?"
        ),
        answer="Reduced oxygen affinity with enhanced unloading at a given PO2",
        answer_rationale=(
            "Heat, carbon dioxide, and acidosis shift the oxygen-hemoglobin curve rightward, facilitating "
            "oxygen release to active tissue."
        ),
        distractors=(
            (
                "Increased oxygen affinity with reduced tissue extraction",
                "This describes a left shift and would oppose oxygen delivery where metabolic demand is "
                "high.",
            ),
            (
                "Higher saturation at every tissue PO2 because of the Bohr effect",
                "The Bohr effect lowers saturation at a given PO2 in acidic, carbon-dioxide-rich tissue.",
            ),
            (
                "A right shift caused by an acute fall in erythrocyte 2,3-BPG",
                "A fall in 2,3-BPG shifts the curve left; it is not the mechanism of the acute exercise "
                "response.",
            ),
        ),
        explanation=(
            "The Bohr effect describes the reduction in hemoglobin oxygen affinity caused by increased "
            "CO2 and hydrogen ions; higher temperature contributes in the same direction. The resulting "
            "right shift permits more oxygen to leave hemoglobin at the PO2 encountered in metabolically "
            "active muscle."
        ),
        difficulty="0.41",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[12],
        position=13,
        stem=(
            "A patient with emphysema can inhale reasonably well but develops marked airflow limitation "
            "during forced expiration. Which mechanical change best explains the expiratory collapse?"
        ),
        answer="The equal-pressure point moves toward small, noncartilaginous airways",
        answer_rationale=(
            "Loss of elastic recoil lowers intraluminal pressure, so pleural pressure compresses more "
            "distal collapsible airways during forced expiration."
        ),
        distractors=(
            (
                "The equal-pressure point moves into the rigid trachea",
                "Compression within a cartilage-supported airway would be less limiting, opposite to "
                "the emphysema mechanism.",
            ),
            (
                "Alveolar elastic recoil increases and splints bronchioles open",
                "Emphysema destroys elastic tissue, reducing recoil and radial traction rather than "
                "increasing them.",
            ),
            (
                "Pleural pressure remains negative throughout forced expiration",
                "Forced expiration makes pleural pressure positive; dynamic compression depends on that "
                "pressure gradient.",
            ),
        ),
        explanation=(
            "In forced expiration, airway pressure falls from alveoli toward the mouth until it equals "
            "pleural pressure. Emphysema reduces elastic recoil and radial traction, shifting this point "
            "peripherally into unsupported bronchioles; beyond it, positive pleural pressure narrows the "
            "airway and limits flow despite greater effort."
        ),
        difficulty="0.70",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[13],
        position=14,
        stem=(
            "A patient with resistant hypertension has spontaneous hypokalemia, metabolic alkalosis, and "
            "a high plasma aldosterone concentration. What renin finding is expected before treatment?"
        ),
        answer="Suppressed renin from sodium retention and extracellular-volume expansion",
        answer_rationale=(
            "Autonomous aldosterone expands effective circulating volume, increasing renal perfusion "
            "feedback and inhibiting renin release."
        ),
        distractors=(
            (
                "Markedly elevated renin from direct aldosterone stimulation",
                "Aldosterone does not stimulate renin directly; volume expansion suppresses the "
                "juxtaglomerular response.",
            ),
            (
                "Elevated renin because hypokalemia activates macula-densa chloride sensing",
                "Renin regulation is dominated here by expanded effective volume, and hypokalemia does "
                "not reverse that suppression.",
            ),
            (
                "Normal renin because aldosterone acts only in the collecting duct",
                "Although aldosterone's tubular action is distal, the resulting sodium retention feeds "
                "back systemically to suppress renin.",
            ),
        ),
        explanation=(
            "Primary aldosteronism produces autonomous mineralocorticoid activity, renal sodium retention, "
            "potassium and hydrogen-ion loss, and expansion of effective circulating volume. Increased "
            "renal perfusion and sodium delivery then suppress juxtaglomerular renin, yielding a high "
            "aldosterone-to-renin ratio."
        ),
        difficulty="0.51",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[14],
        position=15,
        stem=(
            "An enzyme assay is repeated in the presence of a reversible inhibitor. A sufficiently high "
            "substrate concentration restores the original maximal reaction velocity, but more substrate "
            "is required to reach half that velocity. Which kinetic change occurred?"
        ),
        answer="The apparent Km increased while Vmax remained unchanged",
        answer_rationale=(
            "A competitive inhibitor can be outcompeted at high substrate concentration but lowers "
            "apparent substrate affinity."
        ),
        distractors=(
            (
                "Both apparent Km and Vmax decreased",
                "A reduced Vmax that cannot be restored is inconsistent with the stated competitive "
                "pattern.",
            ),
            (
                "Apparent Km remained unchanged while Vmax decreased",
                "This is the classic idealized noncompetitive pattern, not inhibition overcome by more "
                "substrate.",
            ),
            (
                "Apparent Km decreased while Vmax remained unchanged",
                "A lower Km implies greater apparent affinity, whereas competition requires more "
                "substrate to reach half-maximal velocity.",
            ),
        ),
        explanation=(
            "Competitive inhibitor and substrate vie for the same enzyme form. Raising substrate can "
            "restore Vmax because substrate eventually predominates, but the concentration needed for "
            "half-maximal velocity rises, so the apparent Km increases and the Michaelis-Menten curve "
            "shifts rightward."
        ),
        difficulty="0.55",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[15],
        position=16,
        stem=(
            "A 3-day-old boy becomes lethargic and tachypneic after protein feeding. Ammonia is very "
            "high, blood urea nitrogen is low, and urine orotic acid is increased without megaloblastic "
            "anemia. Which enzyme defect best unifies these findings?"
        ),
        answer="Ornithine transcarbamylase deficiency",
        answer_rationale=(
            "Blocked mitochondrial citrulline formation causes hyperammonemia and diverts accumulated "
            "carbamoyl phosphate into pyrimidine synthesis, raising orotic acid."
        ),
        distractors=(
            (
                "Carbamoyl phosphate synthetase I deficiency",
                "This proximal urea-cycle defect causes hyperammonemia but does not usually increase "
                "orotic acid because carbamoyl phosphate is not accumulated.",
            ),
            (
                "UMP synthase deficiency",
                "This causes hereditary orotic aciduria with megaloblastic anemia, not severe "
                "hyperammonemia after feeding.",
            ),
            (
                "Arginase deficiency",
                "Arginase deficiency occurs distally, often with elevated arginine and progressive "
                "neurologic findings rather than this neonatal pattern.",
            ),
        ),
        explanation=(
            "Ornithine transcarbamylase normally combines ornithine with mitochondrial carbamoyl "
            "phosphate. Its X-linked deficiency impairs ureagenesis, causing hyperammonemia and low "
            "urea production, while excess carbamoyl phosphate enters cytosolic pyrimidine synthesis "
            "and produces orotic aciduria."
        ),
        difficulty="0.67",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[16],
        position=17,
        stem=(
            "Two days after receiving dapsone, a patient develops jaundice and dark urine. The blood "
            "film shows bite cells, and a supravital stain reveals Heinz bodies. Which protective "
            "reaction was inadequate in the erythrocytes?"
        ),
        answer="Generation of NADPH to maintain glutathione in its reduced form",
        answer_rationale=(
            "G6PD supplies pentose-phosphate-pathway NADPH, which allows glutathione reductase to "
            "restore antioxidant glutathione."
        ),
        distractors=(
            (
                "Production of ATP through mitochondrial oxidative phosphorylation",
                "Mature erythrocytes lack mitochondria and obtain ATP from glycolysis, so this cannot "
                "explain the oxidant-triggered hemolysis.",
            ),
            (
                "Conversion of methemoglobin to hemoglobin by vitamin B12",
                "Vitamin B12 is not the erythrocyte antioxidant cofactor implicated by bite cells and "
                "Heinz bodies.",
            ),
            (
                "Synthesis of heme through porphobilinogen deaminase",
                "A heme-synthesis defect produces a different clinical pattern and does not cause the "
                "classic episodic oxidant hemolysis shown.",
            ),
        ),
        explanation=(
            "Erythrocytes depend on glucose-6-phosphate dehydrogenase to generate NADPH because they "
            "cannot use mitochondrial sources. NADPH keeps glutathione reduced so it can neutralize "
            "oxidants; deficiency permits hemoglobin denaturation into Heinz bodies and splenic removal "
            "of inclusions, creating bite cells."
        ),
        difficulty="0.54",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[17],
        position=18,
        stem=(
            "A strict vegan has macrocytosis, loss of vibration sense, and a low serum cobalamin level. "
            "Which metabolite most specifically supports cobalamin deficiency rather than isolated "
            "folate deficiency?"
        ),
        answer="Methylmalonic acid",
        answer_rationale=(
            "Cobalamin is required by methylmalonyl-CoA mutase, so its deficiency causes methylmalonic "
            "acid accumulation; folate deficiency does not."
        ),
        distractors=(
            (
                "Homocysteine",
                "Homocysteine rises in both cobalamin and folate deficiency and therefore does not "
                "distinguish the two reliably.",
            ),
            (
                "Formiminoglutamate after histidine loading",
                "Excess formiminoglutamate is more directly associated with impaired folate-dependent "
                "one-carbon transfer.",
            ),
            (
                "Orotic acid",
                "Orotic acid reflects pyrimidine or urea-cycle abnormalities rather than the specific "
                "cobalamin-dependent reaction.",
            ),
        ),
        explanation=(
            "Vitamin B12 is a cofactor for methylmalonyl-CoA mutase and methionine synthase. Loss of the "
            "first reaction raises methylmalonic acid, whereas folate deficiency leaves it normal; both "
            "deficiencies can elevate homocysteine, so methylmalonic acid is the more discriminating "
            "biochemical marker in this comparison."
        ),
        difficulty="0.52",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[18],
        position=19,
        stem=(
            "An infant with hyperphenylalaninaemia develops dystonia and oculogyric crises despite "
            "dietary phenylalanine restriction. Treatment adds levodopa and 5-hydroxytryptophan while "
            "a missing pteridine cofactor is replaced. Which deficiency prompted this combined therapy?"
        ),
        answer="Tetrahydrobiopterin deficiency",
        answer_rationale=(
            "BH4 supports phenylalanine, tyrosine, and tryptophan hydroxylases, linking impaired "
            "phenylalanine handling with low catecholamine and serotonin synthesis."
        ),
        distractors=(
            (
                "Pyridoxal phosphate deficiency",
                "Vitamin B6 supports many transamination and decarboxylation reactions but is not the "
                "shared hydroxylase cofactor in this pattern.",
            ),
            (
                "Tetrahydrofolate deficiency",
                "Folate carries one-carbon units and does not directly couple phenylalanine hydroxylation "
                "to monoamine synthesis.",
            ),
            (
                "Thiamine pyrophosphate deficiency",
                "Thiamine is used in oxidative decarboxylation and transketolase reactions, not these "
                "aromatic amino-acid hydroxylases.",
            ),
        ),
        explanation=(
            "Tetrahydrobiopterin is required for phenylalanine hydroxylase and for the hydroxylases that "
            "initiate catecholamine and serotonin synthesis. A defect in BH4 generation or recycling can "
            "therefore resemble phenylketonuria while adding neurotransmitter deficiency, which requires "
            "management beyond simple phenylalanine restriction."
        ),
        difficulty="0.61",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[19],
        position=20,
        stem=(
            "A man developed chorea at 58 years of age. His son carries the same disease allele but "
            "develops behavioral change and involuntary movements at 34. Which molecular event most "
            "likely occurred during transmission?"
        ),
        answer="Expansion of the CAG repeat during paternal gametogenesis",
        answer_rationale=(
            "Huntington disease shows anticipation, especially through paternal transmission, when an "
            "unstable CAG tract expands."
        ),
        distractors=(
            (
                "Contraction of the CAG repeat during paternal gametogenesis",
                "Repeat contraction would generally reduce rather than advance disease severity and age "
                "at onset.",
            ),
            (
                "Expansion of a CGG repeat during maternal oogenesis",
                "A CGG expansion is characteristic of fragile X-related disorders, not Huntington "
                "disease.",
            ),
            (
                "Loss of mitochondrial DNA during maternal transmission",
                "The pedigree specifies affected father-to-son transmission, which excludes a "
                "mitochondrial inheritance mechanism.",
            ),
        ),
        explanation=(
            "The huntingtin allele contains an unstable CAG repeat. Larger expansions correlate with "
            "earlier onset, and expansion is particularly likely during spermatogenesis, producing "
            "paternal anticipation. The son can therefore manifest disease decades earlier despite "
            "inheriting the disorder from a more mildly affected father."
        ),
        difficulty="0.57",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[20],
        position=21,
        stem=(
            "Muscle, buccal, and blood samples from members of one maternal pedigree contain markedly "
            "different fractions of a pathogenic mitochondrial variant. Clinical disease appears only "
            "in organs whose energy production falls below a critical level. What accounts for this pattern?"
        ),
        answer="Different mutant mitochondrial proportions crossing tissue-specific thresholds",
        answer_rationale=(
            "Replicative segregation creates variable heteroplasmy, and dysfunction appears when a "
            "tissue's mutant load exceeds its bioenergetic threshold."
        ),
        distractors=(
            (
                "Genomic imprinting of the paternal mitochondrial allele",
                "Human mitochondrial DNA is overwhelmingly maternally inherited, so a paternal imprinted "
                "allele does not explain the siblings.",
            ),
            (
                "X-chromosome inactivation in skeletal muscle",
                "The causal variant is mitochondrial rather than X-linked, and the phenotype spans "
                "multiple high-energy tissues.",
            ),
            (
                "A fixed mutant load with identical expression in every tissue",
                "This would predict similar severity, whereas heteroplasmy and thresholds create the "
                "observed variability.",
            ),
        ),
        explanation=(
            "Cells can contain a mixture of normal and mutant mitochondrial genomes, termed heteroplasmy. "
            "Random replicative segregation changes that proportion among embryos and tissues, and each "
            "organ has a threshold above which oxidative phosphorylation fails, so relatives carrying "
            "the same variant may differ markedly in severity."
        ),
        difficulty="0.59",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[21],
        position=22,
        stem=(
            "A drug produces an AUC of 40 mg*h/L after a 200-mg oral dose and an AUC of 20 mg*h/L after "
            "a 50-mg intravenous dose. Assuming linear pharmacokinetics, what is its absolute oral "
            "bioavailability?"
        ),
        answer="50%",
        answer_rationale=(
            "Dose-normalized exposure is 40/200 orally and 20/50 intravenously; their ratio is 0.5."
        ),
        distractors=(
            (
                "25%",
                "This divides the doses without correctly comparing the dose-normalized oral and "
                "intravenous AUC values.",
            ),
            (
                "80%",
                "This treats the raw oral-to-intravenous AUC relationship as though the administered "
                "doses were equal.",
            ),
            (
                "100%",
                "Complete bioavailability would require equal dose-normalized exposure by the two "
                "routes, which is not present here.",
            ),
        ),
        explanation=(
            "Absolute bioavailability is (AUC oral / dose oral) divided by (AUC intravenous / dose "
            "intravenous). Here the normalized exposures are 0.20 and 0.40, respectively, giving F = "
            "0.50 or 50%; direct comparison of the unadjusted AUCs would be misleading because the doses "
            "differ fourfold."
        ),
        difficulty="0.61",
        seconds=90,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[22],
        position=23,
        stem=(
            "A medicine with first-order elimination has a 12-hour half-life and is started as a "
            "constant infusion without a loading dose. Approximately when will its concentration reach "
            "practical steady state, defined here as roughly 94% to 97% of the final plateau?"
        ),
        answer="After about 48 to 60 hours",
        answer_rationale=(
            "Four to five half-lives achieve roughly 94% to 97% of steady state, regardless of the "
            "infusion rate."
        ),
        distractors=(
            (
                "After about 12 hours",
                "One half-life reaches only 50% of the eventual steady-state concentration.",
            ),
            (
                "After about 24 hours",
                "Two half-lives reach approximately 75%, which is not yet within a few percent of the "
                "plateau.",
            ),
            (
                "At a time determined only by the infusion rate",
                "Infusion rate determines the plateau concentration, while elimination half-life "
                "determines the approach time.",
            ),
        ),
        explanation=(
            "With first-order elimination, the remaining gap to steady state halves during each half-life. "
            "The concentration is about 50%, 75%, 87.5%, 93.75%, and 96.9% after one through five "
            "half-lives. For a 12-hour half-life, practical steady state is therefore reached after about "
            "48 to 60 hours."
        ),
        difficulty="0.48",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[23],
        position=24,
        stem=(
            "A patient maintained on a high-efficacy opioid receives buprenorphine too soon and develops "
            "abrupt withdrawal. Which receptor-level property of buprenorphine best accounts for this "
            "reaction?"
        ),
        answer="High-affinity partial agonism that displaces a full agonist",
        answer_rationale=(
            "Buprenorphine occupies mu receptors strongly but produces lower intrinsic activity, so net "
            "signaling falls after displacement."
        ),
        distractors=(
            (
                "Low-affinity full agonism that adds to receptor activation",
                "A low-affinity full agonist would not efficiently displace the existing opioid or "
                "precipitate this abrupt fall in signaling.",
            ),
            (
                "Irreversible antagonism of all opioid receptor subtypes",
                "Buprenorphine is not an irreversible pan-opioid antagonist; it retains partial mu "
                "agonist activity.",
            ),
            (
                "Competitive inhibition of hepatic opioid metabolism",
                "Reduced metabolism would tend to increase full-agonist exposure rather than immediately "
                "precipitate withdrawal at the receptor.",
            ),
        ),
        explanation=(
            "A partial agonist has lower efficacy than a full agonist even when receptor occupancy is high. "
            "Buprenorphine's strong mu-receptor affinity lets it displace a full agonist; if given before "
            "sufficient abstinence, the resulting decrease in receptor activation can produce sudden "
            "precipitated withdrawal."
        ),
        difficulty="0.62",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[24],
        position=25,
        stem=(
            "A pesticide applicator arrives with miosis, profuse bronchial secretions, wheeze, bradycardia, "
            "and muscle fasciculations. Which drug must be titrated immediately to reverse the "
            "life-threatening muscarinic findings?"
        ),
        answer="Atropine",
        answer_rationale=(
            "Atropine competitively blocks muscarinic receptors and is rapidly titrated until airway "
            "secretions and cardiorespiratory instability improve."
        ),
        distractors=(
            (
                "Pralidoxime alone",
                "Oxime therapy can reactivate acetylcholinesterase before aging but does not replace "
                "immediate muscarinic receptor blockade.",
            ),
            (
                "Physostigmine",
                "Further acetylcholinesterase inhibition would intensify the cholinergic toxidrome and "
                "worsen secretions and bradycardia.",
            ),
            (
                "Naloxone",
                "Naloxone reverses opioid receptor agonism and does not treat excess acetylcholine at "
                "muscarinic synapses.",
            ),
        ),
        explanation=(
            "Organophosphate exposure inhibits acetylcholinesterase, producing muscarinic, nicotinic, and "
            "central toxicity. Airway secretions and bronchospasm kill early, so atropine is repeatedly "
            "dosed to clinical effect; pralidoxime is an important adjunct for enzyme reactivation and "
            "nicotinic weakness but must not delay atropinization."
        ),
        difficulty="0.47",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[25],
        position=26,
        stem=(
            "A patient presents 10 hours after an uncertain amount of acetaminophen was ingested. The "
            "laboratory cannot return a drug concentration for several more hours. What is the safest "
            "immediate management?"
        ),
        answer="Begin N-acetylcysteine now while completing risk assessment",
        answer_rationale=(
            "Benefit is greatest within eight hours, and treatment should not be delayed when a potentially "
            "toxic delayed presentation cannot be promptly quantified."
        ),
        distractors=(
            (
                "Wait for the acetaminophen concentration before treating",
                "Further delay after ten hours may reduce antidotal benefit when clinically important "
                "exposure remains possible.",
            ),
            (
                "Give activated charcoal as the only therapy",
                "Charcoal may have a limited early role but does not replenish glutathione or replace "
                "N-acetylcysteine in delayed toxicity.",
            ),
            (
                "Start fomepizole monotherapy",
                "Fomepizole targets toxic alcohol metabolism and is not standard sole treatment for "
                "acetaminophen poisoning.",
            ),
        ),
        explanation=(
            "N-acetylcysteine restores glutathione and detoxifies the reactive acetaminophen metabolite. "
            "Because efficacy is time-sensitive and remains useful after eight hours, a delayed patient "
            "with uncertain dose or unavailable timely results should receive treatment immediately; "
            "therapy can later be refined using concentrations and hepatic tests."
        ),
        difficulty="0.60",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[26],
        position=27,
        stem=(
            "On day 6 of unfractionated heparin, a patient's platelet count falls from 260,000 to 90,000/mm3 "
            "and ultrasound confirms a new proximal deep-vein thrombosis. What anticoagulant strategy is "
            "most appropriate now?"
        ),
        answer="Stop all heparin and start argatroban",
        answer_rationale=(
            "Suspected immune HIT with thrombosis requires immediate non-heparin anticoagulation; the direct "
            "thrombin inhibitor argatroban is an accepted option."
        ),
        distractors=(
            (
                "Continue heparin and transfuse platelets prophylactically",
                "Ongoing heparin fuels antibody-mediated thrombosis, and routine platelet transfusion may "
                "increase thrombotic risk.",
            ),
            (
                "Stop heparin and begin warfarin immediately as monotherapy",
                "Early isolated warfarin can worsen protein C depletion and cause venous limb gangrene "
                "before platelet recovery.",
            ),
            (
                "Change unfractionated heparin to low-molecular-weight heparin",
                "HIT antibodies commonly cross-react with heparin products, so switching within the same "
                "drug class is unsafe.",
            ),
        ),
        explanation=(
            "A platelet fall greater than 50% beginning five to ten days after heparin, especially with new "
            "thrombosis, is strongly concerning for immune heparin-induced thrombocytopenia. Every heparin "
            "source should be stopped and a therapeutic non-heparin anticoagulant started while confirmatory "
            "testing proceeds; warfarin waits until platelet recovery."
        ),
        difficulty="0.68",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[27],
        position=28,
        stem=(
            "A hypertension clinic finds that captopril often causes an irritating cough whereas losartan, "
            "despite blocking the same hormonal axis downstream, rarely does. Loss of the enzyme's peptide-"
            "cleaving action increases which airway-active mediator?"
        ),
        answer="Bradykinin",
        answer_rationale=(
            "Angiotensin-converting enzyme normally degrades bradykinin; inhibition allows it and related "
            "peptides to accumulate in the airway."
        ),
        distractors=(
            (
                "Angiotensin II",
                "ACE inhibition lowers rather than increases angiotensin II generation, so this does not "
                "explain the cough.",
            ),
            (
                "Aldosterone",
                "Aldosterone production generally falls with reduced angiotensin II and is not the direct "
                "airway irritant implicated.",
            ),
            (
                "Acetylcholine",
                "The drug does not inhibit acetylcholinesterase, and a cholinergic syndrome is absent.",
            ),
        ),
        explanation=(
            "Angiotensin-converting enzyme is also kininase II, an enzyme that degrades bradykinin and "
            "substance P. ACE inhibition therefore raises these mediators in susceptible patients, producing "
            "a characteristic nonproductive cough; replacing the drug with an angiotensin-receptor blocker "
            "usually avoids this mechanism."
        ),
        difficulty="0.40",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[28],
        position=29,
        stem=(
            "A patient receiving extended-interval gentamicin develops acute kidney injury and a persistently "
            "high pre-dose concentration. Which adjustment best preserves concentration-dependent killing "
            "while reducing accumulation?"
        ),
        answer="Lengthen the dosing interval and guide the next dose by concentration",
        answer_rationale=(
            "Reduced renal clearance prolongs aminoglycoside exposure; spacing doses preserves the desired "
            "peak while allowing the trough to fall."
        ),
        distractors=(
            (
                "Shorten the interval while keeping each dose unchanged",
                "More frequent dosing would further increase accumulation and nephrotoxic exposure.",
            ),
            (
                "Lower every dose but keep the same interval without monitoring",
                "This may blunt the bactericidal peak yet still permit accumulation when clearance is "
                "rapidly changing.",
            ),
            (
                "Continue the regimen because peak concentration alone determines toxicity",
                "Persistent exposure and elevated troughs are important toxicity signals and require "
                "adjustment in renal impairment.",
            ),
        ),
        explanation=(
            "Gentamicin is cleared mainly by glomerular filtration and displays concentration-dependent "
            "killing with a post-antibiotic effect. When renal clearance falls, the interval should generally "
            "be extended and redosing individualized using levels, allowing an effective peak without a "
            "persistently elevated toxic trough."
        ),
        difficulty="0.64",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[29],
        position=30,
        stem=(
            "A patient stable on warfarin begins trimethoprim-sulfamethoxazole for infection. Four days later, "
            "the INR is markedly elevated without a change in warfarin dose. Which interaction best explains "
            "the result?"
        ),
        answer="Reduced S-warfarin metabolism through CYP2C9 inhibition",
        answer_rationale=(
            "Sulfamethoxazole inhibits CYP2C9, increasing exposure to the more potent warfarin enantiomer and "
            "raising anticoagulant effect."
        ),
        distractors=(
            (
                "Induction of CYP2C9 with faster warfarin clearance",
                "Enzyme induction would lower warfarin exposure and INR, the opposite of the observed "
                "response.",
            ),
            (
                "Increased intestinal vitamin K synthesis",
                "More vitamin K would antagonize warfarin; antibiotics may instead reduce vitamin-producing "
                "flora.",
            ),
            (
                "Direct activation of vitamin K epoxide reductase",
                "Trimethoprim-sulfamethoxazole does not reverse warfarin by activating its molecular target.",
            ),
        ),
        explanation=(
            "Trimethoprim-sulfamethoxazole is a clinically important potentiator of warfarin, notably through "
            "CYP2C9 inhibition of S-warfarin metabolism; reduced gut vitamin K can contribute. The combination "
            "requires close INR monitoring and often pre-emptive dose adjustment because serious bleeding can "
            "result from the rapid rise in anticoagulant effect."
        ),
        difficulty="0.63",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[30],
        position=31,
        stem=(
            "An older adult overdoses on glipizide. After intravenous dextrose restores consciousness, "
            "hypoglycemia recurs twice because endogenous insulin remains high. Which adjunct most directly "
            "prevents further insulin-mediated episodes?"
        ),
        answer="Octreotide",
        answer_rationale=(
            "This somatostatin analogue suppresses pancreatic insulin secretion and interrupts the cycle of "
            "dextrose-stimulated recurrent hypoglycemia."
        ),
        distractors=(
            (
                "Glucagon infusion as definitive therapy",
                "Glucagon may transiently mobilize glycogen but can also stimulate insulin and is unreliable "
                "after stores are depleted.",
            ),
            (
                "Naloxone",
                "Naloxone treats opioid toxicity and has no mechanism for suppressing sulfonylurea-driven "
                "pancreatic insulin release.",
            ),
            (
                "Protamine sulfate",
                "Protamine neutralizes heparin and does not reverse either sulfonylurea action or excess "
                "insulin secretion.",
            ),
        ),
        explanation=(
            "Sulfonylureas close beta-cell ATP-sensitive potassium channels and can sustain insulin release "
            "long after an initial glucose bolus. Dextrose treats the immediate neuroglycopenia but may provoke "
            "more insulin; octreotide inhibits pancreatic hormone secretion and reduces recurrent episodes, "
            "with glucose monitoring continued afterward."
        ),
        difficulty="0.66",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[31],
        position=32,
        stem=(
            "Seconds after a large bupivacaine dose during a regional block, a patient has a seizure followed "
            "by hypotension and a wide-complex ventricular arrhythmia that is resistant to initial resuscitation. "
            "Which specific rescue should be added?"
        ),
        answer="Intravenous lipid emulsion",
        answer_rationale=(
            "Lipid emulsion is recommended rescue therapy for severe local-anesthetic systemic toxicity and "
            "can reduce the bioavailable lipophilic anesthetic burden."
        ),
        distractors=(
            (
                "Intravenous calcium gluconate alone",
                "Calcium may support selected toxicologic states but is not the specific rescue for severe "
                "bupivacaine systemic toxicity.",
            ),
            (
                "Flumazenil",
                "Flumazenil antagonizes benzodiazepines and does not reverse local-anesthetic sodium-channel "
                "blockade.",
            ),
            (
                "Methylene blue",
                "Methylene blue treats important forms of methemoglobinemia or vasoplegia, not this seizure and "
                "cardiotoxicity syndrome.",
            ),
        ),
        explanation=(
            "Local-anesthetic systemic toxicity can progress from neurologic excitation to profound myocardial "
            "sodium-channel blockade and ventricular arrhythmia, particularly with bupivacaine. Alongside "
            "modified resuscitation, intravenous lipid emulsion acts as a lipid sink or shuttle and is a key "
            "targeted rescue when cardiovascular toxicity is severe."
        ),
        difficulty="0.64",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[32],
        position=33,
        stem=(
            "A septic patient received an initial vancomycin dose, then developed rapidly worsening acute "
            "kidney injury. The measured concentration remains above the safe redosing threshold when the next "
            "scheduled dose is due. What is the best dosing approach?"
        ),
        answer="Withhold the dose and redose according to serial concentrations",
        answer_rationale=(
            "Unstable renal clearance makes a fixed interval unreliable; level-guided redosing avoids further "
            "accumulation while maintaining exposure."
        ),
        distractors=(
            (
                "Give the full dose on schedule because the loading dose fixes exposure",
                "A loading dose does not protect against subsequent accumulation when renal clearance abruptly "
                "declines.",
            ),
            (
                "Double the dose and extend the infusion time",
                "Longer infusion can reduce infusion reactions but does not correct excessive systemic exposure "
                "from impaired elimination.",
            ),
            (
                "Shorten the interval to maintain concentration-dependent killing",
                "Vancomycin exposure would rise further, and shortening the interval is unsafe with a high level "
                "and acute kidney injury.",
            ),
        ),
        explanation=(
            "Vancomycin is predominantly renally eliminated, so acute changes in kidney function make calendar-"
            "based maintenance dosing unreliable. When a concentration is still excessive, the next dose should "
            "be held and repeat measurements used to determine redosing; exposure targets and the infection's "
            "urgency guide subsequent individualized dosing."
        ),
        difficulty="0.62",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[33],
        position=34,
        stem=(
            "A biopsy after hormone withdrawal shows isolated shrunken cells with intensely eosinophilic "
            "cytoplasm, condensed fragmented nuclei, and membrane-bound bodies being phagocytosed without a "
            "neutrophilic response. Which process is occurring?"
        ),
        answer="Apoptosis",
        answer_rationale=(
            "Programmed cell death produces cell shrinkage, chromatin fragmentation, and contained apoptotic "
            "bodies that are cleared without spilling inflammatory contents."
        ),
        distractors=(
            (
                "Coagulative necrosis",
                "Coagulative necrosis usually affects contiguous tissue, preserves ghost architecture, and "
                "elicits inflammation rather than isolated apoptotic bodies.",
            ),
            (
                "Ferroptosis",
                "Ferroptosis is an iron-dependent lipid-peroxidation injury and does not characteristically "
                "create orderly membrane-bound nuclear fragments for silent clearance.",
            ),
            (
                "Pyroptosis",
                "Pyroptosis is lytic and strongly inflammatory through inflammasome signaling, unlike the quiet "
                "clearance described.",
            ),
        ),
        explanation=(
            "Apoptosis activates caspases, causing cytoskeletal breakdown, chromatin condensation, and formation "
            "of membrane-bound apoptotic bodies. Because cellular contents remain contained and are rapidly "
            "recognized by phagocytes, surrounding inflammation is minimal, distinguishing apoptosis from most "
            "forms of accidental necrosis."
        ),
        difficulty="0.42",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[34],
        position=35,
        stem=(
            "During acute bacterial inflammation, a neutrophil repeatedly tethers to and releases from activated "
            "endothelium before firm arrest. Which adhesion interaction is chiefly responsible for this rolling "
            "phase?"
        ),
        answer="Endothelial selectins binding sialyl-Lewis X-containing ligands",
        answer_rationale=(
            "E- and P-selectin form transient low-affinity bonds that slow leukocytes and create rolling along "
            "the vessel wall."
        ),
        distractors=(
            (
                "Leukocyte beta-2 integrins binding ICAM-1 at high affinity",
                "Activated integrins mediate firm adhesion after rolling rather than the repeated tether-release "
                "behavior.",
            ),
            (
                "PECAM-1 interactions across the endothelial junction",
                "PECAM-1 participates mainly in transmigration after the leukocyte has firmly adhered.",
            ),
            (
                "Cadherin binding between adjacent neutrophils",
                "Cadherins organize cell-cell junctions but are not the principal endothelial rolling receptors "
                "in acute inflammation.",
            ),
        ),
        explanation=(
            "Inflammatory cytokines induce endothelial E-selectin and mobilize P-selectin. Their transient bonds "
            "with carbohydrate ligands such as sialyl-Lewis X slow circulating leukocytes into rolling; chemokines "
            "then activate leukocyte integrins for firm ICAM-mediated arrest before diapedesis through the vessel "
            "wall."
        ),
        difficulty="0.51",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[35],
        position=36,
        stem=(
            "A patient with chronic occult gastrointestinal blood loss has hemoglobin 8.9 g/dL and microcytosis. "
            "Which complete iron-study profile is most consistent with depleted body iron stores?"
        ),
        answer="Low ferritin, low serum iron, high TIBC, and low transferrin saturation",
        answer_rationale=(
            "Iron depletion lowers ferritin and circulating iron while the liver increases transferrin, producing "
            "high binding capacity and low saturation."
        ),
        distractors=(
            (
                "High ferritin, low serum iron, low TIBC, and low transferrin saturation",
                "This pattern is more typical of inflammatory iron restriction, where ferritin is preserved or "
                "raised and transferrin falls.",
            ),
            (
                "High ferritin, high serum iron, low TIBC, and high transferrin saturation",
                "This suggests iron overload rather than loss of iron stores from chronic bleeding.",
            ),
            (
                "Normal ferritin, normal serum iron, high TIBC, and high transferrin saturation",
                "High saturation is incompatible with depleted available iron, and the overall set is internally "
                "inconsistent.",
            ),
        ),
        explanation=(
            "Ferritin usually falls early as storage iron is exhausted, followed by reduced serum iron. Hepatic "
            "transferrin production increases, raising total iron-binding capacity, but little iron is available "
            "to occupy it, so transferrin saturation falls. This integrated pattern supports iron deficiency while "
            "the bleeding source still requires evaluation."
        ),
        difficulty="0.49",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[36],
        position=37,
        stem=(
            "A 5-year-old develops edema and heavy proteinuria after a respiratory infection. Light microscopy "
            "is nearly normal and immunofluorescence is negative. Which ultrastructural finding is most likely?"
        ),
        answer="Diffuse effacement of podocyte foot processes",
        answer_rationale=(
            "Minimal change disease is a podocytopathy whose characteristic lesion is widespread foot-process "
            "effacement on electron microscopy."
        ),
        distractors=(
            (
                "Subepithelial immune deposits with basement-membrane spikes",
                "This is characteristic of membranous nephropathy and would not fit negative immunofluorescence "
                "in a young child.",
            ),
            (
                "Mesangial IgA immune-complex deposition",
                "IgA nephropathy produces positive mesangial immunofluorescence and usually a nephritic "
                "presentation.",
            ),
            (
                "Linear IgG staining along the glomerular basement membrane",
                "Linear staining indicates anti-basement-membrane disease, not minimal change nephrotic syndrome.",
            ),
        ),
        explanation=(
            "Minimal change disease commonly causes childhood nephrotic syndrome with bland light microscopy and "
            "negative immunofluorescence. Electron microscopy demonstrates diffuse podocyte foot-process "
            "effacement, reflecting loss of the normal filtration-slit architecture and explaining the often "
            "selective albuminuria."
        ),
        difficulty="0.46",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[37],
        position=38,
        stem=(
            "A 16-year-old has hundreds of colorectal adenomas and a pathogenic germline APC variant. Loss of the "
            "remaining normal allele most directly causes accumulation of which signaling protein?"
        ),
        answer="Beta-catenin",
        answer_rationale=(
            "APC participates in the beta-catenin destruction complex; biallelic loss activates Wnt transcriptional "
            "signaling."
        ),
        distractors=(
            (
                "Retinoblastoma protein",
                "RB regulates the G1/S checkpoint but is not the principal protein stabilized by APC loss in "
                "familial adenomatous polyposis.",
            ),
            (
                "Mismatch-repair protein MLH1",
                "MLH1 loss causes microsatellite instability, a different colorectal tumorigenesis pathway.",
            ),
            (
                "VHL-bound hypoxia-inducible factor degradation complex",
                "VHL regulates hypoxia signaling in clear-cell renal tumorigenesis rather than APC-driven polyposis.",
            ),
        ),
        explanation=(
            "APC is a tumor suppressor and component of a complex that normally targets beta-catenin for "
            "degradation when Wnt signaling is absent. A germline first hit followed by somatic loss of the remaining "
            "allele permits beta-catenin accumulation, transcription of growth-promoting genes, and formation of "
            "numerous colorectal adenomas."
        ),
        difficulty="0.59",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[38],
        position=39,
        stem=(
            "A breast carcinoma is strongly positive by HER2 immunohistochemistry, and in-situ hybridization shows "
            "many copies of the corresponding genomic region. What molecular alteration is driving the receptor "
            "overexpression?"
        ),
        answer="ERBB2 gene amplification",
        answer_rationale=(
            "HER2 is encoded by ERBB2, and amplification creates excess gene copies that lead to receptor "
            "overexpression and pathway activation."
        ),
        distractors=(
            (
                "ESR1 gene deletion",
                "Loss of the estrogen-receptor gene does not generate multiple HER2 signals or explain HER2 "
                "protein overexpression.",
            ),
            (
                "BRCA1 promoter methylation alone",
                "BRCA1 silencing affects DNA repair but is not the direct copy-number event demonstrated at the "
                "HER2 locus.",
            ),
            (
                "BCR-ABL1 fusion",
                "This tyrosine-kinase fusion is associated with myeloid and selected lymphoid leukemias, not HER2-"
                "amplified breast cancer.",
            ),
        ),
        explanation=(
            "ERBB2 encodes the HER2 receptor tyrosine kinase. Gene amplification produces many ERBB2 copies and "
            "consequent protein overexpression, which can be demonstrated by in-situ hybridization and strong "
            "membranous immunostaining. This alteration is biologically aggressive but also predicts benefit from "
            "appropriately selected HER2-directed therapy."
        ),
        difficulty="0.53",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[39],
        position=40,
        stem=(
            "Fine-needle aspiration of a thyroid nodule shows optically clear overlapping nuclei with longitudinal "
            "grooves and cytoplasmic pseudoinclusions. Which diagnosis is most strongly supported?"
        ),
        answer="Papillary thyroid carcinoma",
        answer_rationale=(
            "Nuclear clearing, grooves, and intranuclear cytoplasmic pseudoinclusions are defining cytologic features "
            "of papillary thyroid carcinoma."
        ),
        distractors=(
            (
                "Medullary thyroid carcinoma",
                "Medullary carcinoma shows neuroendocrine cells and stromal amyloid rather than the classic papillary "
                "nuclear pattern.",
            ),
            (
                "Follicular thyroid carcinoma",
                "Follicular carcinoma requires capsular or vascular invasion and generally lacks these distinctive "
                "nuclear changes.",
            ),
            (
                "Oncocytic thyroid neoplasm",
                "An oncocytic lesion is dominated by granular mitochondria-rich cytoplasm rather than the "
                "diagnostic constellation of nuclear clearing, grooves, and pseudoinclusions.",
            ),
        ),
        explanation=(
            "Papillary thyroid carcinoma is identified primarily by its nuclear morphology: chromatin clearing, "
            "crowding, grooves, and intranuclear cytoplasmic pseudoinclusions. Papillary architecture or psammoma "
            "bodies can support the diagnosis, but the characteristic nuclei distinguish it from follicular, "
            "medullary, and anaplastic neoplasms."
        ),
        difficulty="0.44",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[40],
        position=41,
        stem=(
            "An excised lymph node contains scattered giant binucleate cells with prominent eosinophilic nucleoli "
            "in a mixed inflammatory background. Which immunophenotype best supports classical Hodgkin lymphoma?"
        ),
        answer="CD15 positive, CD30 positive, weak PAX5, and CD45 negative",
        answer_rationale=(
            "Classical Reed-Sternberg cells typically express CD15 and CD30, retain weak B-cell-lineage PAX5, and "
            "lack leukocyte common antigen."
        ),
        distractors=(
            (
                "CD20 strong, CD45 positive, and CD30 negative",
                "This profile supports a conventional mature B-cell neoplasm more than classical Hodgkin lymphoma.",
            ),
            (
                "CD3 positive, TdT positive, and CD15 negative",
                "T-cell and immaturity markers point toward lymphoblastic disease, not classical Reed-Sternberg "
                "cells.",
            ),
            (
                "Cyclin D1 positive, CD5 positive, and CD23 negative",
                "This combination is characteristic of mantle-cell lymphoma rather than classical Hodgkin "
                "lymphoma.",
            ),
        ),
        explanation=(
            "Classical Hodgkin lymphoma contains few neoplastic Reed-Sternberg cells among many reactive cells. "
            "Those tumor cells characteristically show strong CD30, frequent CD15, weak PAX5 reflecting attenuated "
            "B-cell identity, and absence of CD45. The combined morphology and panel are more reliable than any "
            "single marker alone."
        ),
        difficulty="0.61",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[41],
        position=42,
        stem=(
            "A chronic intracellular infection produces compact epithelioid granulomas. Which T-cell-derived "
            "cytokine most directly enhances macrophage microbicidal activity within these lesions?"
        ),
        answer="Interferon-gamma",
        answer_rationale=(
            "Th1-derived interferon-gamma classically activates macrophages, increasing their ability to contain "
            "and kill intracellular organisms."
        ),
        distractors=(
            (
                "Interleukin-4",
                "IL-4 promotes Th2 responses and alternative macrophage activation rather than the classical "
                "microbicidal program.",
            ),
            (
                "Interleukin-5",
                "IL-5 chiefly supports eosinophil growth and activation, which does not drive epithelioid granuloma "
                "macrophage killing.",
            ),
            (
                "Interleukin-10",
                "IL-10 is anti-inflammatory and suppresses macrophage activation, opposing the requested response.",
            ),
        ),
        explanation=(
            "Persistent intracellular antigens stimulate a Th1 response. Interferon-gamma from sensitized T cells "
            "activates macrophages, promotes their epithelioid transformation, and improves intracellular killing; "
            "tumor necrosis factor helps recruit and maintain the organized granuloma, but interferon-gamma is the "
            "key macrophage-activating signal."
        ),
        difficulty="0.48",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[42],
        position=43,
        stem=(
            "A cardiac biopsy contains extracellular deposits that stain salmon-red with Congo red. Under polarized "
            "light, which optical finding confirms amyloid's ordered fibril structure?"
        ),
        answer="Apple-green birefringence",
        answer_rationale=(
            "Congo-red molecules align along amyloid beta-pleated sheets and generate characteristic apple-green "
            "birefringence in polarized light."
        ),
        distractors=(
            (
                "Bright red fluorescence after Ziehl-Neelsen staining",
                "Acid-fast fluorescence or staining identifies mycobacterial cell walls, not extracellular amyloid "
                "fibrils.",
            ),
            (
                "Blue metachromasia with toluidine blue",
                "Metachromasia is associated with substances such as mast-cell granules and is not the confirmatory "
                "Congo-red optical feature.",
            ),
            (
                "Black staining with a silver reticulin preparation",
                "Reticulin stains framework fibers and does not demonstrate the beta-pleated sheet property of "
                "amyloid.",
            ),
        ),
        explanation=(
            "Amyloid proteins share a beta-pleated sheet conformation despite different precursor proteins. Congo "
            "red binds in an ordered orientation along these fibrils, and polarized microscopy produces the classic "
            "apple-green birefringence. The finding confirms amyloid but does not by itself determine the precursor, "
            "which requires typing."
        ),
        difficulty="0.39",
        seconds=50,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[43],
        position=44,
        stem=(
            "After a major placental abruption, an obstetric patient becomes oliguric and bleeds from the gums. "
            "A peripheral smear contains fragmented erythrocytes. Which coagulation profile would confirm a "
            "systemic consumptive process rather than isolated thrombocytopenia?"
        ),
        answer="Low platelets, prolonged PT and aPTT, low fibrinogen, and high D-dimer",
        answer_rationale=(
            "Systemic coagulation activation consumes platelets and factors while secondary fibrinolysis raises "
            "fibrin-degradation products."
        ),
        distractors=(
            (
                "Normal platelets, isolated prolonged aPTT, normal fibrinogen, and normal D-dimer",
                "This isolated intrinsic-pathway pattern does not show consumptive coagulation or secondary "
                "fibrinolysis.",
            ),
            (
                "High platelets, shortened PT, high fibrinogen, and low D-dimer",
                "The direction of every major consumptive marker is opposite to overt DIC.",
            ),
            (
                "Low platelets, normal PT and aPTT, normal fibrinogen, and low D-dimer",
                "This may suggest isolated platelet consumption but lacks the factor consumption and fibrin turnover "
                "expected in DIC.",
            ),
        ),
        explanation=(
            "DIC generates widespread thrombin and fibrin, causing microvascular thrombosis while simultaneously "
            "consuming platelets and clotting factors. PT and aPTT often prolong, fibrinogen falls, and fibrin "
            "breakdown elevates D-dimer; the coexistence of bleeding and organ ischemia reflects the same systemic "
            "process."
        ),
        difficulty="0.52",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[44],
        position=45,
        stem=(
            "A blood-bank investigation of an abrupt transfusion reaction finds donor-cell agglutination, a "
            "complement-positive direct antiglobulin test, and rapidly rising plasma-free hemoglobin. Which "
            "pre-existing recipient factor initiated this event?"
        ),
        answer="Preformed recipient IgM activating complement against donor ABO antigens",
        answer_rationale=(
            "Naturally occurring ABO isohemagglutinins efficiently fix complement, producing rapid intravascular "
            "destruction of mismatched red cells."
        ),
        distractors=(
            (
                "Recipient IgE triggering mast-cell degranulation on donor erythrocytes",
                "IgE explains allergic transfusion reactions but not brisk complement-mediated hemoglobinuria and "
                "flank pain.",
            ),
            (
                "Donor T cells attacking recipient marrow over several weeks",
                "This describes transfusion-associated graft-versus-host disease, which is delayed and not an acute "
                "hemolytic event.",
            ),
            (
                "New recipient IgG formed months later against a minor antigen",
                "A newly generated delayed antibody response cannot explain a reaction beginning within minutes of "
                "the incompatible transfusion.",
            ),
        ),
        explanation=(
            "ABO-incompatible transfusion exposes donor red cells to pre-existing recipient IgM antibodies. Their "
            "pentameric structure strongly activates complement, causing immediate intravascular hemolysis, free "
            "hemoglobin, hypotension, and possible DIC or kidney injury; the transfusion must be stopped and the "
            "reaction investigated urgently."
        ),
        difficulty="0.57",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[45],
        position=46,
        stem=(
            "An infant has tumors arising independently in both retinas, and germline testing identifies one "
            "nonfunctional RB1 allele in every nucleated cell. What event is required in an individual retinal "
            "precursor for a tumor to form?"
        ),
        answer="Somatic loss or inactivation of the remaining functional RB1 allele",
        answer_rationale=(
            "RB1 is a tumor-suppressor gene; a germline first hit predisposes many retinal cells, but each tumor "
            "requires a second hit affecting the normal allele."
        ),
        distractors=(
            (
                "Amplification of the inherited nonfunctional RB1 allele",
                "More copies of an already inactive allele do not supply the required loss of remaining tumor-"
                "suppressor function.",
            ),
            (
                "Activation of both normal RB1 alleles by phosphorylation",
                "Only one normal allele remains, and RB phosphorylation functionally releases the cell-cycle brake "
                "rather than restoring it.",
            ),
            (
                "Maternal mitochondrial DNA deletion in the retinal cell",
                "Retinoblastoma predisposition follows nuclear RB1 tumor-suppressor genetics, not mitochondrial "
                "inheritance.",
            ),
        ),
        explanation=(
            "Heritable retinoblastoma follows the two-hit model. A child inherits one defective RB1 allele, making "
            "every retinal precursor one event away from complete loss; independent somatic deletion, mutation, or "
            "silencing of the remaining allele can therefore generate multiple bilateral tumors at an early age."
        ),
        difficulty="0.59",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[46],
        position=47,
        stem=(
            "Purulent material from a deep skin abscess grows golden colonies of gram-positive cocci in clusters. "
            "The isolate is catalase positive. Which additional bedside laboratory result most strongly identifies "
            "the organism?"
        ),
        answer="Plasma coagulation caused by coagulase activity",
        answer_rationale=(
            "Staphylococcus aureus is characteristically coagulase positive, distinguishing it from most other "
            "clinically common staphylococci."
        ),
        distractors=(
            (
                "Bile solubility with optochin susceptibility",
                "These properties identify Streptococcus pneumoniae, a catalase-negative diplococcus rather than "
                "cluster-forming staphylococci.",
            ),
            (
                "PYR positivity with growth in 6.5% sodium chloride",
                "This pattern supports Enterococcus species and does not fit catalase-positive golden clustered "
                "cocci.",
            ),
            (
                "Bacitracin susceptibility with beta-hemolysis",
                "This traditional phenotype points toward group A streptococci, which are catalase negative and form "
                "chains.",
            ),
        ),
        explanation=(
            "Staphylococcus aureus commonly forms golden-pigmented colonies, grows as gram-positive coccal clusters, "
            "and produces catalase. Demonstration of bound or free coagulase strongly supports the species by "
            "showing its capacity to convert fibrinogen to fibrin, helping separate it from coagulase-negative "
            "staphylococci."
        ),
        difficulty="0.38",
        seconds=50,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[47],
        position=48,
        stem=(
            "A slow-growing bacillus remains red after carbol-fuchsin staining followed by acid-alcohol decolorization. "
            "Which cell-envelope component is chiefly responsible for this staining behavior?"
        ),
        answer="Long-chain mycolic acids in a lipid-rich cell wall",
        answer_rationale=(
            "The waxy mycolate layer retains carbol-fuchsin despite acid-alcohol treatment and produces acid-fastness."
        ),
        distractors=(
            (
                "Lipopolysaccharide containing lipid A",
                "Lipid A is an outer-membrane component of gram-negative bacteria and does not confer classic acid-"
                "fast staining.",
            ),
            (
                "A thick capsule made only of hyaluronic acid",
                "Capsular hyaluronic acid can resist phagocytosis but does not retain carbol-fuchsin after acid "
                "decolorization.",
            ),
            (
                "Teichoic acids anchored to peptidoglycan",
                "Teichoic acids characterize many gram-positive walls but are not the basis of mycobacterial acid-"
                "fastness.",
            ),
        ),
        explanation=(
            "Mycobacterial envelopes contain abundant long-chain mycolic acids linked to an arabinogalactan-"
            "peptidoglycan core. This hydrophobic, waxy barrier is difficult to stain, but once heated or detergent-"
            "assisted carbol-fuchsin penetrates, it resists removal by acid-alcohol, creating the acid-fast phenotype."
        ),
        difficulty="0.37",
        seconds=50,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[48],
        position=49,
        stem=(
            "A 72-year-old receiving chronic glucocorticoids develops meningitis. Cerebrospinal fluid culture grows "
            "a small gram-positive rod with tumbling motility that is not reliably covered by third-generation "
            "cephalosporins. Which pathogen is most likely?"
        ),
        answer="Listeria monocytogenes",
        answer_rationale=(
            "Listeria causes meningitis in older or immunocompromised hosts, shows tumbling motility, and is "
            "intrinsically resistant to usual cephalosporin therapy."
        ),
        distractors=(
            (
                "Streptococcus pneumoniae",
                "This is a gram-positive lancet-shaped diplococcus rather than a tumbling motile rod and is generally "
                "targeted by cephalosporin-based empiric therapy.",
            ),
            (
                "Neisseria meningitidis",
                "Meningococcus is an oxidase-positive gram-negative diplococcus and does not display tumbling "
                "motility.",
            ),
            (
                "Haemophilus influenzae",
                "This organism is a small gram-negative coccobacillus requiring X and V factors, not a motile gram-"
                "positive rod.",
            ),
        ),
        explanation=(
            "Listeria monocytogenes is a facultative intracellular gram-positive rod that particularly affects "
            "neonates, pregnant patients, older adults, and people with impaired cellular immunity. Tumbling motility "
            "and cephalosporin resistance are useful clues, and empiric meningitis regimens for at-risk adults add "
            "ampicillin to cover it."
        ),
        difficulty="0.50",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[49],
        position=50,
        stem=(
            "Several days after extensive thermal injury, a patient develops sepsis and a burn eschar produces "
            "blue-green drainage with a sweet, grape-like odor. Which organism best fits this wound phenotype?"
        ),
        answer="Pseudomonas aeruginosa",
        answer_rationale=(
            "Pseudomonas commonly infects burns and produces pigments such as pyocyanin together with a characteristic "
            "fruity odor."
        ),
        distractors=(
            (
                "Clostridium perfringens",
                "This anaerobe causes myonecrosis with gas and severe pain, not the characteristic blue-green pigment "
                "described.",
            ),
            (
                "Streptococcus pyogenes",
                "Group A streptococcus can cause invasive soft-tissue infection but does not produce pyocyanin or the "
                "typical fruity odor.",
            ),
            (
                "Candida albicans",
                "Candida may colonize critically ill patients but does not create this pigmented oxidase-positive burn "
                "wound phenotype.",
            ),
        ),
        explanation=(
            "Pseudomonas aeruginosa thrives in moist environments and is a major opportunistic pathogen in extensive "
            "burns. Its pyocyanin and pyoverdine pigments can color drainage blue-green, and volatile compounds create "
            "a characteristic fruity odor; invasive disease can progress rapidly to bacteremia and necrotic skin "
            "lesions."
        ),
        difficulty="0.42",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[50],
        position=51,
        stem=(
            "After a prolonged antibiotic course, a hospitalized patient develops profuse diarrhea and colonic "
            "pseudomembranes. The principal cytotoxin enters enterocytes and disrupts their actin cytoskeleton. Which "
            "molecular action causes this injury?"
        ),
        answer="Glucosylation and inactivation of Rho-family GTPases",
        answer_rationale=(
            "Clostridioides difficile toxin B modifies Rho proteins, causing actin depolymerization, loss of cell shape, "
            "and barrier failure."
        ),
        distractors=(
            (
                "ADP-ribosylation that permanently activates Gs alpha",
                "This is the mechanism of cholera toxin, which drives chloride secretion without forming the same "
                "pseudomembranous injury.",
            ),
            (
                "Cleavage of synaptobrevin at inhibitory nerve terminals",
                "This describes tetanus neurotoxin action and does not explain antibiotic-associated colitis.",
            ),
            (
                "Inhibition of the 60S ribosomal subunit by depurinating rRNA",
                "This mechanism belongs to Shiga-family toxins rather than the Rho-targeting C. difficile cytotoxin.",
            ),
        ),
        explanation=(
            "C. difficile toxin B is a glucosyltransferase that inactivates Rho-family small GTPases. The resulting "
            "collapse of actin architecture disrupts tight junctions, rounds and kills epithelial cells, and promotes "
            "inflammation and pseudomembrane formation; this differs mechanistically from secretory enterotoxins that "
            "alter cyclic nucleotides."
        ),
        difficulty="0.69",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[51],
        position=52,
        stem=(
            "A patient recovering from acute hepatitis B has undetectable HBsAg, but anti-HBs has not yet appeared. "
            "Which serologic marker is most useful for recognizing infection during this interval?"
        ),
        answer="IgM antibody to hepatitis B core antigen",
        answer_rationale=(
            "IgM anti-HBc remains detectable during the serologic window between disappearance of surface antigen "
            "and appearance of surface antibody."
        ),
        distractors=(
            (
                "IgG antibody to hepatitis B surface antigen",
                "Anti-HBs is specifically absent during the window described and is not classed as an IgG-only test "
                "result here.",
            ),
            (
                "Hepatitis B e antigen alone",
                "HBeAg reflects active replication in selected phases but may already be absent and is not the key "
                "window marker.",
            ),
            (
                "IgM antibody to hepatitis A virus",
                "This marker diagnoses acute hepatitis A and provides no evidence of hepatitis B infection.",
            ),
        ),
        explanation=(
            "During resolution of acute hepatitis B, HBsAg may disappear before protective anti-HBs becomes "
            "detectable. IgM anti-HBc bridges this window and indicates recent infection; total or IgG anti-HBc can "
            "persist much longer, so the IgM class is important when timing an acute episode."
        ),
        difficulty="0.53",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[52],
        position=53,
        stem=(
            "Twelve days after an infusion of animal-derived immunoglobulin, a child develops palpable purpura, "
            "synovitis, and hematuria. Vessel-wall immunofluorescence is granular, and circulating complement is "
            "consumed. Which effector process produced the illness?"
        ),
        answer="Circulating immune-complex deposition with complement activation",
        answer_rationale=(
            "Antibodies bind soluble foreign proteins, and the resulting complexes deposit in vessels and glomeruli, "
            "producing a type III hypersensitivity reaction."
        ),
        distractors=(
            (
                "IgE-mediated mast-cell activation within minutes",
                "Immediate type I hypersensitivity occurs rapidly and does not explain delayed arthralgia, proteinuria, "
                "and complement consumption.",
            ),
            (
                "Antibody-dependent destruction of a fixed cell-surface antigen",
                "This describes type II hypersensitivity rather than deposition of soluble circulating complexes in "
                "multiple tissues.",
            ),
            (
                "Delayed T-cell cytotoxicity without antibody involvement",
                "Type IV reactions are T-cell mediated and do not characteristically consume complement through "
                "circulating complexes.",
            ),
        ),
        explanation=(
            "Serum sickness is a systemic type III hypersensitivity reaction. Antibodies generated against persistent "
            "foreign soluble antigen form complexes that circulate, deposit in vessel walls, joints, and glomeruli, "
            "and activate complement; this accounts for the delayed onset, rash, arthralgia, renal findings, and low "
            "complement."
        ),
        difficulty="0.55",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[53],
        position=54,
        stem=(
            "A patient beginning eculizumab is vaccinated and counselled about a specific increase in invasive "
            "meningococcal disease. The drug prevents C5 cleavage. Which host-defence structure is consequently "
            "unable to assemble?"
        ),
        answer="The C5b-C9 membrane attack complex",
        answer_rationale=(
            "C5 cleavage initiates terminal-complement assembly, so blockade prevents formation of the bactericidal "
            "membrane pore."
        ),
        distractors=(
            (
                "The C3b opsonin coat",
                "C3 activation and deposition occur upstream of C5 and are not the structure directly assembled from "
                "the terminal components.",
            ),
            (
                "The neutrophil NADPH-oxidase complex",
                "Oxidative-burst machinery is intracellular phagocyte equipment and is not constructed by complement "
                "cleavage products.",
            ),
            (
                "The B-cell antigen-receptor complex",
                "B-cell receptors are immunoglobulin-associated signalling structures and do not require C5 cleavage "
                "for assembly.",
            ),
        ),
        explanation=(
            "Eculizumab prevents C5 from yielding C5a and C5b. Without C5b, C6, C7, C8, and multiple C9 molecules "
            "cannot assemble the membrane attack complex that forms pores in susceptible bacteria. This pharmacologic "
            "terminal-complement defect explains the meningococcal-risk counselling and preventive measures."
        ),
        difficulty="0.49",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[54],
        position=55,
        stem=(
            "A newborn has truncus arteriosus, hypocalcemic seizures, an absent thymic shadow, and profound T-cell "
            "lymphopenia. Which developmental abnormality best explains the immune defect?"
        ),
        answer="Failure of third- and fourth-pharyngeal-pouch development",
        answer_rationale=(
            "DiGeorge syndrome disrupts thymic and parathyroid development, producing T-cell deficiency and "
            "hypocalcemia alongside conotruncal anomalies."
        ),
        distractors=(
            (
                "Failure of bursal-equivalent B-cell maturation in bone marrow",
                "A primary B-cell maturation block causes agammaglobulinemia, not absent thymus with conotruncal and "
                "parathyroid defects.",
            ),
            (
                "Defective lysosomal trafficking in neutrophils",
                "This mechanism causes disorders such as Chediak-Higashi syndrome and does not produce the stated "
                "embryologic anomalies.",
            ),
            (
                "Failure of terminal complement-complex assembly",
                "Complement deficiency predisposes to Neisseria but does not cause thymic aplasia, hypocalcemia, or "
                "cardiac outflow defects.",
            ),
        ),
        explanation=(
            "DiGeorge syndrome, commonly associated with a 22q11.2 deletion, disrupts development of the third and "
            "fourth pharyngeal pouches and related neural-crest-dependent structures. Thymic hypoplasia impairs T-cell "
            "maturation, parathyroid hypoplasia causes hypocalcemia, and conotruncal cardiac malformations provide a "
            "recognizable syndromic combination."
        ),
        difficulty="0.52",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[55],
        position=56,
        stem=(
            "A child with falciparum malaria develops coma despite a modest number of circulating parasitized "
            "erythrocytes. Which parasite-host interaction explains severe microvascular sequestration in the brain?"
        ),
        answer="PfEMP1-mediated adhesion of infected erythrocytes to endothelial receptors",
        answer_rationale=(
            "Variant PfEMP1 proteins form knobs on infected red cells, enabling cytoadherence and sequestration away "
            "from splenic clearance."
        ),
        distractors=(
            (
                "Duffy-antigen invasion restricted to reticulocytes",
                "Duffy-dependent invasion is associated with Plasmodium vivax and does not explain falciparum cerebral "
                "sequestration.",
            ),
            (
                "Erythrocyte rosetting caused solely by anti-malarial antibodies",
                "Antibodies are not the sole cause; parasite-expressed adhesion proteins are central to endothelial "
                "binding and sequestration.",
            ),
            (
                "Release of merozoites only from hepatocytes into portal blood",
                "The hepatic stage precedes erythrocytic disease and does not directly produce cerebral capillary "
                "cytoadherence.",
            ),
        ),
        explanation=(
            "P. falciparum exports PfEMP1 to knob-like structures on infected erythrocytes. Binding to endothelial "
            "receptors such as ICAM-1 and CD36 sequesters mature parasite stages in small vessels, avoiding splenic "
            "removal but obstructing microcirculation and activating endothelium; this is fundamental to cerebral "
            "and other severe malaria syndromes."
        ),
        difficulty="0.68",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[56],
        position=57,
        stem=(
            "A traveler develops bloody diarrhea followed weeks later by fever and right-upper-quadrant pain. Imaging "
            "shows a solitary right-lobe liver abscess, and aspirate is thick brown material without abundant "
            "neutrophils. Which organism is most likely?"
        ),
        answer="Entamoeba histolytica",
        answer_rationale=(
            "Invasive trophozoites cause flask-shaped colonic ulcers and can spread through the portal circulation to "
            "form an amoebic liver abscess."
        ),
        distractors=(
            (
                "Giardia duodenalis",
                "Giardia causes noninvasive malabsorptive diarrhea and does not produce bloody colitis or liver "
                "abscesses.",
            ),
            (
                "Echinococcus granulosus",
                "Hydatid disease forms a structured parasitic cyst with daughter cysts rather than preceding "
                "dysentery and a necrotic amoebic-type abscess.",
            ),
            (
                "Klebsiella pneumoniae",
                "Klebsiella may cause a pyogenic liver abscess rich in inflammatory cells and cultivable bacteria, "
                "not this post-dysenteric paucicellular lesion.",
            ),
        ),
        explanation=(
            "E. histolytica trophozoites invade colonic mucosa, producing flask-shaped ulcers and dysentery, then may "
            "enter portal venules and seed the right hepatic lobe. Liquefied necrotic material in an amoebic abscess is "
            "classically brown and contains relatively few inflammatory cells because viable trophozoites concentrate "
            "near the lesion's edge."
        ),
        difficulty="0.51",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[57],
        position=58,
        stem=(
            "A patient with new focal seizures has multiple parenchymal ring lesions at different stages, several with "
            "an eccentric internal scolex. Which exposure produced the tissue larval infection?"
        ),
        answer="Ingestion of Taenia solium eggs shed by a human tapeworm carrier",
        answer_rationale=(
            "Swallowed eggs release oncospheres that disseminate and develop into cysticerci in brain and other tissues."
        ),
        distractors=(
            (
                "Eating pork containing cysticerci without subsequent egg exposure",
                "Ingested pork cysticerci usually mature into an intestinal adult tapeworm; tissue cysticercosis follows "
                "ingested eggs.",
            ),
            (
                "Skin penetration by freshwater cercariae",
                "This is the route for schistosome infection and does not produce cysts with a Taenia scolex in brain.",
            ),
            (
                "Ingestion of fish carrying Diphyllobothrium larvae",
                "Fish tapeworm infection is associated with intestinal disease and possible vitamin B12 deficiency, "
                "not neurocysticercosis.",
            ),
        ),
        explanation=(
            "Neurocysticercosis occurs when a person ingests T. solium eggs from fecal contamination or autoinfection. "
            "Oncospheres penetrate the bowel and disseminate hematogenously to form larval cysticerci in the central "
            "nervous system. By contrast, eating undercooked pork containing cysticerci produces the intestinal adult "
            "tapeworm and can make the person an egg source."
        ),
        difficulty="0.58",
        seconds=70,
    ),
)

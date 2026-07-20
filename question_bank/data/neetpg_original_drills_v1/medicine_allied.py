from __future__ import annotations

from question_bank.data.neetpg_mock_v1.catalog import MOCK_V1_QUESTIONS
from question_bank.data.neetpg_mock_v1.schema import QuestionSpec, QuestionStyle

from .builder import original_drill

QUESTIONS: tuple[QuestionSpec, ...] = (
    original_drill(
        original=MOCK_V1_QUESTIONS[58],
        position=59,
        stem=(
            "At an outdoor scene, a deceased person is lying face down. Blanching from ground "
            "pressure is present on the chest, yet non-blanching lividity is fixed over the back "
            "and calves. Which reconstruction best accounts for this mismatch?"
        ),
        answer="The body remained supine until lividity fixed and was later turned face down",
        answer_rationale=(
            "Fixed lividity on the posterior surface records the earlier dependent position and "
            "does not redistribute completely after later movement."
        ),
        distractors=(
            (
                "The person remained face down continuously after death",
                "Continuous prone positioning should produce dependent anterior lividity rather "
                "than fixed posterior lividity.",
            ),
            (
                "The posterior colour proves death from hypothermia",
                "The distribution reflects gravity and position; colour or location alone does "
                "not establish hypothermia as the cause of death.",
            ),
            (
                "The finding dates death to an exact six-hour interval",
                "Fixation varies with environment and physiology, so it cannot provide an exact "
                "time since death in isolation.",
            ),
        ),
        explanation=(
            "Livor mortis develops in dependent vessels. Once substantially fixed, it persists "
            "despite repositioning, so posterior fixed lividity in a prone body supports movement "
            "from an earlier supine position. Scene pressure marks and other postmortem findings "
            "should still be integrated before giving a qualified reconstruction."
        ),
        difficulty="0.58",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[59],
        position=60,
        stem=(
            "A muscle sample obtained soon after death becomes stiff even though no action "
            "potentials are being generated. Calcium has exposed actin-binding sites, but the "
            "myosin heads cannot detach. Which intracellular change most directly explains this?"
        ),
        answer="Depletion of ATP prevents actin-myosin cross-bridge release",
        answer_rationale=(
            "ATP binding is required for myosin to detach from actin; its depletion locks formed "
            "cross-bridges and produces rigor."
        ),
        distractors=(
            (
                "Excess ATP keeps myosin continuously attached to actin",
                "ATP promotes cross-bridge detachment rather than locking myosin onto actin, so "
                "excess ATP does not explain rigor.",
            ),
            (
                "Complete removal of calcium exposes additional actin sites",
                "Lower cytosolic calcium covers actin-binding sites and favours relaxation rather "
                "than persistent contraction.",
            ),
            (
                "New acetylcholine synthesis drives sustained motor-endplate firing",
                "Rigor is a postmortem biochemical process and does not require ongoing neural "
                "transmission at the motor endplate.",
            ),
        ),
        explanation=(
            "After death, oxidative phosphorylation stops and ATP stores fall. Calcium leaks into "
            "the cytosol and permits cross-bridge formation, but without fresh ATP the myosin heads "
            "cannot disengage from actin. The resulting locked cross-bridges create rigor mortis "
            "until proteolysis later disrupts the contractile apparatus."
        ),
        difficulty="0.49",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[60],
        position=61,
        stem=(
            "A body is recovered from a poorly insulated room after an unknown interval. The room "
            "temperature fluctuated overnight, the person had a recent febrile illness, rigor is "
            "partial, and lividity is not fully fixed. How should the postmortem interval be stated?"
        ),
        answer="As a qualified range integrating the scene, temperature, and several postmortem signs",
        answer_rationale=(
            "Each sign has substantial biological and environmental variation, so converging "
            "observations support a cautious interval rather than a precise timestamp."
        ),
        distractors=(
            (
                "As an exact hour calculated from the current rectal temperature alone",
                "A single temperature reading is vulnerable to ambient fluctuation, fever, body "
                "habitus, clothing, and measurement uncertainty.",
            ),
            (
                "As exactly four hours because rigor is only partial",
                "The onset and progression of rigor vary widely and cannot independently fix the "
                "time since death to one value.",
            ),
            (
                "As unknowable, with no attempt to combine scene and body findings",
                "Uncertainty should be expressed, but a defensible range can still be estimated by "
                "integrating independent findings and modifiers.",
            ),
        ),
        explanation=(
            "Postmortem interval estimation is probabilistic. Temperature change, lividity, rigor, "
            "scene conditions, clothing, illness, body size, and decomposition should be assessed "
            "together. A range with explicit assumptions and limitations is more defensible than an "
            "exact time inferred from any single evolving sign."
        ),
        difficulty="0.63",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[61],
        position=62,
        stem=(
            "A mechanic is found confused beside a running petrol generator in a closed repair bay. "
            "After rescue, arterial blood gas shows PaO2 96 mmHg and the monitor displays SpO2 99%, "
            "yet a coworker from the same bay has headache and vomiting. Which measurement can expose "
            "the oxygen-carrying defect hidden by these readings?"
        ),
        answer="Measurement of carboxyhaemoglobin by blood co-oximetry",
        answer_rationale=(
            "Multiwavelength co-oximetry distinguishes carboxyhaemoglobin from oxyhaemoglobin even "
            "when dissolved oxygen tension remains normal."
        ),
        distractors=(
            (
                "Repeat conventional pulse oximetry after warming the hand",
                "Standard pulse oximetry cannot reliably distinguish oxyhaemoglobin from "
                "carboxyhaemoglobin and may appear reassuring.",
            ),
            (
                "Use PaO2 alone as the measure of tissue oxygen carriage",
                "PaO2 reflects dissolved plasma oxygen and may be normal despite impaired "
                "haemoglobin oxygen carriage from carbon monoxide.",
            ),
            (
                "Order a serum cholinesterase activity level",
                "Cholinesterase testing supports organophosphate exposure, not carbon monoxide "
                "binding to haemoglobin.",
            ),
        ),
        explanation=(
            "Carbon monoxide reduces oxygen delivery by forming carboxyhaemoglobin and altering the "
            "remaining haemoglobin's oxygen affinity. Conventional pulse oximetry and PaO2 can both "
            "look normal. Blood co-oximetry directly measures carboxyhaemoglobin and is the relevant "
            "confirmatory test, although treatment must not wait for the result."
        ),
        difficulty="0.57",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[62],
        position=63,
        stem=(
            "A garage worker is brought out of an enclosed space with dizziness, vomiting, and "
            "transient loss of consciousness after an engine ran nearby. Carbon monoxide exposure "
            "is strongly suspected, but the co-oximetry result will take 25 minutes. What should be "
            "done immediately?"
        ),
        answer="Administer high-concentration oxygen through a tight-fitting reservoir mask",
        answer_rationale=(
            "Immediate high inspired oxygen accelerates carbon monoxide elimination and treats "
            "tissue hypoxia; laboratory confirmation should not delay it."
        ),
        distractors=(
            (
                "Wait for the carboxyhaemoglobin value before giving oxygen",
                "A delay prolongs cellular hypoxia and is unsafe when the exposure history and "
                "symptoms already support carbon monoxide poisoning.",
            ),
            (
                "Give intravenous methylene blue as the first antidote",
                "Methylene blue is used for significant methaemoglobinaemia and is not first-line "
                "therapy for carbon monoxide poisoning.",
            ),
            (
                "Induce vomiting to remove inhaled carbon monoxide",
                "Carbon monoxide is inhaled and already systemically absorbed; gastric "
                "decontamination offers no benefit and may cause aspiration.",
            ),
        ),
        explanation=(
            "Suspected carbon monoxide poisoning is treated immediately with the highest practical "
            "concentration of oxygen, while airway, breathing, circulation, neurologic status, and "
            "cardiac injury are assessed. Co-oximetry helps confirm exposure, and hyperbaric oxygen "
            "may later be considered for selected severe presentations."
        ),
        difficulty="0.46",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[63],
        position=64,
        stem=(
            "A new rapid test is compared with a definitive reference standard in 500 adults. The "
            "reference standard identifies disease in 160 adults, of whom 144 have a positive rapid "
            "test. What is the sensitivity of the rapid test?"
        ),
        answer="90%",
        answer_rationale=(
            "Sensitivity is true positives divided by all people with disease: 144 divided by 160 "
            "equals 0.90, or 90%."
        ),
        distractors=(
            (
                "10%",
                "This is the false-negative proportion, calculated as 16 divided by 160, rather "
                "than the sensitivity.",
            ),
            (
                "28.8%",
                "This divides true positives by the full study population and therefore does not "
                "condition on reference-standard disease.",
            ),
            (
                "96.8%",
                "This value is not obtained from the true-positive and false-negative cells given "
                "for the diseased group.",
            ),
        ),
        explanation=(
            "Sensitivity asks how often the index test is positive among people who truly have the "
            "disease. Here there are 144 true positives and 16 false negatives, so sensitivity is "
            "144/(144+16) = 144/160 = 90%. Results among participants without disease are not part "
            "of this calculation."
        ),
        difficulty="0.44",
        seconds=75,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[64],
        position=65,
        stem=(
            "In a validation study, 240 participants are free of disease by the reference standard. "
            "The index test is falsely positive in 36 of them. What is the specificity of the index "
            "test?"
        ),
        answer="85%",
        answer_rationale=(
            "There are 204 true negatives, so specificity is 204 divided by 240, which equals 85%."
        ),
        distractors=(
            (
                "15%",
                "Fifteen percent is the false-positive proportion, not the true-negative proportion "
                "requested by specificity.",
            ),
            (
                "36%",
                "The number of false positives is a count, and treating it as a percentage ignores "
                "the 240-person non-diseased denominator.",
            ),
            (
                "204%",
                "The true-negative count must be divided by all reference-negative participants; a "
                "count itself is not a valid percentage.",
            ),
        ),
        explanation=(
            "Specificity is the probability that the test is negative among people who do not have "
            "the disease. Of 240 reference-negative participants, 36 are false positive and 204 are "
            "true negative. Therefore specificity is 204/(204+36) = 204/240 = 0.85, or 85%."
        ),
        difficulty="0.43",
        seconds=70,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[65],
        position=66,
        stem=(
            "A test with unchanged sensitivity and specificity is first used in an asymptomatic "
            "population where disease prevalence is 3%, then in a referral clinic where prevalence "
            "is 30%. What change should be expected in the referral clinic?"
        ),
        answer="A larger proportion of positive results will be true positives",
        answer_rationale=(
            "Higher pretest prevalence increases positive predictive value when the test's "
            "sensitivity and specificity remain unchanged."
        ),
        distractors=(
            (
                "Sensitivity will necessarily rise tenfold",
                "Sensitivity is an intrinsic conditional test characteristic in this comparison and "
                "is specified as unchanged.",
            ),
            (
                "Specificity will fall to one tenth of its original value",
                "Changing prevalence alone does not mathematically force the stated specificity to "
                "change.",
            ),
            (
                "A smaller proportion of positive results will represent disease",
                "That direction is opposite to the expected rise in positive predictive value in a "
                "higher-prevalence setting.",
            ),
        ),
        explanation=(
            "Positive predictive value depends on both test performance and pretest prevalence. In "
            "the referral clinic, true disease contributes a larger share of all tested patients, so "
            "a positive result is more likely to be a true positive. Sensitivity and specificity are "
            "held constant in the scenario."
        ),
        difficulty="0.52",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[66],
        position=67,
        stem=(
            "The same screening assay is moved from a specialty clinic to a community with much "
            "lower disease prevalence. The assay threshold and laboratory performance do not "
            "change. Which paired effect on predictive values is most likely?"
        ),
        answer="Positive predictive value decreases and negative predictive value increases",
        answer_rationale=(
            "With fewer diseased people, false positives form a larger share of positive results "
            "while true negatives dominate negative results."
        ),
        distractors=(
            (
                "Both positive and negative predictive values increase",
                "Lower prevalence does not improve both measures; it reduces the probability that a "
                "positive result represents true disease.",
            ),
            (
                "Positive predictive value increases and negative predictive value decreases",
                "This is the usual direction when prevalence rises, not when the test is moved to a "
                "lower-prevalence setting.",
            ),
            (
                "Neither predictive value changes because sensitivity is fixed",
                "Predictive values depend on prevalence even when sensitivity and specificity stay "
                "constant.",
            ),
        ),
        explanation=(
            "In a low-prevalence population, most tested people are disease-free. False positives "
            "therefore dilute the positive results and lower PPV, whereas the abundance of true "
            "negatives makes a negative result more reassuring and raises NPV. This is why predictive "
            "values must be interpreted in the tested population."
        ),
        difficulty="0.55",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[67],
        position=68,
        stem=(
            "During one year, 72 of 600 workers exposed to a solvent develop dermatitis, compared "
            "with 30 of 600 unexposed workers. What is the risk difference attributable to the "
            "exposure?"
        ),
        answer="7 percentage points",
        answer_rationale=(
            "Risk is 12% in exposed workers and 5% in unexposed workers, so the absolute excess is "
            "12% minus 5% = 7 percentage points."
        ),
        distractors=(
            (
                "2.4 percentage points",
                "The value 2.4 corresponds to a ratio of the two risks, not their absolute "
                "difference in percentage points.",
            ),
            (
                "17 percentage points",
                "Adding the two risks gives 17%, but risk difference requires subtraction of the "
                "unexposed risk from the exposed risk.",
            ),
            (
                "42 percentage points",
                "The excess count of 42 cases has not been divided by the common group size of 600 "
                "to obtain an absolute risk difference.",
            ),
        ),
        explanation=(
            "Cumulative incidence is 72/600 = 0.12 in the exposed group and 30/600 = 0.05 in the "
            "unexposed group. Risk difference is the exposed risk minus the unexposed risk: 0.12 - "
            "0.05 = 0.07. Expressed as an absolute measure, this is 7 additional cases per 100 workers."
        ),
        difficulty="0.50",
        seconds=85,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[68],
        position=69,
        stem=(
            "A cohort study records a disease in 48 of 400 exposed participants and 20 of 500 "
            "unexposed participants. What is the relative risk associated with the exposure?"
        ),
        answer="3.0",
        answer_rationale=(
            "The exposed risk is 0.12 and the unexposed risk is 0.04; 0.12 divided by 0.04 equals 3.0."
        ),
        distractors=(
            (
                "0.33",
                "This reverses the comparison by dividing unexposed risk by exposed risk rather "
                "than exposed by unexposed.",
            ),
            (
                "0.08",
                "This is the absolute risk difference, not the ratio of cumulative incidences asked "
                "for here.",
            ),
            (
                "2.4",
                "Dividing the raw case counts ignores the different denominators of 400 and 500 in "
                "the two cohort groups.",
            ),
        ),
        explanation=(
            "Relative risk compares cumulative incidence in exposed and unexposed groups. The two "
            "risks are 48/400 = 12% and 20/500 = 4%. Their ratio is 12%/4% = 3.0, meaning the observed "
            "risk in the exposed cohort is three times the risk in the unexposed cohort."
        ),
        difficulty="0.49",
        seconds=85,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[69],
        position=70,
        stem=(
            "Archived payroll and safety records identify every worker who handled a rarely used "
            "industrial catalyst between 1995 and 2005, as well as comparable workers who did not. "
            "Investigators want to compare later respiratory, neurologic, and malignant outcomes. "
            "Which design is most efficient?"
        ),
        answer="Retrospective cohort study",
        answer_rationale=(
            "Existing records define exposed and unexposed groups first, allowing several subsequent "
            "outcomes to be compared efficiently."
        ),
        distractors=(
            (
                "Case-control study anchored on one selected cancer",
                "This would efficiently study a rare outcome but would not exploit the rare exposure "
                "cohort to evaluate several different outcomes.",
            ),
            (
                "Cross-sectional survey of current employees",
                "A single present-time assessment would miss former workers and would not establish "
                "the recorded exposure-to-outcome sequence well.",
            ),
            (
                "Ecological comparison of towns near and far from the factory",
                "Group-level location data would discard the available individual exposure records "
                "and introduce ecological inference limitations.",
            ),
        ),
        explanation=(
            "When a rare historical exposure can be reconstructed from reliable records, a "
            "retrospective cohort is efficient. Investigators classify individuals by exposure, then "
            "ascertain multiple later outcomes in both groups. A case-control design is more natural "
            "when a rare disease, rather than a rare exposure, is the sampling anchor."
        ),
        difficulty="0.60",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[70],
        position=71,
        stem=(
            "A regional registry has identified 42 people with a very rare hepatic angiosarcoma. "
            "Investigators select people without the tumour from the same source population and "
            "compare prior occupational exposures. Which study design is being used?"
        ),
        answer="Case-control study",
        answer_rationale=(
            "Sampling begins with a rare outcome and compares antecedent exposures between cases and "
            "controls from the same source population."
        ),
        distractors=(
            (
                "Prospective cohort study",
                "A prospective cohort would begin with exposure status and wait for incident disease, "
                "which is inefficient for an exceptionally rare tumour.",
            ),
            (
                "Randomized controlled trial",
                "Investigators cannot ethically assign a potentially carcinogenic occupational "
                "exposure, and no intervention is described.",
            ),
            (
                "Case series",
                "A case series would describe affected patients without the explicitly selected "
                "comparison group of controls.",
            ),
        ),
        explanation=(
            "A case-control study samples on outcome status: cases have the disease and controls do "
            "not, after which previous exposures are compared. This approach is efficient for rare "
            "diseases and can evaluate several possible exposures, provided controls represent the "
            "population that produced the cases."
        ),
        difficulty="0.48",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[71],
        position=72,
        stem=(
            "A randomized screening trial reports a higher five-year survival proportion among cancers "
            "found in the screened arm, but it has not shown fewer cancer deaths. Which primary comparison "
            "would best determine whether screening truly postpones death rather than merely starting the "
            "survival clock earlier?"
        ),
        answer="Cancer-specific mortality between the randomized groups",
        answer_rationale=(
            "Mortality from the point of randomization is not lengthened simply by moving the recorded "
            "diagnosis date earlier."
        ),
        distractors=(
            (
                "Five-year survival measured only from the date of diagnosis",
                "Starting follow-up at diagnosis preserves the timing artifact that the analysis needs "
                "to avoid.",
            ),
            (
                "Mean tumour size among screen-detected cases",
                "Tumour size describes stage at detection but cannot by itself prove that death is "
                "postponed.",
            ),
            (
                "The proportion of positive screening tests that are malignant",
                "Positive predictive value measures test yield and does not establish a mortality "
                "benefit.",
            ),
        ),
        explanation=(
            "Lead-time bias can improve diagnosis-to-death survival even when the date of death is unchanged. "
            "Comparing disease-specific mortality from randomization preserves the original time origin and "
            "therefore asks whether screening actually prevents or postpones cancer deaths. Test yield, tumour "
            "size, and survival measured from diagnosis cannot answer that causal question alone."
        ),
        difficulty="0.55",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[72],
        position=73,
        stem=(
            "Screen-detected prostate cancers in a trial have much better outcomes than cancers first "
            "found after symptoms. Review shows that screening disproportionately identifies slowly "
            "growing lesions with long asymptomatic phases. What most directly causes this difference?"
        ),
        answer="Length bias",
        answer_rationale=(
            "Slow-growing disease remains detectable for longer and is therefore overrepresented "
            "among cases found at periodic screening."
        ),
        distractors=(
            (
                "Lead-time bias only",
                "Lead time shifts the diagnosis date, whereas the stem specifically describes "
                "preferential sampling of biologically indolent disease.",
            ),
            (
                "Observer-expectancy bias",
                "Observer expectations do not explain why lesions with longer preclinical duration are "
                "more likely to be captured by screening.",
            ),
            (
                "Confounding by indication",
                "No treatment-selection mechanism is described; the distortion arises from the "
                "duration of the screen-detectable phase.",
            ),
        ),
        explanation=(
            "Periodic screening has more opportunities to detect disease that progresses slowly and "
            "remains in a preclinical detectable phase for a long time. Aggressive disease may arise "
            "and become symptomatic between rounds. Consequently, screen-detected cases can appear to "
            "have better prognosis even without a causal benefit from screening."
        ),
        difficulty="0.57",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[73],
        position=74,
        stem=(
            "One child is the primary case of gastroenteritis in a household of nine people. Over the "
            "next incubation period, three of the other eight household members develop the same "
            "infection; all eight were initially susceptible. What is the secondary attack rate?"
        ),
        answer="37.5%",
        answer_rationale=(
            "The primary case is excluded, leaving eight susceptible contacts; three secondary cases "
            "divided by eight contacts equals 37.5%."
        ),
        distractors=(
            (
                "33.3%",
                "This incorrectly divides the three secondary cases by all nine household members, "
                "including the primary case.",
            ),
            (
                "42.9%",
                "This would require a denominator of seven, but the stem states that all eight "
                "non-primary household contacts were susceptible.",
            ),
            (
                "44.4%",
                "Counting the primary and secondary cases together changes the numerator and no "
                "longer calculates a secondary attack rate.",
            ),
        ),
        explanation=(
            "Secondary attack rate measures spread among susceptible contacts of primary cases during "
            "an appropriate incubation period. The primary case is removed from the denominator. Here "
            "the calculation is 3 secondary cases / 8 susceptible contacts x 100 = 37.5%."
        ),
        difficulty="0.51",
        seconds=80,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[74],
        position=75,
        stem=(
            "A boarding-house cluster begins with one primary case among ten residents. Two of the "
            "remaining residents have documented protective immunity, and three secondary cases occur "
            "among the contacts during one incubation period. What is the secondary attack rate?"
        ),
        answer="42.9%",
        answer_rationale=(
            "After excluding the primary case and two immune contacts, seven susceptible contacts "
            "remain; 3/7 x 100 is approximately 42.9%."
        ),
        distractors=(
            (
                "30%",
                "This uses all ten residents as the denominator and fails to remove the primary case "
                "and immune contacts.",
            ),
            (
                "33.3%",
                "This excludes only the primary case, leaving immune residents incorrectly included "
                "among people at risk.",
            ),
            (
                "50%",
                "A denominator of six would omit one additional susceptible contact without a basis "
                "in the information given.",
            ),
        ),
        explanation=(
            "The denominator for secondary attack rate contains susceptible exposed contacts, not the "
            "primary case or contacts already known to be immune. Ten minus one primary case minus two "
            "immune contacts leaves seven people at risk. Three secondary cases among seven gives "
            "42.9% after rounding."
        ),
        difficulty="0.57",
        seconds=85,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[75],
        position=76,
        stem=(
            "A district register documents 960 infants receiving DTP1 and 816 of the same target "
            "cohort receiving DTP3. Using the standard programme indicator, what is the DTP1-to-DTP3 "
            "dropout percentage?"
        ),
        answer="15%",
        answer_rationale=("Dropout is (960 - 816) divided by 960 x 100; 144/960 equals 15%."),
        distractors=(
            (
                "17.6%",
                "This uses DTP3 recipients as the denominator, whereas series dropout is referenced "
                "to those who started with DTP1.",
            ),
            (
                "85%",
                "This is the proportion of DTP1 recipients who completed DTP3, not the proportion who "
                "dropped out.",
            ),
            (
                "144%",
                "The difference of 144 is a count and must be divided by DTP1 recipients before being "
                "expressed as a percentage.",
            ),
        ),
        explanation=(
            "The DTP1-to-DTP3 dropout indicator asks what proportion of children who began the series "
            "did not reach the third dose. It is calculated as (DTP1 - DTP3)/DTP1 x 100. Here that is "
            "(960 - 816)/960 x 100 = 15%, distinct from DTP3 coverage in the target population."
        ),
        difficulty="0.48",
        seconds=80,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[76],
        position=77,
        stem=(
            "After reconciling duplicate entries, a block has a validated target population of 900 "
            "infants for the year. The immunization register confirms that 855 received DTP3. What is "
            "the documented DTP3 coverage?"
        ),
        answer="95%",
        answer_rationale=(
            "Coverage is documented DTP3 recipients divided by the validated target population: "
            "855/900 x 100 = 95%."
        ),
        distractors=(
            (
                "5%",
                "Five percent is the uncovered proportion, not the requested proportion who received "
                "DTP3.",
            ),
            (
                "105.3%",
                "This reverses the numerator and denominator; the target population is the "
                "denominator for coverage.",
            ),
            (
                "85.5%",
                "This treats the recipient count as if the target were 1,000, contrary to the "
                "validated denominator of 900.",
            ),
        ),
        explanation=(
            "Vaccination coverage uses the number of people in the target group who received the dose "
            "as the numerator and the validated target population as the denominator. The calculation "
            "is 855/900 x 100 = 95%. It should not be confused with dropout, which uses DTP1 recipients "
            "as its starting denominator."
        ),
        difficulty="0.43",
        seconds=70,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[77],
        position=78,
        stem=(
            "Paramedics transmit an ECG from a badminton court showing a new inferior injury pattern "
            "with reciprocal change. Symptoms began 35 minutes ago. They can reach a continuously "
            "staffed catheter laboratory whose expected wire-crossing time is within the recommended "
            "window, and no bleeding contraindication is identified. Which destination plan should be "
            "activated now?"
        ),
        answer="Activate primary PCI and start indicated antithrombotic therapy without delay",
        answer_rationale=(
            "Timely primary PCI is the preferred reperfusion approach for eligible STEMI at a "
            "PCI-capable centre, alongside immediate antithrombotic treatment."
        ),
        distractors=(
            (
                "Observe for spontaneous ST-segment resolution before deciding",
                "Waiting sacrifices myocardium in a clear acute STEMI when definitive reperfusion is "
                "immediately available.",
            ),
            (
                "Schedule exercise stress testing before coronary angiography",
                "Stress testing is inappropriate in ongoing ST-elevation infarction and would delay "
                "urgent reperfusion.",
            ),
            (
                "Give analgesia alone and arrange elective PCI after 48 hours",
                "Symptom control does not restore culprit-artery flow, and elective delay is unsafe "
                "within the acute reperfusion window.",
            ),
        ),
        explanation=(
            "This is an early inferior STEMI at a centre able to deliver primary PCI promptly. The "
            "culprit artery should be opened as soon as possible, with aspirin and the other indicated "
            "antithrombotic components started according to the PCI pathway. Observation, stress "
            "testing, or elective delay would prolong ischaemic time."
        ),
        difficulty="0.57",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[78],
        position=79,
        stem=(
            "A 68-year-old woman has 40 minutes of rest pain, horizontal ST depression in the lateral "
            "leads, and a rising high-sensitivity troponin. She has no gastrointestinal bleeding and "
            "no history of aspirin hypersensitivity. Which medication should be loaded promptly?"
        ),
        answer="Aspirin",
        answer_rationale=(
            "A prompt aspirin loading dose reduces thrombotic events in acute NSTEMI when there is no "
            "active bleeding or hypersensitivity."
        ),
        distractors=(
            (
                "Warfarin",
                "Warfarin has delayed onset and is not the immediate antiplatelet loading therapy for "
                "an acute non-ST-elevation coronary syndrome.",
            ),
            (
                "Digoxin",
                "Digoxin may be used for selected rate-control or heart-failure indications but does "
                "not treat coronary platelet thrombosis.",
            ),
            (
                "Alteplase",
                "Routine fibrinolysis is not indicated for NSTEMI without persistent diagnostic "
                "ST-segment elevation.",
            ),
        ),
        explanation=(
            "The symptoms, dynamic ischaemic ECG change, and troponin rise establish NSTEMI. In the "
            "absence of active bleeding or true aspirin hypersensitivity, aspirin should be loaded "
            "promptly, with further antithrombotic and invasive management guided by bleeding risk, "
            "ischaemic risk, and the planned strategy."
        ),
        difficulty="0.45",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[79],
        position=80,
        stem=(
            "A patient with an inferior STEMI becomes hypotensive after arrival. Examination shows "
            "elevated jugular venous pressure, clear lungs, and cool extremities; right-sided leads show "
            "ST elevation in V4R. What is the most appropriate initial haemodynamic manoeuvre?"
        ),
        answer="Withhold preload-reducing drugs and give a cautious isotonic crystalloid challenge",
        answer_rationale=(
            "Right-ventricular infarction is preload dependent, so cautious volume support can improve "
            "output while nitrates and other preload reducers may worsen hypotension."
        ),
        distractors=(
            (
                "Give repeated sublingual nitrate doses to lower filling pressure",
                "Nitrates reduce venous return and can precipitate profound hypotension in a "
                "preload-dependent right-ventricular infarct.",
            ),
            (
                "Administer a large loop-diuretic dose despite clear lungs",
                "Diuresis further reduces preload and is not supported by the absence of pulmonary "
                "congestion.",
            ),
            (
                "Restrict all fluid because the jugular venous pressure is elevated",
                "Raised right-sided pressure does not mean adequate left-sided filling in right-"
                "ventricular infarction; a monitored cautious challenge is appropriate.",
            ),
        ),
        explanation=(
            "Inferior infarction with V4R elevation, raised JVP, hypotension, and clear lungs indicates "
            "right-ventricular involvement. Cardiac output may be highly preload dependent. Avoid "
            "nitrates and unnecessary diuresis, give a cautious monitored crystalloid challenge, and "
            "continue urgent reperfusion and rhythm management."
        ),
        difficulty="0.64",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[80],
        position=81,
        stem=(
            "A 72-year-old patient has a heart rate of 28/min, systolic pressure of 68 mmHg, confusion, "
            "and complete atrioventricular block. Oxygen and intravenous access are established, but "
            "atropine produces no improvement. Which intervention should be started next while expert "
            "help is mobilized?"
        ),
        answer="Transcutaneous cardiac pacing",
        answer_rationale=(
            "Haemodynamically compromising bradycardia unresponsive to atropine requires immediate "
            "pacing or vasoactive support; transcutaneous pacing can be started rapidly."
        ),
        distractors=(
            (
                "Synchronized cardioversion",
                "Cardioversion treats unstable tachyarrhythmias and does not correct a profound "
                "bradycardic complete heart block.",
            ),
            (
                "Adenosine bolus",
                "Adenosine transiently blocks AV nodal conduction and could worsen, rather than treat, "
                "this bradyarrhythmia.",
            ),
            (
                "Delay intervention until a twelve-lead ECG is formally reported",
                "The patient already has life-threatening compromise; diagnostic documentation must "
                "not postpone immediate stabilization.",
            ),
        ),
        explanation=(
            "This patient has shock and altered mental status from severe bradycardia, with no response "
            "to atropine. Transcutaneous pacing should begin promptly while analgesia or sedation is "
            "provided as feasible and a definitive pacing plan is arranged. Dopamine or epinephrine "
            "infusion can support perfusion if pacing is delayed or ineffective."
        ),
        difficulty="0.58",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[81],
        position=82,
        stem=(
            "A 66-year-old patient develops sinus bradycardia at 34/min with chest discomfort and a "
            "blood pressure of 78/44 mmHg. The airway is patent, oxygenation is adequate, and monitoring "
            "and intravenous access are in place. Which drug is the appropriate initial medication?"
        ),
        answer="Intravenous atropine",
        answer_rationale=(
            "Atropine is the first-line medication for symptomatic adult bradycardia while pacing and "
            "vasoactive escalation are prepared."
        ),
        distractors=(
            (
                "Intravenous adenosine",
                "Adenosine is used for selected regular supraventricular tachycardias and can further "
                "slow atrioventricular conduction.",
            ),
            (
                "Oral propranolol",
                "A beta blocker reduces heart rate and contractility, making it inappropriate in "
                "haemodynamically significant bradycardia.",
            ),
            (
                "Intravenous amiodarone",
                "Amiodarone is an antiarrhythmic for selected tachyarrhythmias and is not the initial "
                "drug for this bradycardic presentation.",
            ),
        ),
        explanation=(
            "Hypotension and ischaemic discomfort establish cardiopulmonary compromise from "
            "bradycardia. After immediate supportive steps, intravenous atropine is the initial drug. "
            "If ineffective, transcutaneous pacing and/or dopamine or epinephrine infusion should not "
            "be delayed while the cause and definitive pacing needs are assessed."
        ),
        difficulty="0.43",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[82],
        position=83,
        stem=(
            "A patient with an acute anterior infarction has persistent complete heart block and shock. "
            "Transcutaneous pacing is attempted, but electrical capture is intermittent despite pad "
            "repositioning and appropriate output. What is the most appropriate definitive escalation?"
        ),
        answer="Urgent expert-led temporary transvenous pacing",
        answer_rationale=(
            "Unstable high-grade block with unreliable external capture requires a dependable "
            "temporary transvenous pacing route while the underlying cause is treated."
        ),
        distractors=(
            (
                "Remove the pacing pads and observe for intrinsic recovery",
                "Observation leaves a shocked patient without reliable cardiac output and is unsafe "
                "in persistent complete heart block.",
            ),
            (
                "Use elective permanent pacemaker implantation before stabilization",
                "Immediate temporary support and infarct management come first; permanent-device need "
                "is decided after clinical assessment.",
            ),
            (
                "Treat the bradycardia with repeated adenosine boluses",
                "Adenosine suppresses atrioventricular conduction and cannot provide reliable pacing "
                "for complete block.",
            ),
        ),
        explanation=(
            "The patient remains unstable and transcutaneous capture is unreliable. Temporary "
            "transvenous pacing provides more dependable electrical support and should be arranged by "
            "an experienced team without interrupting reperfusion and other resuscitative care. "
            "Vasoactive infusion may bridge perfusion while access and pacing are established."
        ),
        difficulty="0.66",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[83],
        position=84,
        stem=(
            "A 61-year-old patient with pyelonephritis remains hypotensive after an individualized "
            "initial crystalloid resuscitation. Mean arterial pressure is 54 mmHg, capillary refill is "
            "prolonged, and lactate remains elevated. Which vasoactive agent should be started first?"
        ),
        answer="Norepinephrine infusion",
        answer_rationale=(
            "Norepinephrine is the recommended first-line vasopressor for septic shock that remains "
            "hypotensive after appropriate initial fluid resuscitation."
        ),
        distractors=(
            (
                "Isoproterenol infusion",
                "Predominant beta stimulation can worsen tachycardia and vasodilation and is not the "
                "first-line pressor for septic shock.",
            ),
            (
                "Sublingual nitroglycerin",
                "Nitroglycerin reduces vascular tone and preload, which would aggravate this shock "
                "state rather than restore perfusion pressure.",
            ),
            (
                "Furosemide infusion",
                "A diuretic does not correct distributive vasodilation and may worsen effective "
                "circulating volume in an underperfused patient.",
            ),
        ),
        explanation=(
            "Persistent hypotension and hypoperfusion after appropriate early fluid resuscitation "
            "indicate septic shock requiring vasopressor support. Norepinephrine is first line because "
            "it raises vascular tone effectively with less tachyarrhythmia than alternatives such as "
            "dopamine. Antibiotics and source control proceed in parallel."
        ),
        difficulty="0.49",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[84],
        position=85,
        stem=(
            "A woman with autoimmune adrenal insufficiency has vomiting, confusion, blood pressure "
            "66/38 mmHg, glucose 48 mg/dL, sodium 123 mmol/L, and potassium 6.0 mmol/L after missing "
            "steroid doses. A cortisol sample has been drawn. What treatment should begin now?"
        ),
        answer="Parenteral hydrocortisone plus rapid isotonic fluid, with dextrose for hypoglycaemia",
        answer_rationale=(
            "Suspected adrenal crisis is treated immediately with stress-dose hydrocortisone and "
            "volume resuscitation; documented hypoglycaemia also requires dextrose."
        ),
        distractors=(
            (
                "Wait for the cortisol result before giving glucocorticoid",
                "Treatment delay can be fatal; diagnostic sampling may precede therapy only if it "
                "does not postpone hydrocortisone and fluids.",
            ),
            (
                "Restrict sodium and water until the hyponatraemia resolves",
                "The patient is in hypovolaemic shock and needs isotonic resuscitation, not fluid "
                "restriction.",
            ),
            (
                "Give oral fludrocortisone alone and reassess tomorrow",
                "Oral mineralocorticoid alone is inadequate for acute glucocorticoid deficiency, "
                "shock, vomiting, and hypoglycaemia.",
            ),
        ),
        explanation=(
            "The combination of known adrenal insufficiency, steroid omission, shock, vomiting, "
            "hyponatraemia, hyperkalaemia, and hypoglycaemia is an adrenal crisis. After drawing useful "
            "samples if immediately feasible, give parenteral hydrocortisone and rapid isotonic saline; "
            "add dextrose and treat the precipitating illness without awaiting confirmation."
        ),
        difficulty="0.56",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[85],
        position=86,
        stem=(
            "Minutes after receiving an intravenous antibiotic, a patient develops generalized hives, "
            "stridor, wheeze, and a blood pressure of 72/38 mmHg. Which treatment should be delivered "
            "first while airway and circulatory support are organized?"
        ),
        answer="Intramuscular epinephrine into the anterolateral thigh",
        answer_rationale=(
            "Epinephrine given intramuscularly in the thigh is the immediate first-line treatment for "
            "anaphylaxis with airway and circulatory compromise."
        ),
        distractors=(
            (
                "Nebulized salbutamol as the only treatment",
                "A bronchodilator may relieve residual bronchospasm but does not reverse upper-airway "
                "oedema or distributive shock.",
            ),
            (
                "Intravenous chlorpheniramine alone",
                "An antihistamine has delayed, adjunctive effects and must never delay epinephrine in "
                "life-threatening anaphylaxis.",
            ),
            (
                "Subcutaneous hydrocortisone",
                "This route and drug do not provide the rapid alpha- and beta-adrenergic effects needed "
                "for immediate resuscitation.",
            ),
        ),
        explanation=(
            "This is anaphylaxis with respiratory and circulatory involvement. Give intramuscular "
            "epinephrine promptly in the anterolateral thigh and repeat according to response, while "
            "providing oxygen, airway support, monitoring, and rapid crystalloid for shock. "
            "Antihistamines, bronchodilators, and steroids are only adjuncts."
        ),
        difficulty="0.42",
        seconds=50,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[86],
        position=87,
        stem=(
            "An adult with diabetic ketoacidosis has glucose 510 mg/dL, venous pH 7.12, and serum "
            "potassium 2.8 mmol/L before insulin is started. Fluids are already running and cardiac "
            "monitoring is available. What is the safest next metabolic step?"
        ),
        answer="Replace potassium and postpone insulin until potassium reaches a safe threshold",
        answer_rationale=(
            "Insulin would shift potassium intracellularly and can provoke a lethal arrhythmia when "
            "significant hypokalaemia is already present."
        ),
        distractors=(
            (
                "Start a high-dose insulin infusion immediately without potassium",
                "Immediate insulin would further lower extracellular potassium and create severe "
                "arrhythmic risk.",
            ),
            (
                "Give sodium bicarbonate solely because glucose exceeds 500 mg/dL",
                "Glucose concentration is not an indication for bicarbonate, and potassium safety must "
                "be addressed first.",
            ),
            (
                "Stop all intravenous fluid until potassium normalizes",
                "Volume resuscitation remains necessary in DKA; potassium is added and monitored rather "
                "than withholding needed fluid.",
            ),
        ),
        explanation=(
            "Total-body potassium is depleted in DKA even when the initial serum value is normal or "
            "high. Here the measured potassium is already dangerously low. Continue appropriate "
            "fluids, begin monitored potassium replacement, and defer insulin until the potassium is "
            "above the guideline safety threshold, then start insulin with frequent checks."
        ),
        difficulty="0.58",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[87],
        position=88,
        stem=(
            "Six hours into DKA treatment, glucose has fallen to 184 mg/dL, but beta-hydroxybutyrate "
            "remains elevated and venous pH is 7.22. Potassium is being maintained safely. What change "
            "allows treatment of the ketoacidosis to continue?"
        ),
        answer="Add intravenous dextrose and continue an adjusted insulin infusion",
        answer_rationale=(
            "Dextrose prevents hypoglycaemia while ongoing insulin suppresses ketogenesis and clears "
            "the unresolved acidosis."
        ),
        distractors=(
            (
                "Stop insulin because glucose is below 200 mg/dL",
                "Stopping insulin before ketonaemia and acidosis resolve permits ongoing ketogenesis "
                "and recurrence of hyperglycaemia.",
            ),
            (
                "Switch to oral glucose-lowering therapy immediately",
                "Oral agents do not rapidly suppress ketogenesis in active DKA and are inappropriate "
                "during this unstable phase.",
            ),
            (
                "Give glucagon and discontinue all intravenous fluids",
                "Glucagon raises glucose and does not treat ketogenesis; ongoing fluid and insulin "
                "management remain necessary.",
            ),
        ),
        explanation=(
            "Plasma glucose often corrects before ketoacidosis. Insulin must continue until the "
            "biochemical criteria for DKA resolution are met. Adding dextrose permits continued "
            "insulin without hypoglycaemia, while potassium, glucose, ketones, acid-base status, and "
            "fluid balance are monitored and the precipitating cause is treated."
        ),
        difficulty="0.60",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[88],
        position=89,
        stem=(
            "A patient treated for DKA now has glucose 142 mg/dL. Which additional laboratory pattern "
            "best supports that the ketoacidosis itself has resolved rather than only the hyperglycaemia?"
        ),
        answer="Beta-hydroxybutyrate below 0.6 mmol/L with venous pH at least 7.3",
        answer_rationale=(
            "Resolution is based on clearing ketonaemia together with correction of acidaemia, not on "
            "glucose normalization alone."
        ),
        distractors=(
            (
                "Persistent beta-hydroxybutyrate of 3.8 mmol/L despite normal glucose",
                "Substantial ketonaemia means the core metabolic disturbance remains active despite "
                "the lower glucose.",
            ),
            (
                "Venous pH 7.18 with bicarbonate 11 mmol/L",
                "Ongoing acidaemia and low bicarbonate are incompatible with biochemical resolution "
                "of DKA.",
            ),
            (
                "Urine glucose becoming negative while blood ketones rise",
                "Urine glucose does not define DKA resolution, and rising blood ketones indicate "
                "ongoing ketogenesis.",
            ),
        ),
        explanation=(
            "A normal glucose value can occur before the ketotic acidosis has cleared, especially once "
            "dextrose is added to treatment. Current biochemical assessment emphasizes low circulating "
            "beta-hydroxybutyrate plus recovery of venous pH or bicarbonate. Insulin should not be "
            "stopped solely because glucose has reached the target range."
        ),
        difficulty="0.66",
        seconds=80,
        style=QuestionStyle.DATA_INTERPRETATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[89],
        position=90,
        stem=(
            "An oliguric patient has potassium 7.4 mmol/L. The ECG shows loss of P waves and marked "
            "QRS widening. While therapies to shift and remove potassium are prepared, which drug has "
            "the highest immediate priority?"
        ),
        answer="Intravenous calcium",
        answer_rationale=(
            "Intravenous calcium rapidly stabilizes the cardiac membrane when hyperkalaemia is causing "
            "ECG toxicity, although it does not lower serum potassium."
        ),
        distractors=(
            (
                "Oral sodium polystyrene sulfonate alone",
                "A slow gastrointestinal potassium-removal strategy cannot immediately protect the "
                "myocardium in severe ECG toxicity.",
            ),
            (
                "Intravenous furosemide as the sole emergency treatment",
                "A diuretic is unreliable in oliguria and does not provide immediate membrane "
                "stabilization.",
            ),
            (
                "Subcutaneous insulin without glucose monitoring",
                "The route is too slow and unmonitored insulin risks hypoglycaemia; it also does not "
                "replace urgent cardiac stabilization.",
            ),
        ),
        explanation=(
            "Severe hyperkalaemia with QRS widening is an immediate arrhythmic emergency. Intravenous "
            "calcium is given first to antagonize potassium's myocardial effects. It must be followed "
            "by intracellular-shift therapy and a definitive potassium-removal plan, with repeated ECG "
            "and biochemical monitoring because calcium does not reduce total-body potassium."
        ),
        difficulty="0.50",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[90],
        position=91,
        stem=(
            "A monitored patient has acute potassium 6.8 mmol/L after tumour lysis. Cardiac protection "
            "has been addressed, and definitive potassium removal is being arranged. Which treatment "
            "rapidly moves potassium into cells and requires scheduled glucose surveillance?"
        ),
        answer="Intravenous regular insulin given with glucose",
        answer_rationale=(
            "Insulin activates cellular potassium uptake; glucose and serial monitoring reduce the "
            "important treatment risk of hypoglycaemia."
        ),
        distractors=(
            (
                "Oral calcium carbonate",
                "Oral calcium is not a rapid intracellular-shift therapy and does not treat acute "
                "hyperkalaemia.",
            ),
            (
                "Intravenous isotonic saline alone",
                "Saline may support circulation but does not predictably shift potassium into cells in "
                "the required timeframe.",
            ),
            (
                "Intramuscular glucagon",
                "Glucagon is used for severe hypoglycaemia and does not provide the standard rapid "
                "potassium shift needed here.",
            ),
        ),
        explanation=(
            "Intravenous insulin stimulates the sodium-potassium ATPase and lowers extracellular "
            "potassium within minutes by redistribution. Glucose is co-administered according to the "
            "patient's glucose level, and serial glucose checks are essential because delayed "
            "hypoglycaemia is common. This is temporary therapy and must accompany potassium removal."
        ),
        difficulty="0.51",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[91],
        position=92,
        stem=(
            "An anuric haemodialysis patient misses two sessions and presents with potassium 7.2 mmol/L. "
            "After calcium and repeated intracellular-shift therapy, potassium rebounds to 6.9 mmol/L "
            "and urine output remains absent. What is the necessary definitive action?"
        ),
        answer="Arrange urgent haemodialysis",
        answer_rationale=(
            "With negligible renal clearance and recurrent severe hyperkalaemia despite temporizing "
            "measures, dialysis is required to remove potassium from the body."
        ),
        distractors=(
            (
                "Repeat insulin indefinitely without a removal strategy",
                "Redistribution is temporary, and repeated dosing alone risks hypoglycaemia while total-"
                "body potassium remains excessive.",
            ),
            (
                "Discharge once the ECG transiently normalizes",
                "ECG improvement does not establish potassium removal, and rebound is already documented "
                "in an anuric patient.",
            ),
            (
                "Start an oral potassium supplement",
                "Additional potassium would worsen a life-threatening excess and has no therapeutic "
                "role in this setting.",
            ),
        ),
        explanation=(
            "Calcium protects the heart and insulin-based therapy temporarily redistributes potassium, "
            "but neither removes enough potassium from this anuric patient. Rebound despite treatment "
            "shows that temporizing measures are insufficient. Urgent dialysis provides rapid, "
            "definitive potassium removal with continuous monitoring during preparation."
        ),
        difficulty="0.60",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[92],
        position=93,
        stem=(
            "A man has three weeks of cough, weight loss, night sweats, and an upper-lobe cavitary "
            "opacity. He can produce sputum and has not yet received bacteriological testing. Which "
            "initial test best provides rapid detection of pulmonary tuberculosis and key resistance "
            "information?"
        ),
        answer="A WHO-recommended rapid automated nucleic-acid amplification assay on sputum",
        answer_rationale=(
            "Rapid molecular testing is recommended as the initial bacteriological approach and can "
            "simultaneously detect Mycobacterium tuberculosis and selected drug resistance."
        ),
        distractors=(
            (
                "Tuberculin skin testing as the sole diagnostic test",
                "A skin test reflects immune sensitization and cannot confirm active pulmonary disease "
                "or provide drug-resistance information.",
            ),
            (
                "Chest radiography alone",
                "Imaging can support suspicion but is not bacteriological confirmation and cannot "
                "define antimicrobial resistance.",
            ),
            (
                "Serum antibody testing for tuberculosis",
                "Commercial serologic antibody tests do not provide a reliable recommended diagnosis "
                "of active pulmonary tuberculosis.",
            ),
        ),
        explanation=(
            "The clinical and radiographic findings warrant immediate bacteriological evaluation. A "
            "WHO-recommended rapid automated NAAT on a respiratory specimen can detect tuberculosis "
            "quickly and report rifampicin-resistance information, accelerating isolation, treatment, "
            "and further susceptibility testing compared with relying on imaging or immune tests."
        ),
        difficulty="0.48",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[93],
        position=94,
        stem=(
            "A patient with subacute fever, headache, cranial nerve palsy, lymphocytic cerebrospinal "
            "fluid, low CSF glucose, and basal meningeal enhancement is being evaluated for tuberculous "
            "meningitis. Which specimen-test pairing should be prioritized for rapid microbiological "
            "confirmation?"
        ),
        answer="Cerebrospinal fluid tested with a WHO-recommended rapid molecular assay",
        answer_rationale=(
            "CSF rapid NAAT, particularly an assay recommended for paucibacillary disease, can rapidly "
            "support TB meningitis diagnosis and resistance assessment."
        ),
        distractors=(
            (
                "Serum tested only for tuberculosis IgG",
                "Serum antibody status cannot reliably distinguish active CNS tuberculosis from prior "
                "exposure or infection.",
            ),
            (
                "Urine tested with a routine bacterial dipstick",
                "A urine dipstick neither samples the affected compartment nor detects central nervous "
                "system tuberculosis.",
            ),
            (
                "A repeat CT scan without microbiological sampling",
                "Imaging may show complications but cannot identify the organism or provide molecular "
                "resistance data.",
            ),
        ),
        explanation=(
            "Tuberculous meningitis is often paucibacillary, and delayed treatment carries substantial "
            "mortality and neurologic injury. CSF should undergo a WHO-recommended rapid molecular test "
            "alongside culture and other CSF studies. A negative molecular result does not by itself "
            "exclude disease when the clinical probability remains high."
        ),
        difficulty="0.60",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[94],
        position=95,
        stem=(
            "A sputum rapid molecular assay reports Mycobacterium tuberculosis detected with "
            "rifampicin resistance detected. The patient is clinically stable and has not yet had "
            "expanded susceptibility testing. What is the most appropriate interpretation and next "
            "step?"
        ),
        answer="Act on the resistance signal and send further specimens through the resistant-TB testing pathway",
        answer_rationale=(
            "A molecular rifampicin-resistance result is clinically actionable and should trigger "
            "resistant-TB management plus expanded drug-susceptibility characterization."
        ),
        distractors=(
            (
                "Ignore the result until several months of first-line therapy fail",
                "Delaying action risks ineffective therapy, ongoing transmission, and amplification of "
                "resistance.",
            ),
            (
                "Interpret rifampicin resistance as proof that every TB drug is ineffective",
                "The signal identifies rifampicin resistance but does not define susceptibility to all "
                "other drugs; expanded testing is needed.",
            ),
            (
                "Repeat chest radiography as the only confirmation",
                "Radiography cannot confirm or refute a molecular resistance mutation and provides no "
                "expanded susceptibility profile.",
            ),
        ),
        explanation=(
            "Rifampicin resistance detected by a validated rapid assay should not be dismissed. The "
            "patient enters the resistant-TB pathway, where an effective regimen and infection-control "
            "plan are initiated according to programme guidance while further molecular and phenotypic "
            "testing defines resistance to additional agents."
        ),
        difficulty="0.62",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[95],
        position=96,
        stem=(
            "A 63-year-old patient awakens at 06:30 with aphasia and right hemiparesis; the last known "
            "well time was 22:00. Noncontrast CT shows no haemorrhage. Which next investigation is most "
            "useful for determining eligibility for reperfusion despite the unknown onset time?"
        ),
        answer="Urgent advanced brain imaging plus intracranial vessel imaging",
        answer_rationale=(
            "Perfusion or tissue-based imaging and vessel imaging can identify salvageable tissue and "
            "large-vessel occlusion in an imaging-selected wake-up stroke pathway."
        ),
        distractors=(
            (
                "Elective carotid ultrasonography at a clinic next week",
                "Delayed extracranial imaging cannot guide the immediate thrombolysis or thrombectomy "
                "decision in an acute disabling stroke.",
            ),
            (
                "Lumbar puncture before any vascular imaging",
                "The presentation and CT do not require routine CSF sampling, which would delay urgent "
                "reperfusion assessment.",
            ),
            (
                "Twenty-four-hour Holter monitoring as the only next test",
                "Rhythm monitoring can investigate a cause later but does not show an occluded vessel "
                "or viable penumbra now.",
            ),
        ),
        explanation=(
            "An unknown-onset stroke is not automatically excluded from reperfusion. After excluding "
            "haemorrhage, urgent CT or MR tissue-based imaging can identify a favourable mismatch, while "
            "CT or MR angiography can demonstrate a treatable large-vessel occlusion. These results "
            "support rapid selection for thrombolysis and/or thrombectomy."
        ),
        difficulty="0.66",
        seconds=85,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[96],
        position=97,
        stem=(
            "A patient presents 95 minutes after onset of disabling left-sided weakness. Imaging shows "
            "no haemorrhage and an acute proximal middle cerebral artery occlusion. There is no "
            "contraindication to intravenous thrombolysis, and thrombectomy is available. What is the "
            "best sequence?"
        ),
        answer="Give eligible intravenous thrombolysis and proceed immediately to thrombectomy",
        answer_rationale=(
            "Thrombolysis should not be withheld in an eligible early patient, and transfer to the "
            "angiography suite should continue without waiting to see whether symptoms improve."
        ),
        distractors=(
            (
                "Wait one hour after thrombolysis before deciding about thrombectomy",
                "Waiting for clinical response delays proven endovascular reperfusion in a documented "
                "large-vessel occlusion.",
            ),
            (
                "Withhold all reperfusion because two treatments cannot be combined",
                "Eligible thrombolysis can be used as bridging therapy before thrombectomy; the options "
                "are not mutually exclusive.",
            ),
            (
                "Start heparin and reassess the occlusion after 24 hours",
                "Anticoagulation does not provide timely reperfusion and would forfeit the acute "
                "thrombolysis and thrombectomy window.",
            ),
        ),
        explanation=(
            "This early disabling ischaemic stroke has a proven proximal large-vessel occlusion. If the "
            "patient is eligible, intravenous thrombolysis is started promptly, but it must not delay "
            "mechanical thrombectomy. The team proceeds directly to endovascular therapy rather than "
            "waiting to assess whether thrombolysis alone succeeds."
        ),
        difficulty="0.64",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[97],
        position=98,
        stem=(
            "A city-bus driver develops a complete left homonymous hemianopia 70 minutes before arrival. "
            "The deficit prevents safe navigation despite an NIH Stroke Scale score of 2. CT excludes "
            "haemorrhage, glucose is normal, and standard safety criteria are satisfied. Which feature "
            "should determine whether the low score precludes thrombolysis?"
        ),
        answer="It should not exclude thrombolysis because the visual-field deficit is disabling",
        answer_rationale=(
            "Treatment decisions consider functional disability, and a low numerical score can still "
            "represent a profoundly disabling deficit such as a dense visual-field loss."
        ),
        distractors=(
            (
                "It absolutely contraindicates thrombolysis whenever the score is below 5",
                "There is no universal low-score exclusion when the persisting deficit is functionally "
                "disabling.",
            ),
            (
                "It proves the event is a transient ischaemic attack rather than stroke",
                "A low score does not establish symptom resolution or exclude cerebral infarction.",
            ),
            (
                "It requires waiting six hours to see whether vision returns",
                "Deliberate delay may lose reperfusion benefit and is inappropriate for a current "
                "disabling deficit within the treatment window.",
            ),
        ),
        explanation=(
            "The NIHSS can underweight deficits that are highly disabling for an individual. A complete "
            "hemianopia compromises mobility, reading, driving, and independence despite a score of "
            "only 2. If standard timing, imaging, and safety criteria are satisfied, the low score alone "
            "should not prevent intravenous thrombolysis."
        ),
        difficulty="0.68",
        seconds=75,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[98],
        position=99,
        stem=(
            "A hospitalized patient with cirrhosis, ascites, and new acute kidney injury undergoes an "
            "early diagnostic tap. Ascitic leukocytes are 1,000/mm3 with 32% neutrophils. There is no "
            "perforation or other secondary source on assessment, and cultures will not return today. "
            "What should the team do with this calculated neutrophil count?"
        ),
        answer="Begin empiric treatment for spontaneous bacterial peritonitis now",
        answer_rationale=(
            "The calculated PMN count is 320/mm3, above the 250/mm3 treatment threshold, so SBP therapy "
            "must begin before culture results are available."
        ),
        distractors=(
            (
                "Wait for a positive culture before giving antibiotics",
                "Culture can be negative or delayed, and waiting in a patient above the PMN threshold "
                "risks clinical deterioration.",
            ),
            (
                "Repeat paracentesis in one month without treatment",
                "The current result and symptoms require immediate management, not delayed surveillance.",
            ),
            (
                "Treat only if the PMN count exceeds 1,000/mm3",
                "The accepted diagnostic and treatment threshold is much lower at 250 PMN/mm3.",
            ),
        ),
        explanation=(
            "The absolute ascitic PMN count is 1,000 x 0.32 = 320 cells/mm3. In cirrhotic ascites, a "
            "count at or above 250 cells/mm3 is sufficient to diagnose and treat SBP in the appropriate "
            "setting. Empiric antibiotics should start promptly, with adjunctive albumin considered "
            "according to risk criteria and culture used to refine rather than postpone therapy."
        ),
        difficulty="0.51",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[99],
        position=100,
        stem=(
            "A patient with decompensated cirrhosis completes treatment for a first episode of "
            "spontaneous bacterial peritonitis and is ready for discharge. The infection has resolved. "
            "Which strategy most directly reduces the high risk of another episode?"
        ),
        answer="Start guideline-appropriate long-term secondary antibiotic prophylaxis",
        answer_rationale=(
            "Prior SBP confers a high recurrence risk, so secondary prophylaxis is recommended after "
            "successful treatment, tailored to local guidance and resistance patterns."
        ),
        distractors=(
            (
                "Give no prophylaxis because the ascitic culture is now sterile",
                "Microbiological resolution of the acute episode does not remove the substantial future "
                "recurrence risk.",
            ),
            (
                "Prescribe a proton-pump inhibitor solely to prevent SBP",
                "Acid suppression is not secondary antibiotic prophylaxis and should not be added "
                "without its own indication.",
            ),
            (
                "Plan monthly therapeutic paracentesis as infection prevention",
                "Fluid removal can relieve tense ascites but does not replace evidence-based secondary "
                "antibiotic prophylaxis.",
            ),
        ),
        explanation=(
            "An episode of SBP predicts a high likelihood of recurrence in persistent cirrhotic "
            "ascites. After the acute infection is treated, secondary antibiotic prophylaxis should be "
            "started using the locally recommended agent and reviewed for adverse effects and "
            "resistance. Broader cirrhosis care and transplant assessment continue in parallel."
        ),
        difficulty="0.56",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[100],
        position=101,
        stem=(
            "A patient with thyroid storm is to receive both a thionamide and inorganic iodide. Which "
            "sequence prevents the iodide load from being used for new thyroid hormone synthesis?"
        ),
        answer="Give the thionamide first, then administer iodide after an interval",
        answer_rationale=(
            "Thionamide first blocks organification; subsequent iodide then suppresses hormone release "
            "without providing substrate before synthesis is inhibited."
        ),
        distractors=(
            (
                "Give iodide first and delay the thionamide until the next day",
                "Iodide before synthesis blockade may supply substrate for additional hormone "
                "production and is the wrong sequence.",
            ),
            (
                "Give iodide alone because it permanently stops hormone synthesis",
                "Iodide's acute inhibitory effect is not permanent and does not replace the other "
                "components of thyroid-storm treatment.",
            ),
            (
                "Omit both agents and use antipyretics as definitive therapy",
                "Supportive cooling alone does not control ongoing hormone synthesis, release, or "
                "adrenergic effects.",
            ),
        ),
        explanation=(
            "In thyroid storm, the thionamide is administered before iodide so organification and new "
            "hormone synthesis are blocked before an iodine load is delivered. Iodide is then given "
            "after an appropriate interval to inhibit release. This sequence forms only one part of a "
            "multimodal emergency regimen."
        ),
        difficulty="0.60",
        seconds=70,
        style=QuestionStyle.SEQUENTIAL_REASONING,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[101],
        position=102,
        stem=(
            "A patient with fever of 40.3 C, agitation, atrial fibrillation, vomiting, heart failure, "
            "and severe biochemical thyrotoxicosis is diagnosed with thyroid storm triggered by "
            "pneumonia. Which management plan addresses the major mechanisms and precipitant?"
        ),
        answer=(
            "Beta blockade, thionamide, delayed iodide, glucocorticoid, supportive care, and treatment "
            "of pneumonia"
        ),
        answer_rationale=(
            "Thyroid storm requires simultaneous control of adrenergic effects, hormone synthesis and "
            "release, peripheral conversion, organ dysfunction, and the trigger."
        ),
        distractors=(
            (
                "Antibiotics and cooling alone while waiting for thyroid tests to normalize",
                "Treating the trigger is necessary but does not control the multiple life-threatening "
                "thyrotoxic mechanisms.",
            ),
            (
                "Iodide alone followed immediately by discharge when fever falls",
                "Single-agent iodide is incomplete, correct sequencing matters, and organ failure "
                "requires monitored inpatient care.",
            ),
            (
                "Thionamide alone without cardiovascular or supportive management",
                "Blocking synthesis alone is too slow and leaves adrenergic excess, hormone release, "
                "systemic decompensation, and the precipitant untreated.",
            ),
        ),
        explanation=(
            "Thyroid storm is treated as a multisystem emergency. Beta blockade controls adrenergic "
            "effects when safe, a thionamide blocks synthesis, iodide follows to inhibit release, and a "
            "glucocorticoid reduces peripheral conversion and supports possible adrenal insufficiency. "
            "Cooling, fluids, organ support, and treatment of pneumonia are equally important."
        ),
        difficulty="0.68",
        seconds=90,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[102],
        position=103,
        stem=(
            "A community nurse evaluates a 30-month-old with profuse diarrhoea. The child is difficult "
            "to arouse, drinks only a few weak sips when offered oral solution, and an abdominal skin "
            "fold remains tented before returning. The referral centre can provide intravenous fluid. "
            "Which IMCI pathway fits the combination rather than any single sign alone?"
        ),
        answer="Severe dehydration; begin urgent Plan C treatment",
        answer_rationale=(
            "Lethargy, poor drinking, and a very slow skin pinch provide at least two severe IMCI signs, "
            "requiring immediate Plan C resuscitation."
        ),
        distractors=(
            (
                "No dehydration; continue home fluids only",
                "The observed lethargy, poor drinking, and prolonged skin tenting are incompatible "
                "with the no-dehydration category.",
            ),
            (
                "Some dehydration; delay treatment until stool culture is available",
                "Multiple severe signs exceed the Plan B category, and microbiological testing must not "
                "delay urgent rehydration.",
            ),
            (
                "Persistent diarrhoea; start antimotility medication as the priority",
                "The immediate life-threatening problem is severe dehydration, and antimotility drugs "
                "are not the resuscitative treatment for this child.",
            ),
        ),
        explanation=(
            "IMCI classifies severe dehydration when at least two severe signs are present. This child "
            "is difficult to arouse, drinks poorly, and has a skin pinch that remains tented before "
            "returning, providing several severe signs and requiring urgent Plan C rehydration with "
            "close reassessment."
        ),
        difficulty="0.50",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[103],
        position=104,
        stem=(
            "A 20-month-old child weighing 10 kg has severe dehydration from diarrhoea. Intravenous "
            "access is obtained, and there is no condition requiring a different shock protocol. Which "
            "fluid plan matches age-adjusted IMCI Plan C?"
        ),
        answer=(
            "Ringer lactate or normal saline 100 mL/kg: 30 mL/kg in 30 minutes, then 70 mL/kg over "
            "2.5 hours"
        ),
        answer_rationale=(
            "For a child aged 12 months to 5 years, Plan C gives 100 mL/kg isotonic fluid in the "
            "specified 30/70 sequence with frequent reassessment."
        ),
        distractors=(
            (
                "Five-percent dextrose 20 mL/kg over 24 hours with no reassessment",
                "Dextrose water is not the recommended isotonic replacement fluid and the volume and "
                "time course are inadequate for severe dehydration.",
            ),
            (
                "Ringer lactate 30 mL/kg over 6 hours with no further fluid",
                "This omits most of the required 100 mL/kg Plan C volume and does not follow the age-"
                "adjusted sequence.",
            ),
            (
                "Oral rehydration solution alone at home despite inability to drink",
                "A child with severe dehydration and available IV access needs urgent intravenous Plan "
                "C rather than unsupervised home treatment.",
            ),
        ),
        explanation=(
            "Plan C uses Ringer lactate, or normal saline when Ringer lactate is unavailable, totaling "
            "100 mL/kg. In children aged 12 months through 5 years, 30 mL/kg is given over 30 minutes "
            "and 70 mL/kg over the next 2.5 hours. Pulse, perfusion, mental status, hydration, glucose, "
            "and oral intake are reassessed frequently."
        ),
        difficulty="0.64",
        seconds=95,
        style=QuestionStyle.CALCULATION,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[104],
        position=105,
        stem=(
            "A term newborn has been warmed, positioned, dried, and stimulated. The infant remains "
            "gasping with a heart rate of 82/min. What should the resuscitation team begin immediately?"
        ),
        answer="Positive-pressure ventilation",
        answer_rationale=(
            "Gasping and a heart rate below 100/min after initial steps are indications to establish "
            "effective lung ventilation without delay."
        ),
        distractors=(
            (
                "Chest compressions before attempting ventilation",
                "Newborn bradycardia is usually ventilatory; compressions are reserved for a heart rate "
                "below 60 after effective ventilation.",
            ),
            (
                "Continue tactile stimulation for another five minutes",
                "Persistent gasping with bradycardia requires ventilation, and prolonged stimulation "
                "would delay the key intervention.",
            ),
            (
                "Give an intravenous fluid bolus as the sole first step",
                "No evidence of blood loss is provided, and fluid cannot replace the urgent need for "
                "effective ventilation.",
            ),
        ),
        explanation=(
            "After the initial newborn steps, apnoea, gasping, or a heart rate below 100/min indicates "
            "positive-pressure ventilation. The team checks chest movement and heart-rate response, "
            "performs ventilation-corrective steps if needed, and escalates only after effective lung "
            "ventilation has been established."
        ),
        difficulty="0.43",
        seconds=55,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[105],
        position=106,
        stem=(
            "A newborn receives 30 seconds of positive-pressure ventilation with visible chest "
            "movement and confirmed effective breaths. The heart rate remains 48/min. What is the next "
            "resuscitation step?"
        ),
        answer="Begin coordinated chest compressions and ventilation at a 3:1 ratio",
        answer_rationale=(
            "A heart rate below 60/min after 30 seconds of effective ventilation triggers coordinated "
            "newborn chest compressions while ventilation continues."
        ),
        distractors=(
            (
                "Stop ventilation and observe for spontaneous recovery",
                "Severe persistent bradycardia after effective ventilation requires escalation, not "
                "withdrawal of respiratory support.",
            ),
            (
                "Use a 30:2 adult compression-to-ventilation ratio",
                "The neonatal algorithm uses a 3:1 coordinated ratio because respiratory compromise is "
                "the usual primary cause.",
            ),
            (
                "Give oral glucose before any further resuscitation",
                "Oral therapy is unsafe and irrelevant during active neonatal resuscitation with a heart "
                "rate below 60/min.",
            ),
        ),
        explanation=(
            "The critical prerequisite is effective ventilation, confirmed here by chest movement. If "
            "the heart rate remains below 60/min after 30 seconds of effective ventilation, start chest "
            "compressions coordinated with ventilation at 3:1 and use the recommended oxygen strategy. "
            "Reassess the heart rate after coordinated support."
        ),
        difficulty="0.54",
        seconds=60,
        style=QuestionStyle.SEQUENTIAL_REASONING,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[106],
        position=107,
        stem=(
            "A 3-year-old child has fever, cough, lower-chest indrawing, and an oxygen saturation of "
            "84% on room air. The child is alert and can drink. What immediate addition to pneumonia "
            "management is essential?"
        ),
        answer="Give oxygen promptly and arrange hospital-level assessment and treatment",
        answer_rationale=(
            "Documented hypoxaemia requires immediate oxygen and facility-based management even when "
            "the child remains alert and able to drink."
        ),
        distractors=(
            (
                "Send the child home with cough syrup alone",
                "Severe hypoxaemia is a high-risk finding that cannot be managed safely with symptom "
                "relief at home.",
            ),
            (
                "Withhold oxygen because the child has no cyanosis",
                "Pulse oximetry already demonstrates clinically important hypoxaemia; visible cyanosis "
                "is an insensitive late sign.",
            ),
            (
                "Delay referral until a chest radiograph is reported tomorrow",
                "Imaging must not postpone oxygen and escalation for a child with saturation of 84%.",
            ),
        ),
        explanation=(
            "An oxygen saturation of 84% represents severe hypoxaemia. Oxygen should be delivered "
            "immediately, with antibiotic treatment and hospital-level monitoring or referral organized "
            "according to the pneumonia classification and local protocol. The ability to drink does "
            "not negate the objective oxygen deficit."
        ),
        difficulty="0.46",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[107],
        position=108,
        stem=(
            "A 2-year-old child with cough is unable to drink, vomits everything, and is abnormally "
            "sleepy. Respiratory rate is elevated. Under IMCI, what is the appropriate classification "
            "and disposition?"
        ),
        answer="Severe pneumonia or very severe disease; give pre-referral care and refer urgently",
        answer_rationale=(
            "Inability to drink, vomiting everything, and abnormal lethargy are general danger signs "
            "that require severe classification and urgent facility care."
        ),
        distractors=(
            (
                "Simple cough; advise fluids at home without treatment",
                "Multiple general danger signs make home-only management unsafe regardless of the cough "
                "duration.",
            ),
            (
                "Non-severe pneumonia; defer reassessment for two weeks",
                "Danger signs override a routine outpatient category and require urgent referral after "
                "pre-referral treatment.",
            ),
            (
                "Asthma alone; give an inhaler and discharge immediately",
                "No recurrent wheeze history is supplied, and the systemic danger signs require broader "
                "emergency assessment.",
            ),
        ),
        explanation=(
            "IMCI general danger signs include inability to drink or breastfeed, vomiting everything, "
            "convulsions, and lethargy or unconsciousness. A child with cough or difficult breathing "
            "and a danger sign is classified in the severe category, receives indicated pre-referral "
            "antibiotic and supportive care, and is referred urgently."
        ),
        difficulty="0.50",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[108],
        position=109,
        stem=(
            "During an outpatient visit, a patient says, 'I will use the loaded pistol in my cupboard "
            "tonight after my family sleeps.' The patient refuses to promise safety and attempts to "
            "leave. What is the clinician's immediate priority?"
        ),
        answer="Maintain supervised safety, restrict access to the weapon, and arrange urgent specialist assessment",
        answer_rationale=(
            "Specific intent, plan, available lethal means, and near timing indicate imminent risk "
            "requiring continuous safety measures and emergency assessment."
        ),
        distractors=(
            (
                "Schedule a routine appointment in four weeks and allow the patient to leave alone",
                "Routine follow-up is insufficient for an explicit, imminent, and feasible suicide plan.",
            ),
            (
                "Keep the disclosure confidential from all emergency supports",
                "Protection of life permits necessary escalation and information sharing when imminent "
                "risk is present.",
            ),
            (
                "Ask the patient to sign a no-suicide contract as the only intervention",
                "A contract does not reliably mitigate imminent risk and cannot replace supervision, "
                "means restriction, and urgent assessment.",
            ),
        ),
        explanation=(
            "The patient has intent, a specific plan, immediate timing, and access to a highly lethal "
            "method. Do not leave the patient alone or permit unsupervised departure. Mobilize emergency "
            "and psychiatric support, reduce access to the firearm through safe lawful means, and use "
            "the least restrictive setting that can reliably maintain safety."
        ),
        difficulty="0.52",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[109],
        position=110,
        stem=(
            "A 20-year-old adult with depression starts an SSRI. There is no current plan or intent, "
            "but the patient recently had passive death wishes and is considered at increased suicide "
            "risk. When should suicidality first be reviewed after treatment begins?"
        ),
        answer="About one week after starting treatment, then as often as risk requires",
        answer_rationale=(
            "Young adults at increased risk need early review, approximately one week after starting "
            "an antidepressant, with frequency adjusted to evolving clinical risk."
        ),
        distractors=(
            (
                "Only after the full prescription has finished in three months",
                "Waiting months misses the early treatment period in which symptoms, activation, and "
                "suicidal thinking require monitoring.",
            ),
            (
                "No review is needed unless the family reports an attempt",
                "Monitoring should be proactive and direct rather than dependent on a crisis or third-"
                "party report.",
            ),
            (
                "Exactly one year later regardless of symptoms",
                "A fixed distant review ignores the known need for early reassessment and individualized "
                "risk-based follow-up.",
            ),
        ),
        explanation=(
            "For a young adult at increased suicide risk, arrange an early review roughly one week "
            "after antidepressant initiation and continue follow-up at a frequency determined by risk. "
            "The review should directly assess suicidal thoughts, intent, activation, adverse effects, "
            "adherence, supports, and access to means, with urgent escalation if risk increases."
        ),
        difficulty="0.54",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[110],
        position=111,
        stem=(
            "A person with schizophrenia has persistent hallucinations and delusions despite verified "
            "adherence to two different antipsychotics, each given sequentially at an adequate dose and "
            "duration. Substance use and major diagnostic alternatives have been excluded. Which "
            "treatment should now be offered with its required monitoring?"
        ),
        answer="Clozapine",
        answer_rationale=(
            "Clozapine is indicated for treatment-resistant schizophrenia after non-response to two "
            "genuine sequential adequate antipsychotic trials."
        ),
        distractors=(
            (
                "A third brief low-dose trial of the same ineffective drug",
                "Repeating an inadequate version of a failed strategy does not address verified "
                "treatment resistance.",
            ),
            (
                "Benzodiazepine monotherapy for the psychotic illness",
                "A benzodiazepine may have limited adjunctive uses but does not replace an antipsychotic "
                "for persistent schizophrenia.",
            ),
            (
                "Stop all antipsychotic treatment permanently",
                "Persistent psychosis after adequate trials calls for evidence-based escalation, not "
                "unmonitored withdrawal of effective-class treatment.",
            ),
        ),
        explanation=(
            "Treatment resistance is supported only after two adequate sequential antipsychotic trials "
            "have failed despite adherence. Clozapine should then be offered, with shared decision-"
            "making and the mandated blood, metabolic, cardiovascular, and adverse-effect monitoring. "
            "Delaying clozapine with serial inadequate trials prolongs uncontrolled illness."
        ),
        difficulty="0.48",
        seconds=65,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[111],
        position=112,
        stem=(
            "A patient is labelled as having treatment-resistant schizophrenia after olanzapine was "
            "stopped at three weeks because of mild sedation and risperidone was taken intermittently "
            "for one month. What should be done before accepting the label and moving to clozapine?"
        ),
        answer="Address adherence and tolerability, then complete two sequential adequate dose-duration trials",
        answer_rationale=(
            "Neither prior trial was demonstrably adequate, so pseudo-resistance from brief exposure "
            "and poor adherence must be corrected first."
        ),
        distractors=(
            (
                "Diagnose treatment resistance immediately because two drug names were prescribed",
                "The number of prescriptions does not establish adequate exposure, adherence, or a true "
                "lack of response.",
            ),
            (
                "Begin clozapine without baseline assessment or monitoring",
                "Clozapine requires a valid indication, shared planning, baseline evaluation, and ongoing "
                "safety monitoring.",
            ),
            (
                "Conclude that all antipsychotic treatment is futile",
                "Inadequate trials cannot demonstrate class-wide treatment failure, and correctable "
                "causes of apparent non-response remain.",
            ),
        ),
        explanation=(
            "Apparent non-response may reflect inadequate dose or duration, missed doses, intolerable "
            "effects, substance use, interactions, or an incorrect diagnosis. Here one drug was stopped "
            "very early and the other was taken inconsistently. Those barriers should be addressed and "
            "two genuinely adequate sequential trials documented before declaring resistance."
        ),
        difficulty="0.62",
        seconds=80,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[112],
        position=113,
        stem=(
            "A gardener repeatedly sustains unnoticed minor burns over one copper-coloured forearm "
            "plaque. Mapping shows absent temperature perception and blunted pinprick confined to the "
            "plaque, while sensation is intact two centimetres beyond its edge. What diagnostic weight "
            "should be assigned to this sharply localized finding?"
        ),
        answer="Definite sensory loss in the patch is a cardinal sign supporting leprosy",
        answer_rationale=(
            "A pale or reddish skin lesion with unequivocal sensory loss is one of the cardinal clinical "
            "signs used to establish leprosy."
        ),
        distractors=(
            (
                "The lesion excludes leprosy because it is solitary",
                "Leprosy can present with a single lesion; lesion number does not negate a cardinal "
                "sensory finding.",
            ),
            (
                "Normal surrounding skin sensation proves a generalized neuropathy",
                "The localized sensory deficit within the lesion argues for focal cutaneous nerve "
                "involvement rather than a generalized neuropathy.",
            ),
            (
                "Sensory testing is irrelevant unless an ulcer is already present",
                "Careful sensory examination of a suspicious patch is central to early diagnosis and "
                "does not require ulceration.",
            ),
        ),
        explanation=(
            "Leprosy may be diagnosed clinically when a cardinal sign is present. Definite loss of "
            "sensation in a hypopigmented or reddish skin patch reflects involvement of cutaneous "
            "nerves and is a cardinal sign. The rest of the skin and peripheral nerves should still be "
            "examined to classify disease and identify functional impairment."
        ),
        difficulty="0.46",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[113],
        position=114,
        stem=(
            "A patient has numbness of the little finger, weakness of finger abduction, and a visibly "
            "thickened, tender ulnar nerve behind the medial epicondyle. Skin examination shows a few "
            "poorly defined patches. Which feature most strongly fulfils a cardinal sign of leprosy?"
        ),
        answer="A thickened peripheral nerve with corresponding sensory and motor impairment",
        answer_rationale=(
            "Peripheral nerve enlargement accompanied by function loss in its distribution is a "
            "cardinal clinical sign of leprosy."
        ),
        distractors=(
            (
                "Tenderness of the elbow without neurologic deficit",
                "Local tenderness alone is nonspecific and does not demonstrate the characteristic "
                "nerve thickening plus functional loss.",
            ),
            (
                "Any poorly defined patch with completely normal sensation",
                "A nonspecific patch without sensory change does not itself fulfil the relevant cardinal "
                "criterion.",
            ),
            (
                "Weakness that does not follow any peripheral nerve distribution",
                "Nonspecific weakness lacks the anatomical linkage between an enlarged nerve and its "
                "sensory or motor territory.",
            ),
        ),
        explanation=(
            "Leprosy has a predilection for peripheral nerves. Palpable nerve thickening becomes a "
            "cardinal sign when accompanied by sensory or motor impairment in that nerve's territory. "
            "Here ulnar-distribution numbness and intrinsic-hand weakness correspond to the enlarged "
            "ulnar nerve, supporting the diagnosis and prompting disability assessment."
        ),
        difficulty="0.53",
        seconds=70,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[114],
        position=115,
        stem=(
            "A school student has nocturnal itch and typical scabies burrows. Two siblings share the "
            "same bedroom but currently deny itching. In addition to treating the student, which "
            "household strategy best prevents reinfestation?"
        ),
        answer="Treat close household contacts at the same time, even if they are asymptomatic",
        answer_rationale=(
            "Contacts can be infested before symptoms appear, so simultaneous treatment interrupts "
            "transmission and prevents the treated patient from being reinfested."
        ),
        distractors=(
            (
                "Treat only contacts who develop itch during the next month",
                "Waiting for symptoms leaves presymptomatic infestation untreated and allows continuing "
                "household transmission.",
            ),
            (
                "Separate treatment dates by two weeks for every family member",
                "Staggering therapy creates opportunities for untreated contacts to reinfest those "
                "already treated.",
            ),
            (
                "Give prophylactic oral antibiotics to the whole household",
                "Antibiotics do not eradicate Sarcoptes scabiei and are reserved for a separate bacterial "
                "infection when clinically indicated.",
            ),
        ),
        explanation=(
            "Scabies symptoms may be delayed after a first infestation, so apparently well household "
            "members can still carry and transmit mites. The index patient and close contacts should be "
            "treated simultaneously, with medication applied correctly and recently used clothing and "
            "bedding managed according to local instructions."
        ),
        difficulty="0.44",
        seconds=60,
    ),
    original_drill(
        original=MOCK_V1_QUESTIONS[115],
        position=116,
        stem=(
            "A parent returns 12 days after the family used prescribed scabicide together. The child's "
            "old papules are flattening, dermoscopic examination finds no mite or new track, but itching "
            "still flares after a hot bath. How should this isolated residual symptom be handled?"
        ),
        answer="Post-treatment pruritus can persist temporarily despite successful mite eradication",
        answer_rationale=(
            "Inflammatory hypersensitivity can outlast the mites; absence of new lesions and correct "
            "contact treatment make immediate failure less likely."
        ),
        distractors=(
            (
                "Persistent itch alone proves treatment resistance",
                "Itch may continue for a short period after effective treatment and is not by itself "
                "evidence of resistant infestation.",
            ),
            (
                "The patient must have acquired a bacterial bloodstream infection",
                "Residual itch and excoriations without systemic illness do not establish invasive "
                "bacterial infection.",
            ),
            (
                "All therapy should be repeated daily until there is no itch",
                "Unnecessary repeated scabicide can irritate the skin and worsen symptoms; retreatment "
                "requires evidence of reinfestation or failure.",
            ),
        ),
        explanation=(
            "Pruritus can persist after successful scabies treatment because the immune response and "
            "eczematous irritation resolve more slowly than mite eradication. In the absence of new "
            "burrows or papules and with simultaneous contact treatment, provide reassurance and "
            "symptomatic skin care while monitoring for genuinely new lesions."
        ),
        difficulty="0.49",
        seconds=65,
    ),
)

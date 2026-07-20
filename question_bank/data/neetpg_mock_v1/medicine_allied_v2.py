from __future__ import annotations

from .medicine_allied import QUESTIONS as ORIGINAL_QUESTIONS
from .schema import QuestionSpec, companion_q


def _cq(
    position: int,
    *,
    stem: str,
    options: tuple[str, str, str, str],
    correct: int,
    explanation: str,
    rationales: tuple[str, str, str, str],
    difficulty: str,
    seconds: int | None = None,
) -> QuestionSpec:
    original = ORIGINAL_QUESTIONS[position - 59]
    expected = (original.correct_index + 1) % 4
    if correct != expected:
        raise ValueError(
            f"Companion {position} must rotate key {original.correct_index} to {expected}; got {correct}"
        )
    return companion_q(
        original=original,
        slug=f"mock-v2-{position:03d}",
        stem=stem,
        options=options,
        correct=correct,
        explanation=explanation,
        rationales=rationales,
        difficulty=difficulty,
        seconds=seconds,
    )


QUESTIONS: tuple[QuestionSpec, ...] = (
    _cq(
        59,
        stem=(
            "A body is discovered prone in a locked room. Fixed lividity is confined mainly to the back "
            "and buttocks, with blanching only at sites of posterior pressure. Which reconstruction best "
            "accounts for the mismatch between lividity and the discovery position?"
        ),
        options=(
            "The posterior colour proves carbon monoxide exposure",
            "The body remained prone throughout the postmortem period",
            "The pattern fixes the time of death to an exact clock hour",
            "The body was probably supine while lividity fixed and was turned prone later",
        ),
        correct=3,
        explanation=(
            "Fixed lividity records the dependent surfaces during the period in which blood settled and "
            "became fixed. Posterior lividity in a body found prone therefore supports prior supine positioning "
            "and later movement; it does not identify a precise postmortem interval or a toxicant."
        ),
        rationales=(
            "Carbon monoxide may alter colour but does not explain a gravity-dependent posterior distribution.",
            "A continuously prone body would be expected to develop predominantly anterior dependent lividity.",
            "Lividity varies with environment and physiology and cannot establish an exact clock time alone.",
            "Fixed posterior lividity is concordant with earlier supine dependence followed by later repositioning.",
        ),
        difficulty="0.63",
    ),
    _cq(
        60,
        stem=(
            "Several hours after death, skeletal muscle fibres remain shortened because myosin heads cannot "
            "release from actin. Which postmortem biochemical event most directly explains this state?"
        ),
        options=(
            "Loss of ATP needed for actin-myosin cross-bridge detachment",
            "Excess ATP production from uninterrupted mitochondrial respiration",
            "Complete removal of cytosolic calcium by active pumps",
            "Immediate enzymatic destruction of every contractile protein",
        ),
        correct=0,
        explanation=(
            "Cross-bridge detachment requires ATP. After circulation and oxidative phosphorylation stop, ATP "
            "stores are exhausted while calcium permits actin-myosin interaction, leaving cross-bridges locked "
            "until later proteolysis resolves rigor."
        ),
        rationales=(
            "ATP depletion prevents myosin from releasing actin and directly produces rigor stiffness.",
            "Oxidative phosphorylation stops after death rather than generating an excess ATP supply.",
            "Calcium sequestration itself requires energy and would oppose persistent contraction if maintained.",
            "Contractile proteins are degraded later; their immediate total destruction would not produce rigor.",
        ),
        difficulty="0.47",
    ),
    _cq(
        61,
        stem=(
            "A deceased older adult is found beside an open window during winter. The body is thin, clothing is "
            "wet, core temperature is low, rigor is partial, and lividity is not fully fixed. How should the "
            "forensic examiner communicate the time-since-death estimate?"
        ),
        options=(
            "Report the temperature-derived time to the nearest five minutes",
            "Give a qualified interval integrating all findings and state how cold, wet exposure may alter them",
            "Ignore the scene because rigor follows an invariant schedule in every body",
            "Use lividity alone and omit body habitus from the report",
        ),
        correct=1,
        explanation=(
            "No single postmortem sign behaves as a precise clock. A defensible opinion integrates temperature, "
            "rigor, lividity, body habitus, clothing, and scene conditions, then reports an interval with explicit "
            "uncertainty and factors that may accelerate cooling or alter the usual sequence."
        ),
        rationales=(
            "Temperature models do not justify minute-level precision, especially in unusual environmental exposure.",
            "A qualified multifactor interval transparently reflects both the observations and their limitations.",
            "Rigor timing varies with temperature, activity, illness, body habitus, and other circumstances.",
            "Lividity is only one component and cannot replace relevant scene and body information.",
        ),
        difficulty="0.55",
    ),
    _cq(
        62,
        stem=(
            "Two people become dizzy and confused while sleeping on a boat with a faulty generator. One has "
            "SpO2 99% and arterial PaO2 102 mmHg after rescue, yet carbon monoxide exposure remains likely. "
            "Which investigation should be obtained?"
        ),
        options=(
            "Repeat conventional pulse oximetry after exercise",
            "Measure serum bicarbonate as the sole confirmatory test",
            "Measure carboxyhaemoglobin using blood co-oximetry",
            "Order a routine chest radiograph to quantify carbon monoxide burden",
        ),
        correct=2,
        explanation=(
            "PaO2 measures dissolved oxygen and may remain normal, while standard pulse oximetry cannot reliably "
            "distinguish oxyhaemoglobin from carboxyhaemoglobin. Multiwavelength blood co-oximetry directly "
            "measures carboxyhaemoglobin and is the appropriate confirmatory test."
        ),
        rationales=(
            "Conventional pulse oximetry may appear normal and does not resolve the suspected dyshemoglobinaemia.",
            "Bicarbonate may reflect secondary illness but neither identifies nor quantifies carboxyhaemoglobin.",
            "Co-oximetry separates haemoglobin species and directly measures the suspected carbon monoxide burden.",
            "Chest imaging may assess pulmonary complications but cannot confirm carbon monoxide binding to haemoglobin.",
        ),
        difficulty="0.56",
    ),
    _cq(
        63,
        stem=(
            "A child is removed from a smoke-filled apartment with headache, vomiting, ataxia, and altered "
            "behaviour. A venous co-oximetry sample is being transported to the laboratory. What should be done "
            "during this interval?"
        ),
        options=(
            "Withhold oxygen because it will invalidate the exposure history",
            "Give activated charcoal to bind inhaled carbon monoxide",
            "Use room air until a carboxyhaemoglobin percentage is reported",
            "Administer high-concentration oxygen immediately and continue severity assessment",
        ),
        correct=3,
        explanation=(
            "Suspected symptomatic carbon monoxide poisoning requires immediate high-concentration oxygen; treatment "
            "must not wait for the measured carboxyhaemoglobin. Oxygen accelerates carbon monoxide elimination while "
            "neurologic, cardiac, pregnancy, and exposure features guide further consultation and hyperbaric assessment."
        ),
        rationales=(
            "Treatment should begin immediately even though oxygen can lower a later carboxyhaemoglobin measurement.",
            "Activated charcoal does not bind a gas already absorbed through the lungs.",
            "Room air permits continued tissue hypoxia and unnecessarily slows carbon monoxide elimination.",
            "Immediate high-concentration oxygen is the correct first treatment while severity is assessed.",
        ),
        difficulty="0.43",
    ),
    _cq(
        64,
        stem=(
            "A screening study reports 136 true-positive, 24 false-negative, 64 false-positive, and 576 "
            "true-negative results against its reference standard. What is the test sensitivity?"
        ),
        options=("85%", "15%", "90%", "68%"),
        correct=0,
        explanation=(
            "Sensitivity is the proportion of all reference-standard-positive participants detected by the index "
            "test: true positives divided by true positives plus false negatives. Here it is 136/(136+24), "
            "which equals 136/160, or 85%."
        ),
        rationales=(
            "One hundred thirty-six of 160 reference-positive participants were detected, giving 85% sensitivity.",
            "Fifteen percent is the false-negative proportion among participants with disease.",
            "Ninety percent is the specificity calculated from the reference-negative participants.",
            "Sixty-eight percent is the positive predictive value, 136 divided by all 200 positive tests.",
        ),
        difficulty="0.38",
    ),
    _cq(
        65,
        stem=(
            "A laboratory audit finds that an index assay has a 12% false-positive rate among samples proven "
            "negative by the reference standard. What is the assay specificity?"
        ),
        options=("12%", "88%", "90%", "73%"),
        correct=1,
        explanation=(
            "Among reference-negative samples, the false-positive and true-negative proportions are complements. "
            "Specificity is therefore 1 minus the 0.12 false-positive rate, which equals 0.88 or 88%."
        ),
        rationales=(
            "Twelve percent is the false-positive rate rather than the true-negative proportion.",
            "The complement of a 12% false-positive rate is the correct specificity of 88%.",
            "Ninety percent would correspond to a 10%, not 12%, false-positive rate.",
            "Seventy-three percent is not the complement of the supplied false-positive rate.",
        ),
        difficulty="0.33",
    ),
    _cq(
        66,
        stem=(
            "A fixed rapid test is used in a primary-care screening camp and then in a referral clinic enriched "
            "with patients who have the target disorder. Laboratory performance is unchanged. Which result is "
            "expected in the referral clinic?"
        ),
        options=(
            "Sensitivity necessarily rises because clinicians selected the patients",
            "Specificity necessarily falls because more patients have disease",
            "A larger proportion of positive results are true positives",
            "A larger proportion of negative results are true negatives",
        ),
        correct=2,
        explanation=(
            "When sensitivity and specificity remain fixed, increasing pretest prevalence raises positive predictive "
            "value: a positive result is more likely to represent true disease. Negative predictive value generally "
            "falls because negative results arise in a population containing more disease."
        ),
        rationales=(
            "Sensitivity is conditional on disease status and is assumed unchanged in the question.",
            "Specificity is conditional on absence of disease and is also explicitly unchanged.",
            "Higher prevalence increases the true-positive share of all positive results, which is PPV.",
            "The true-negative share of negative results generally decreases rather than increases as prevalence rises.",
        ),
        difficulty="0.49",
    ),
    _cq(
        67,
        stem=(
            "A molecular assay with stable sensitivity and specificity moves from a high-risk clinic to screening "
            "asymptomatic university entrants, where infection prevalence is far lower. What paired change should "
            "the programme anticipate?"
        ),
        options=(
            "Both positive and negative predictive values increase",
            "Positive predictive value increases while negative predictive value decreases",
            "Both predictive values remain fixed because the assay is identical",
            "Positive predictive value decreases while negative predictive value increases",
        ),
        correct=3,
        explanation=(
            "Lower prevalence produces fewer true positives relative to false positives, lowering positive predictive "
            "value. It also produces many more true negatives relative to false negatives, raising negative predictive "
            "value, even though sensitivity and specificity do not change."
        ),
        rationales=(
            "The two predictive values usually move in opposite directions when prevalence changes.",
            "This describes the effect of higher, not lower, prevalence.",
            "Predictive values depend on pretest prevalence as well as sensitivity and specificity.",
            "A rarer disease lowers PPV and raises NPV for a test with fixed operating characteristics.",
        ),
        difficulty="0.52",
    ),
    _cq(
        68,
        stem=(
            "An occupational-health committee is given two five-year probabilities: 0.14 among exposed workers "
            "and 0.06 among comparable unexposed workers. How many additional cases per 100 exposed workers are "
            "attributable to the exposure?"
        ),
        options=(
            "8 percentage points",
            "A risk ratio of 2.33",
            "6 percentage points",
            "14 percentage points",
        ),
        correct=0,
        explanation=(
            "Attributable risk among exposed people is the absolute risk difference. Subtracting the 0.06 "
            "unexposed risk from the 0.14 exposed risk gives 0.08, or 8 percentage points."
        ),
        rationales=(
            "Subtracting the 6% background risk from the 14% exposed risk gives 8 percentage points.",
            "About 2.33 is the relative risk, not a percentage-point risk difference.",
            "Six percent is the unexposed risk before it is subtracted from exposed risk.",
            "Fourteen percent is the exposed risk before accounting for background risk.",
        ),
        difficulty="0.39",
    ),
    _cq(
        69,
        stem=(
            "During follow-up, 42 of 350 exposed participants develop an outcome, compared with 21 of 420 "
            "unexposed participants. What is the risk ratio for exposed versus unexposed participants?"
        ),
        options=("0.42", "2.4", "0.07", "12.0"),
        correct=1,
        explanation=(
            "Cumulative incidence is 42/350 = 12% in the exposed group and 21/420 = 5% in the unexposed group. "
            "The risk ratio is 12% divided by 5%, which equals 2.4."
        ),
        rationales=(
            "About 0.42 reverses the requested comparison by dividing unexposed risk by exposed risk.",
            "The 12% exposed risk divided by the 5% unexposed risk gives a risk ratio of 2.4.",
            "Zero point zero seven is the seven-percentage-point risk difference expressed as a proportion, not a risk ratio.",
            "Twelve percent is the exposed cumulative incidence rather than the relative-risk ratio.",
        ),
        difficulty="0.38",
    ),
    _cq(
        70,
        stem=(
            "A national registry identifies every technician who handled a rare radiographic contrast agent from "
            "1995 to 2005 and a comparable unexposed workforce. Investigators want to measure later renal, hepatic, "
            "and malignant outcomes. Which design uses these records most efficiently?"
        ),
        options=(
            "A case series of technicians who already have renal disease",
            "A cross-sectional survey that excludes former employees",
            "A retrospective cohort defined by the archived exposure records",
            "Separate randomized trials assigning each suspected outcome",
        ),
        correct=2,
        explanation=(
            "When a rare exposure is clearly documented and several later outcomes are of interest, a retrospective "
            "cohort efficiently anchors sampling on exposure. Historical exposed and unexposed groups can be followed "
            "through records to compare outcome incidence."
        ),
        rationales=(
            "A case series has neither an unexposed comparison nor a valid estimate of exposure-associated risk.",
            "A current-worker survey introduces survivor selection and does not exploit longitudinal outcome records.",
            "A record-defined retrospective cohort starts with the rare exposure and can study multiple outcomes.",
            "Assigning a potentially harmful historical exposure is neither feasible nor ethically acceptable.",
        ),
        difficulty="0.55",
    ),
    _cq(
        71,
        stem=(
            "Clinicians assemble 95 confirmed cases of an uncommon congenital hepatic tumour and want to compare "
            "maternal medications during pregnancy with those reported by children sampled from the same source "
            "population. Which study design is most appropriate?"
        ),
        options=(
            "A cohort enrolling every pregnancy worldwide until enough tumours occur",
            "An ecological study comparing national medication sales with tumour counts",
            "A case series containing the affected children only",
            "A case-control study using the tumour cases and source-population controls",
        ),
        correct=3,
        explanation=(
            "For a rare disease, sampling known cases and suitable controls is efficient, then prior exposures can be "
            "compared. Controls must represent the population that produced the cases so that the exposure odds ratio "
            "has a valid interpretation."
        ),
        rationales=(
            "A worldwide prospective cohort would require enormous follow-up for this very rare outcome.",
            "Aggregate medication sales cannot establish individual exposure and outcome relationships.",
            "A case series has no comparison group for estimating an exposure association.",
            "Case-control sampling efficiently anchors recruitment on the rare tumour and compares prior exposures.",
        ),
        difficulty="0.50",
    ),
    _cq(
        72,
        stem=(
            "A screening trial reports that screened patients live a median of six years after diagnosis versus "
            "four years in controls. Median age at death and disease-specific mortality are identical, and screening "
            "advances diagnosis by two years. Which bias explains the survival difference?"
        ),
        options=(
            "Lead-time bias",
            "Length bias",
            "Selection bias from loss to follow-up",
            "Observer-expectancy bias",
        ),
        correct=0,
        explanation=(
            "Screening has started the survival clock two years earlier without delaying death. The longer measured "
            "interval from diagnosis to death is therefore lead-time bias; unchanged mortality and age at death show "
            "that no true life extension occurred."
        ),
        rationales=(
            "Earlier diagnosis alone lengthens measured survival by the lead time even when death is unchanged.",
            "Length bias concerns preferential detection of slower disease, not a fixed advance in diagnosis time.",
            "No differential loss to follow-up is described as the source of the apparent survival advantage.",
            "The numerical survival difference follows timing of diagnosis rather than observer judgment.",
        ),
        difficulty="0.45",
    ),
    _cq(
        73,
        stem=(
            "Annual screening detects many slowly growing renal tumours that remain asymptomatic for years, whereas "
            "aggressive tumours often present clinically between screening rounds. Why can outcomes among detected "
            "cases appear unusually favourable?"
        ),
        options=(
            "Lead-time bias caused only by naming disease earlier",
            "Length bias caused by oversampling tumours with long detectable phases",
            "Recall bias caused by inaccurate reporting of past screening",
            "Confounding by treatment indication",
        ),
        correct=1,
        explanation=(
            "Slowly progressive disease spends longer in the preclinical screen-detectable state and is therefore more "
            "likely to be sampled at an intermittent screen. This length-weighted sampling enriches screen-detected "
            "cases for indolent biology and creates an apparent prognostic advantage."
        ),
        rationales=(
            "Lead time may coexist, but it does not describe preferential capture of slow-growing tumours.",
            "Long detectable duration makes indolent tumours disproportionately likely to be screen detected.",
            "The distortion arises from tumour natural history rather than participants recalling exposure inaccurately.",
            "Treatment selection is not the mechanism producing enrichment for slow preclinical disease.",
        ),
        difficulty="0.50",
    ),
    _cq(
        74,
        stem=(
            "A school dormitory houses 60 susceptible pupils. Six pupils are identified as co-primary measles "
            "cases on the first day; nine additional pupils develop measles during one incubation period. What is "
            "the secondary attack rate?"
        ),
        options=("15.0%", "18.5%", "16.7%", "10.0%"),
        correct=2,
        explanation=(
            "Co-primary cases are removed from the population at risk for secondary disease. The denominator is "
            "60 - 6 = 54 susceptible contacts, and nine secondary cases occurred, so 9/54 = 16.7%."
        ),
        rationales=(
            "Fifteen percent incorrectly divides secondary cases by all 60 pupils, including primary cases.",
            "Eighteen and one-half percent does not use the correct susceptible-contact denominator.",
            "Nine secondary cases among 54 susceptible contacts produce a secondary attack rate of 16.7%.",
            "Ten percent would represent six rather than nine events among the full dormitory population.",
        ),
        difficulty="0.46",
    ),
    _cq(
        75,
        stem=(
            "At a residential camp of 100 people, four are primary varicella cases and 16 contacts have documented "
            "immunity. Twenty secondary cases occur among the remaining contacts during one incubation period. "
            "What is the secondary attack rate?"
        ),
        options=("20%", "20.8%", "24%", "25%"),
        correct=3,
        explanation=(
            "The denominator includes only susceptible contacts: 100 minus four primary cases minus 16 immune "
            "contacts = 80. Twenty secondary cases among 80 susceptible contacts give 25%."
        ),
        rationales=(
            "Twenty percent incorrectly retains primary cases and immune contacts in the denominator.",
            "Twenty point eight percent excludes only primary cases but leaves immune contacts at risk.",
            "Twenty-four percent is not generated by the susceptible-contact calculation provided.",
            "Excluding both four primary cases and 16 immune contacts gives 20/80, or 25%.",
        ),
        difficulty="0.50",
    ),
    _cq(
        76,
        stem=(
            "Using the same validated infant denominator, a programme reports DTP1 coverage of 96% and DTP3 "
            "coverage of 72%. What is the DTP1-to-DTP3 dropout rate among infants who entered the series?"
        ),
        options=("25%", "24%", "33.3%", "75%"),
        correct=0,
        explanation=(
            "Because both coverage values use the same target denominator, dropout can be calculated as "
            "(DTP1 coverage - DTP3 coverage)/DTP1 coverage. Here, (96 - 72)/96 = 24/96 = 25%."
        ),
        rationales=(
            "The 24-point fall divided by the 96% who entered the series gives 25% dropout.",
            "Twenty-four percent is the absolute coverage-point gap, not dropout relative to DTP1 recipients.",
            "Thirty-three point three percent incorrectly divides the coverage gap by DTP3 coverage.",
            "Seventy-five percent is DTP3 coverage relative to DTP1 coverage, the completion proportion.",
        ),
        difficulty="0.43",
    ),
    _cq(
        77,
        stem=(
            "During a coverage audit, 375 of a district's 2,500 target infants have no valid DTP3 record. Every "
            "other target infant has one deduplicated DTP3 entry. What administrative DTP3 coverage should be reported?"
        ),
        options=("15%", "85%", "88%", "117.6%"),
        correct=1,
        explanation=(
            "The number with DTP3 is 2,500 - 375 = 2,125. Administrative coverage divides this numerator by the "
            "validated target population: 2,125/2,500 = 0.85, giving DTP3 coverage of 85%."
        ),
        rationales=(
            "Fifteen percent is the uncovered proportion, not the proportion receiving DTP3.",
            "Two thousand one hundred twenty-five divided by 2,500 gives the correct 85% coverage.",
            "Eighty-eight percent would require 2,200 recorded DTP3 recipients.",
            "One hundred seventeen point six percent reverses numerator and denominator.",
        ),
        difficulty="0.34",
    ),
    _cq(
        78,
        stem=(
            "A 52-year-old woman arrives 45 minutes after abrupt chest pressure. ECG shows 2-mm ST elevation in "
            "II, III, and aVF with reciprocal ST depression in I and aVL. A catheterization laboratory can provide "
            "primary PCI within 70 minutes, and she has no bleeding contraindication. What should be done now?"
        ),
        options=(
            "Wait for serial troponin results before diagnosing an occlusive infarction",
            "Give fibrinolysis despite immediately available timely primary PCI",
            "Give aspirin, activate primary PCI, and provide indicated adjunctive antithrombotic treatment",
            "Discharge for outpatient stress testing when the pain improves",
        ),
        correct=2,
        explanation=(
            "The ECG and presentation establish acute STEMI requiring immediate reperfusion. When primary PCI can "
            "be delivered promptly, the correct pathway is aspirin and guideline-directed antithrombotic treatment "
            "with immediate catheterization activation rather than waiting for biomarkers or substituting lysis."
        ),
        rationales=(
            "STEMI reperfusion must not be delayed for a biomarker rise when diagnostic ECG changes are present.",
            "Fibrinolysis is not preferred when timely primary PCI is available without prohibitive delay.",
            "Immediate antithrombotic treatment and primary-PCI activation provide the indicated reperfusion strategy.",
            "Outpatient testing is unsafe in an acute ST-elevation coronary occlusion.",
        ),
        difficulty="0.46",
    ),
    _cq(
        79,
        stem=(
            "A 74-year-old man has recurrent chest pain, new lateral ST depression, and a dynamic troponin rise. "
            "There is no persistent ST elevation, active bleeding, or history of aspirin allergy. While an early "
            "invasive strategy is organized, which treatment should not be delayed?"
        ),
        options=(
            "Fibrinolytic therapy for the troponin elevation",
            "Therapeutic ibuprofen for coronary inflammation",
            "Withholding every antiplatelet until after angiography",
            "A loading dose of aspirin",
        ),
        correct=3,
        explanation=(
            "This is a non-ST-elevation acute coronary syndrome. Aspirin should be loaded promptly when not "
            "contraindicated while the patient's ischaemic and bleeding risks guide additional antithrombotic and "
            "invasive management; fibrinolysis is not a treatment for NSTEMI."
        ),
        rationales=(
            "Fibrinolysis is not routinely indicated in NSTEMI and can create serious bleeding harm.",
            "Non-steroidal anti-inflammatory drugs do not treat coronary thrombosis and may worsen cardiovascular risk.",
            "Aspirin should not be withheld in an uncomplicated NSTEMI while awaiting coronary anatomy.",
            "Prompt aspirin loading is foundational antiplatelet treatment when no contraindication exists.",
        ),
        difficulty="0.44",
    ),
    _cq(
        80,
        stem=(
            "During transfer for reperfusion, a patient with inferior STEMI develops blood pressure 78/46 mmHg. "
            "Right-sided ECG leads show ST elevation, the jugular venous pressure is high, and both lung fields are "
            "clear. Which immediate haemodynamic measure is most appropriate?"
        ),
        options=(
            "Withhold nitrates and give a cautious isotonic-fluid bolus with repeated assessment",
            "Give sublingual nitrate repeatedly to reduce right-ventricular filling",
            "Administer high-dose loop diuretic for occult pulmonary congestion",
            "Cancel reperfusion until the blood pressure normalizes spontaneously",
        ),
        correct=0,
        explanation=(
            "Right-ventricular infarction produces preload-dependent hypotension with raised venous pressure and clear "
            "lungs. Preload-reducing nitrates and diuretics can worsen shock; a cautious isotonic-fluid challenge with "
            "close reassessment supports filling while urgent reperfusion continues."
        ),
        rationales=(
            "Careful fluid support and avoidance of preload reduction address the bedside physiology while reperfusion proceeds.",
            "Nitrates reduce venous return and may precipitate profound hypotension in right-ventricular infarction.",
            "Clear lungs and right-sided findings argue against treating this shock with aggressive diuresis.",
            "Haemodynamic support should occur in parallel and must not cancel definitive coronary reperfusion.",
        ),
        difficulty="0.61",
    ),
    _cq(
        81,
        stem=(
            "A patient with Mobitz II block has heart rate 28/min, systolic pressure 68 mmHg, and reduced consciousness. "
            "Atropine has been given without response, and defibrillator pads are already attached. What should the "
            "team do next?"
        ),
        options=(
            "Repeat observation until atropine reaches a delayed steady state",
            "Start transcutaneous pacing while arranging expert-led definitive pacing",
            "Give adenosine to interrupt the slow rhythm",
            "Perform unsynchronized defibrillation despite the organized pulse",
        ),
        correct=1,
        explanation=(
            "This is atropine-refractory bradycardia with severe cardiopulmonary compromise. Transcutaneous pacing "
            "should begin promptly, with analgesia or sedation when feasible, while expert help and a more durable "
            "pacing strategy are arranged."
        ),
        rationales=(
            "Persistent shock and impaired consciousness make passive observation unsafe.",
            "Transcutaneous pacing is the immediate escalation for unstable bradycardia that has not responded to atropine.",
            "Adenosine slows AV conduction and is used for selected tachycardias, not high-grade bradycardia.",
            "Defibrillation is for shockable pulseless rhythms, not organized bradycardia with a pulse.",
        ),
        difficulty="0.53",
    ),
    _cq(
        82,
        stem=(
            "A 66-year-old monitored patient develops sinus bradycardia at 36/min with pulmonary oedema and systolic "
            "pressure 84 mmHg. Airway support and intravenous access are established, and there is no heart-transplant "
            "history. Which medication is the initial bradycardia drug while pacing capability is prepared?"
        ),
        options=(
            "Begin a dopamine infusion before attempting atropine",
            "Adenosine 6 mg rapid intravenous push",
            "Atropine 1 mg intravenous bolus",
            "Amiodarone 150 mg intravenous infusion",
        ),
        correct=2,
        explanation=(
            "Symptomatic adult bradycardia with hypotension and acute heart failure warrants atropine as the initial "
            "drug treatment while readiness for pacing and vasoactive alternatives is maintained. The other listed "
            "agents treat tachyarrhythmias or can further slow conduction."
        ),
        rationales=(
            "A dopamine infusion is an alternative when atropine is ineffective, not the initial medication in this stated setting.",
            "Adenosine transiently blocks AV conduction and would aggravate rather than treat this slow rhythm.",
            "Intravenous atropine is the recommended initial medication for symptomatic bradycardia in this setting.",
            "Amiodarone is not the first-line medication for sinus bradycardia with a pulse.",
        ),
        difficulty="0.40",
    ),
    _cq(
        83,
        stem=(
            "An older adult with acute anterior infarction has complete AV block and recurrent shock. External pacing "
            "temporarily restores perfusion, but high outputs repeatedly fail to maintain capture. Which next step is "
            "most appropriate?"
        ),
        options=(
            "Remove the pads and reassess at an outpatient rhythm clinic",
            "Replace pacing with a beta blocker to slow atrial activity",
            "Continue ineffective external pacing without seeking specialist help",
            "Obtain urgent expert help and establish temporary transvenous pacing",
        ),
        correct=3,
        explanation=(
            "Recurrent haemodynamic compromise from complete block with unreliable transcutaneous capture requires a "
            "more dependable temporary pacing route. Expert-led transvenous pacing should be prepared urgently while "
            "supportive measures and treatment of the infarction continue."
        ),
        rationales=(
            "Unstable complete block cannot be deferred to outpatient monitoring.",
            "A beta blocker may worsen the escape rate and does not provide ventricular pacing.",
            "Repeated loss of capture demonstrates that the current bridge is not sufficiently reliable.",
            "Temporary transvenous pacing provides the appropriate escalation for unstable block with failed external capture.",
        ),
        difficulty="0.58",
    ),
    _cq(
        84,
        stem=(
            "A patient with obstructed pyelonephritis has received initial balanced crystalloid and broad-spectrum "
            "antibiotics. MAP remains 57 mmHg, capillary refill is prolonged, and lactate is 4.5 mmol/L. Which "
            "vasopressor should be started first?"
        ),
        options=(
            "Norepinephrine",
            "Oral midodrine",
            "Dobutamine alone",
            "Routine phenylephrine monotherapy",
        ),
        correct=0,
        explanation=(
            "Persistent infection-associated hypotension after appropriate initial fluid resuscitation is septic shock. "
            "Norepinephrine is the recommended first-line vasopressor to restore perfusion pressure; additional agents "
            "are selected according to response and cardiac function."
        ),
        rationales=(
            "Norepinephrine provides first-line vasoconstrictor support in fluid-resuscitated septic shock.",
            "Oral midodrine is not an adequate initial agent for profound acute septic shock.",
            "Dobutamine is primarily an inotrope and does not replace first-line vasopressor support for low MAP.",
            "Phenylephrine is not the routine first choice when norepinephrine is available.",
        ),
        difficulty="0.43",
    ),
    _cq(
        85,
        stem=(
            "A man receiving chronic glucocorticoids stopped them during gastroenteritis. He now has vomiting, glucose "
            "48 mg/dL, sodium 126 mmol/L, confusion, and blood pressure 76/40 mmHg. Blood can be drawn immediately, "
            "but confirmatory endocrine testing will take hours. What is the priority treatment?"
        ),
        options=(
            "Wait for cortisol and ACTH results before any steroid is given",
            "Give parenteral hydrocortisone, rapid isotonic fluid, and dextrose for hypoglycaemia",
            "Restrict sodium and water because hyponatraemia is present",
            "Start levothyroxine alone and reassess the blood pressure tomorrow",
        ),
        correct=1,
        explanation=(
            "The clinical picture is an adrenal crisis, and treatment cannot wait for confirmation. After drawing "
            "samples if this causes no delay, give parenteral hydrocortisone with rapid isotonic-volume replacement "
            "and glucose-containing therapy for hypoglycaemia."
        ),
        rationales=(
            "Delaying glucocorticoid treatment for laboratory confirmation can be fatal in suspected adrenal crisis.",
            "Immediate hydrocortisone, volume resuscitation, and correction of hypoglycaemia address the life-threatening deficits.",
            "Fluid restriction worsens shock and does not address cortisol deficiency.",
            "Levothyroxine neither treats the crisis nor safely replaces urgent glucocorticoid and fluid therapy.",
        ),
        difficulty="0.52",
    ),
    _cq(
        86,
        stem=(
            "Immediately after eating a dessert, a patient develops diffuse hives, hoarse voice, wheeze, and dizziness; "
            "blood pressure is 80/48 mmHg. Which treatment should be administered first?"
        ),
        options=(
            "Intravenous antihistamine as the only emergency treatment",
            "Nebulized bronchodilator followed by observation without epinephrine",
            "Intramuscular epinephrine into the anterolateral thigh",
            "Oral glucocorticoid with reassessment in four hours",
        ),
        correct=2,
        explanation=(
            "Airway, breathing, and circulatory involvement after an allergen exposure defines anaphylaxis. Intramuscular "
            "epinephrine in the anterolateral thigh is the immediate first-line drug; oxygen, fluid, airway support, and "
            "adjuncts follow according to response."
        ),
        rationales=(
            "Antihistamines do not rapidly reverse airway oedema or shock and cannot replace epinephrine.",
            "A bronchodilator may help wheeze but does not treat the systemic airway and circulatory reaction.",
            "Intramuscular thigh epinephrine is the fastest appropriate first-line treatment for anaphylaxis.",
            "Oral glucocorticoid has delayed action and is inadequate for immediate life-threatening symptoms.",
        ),
        difficulty="0.38",
    ),
    _cq(
        87,
        stem=(
            "After initial saline, an adult with DKA has potassium 3.0 mmol/L, beta-hydroxybutyrate 6.0 mmol/L, "
            "glucose 460 mg/dL, and venous pH 7.12. What should occur before starting the insulin infusion?"
        ),
        options=(
            "Give bicarbonate until the glucose normalizes",
            "Administer a loop diuretic to increase urinary ketone excretion",
            "Stop intravenous fluid to avoid further potassium dilution",
            "Begin potassium replacement and defer insulin until potassium reaches a safe threshold",
        ),
        correct=3,
        explanation=(
            "Insulin drives potassium intracellularly and can trigger dangerous arrhythmia when the initial potassium "
            "is severely low. Potassium must be replaced with close monitoring, and insulin is postponed until the "
            "concentration is above 3.5 mmol/L."
        ),
        rationales=(
            "Bicarbonate is not routine DKA therapy and does not correct the immediate potassium hazard.",
            "A loop diuretic would increase potassium loss and worsen the dangerous deficit.",
            "Ongoing volume replacement is needed; simply stopping fluid does not restore total-body potassium.",
            "Potassium replacement before insulin prevents a further life-threatening intracellular potassium shift.",
        ),
        difficulty="0.60",
    ),
    _cq(
        88,
        stem=(
            "During DKA therapy, glucose has fallen to 190 mg/dL, but venous pH is 7.22 and beta-hydroxybutyrate "
            "remains 2.4 mmol/L. Potassium is 4.0 mmol/L and is being monitored. What adjustment is most appropriate?"
        ),
        options=(
            "Add dextrose to the intravenous fluid and continue adjusted insulin until ketoacidosis resolves",
            "Stop insulin because the glucose is below 200 mg/dL",
            "Switch to oral diet alone despite persistent acidosis and ketonaemia",
            "Use urine glucose negativity as the sole endpoint and discontinue monitoring",
        ),
        correct=0,
        explanation=(
            "Glucose often normalizes before ketonaemia and acidosis resolve. Adding dextrose permits continued insulin "
            "to suppress lipolysis and clear ketones while avoiding hypoglycaemia, with ongoing potassium, glucose, pH, "
            "and ketone monitoring."
        ),
        rationales=(
            "Dextrose supports safe continuation of insulin until biochemical ketoacidosis, not just hyperglycaemia, resolves.",
            "Stopping insulin now allows ongoing ketogenesis because ketonaemia and acidosis remain substantial.",
            "Diet alone is not appropriate while the patient still has active biochemical DKA.",
            "Urine glucose does not establish ketone clearance or correction of metabolic acidosis.",
        ),
        difficulty="0.57",
    ),
    _cq(
        89,
        stem=(
            "An adult treated for DKA has glucose 168 mg/dL. Which accompanying result best establishes that the "
            "ketoacidosis itself has resolved and transition planning can begin?"
        ),
        options=(
            "Beta-hydroxybutyrate 2.1 mmol/L with venous pH 7.24",
            "Beta-hydroxybutyrate 0.4 mmol/L with venous pH 7.32 and bicarbonate 19 mmol/L",
            "Negative urine glucose with beta-hydroxybutyrate 3.0 mmol/L",
            "Normal serum sodium with venous pH 7.21",
        ),
        correct=1,
        explanation=(
            "Resolution requires clearance of ketonaemia together with correction of acidosis, assessed using plasma "
            "beta-hydroxybutyrate and venous pH or bicarbonate. Normal glucose, sodium, or urine glucose alone can occur "
            "while clinically important ketoacidosis persists."
        ),
        rationales=(
            "Substantial ketonaemia and acidemia remain, so this pattern does not show resolution.",
            "Low beta-hydroxybutyrate plus normalized pH and bicarbonate satisfies biochemical resolution criteria.",
            "Urine glucose can clear while active ketonaemia continues and is not a resolution endpoint.",
            "A normal sodium concentration does not compensate for persistent metabolic acidemia.",
        ),
        difficulty="0.58",
    ),
    _cq(
        90,
        stem=(
            "A dialysis patient who missed treatment has potassium 7.5 mmol/L, marked QRS widening, and progressive "
            "loss of P waves. While dialysis and intracellular-shift treatment are prepared, which drug should be "
            "given immediately for cardiac protection?"
        ),
        options=(
            "Oral potassium binder as sole emergency therapy",
            "Intravenous furosemide despite anuria",
            "Intravenous calcium with continuous ECG monitoring",
            "Isotonic saline followed by a routine clinic review",
        ),
        correct=2,
        explanation=(
            "Severe hyperkalaemia with toxic ECG changes threatens imminent ventricular arrhythmia. Intravenous calcium "
            "stabilizes the cardiac membrane rapidly; it does not lower potassium, so shifting and definitive removal "
            "must proceed concurrently."
        ),
        rationales=(
            "An oral binder acts too slowly and cannot provide immediate membrane stabilization.",
            "A loop diuretic cannot remove meaningful potassium in an anuric patient and does not protect the heart.",
            "Intravenous calcium is the immediate cardiac-protective treatment for hyperkalaemic ECG toxicity.",
            "Saline alone neither stabilizes the myocardium nor treats this life-threatening potassium elevation.",
        ),
        difficulty="0.50",
    ),
    _cq(
        91,
        stem=(
            "A patient with tumour lysis syndrome has confirmed potassium 6.6 mmol/L and a normal ECG. Glucose is "
            "96 mg/dL. Definitive potassium elimination is being organized. Which intervention will most promptly "
            "move potassium from extracellular fluid into cells?"
        ),
        options=(
            "Intravenous calcium without another therapy",
            "A low-potassium diet for the next week",
            "Oral resin with repeat blood testing tomorrow",
            "Intravenous insulin with glucose and frequent glucose monitoring",
        ),
        correct=3,
        explanation=(
            "Insulin activates cellular potassium uptake and produces a rapid temporary fall in serum potassium. "
            "Glucose is co-administered in a euglycaemic patient, and protocolized glucose monitoring is essential "
            "because delayed hypoglycaemia is a material treatment risk."
        ),
        rationales=(
            "Calcium protects the myocardium when indicated but does not shift or remove potassium.",
            "Dietary restriction is preventive and far too slow for acute severe hyperkalaemia.",
            "A resin has delayed and variable action and is not the fastest intracellular-shift treatment.",
            "Insulin with glucose rapidly shifts potassium intracellularly while monitoring mitigates hypoglycaemia.",
        ),
        difficulty="0.49",
    ),
    _cq(
        92,
        stem=(
            "An anuric patient with end-stage kidney disease has potassium 7.1 mmol/L and pulmonary oedema. Calcium "
            "and insulin-glucose temporarily improve the ECG, but potassium rises again to 6.9 mmol/L within an hour. "
            "What definitive management is required?"
        ),
        options=(
            "Urgent haemodialysis while monitored temporizing treatment continues",
            "Repeated calcium alone until renal function returns",
            "A large crystalloid bolus to increase urinary potassium excretion",
            "Dietary restriction with outpatient measurement in 48 hours",
        ),
        correct=0,
        explanation=(
            "Temporizing therapies redistribute potassium or stabilize the myocardium but do not remove the body "
            "potassium load. In an anuric, volume-overloaded patient with rapid rebound, urgent haemodialysis provides "
            "the necessary definitive removal."
        ),
        rationales=(
            "Dialysis removes potassium and fluid, addressing both refractory hyperkalaemia and pulmonary oedema.",
            "Calcium does not lower potassium and repeated dosing alone cannot provide definitive control.",
            "An anuric patient cannot excrete the fluid or potassium, and a bolus would worsen pulmonary oedema.",
            "This unstable biochemical emergency cannot safely be managed with diet and delayed reassessment.",
        ),
        difficulty="0.58",
    ),
    _cq(
        93,
        stem=(
            "A man has three weeks of cough, haemoptysis, weight loss, and an apical infiltrate. He can provide sputum, "
            "and pulmonary tuberculosis is suspected. Which initial specimen-based test best provides rapid detection "
            "of tuberculosis and information about rifampicin resistance?"
        ),
        options=(
            "Tuberculin skin testing without a respiratory specimen",
            "A WHO-recommended automated nucleic-acid amplification test on sputum",
            "Mycobacterial culture alone with no rapid molecular assay",
            "A therapeutic fluoroquinolone trial before collecting specimens",
        ),
        correct=1,
        explanation=(
            "Current WHO pathways prioritize a recommended rapid automated molecular assay on the available respiratory "
            "sample as the initial bacteriological test. It detects M tuberculosis and relevant resistance signals "
            "far earlier than culture, while culture and broader susceptibility testing may still follow."
        ),
        rationales=(
            "A skin test indicates immune sensitization and cannot establish active pulmonary disease or resistance.",
            "Rapid molecular testing of sputum directly addresses active TB and rifampicin-resistance detection.",
            "Culture remains useful but should not replace the recommended rapid initial molecular test.",
            "Empirical fluoroquinolone can delay diagnosis and compromise appropriate microbiological assessment.",
        ),
        difficulty="0.46",
    ),
    _cq(
        94,
        stem=(
            "A patient with HIV has headache, confusion, sixth-nerve palsy, basal meningeal enhancement, and CSF with "
            "lymphocytes, high protein, and low glucose. Which rapid microbiological test should be prioritized on the "
            "available CSF?"
        ),
        options=(
            "A serum tuberculin antibody assay",
            "Routine bacterial Gram stain as the only TB investigation",
            "Xpert MTB/RIF Ultra on a sufficiently large CSF specimen",
            "Sputum microscopy alone despite absence of a respiratory specimen",
        ),
        correct=2,
        explanation=(
            "The syndrome is highly suspicious for tuberculous meningitis. Current WHO evidence specifically supports "
            "Xpert MTB/RIF Ultra as the initial low-complexity automated NAAT on CSF; collecting at least 6 mL and "
            "concentrating it where possible improves sensitivity. Culture and concurrent HIV-relevant tests should be "
            "added where available, and a negative molecular result must not delay treatment when clinical suspicion is high."
        ),
        rationales=(
            "Serologic antibody testing does not reliably diagnose active tuberculous meningitis.",
            "A Gram stain evaluates common bacteria but is not an adequate sole test for M tuberculosis.",
            "Xpert Ultra is the WHO-evaluated rapid CSF assay and can detect M tuberculosis and rifampicin resistance.",
            "A respiratory smear alone cannot substitute for testing the CSF in suspected meningeal disease.",
        ),
        difficulty="0.55",
    ),
    _cq(
        95,
        stem=(
            "A patient with smear-positive pulmonary tuberculosis was about to begin a drug-susceptible regimen when "
            "the rapid molecular sputum result returned: M tuberculosis detected and rifampicin resistance detected. "
            "Which response is most appropriate?"
        ),
        options=(
            "Classify the finding as latent infection because sputum cannot show resistance",
            "Begin a standard drug-susceptible regimen and disregard the resistance signal",
            "Use a tuberculin skin test to decide whether the molecular result is actionable",
            "Enter the drug-resistant-TB pathway promptly and obtain expanded susceptibility testing",
        ),
        correct=3,
        explanation=(
            "A validated rapid molecular rifampicin-resistance result is clinically actionable. The patient should move "
            "promptly into the resistant-TB diagnostic and treatment pathway, with expanded susceptibility testing and "
            "regimen selection under the applicable programme rather than waiting for treatment failure."
        ),
        rationales=(
            "M tuberculosis detected in sputum from a symptomatic patient supports active pulmonary disease, not latency.",
            "Ignoring rifampicin resistance risks an ineffective regimen and amplification of further resistance.",
            "A skin test neither confirms active disease nor adjudicates a molecular resistance result.",
            "Prompt resistant-TB management plus broader susceptibility testing is the appropriate next direction.",
        ),
        difficulty="0.57",
    ),
    _cq(
        96,
        stem=(
            "A 59-year-old woman wakes with dense left hemiplegia; she was normal seven hours earlier at bedtime. "
            "Noncontrast CT excludes haemorrhage and does not show a large completed infarct. What should a stroke "
            "centre do next to determine reperfusion eligibility?"
        ),
        options=(
            "Obtain urgent vessel and advanced tissue imaging for imaging-selected thrombolysis or thrombectomy",
            "Exclude all treatment solely because the exact onset clock time is unknown",
            "Give therapeutic heparin before defining the vessel lesion",
            "Delay vascular imaging until repeat CT on the following day",
        ),
        correct=0,
        explanation=(
            "Unknown-onset or wake-up stroke is not automatically excluded from reperfusion. Prompt vascular imaging "
            "and validated advanced tissue-imaging selection can identify patients with salvageable tissue who may "
            "benefit from thrombolysis and/or endovascular thrombectomy."
        ),
        rationales=(
            "Advanced imaging can select eligible unknown-onset patients and simultaneously identify a treatable occlusion.",
            "Clock-time uncertainty alone is no longer a universal exclusion when imaging-based pathways are available.",
            "Empiric full-dose heparin is not a substitute for urgent reperfusion evaluation.",
            "Waiting until tomorrow forfeits time-sensitive brain tissue and potential treatment benefit.",
        ),
        difficulty="0.62",
    ),
    _cq(
        97,
        stem=(
            "A functionally independent patient presents 80 minutes after onset of severe aphasia and right hemiplegia. "
            "CT shows no haemorrhage, angiography shows a proximal middle-cerebral-artery occlusion, and there is no "
            "intravenous-thrombolysis contraindication. What is the optimal reperfusion sequence?"
        ),
        options=(
            "Proceed to thrombectomy but withhold eligible intravenous thrombolysis in every case",
            "Give intravenous thrombolysis promptly and continue directly to thrombectomy without waiting for response",
            "Observe after thrombolysis for several hours before notifying the thrombectomy team",
            "Use aspirin alone because the two reperfusion approaches cannot be combined",
        ),
        correct=1,
        explanation=(
            "An eligible early-presenting patient with large-vessel occlusion should receive intravenous thrombolysis "
            "without delaying mechanical thrombectomy. Transfer and endovascular preparation proceed immediately; the "
            "team should not wait to see whether thrombolysis produces clinical improvement."
        ),
        rationales=(
            "Thrombectomy candidacy does not by itself remove benefit from otherwise eligible intravenous thrombolysis.",
            "Bridging thrombolysis and immediate thrombectomy preparation provide the indicated time-sensitive strategy.",
            "Waiting for a response wastes time and may reduce the probability of functional recovery.",
            "Aspirin alone is inadequate for an eligible disabling stroke with a proximal large-vessel occlusion.",
        ),
        difficulty="0.60",
    ),
    _cq(
        98,
        stem=(
            "A professional pianist presents 75 minutes after sudden isolated right-hand weakness. NIHSS is 2, but "
            "the deficit prevents independent finger movement and is disabling for usual work. CT excludes haemorrhage "
            "and there is no thrombolysis contraindication. Which management principle is correct?"
        ),
        options=(
            "Every NIHSS score below 5 is automatically non-disabling",
            "Delay reperfusion until the deficit increases to an NIHSS of at least 6",
            "Offer intravenous thrombolysis because the low-scoring deficit is functionally disabling",
            "Use therapeutic anticoagulation as a safer substitute for thrombolysis",
        ),
        correct=2,
        explanation=(
            "A low NIHSS score can conceal a functionally devastating focal deficit. Reperfusion decisions should "
            "consider whether the deficit is disabling for the individual; an otherwise eligible patient presenting "
            "early with disabling hand weakness may appropriately receive intravenous thrombolysis."
        ),
        rationales=(
            "The NIHSS total does not determine disability without considering the affected function.",
            "Waiting for neurologic worsening sacrifices time and is not a valid treatment threshold.",
            "Individual functional disability, not a rigid low-score exclusion, supports thrombolysis when otherwise eligible.",
            "Therapeutic anticoagulation is not an equivalent acute reperfusion treatment for this presentation.",
        ),
        difficulty="0.65",
    ),
    _cq(
        99,
        stem=(
            "A hospitalized patient with cirrhosis and ascites develops fever and acute kidney injury. Paracentesis "
            "shows 310 polymorphonuclear cells/mm3, and no perforated or surgically treatable abdominal source is found. "
            "Culture results are pending. What should be done?"
        ),
        options=(
            "Wait for a positive culture because the PMN count is below 500/mm3",
            "Increase diuretics and repeat paracentesis after discharge",
            "Exclude infection because the ascitic fluid is not visibly purulent",
            "Treat spontaneous bacterial peritonitis promptly with appropriate empiric antibiotics",
        ),
        correct=3,
        explanation=(
            "An ascitic PMN count of at least 250/mm3 establishes the treatment threshold for spontaneous bacterial "
            "peritonitis in the absence of a secondary surgical source. Empiric antibiotics should begin immediately; "
            "treatment is not contingent on culture positivity or gross fluid appearance."
        ),
        rationales=(
            "The diagnostic treatment threshold is 250 PMN/mm3, and culture-negative neutrocytic ascites still requires care.",
            "Diuretic escalation does not treat infection and may worsen renal hypoperfusion.",
            "SBP fluid is often not purulent, so visual appearance cannot exclude the diagnosis.",
            "The PMN threshold is exceeded, making prompt empiric SBP therapy the correct action.",
        ),
        difficulty="0.52",
    ),
    _cq(
        100,
        stem=(
            "A patient with cirrhosis recovers from culture-negative spontaneous bacterial peritonitis diagnosed by an "
            "ascitic PMN count of 540/mm3. Which discharge intervention most directly reduces the high risk of another "
            "SBP episode?"
        ),
        options=(
            "Begin guideline-appropriate long-term secondary antibiotic prophylaxis",
            "Prescribe chronic high-dose glucocorticoids",
            "Schedule monthly large-volume paracentesis solely to prevent infection",
            "Provide no prophylaxis because culture was negative",
        ),
        correct=0,
        explanation=(
            "A prior SBP episode confers a high recurrence risk regardless of whether the original culture was positive. "
            "Long-term secondary antibiotic prophylaxis should be selected according to current guidance and local "
            "resistance patterns alongside broader decompensated-cirrhosis and transplant assessment."
        ),
        rationales=(
            "Secondary antibiotic prophylaxis is indicated after recovery from SBP to reduce recurrence.",
            "Glucocorticoids increase infection risk and are not SBP recurrence prophylaxis.",
            "Paracentesis manages selected ascites problems but does not substitute for antimicrobial prophylaxis.",
            "Culture-negative SBP still carries recurrence risk when the diagnostic PMN threshold was met.",
        ),
        difficulty="0.52",
    ),
    _cq(
        101,
        stem=(
            "A patient in thyroid storm has received beta-blockade and a thionamide loading dose. The team plans to "
            "give inorganic iodide. Why should iodide follow rather than precede the thionamide?"
        ),
        options=(
            "Iodide permanently replaces the need for antithyroid medication",
            "Prior thionamide blocks organification so the iodine load is not used for new hormone synthesis",
            "Thionamide prevents every adverse effect of beta-blockade",
            "Iodide must first be converted to radioactive iodine by the pituitary",
        ),
        correct=1,
        explanation=(
            "A thionamide is administered first to inhibit thyroid peroxidase-mediated organification and new hormone "
            "synthesis. Iodide is then given at least one hour later to acutely inhibit hormone release without "
            "providing substrate before synthesis has been blocked."
        ),
        rationales=(
            "Iodide has a transient role and does not permanently replace thionamide therapy.",
            "Blocking organification before the iodine load is the key reason for the treatment sequence.",
            "The sequence is directed at thyroid hormone synthesis, not prevention of all beta-blocker toxicity.",
            "Therapeutic inorganic iodide does not require pituitary conversion to a radioactive form.",
        ),
        difficulty="0.58",
    ),
    _cq(
        102,
        stem=(
            "A patient with severe thyrotoxicosis has fever, agitation, atrial fibrillation, diarrhoea, and heart failure "
            "after pneumonia. Which treatment bundle best covers hormone effects, synthesis, release, conversion, "
            "systemic support, and the precipitant?"
        ),
        options=(
            "Antipyretic treatment alone while awaiting spontaneous recovery",
            "Radioiodine as the only immediate treatment",
            "Careful beta-blockade, thionamide, delayed iodide, glucocorticoid, intensive support, and pneumonia treatment",
            "Levothyroxine plus empiric anticoagulation without antithyroid therapy",
        ),
        correct=2,
        explanation=(
            "Thyroid storm requires simultaneous multimodal treatment: control adrenergic effects, block hormone "
            "synthesis, then inhibit release with iodide, reduce peripheral conversion with glucocorticoid, support "
            "failing organs, and treat the trigger. No single agent addresses this physiology."
        ),
        rationales=(
            "Supportive antipyresis alone leaves ongoing hormone synthesis, release, and adrenergic toxicity untreated.",
            "Radioiodine has delayed action and is not adequate emergency monotherapy for thyroid storm.",
            "The complete bundle addresses each major pathophysiologic target and the precipitating infection.",
            "Levothyroxine worsens thyrotoxicosis and omits the essential antithyroid interventions.",
        ),
        difficulty="0.54",
    ),
    _cq(
        103,
        stem=(
            "A 20-month-old with watery diarrhoea is lethargic and has sunken eyes. When offered oral rehydration "
            "solution, the child drinks eagerly, but an abdominal skin pinch returns very slowly. Which IMCI "
            "classification and next pathway are correct?"
        ),
        options=(
            "No dehydration; advise usual feeding only",
            "Some dehydration; complete routine Plan B without urgent reassessment",
            "Persistent diarrhoea; stop all oral intake",
            "Severe dehydration; initiate urgent Plan C management",
        ),
        correct=3,
        explanation=(
            "Lethargy and a skin pinch returning very slowly are two severe IMCI dehydration signs. Two severe signs "
            "are sufficient for severe-dehydration classification even though the child still drinks eagerly, which is "
            "otherwise a sign used in the some-dehydration category. Urgent Plan C rehydration and close reassessment are required."
        ),
        rationales=(
            "Two severe dehydration signs make home management alone unsafe.",
            "Eager drinking does not reduce the classification when two separate severe signs are present.",
            "Withholding fluid worsens dehydration, and duration rather than these signs defines persistent diarrhoea.",
            "The severe signs meet IMCI criteria for immediate Plan C care.",
        ),
        difficulty="0.44",
    ),
    _cq(
        104,
        stem=(
            "A 7-month-old infant meets IMCI criteria for severe dehydration from diarrhoea. Intravenous access is "
            "available, and there is no severe malnutrition or other reason to modify standard Plan C. Which "
            "intravenous schedule is appropriate?"
        ),
        options=(
            "Give Ringer lactate 100 mL/kg: 30 mL/kg over 1 hour, then 70 mL/kg over 5 hours, with frequent reassessment",
            "Give 100 mL/kg of hypotonic maintenance fluid evenly over 24 hours",
            "Give 30 mL/kg over 30 minutes, then 70 mL/kg over 2.5 hours without age adjustment",
            "Wait for stool culture and serum electrolytes before replacing fluid",
        ),
        correct=0,
        explanation=(
            "For an infant younger than 12 months, standard Plan C gives 100 mL/kg of isotonic fluid: 30 mL/kg during "
            "the first hour and 70 mL/kg over the following five hours. Ringer lactate is preferred and normal saline "
            "is an alternative. The infant is reassessed frequently and oral rehydration is added as soon as drinking is possible."
        ),
        rationales=(
            "This is the age-specific infant Plan C sequence and provides the required 100 mL/kg isotonic replacement.",
            "Slow hypotonic maintenance fluid does not provide standard emergency replacement for severe dehydration.",
            "The 30-minute and 2.5-hour sequence is used for an older child, not an infant younger than 12 months.",
            "Laboratory and microbiology results must not delay life-saving rehydration.",
        ),
        difficulty="0.50",
    ),
    _cq(
        105,
        stem=(
            "After the initial warming, drying, positioning, and stimulation steps, a term newborn remains apnoeic. "
            "The heart rate is 126/min. Which intervention should be initiated immediately?"
        ),
        options=(
            "Start chest compressions because apnoea alone indicates circulatory failure",
            "Positive-pressure ventilation with assessment of chest movement and heart-rate response",
            "Continue tactile stimulation alone because the heart rate exceeds 100/min",
            "Give free-flow oxygen without providing ventilation",
        ),
        correct=1,
        explanation=(
            "Apnoea or gasping after the initial newborn steps is independently an indication for positive-pressure "
            "ventilation, even when the starting heart rate exceeds 100/min. Effective lung inflation is the central "
            "intervention, and chest movement and subsequent heart-rate response are assessed promptly."
        ),
        rationales=(
            "Chest compressions are reserved for a heart rate below 60/min after effective ventilation, not isolated apnoea with a normal rate.",
            "Positive-pressure ventilation is indicated for persistent apnoea regardless of this initially normal heart rate.",
            "Persistent apnoea after completed initial steps requires ventilation rather than further stimulation alone.",
            "Free-flow oxygen does not create the breaths needed by an apnoeic newborn.",
        ),
        difficulty="0.42",
    ),
    _cq(
        106,
        stem=(
            "A newborn required positive-pressure ventilation for apnoea. Mask corrective steps followed by tracheal "
            "intubation now produce bilateral breath sounds and visible chest movement, but the ECG heart rate remains "
            "54/min after 30 seconds of effective lung inflation. What should the team add next?"
        ),
        options=(
            "Stop ventilation and observe because the chest is moving",
            "Give intramuscular epinephrine before starting compressions",
            "Begin coordinated 3:1 chest compressions with ventilation and use 100% oxygen during compressions",
            "Give an empiric fluid bolus before compressions in every newborn",
        ),
        correct=2,
        explanation=(
            "A heart rate below 60/min after at least 30 seconds of effective ventilation is the threshold for neonatal "
            "chest compressions. Compressions are coordinated with ventilation at 3:1, using 100% oxygen during this "
            "phase, while ventilation effectiveness and heart rate are reassessed."
        ),
        rationales=(
            "Persistent heart rate below 60 despite effective ventilation requires escalation rather than observation.",
            "Epinephrine follows effective ventilation and coordinated compressions when severe bradycardia persists.",
            "The stated heart-rate response meets the threshold for 3:1 coordinated neonatal compressions.",
            "Volume is considered when blood loss or hypovolaemia is suspected, not automatically before compressions.",
        ),
        difficulty="0.49",
    ),
    _cq(
        107,
        stem=(
            "At a rural clinic, an 18-month-old being assessed for pneumonia becomes restless and centrally cyanosed. "
            "A reliable pulse-oximeter reading is 82% on room air, and transport to hospital is being arranged. "
            "What must occur immediately before and during transfer?"
        ),
        options=(
            "Discharge with cough suppressant and routine review",
            "Delay oxygen until a chest radiograph confirms pneumonia",
            "Give oral fluid alone because hypoxaemia is expected with fever",
            "Administer oxygen immediately and arrange urgent hospital-level severe-pneumonia care",
        ),
        correct=3,
        explanation=(
            "An oxygen saturation of 82% with cyanosis is severe hypoxaemia in a child with suspected pneumonia. Oxygen must be given "
            "promptly while urgent hospital treatment, antimicrobial therapy, monitoring, and supportive care are "
            "organized; diagnostic imaging must not delay correction of hypoxaemia."
        ),
        rationales=(
            "Severe hypoxaemia and respiratory distress make outpatient symptomatic treatment unsafe.",
            "Oxygen treats an immediate physiologic threat and should not wait for radiography.",
            "Oral fluid does not correct the dangerously low oxygen saturation.",
            "Immediate oxygen and urgent referral directly address severe pneumonia with hypoxaemia.",
        ),
        difficulty="0.40",
    ),
    _cq(
        108,
        stem=(
            "A 2-year-old with cough and fast breathing has had a convulsion and is now unable to drink. There is no "
            "stridor at rest, but a referral facility is available. How should this illness be managed under IMCI?"
        ),
        options=(
            "Classify severe pneumonia or very severe disease, give indicated pre-referral care, and refer urgently",
            "Classify simple cough and provide home advice only",
            "Treat as non-severe pneumonia and schedule review in two weeks",
            "Discharge after a bronchodilator because absence of stridor excludes severe disease",
        ),
        correct=0,
        explanation=(
            "Convulsion and inability to drink are general danger signs. In a child with cough or difficult breathing, "
            "a danger sign triggers severe-pneumonia or very-severe-disease classification, indicated pre-referral "
            "treatment, and urgent hospital referral even if stridor is absent."
        ),
        rationales=(
            "The general danger signs require urgent pre-referral treatment and hospital-level evaluation.",
            "Home advice alone ignores neurologic and feeding danger signs.",
            "Routine outpatient management is inappropriate when any general danger sign is present.",
            "Absence of stridor does not negate convulsion or inability to drink as severe classifications.",
        ),
        difficulty="0.44",
    ),
    _cq(
        109,
        stem=(
            "A patient with major depression states that she will overdose after leaving clinic, has tablets in her bag, "
            "has written a farewell message, and refuses to involve any support person. What is the safest next action?"
        ),
        options=(
            "Arrange a routine therapy appointment next month and let her leave alone",
            "Maintain supervised safety and obtain urgent specialist mental-health assessment",
            "Rely on a written promise not to self-harm as the sole intervention",
            "Avoid discussing suicide because direct questions increase suicidal behaviour",
        ),
        correct=1,
        explanation=(
            "Specific intent, an immediate plan, access to means, preparatory behaviour, and absence of a safe support "
            "arrangement indicate imminent risk. The patient should not leave unsupervised; immediate safety measures "
            "and urgent specialist assessment in an appropriate supervised setting are required."
        ),
        rationales=(
            "Routine delayed follow-up does not contain the immediate, well-prepared suicide risk.",
            "Supervision and urgent specialist assessment are proportionate to the imminent intent, means, and timing.",
            "A no-harm promise is not a substitute for risk management, supervision, or clinical assessment.",
            "Sensitive direct enquiry is appropriate and does not create suicidal intent.",
        ),
        difficulty="0.45",
    ),
    _cq(
        110,
        stem=(
            "A 20-year-old with depression and passive thoughts of death has no plan or intent after comprehensive "
            "assessment. An antidepressant is started with a written safety plan and involved family support. When "
            "should suicide risk be specifically reviewed first?"
        ),
        options=(
            "At six months, regardless of any change in symptoms",
            "Only after the full medication course has ended",
            "About one week after starting treatment, and thereafter as often as risk requires",
            "No further review is needed once an antidepressant has been prescribed",
        ),
        correct=2,
        explanation=(
            "Young adults or people considered at increased suicide risk need early review after starting an "
            "antidepressant. Review at about one week allows reassessment of suicidality, activation, adherence, adverse "
            "effects, and the safety plan, with subsequent frequency individualized to risk."
        ),
        rationales=(
            "Waiting six months misses the period when symptoms, activation, or risk may change early in treatment.",
            "Risk monitoring is required during treatment and cannot be deferred until medication ends.",
            "A one-week review with risk-responsive follow-up matches recommended early monitoring.",
            "Antidepressants do not immediately eliminate suicide risk and do not replace active follow-up.",
        ),
        difficulty="0.47",
    ),
    _cq(
        111,
        stem=(
            "A patient with schizophrenia has persistent hallucinations and delusions after two sequential eight-week "
            "antipsychotic trials at therapeutic tolerated doses. Adherence is verified, one trial used a non-clozapine "
            "second-generation agent, and substance use has been excluded. What is the next pharmacologic step?"
        ),
        options=(
            "Continue the ineffective second medicine indefinitely without reassessment",
            "Combine three non-clozapine antipsychotics before considering another strategy",
            "Stop all treatment because two failures exclude schizophrenia",
            "Offer clozapine with baseline evaluation and the required monitoring programme",
        ),
        correct=3,
        explanation=(
            "Verified non-response to two adequate sequential antipsychotic trials meets the treatment-resistance "
            "criterion for offering clozapine. Baseline physical assessment, blood monitoring, counselling, interaction "
            "review, and ongoing surveillance are integral to safe initiation."
        ),
        rationales=(
            "Repeating a failed strategy without reassessing benefit exposes the patient to ongoing untreated illness.",
            "Routine multi-antipsychotic combinations are not a required step before evidence-based clozapine treatment.",
            "Treatment non-response does not invalidate the diagnosis or justify abandoning pharmacotherapy.",
            "Two genuine failed trials support clozapine, provided its safety-monitoring requirements are met.",
        ),
        difficulty="0.51",
    ),
    _cq(
        112,
        stem=(
            "A patient still has persecutory voices after five weeks of one antipsychotic, but pill counts show frequent "
            "missed doses and the drug was never titrated above a low starting dose. What should occur before considering "
            "clozapine for treatment resistance?"
        ),
        options=(
            "Address adherence and complete adequate therapeutic trials of two different antipsychotics",
            "Start clozapine immediately because any residual voice after one drug is sufficient",
            "Add multiple antipsychotics without correcting dose or adherence",
            "Declare all antipsychotic treatment futile and provide no further drug care",
        ),
        correct=0,
        explanation=(
            "The first exposure was not an adequate therapeutic trial because both adherence and dose were insufficient. "
            "These correctable causes must be addressed, followed by adequate sequential trials, including a second "
            "different antipsychotic if the first genuinely fails, before treatment resistance is diagnosed."
        ),
        rationales=(
            "Optimizing adherence, dose, duration, and a second trial distinguishes pseudo-resistance from true resistance.",
            "One inadequately delivered treatment does not satisfy the criterion for clozapine.",
            "Polypharmacy does not correct the missing evidence that either sequential monotherapy trial was adequate.",
            "Persistent symptoms after an inadequate trial do not justify abandoning evidence-based treatment.",
        ),
        difficulty="0.50",
    ),
    _cq(
        113,
        stem=(
            "A patient has a slowly enlarging erythematous patch on the upper arm. Compared with adjacent skin, pinprick, "
            "temperature, and light-touch sensation are definitely reduced within the lesion. Which interpretation is "
            "most appropriate?"
        ),
        options=(
            "The lesion must be vitiligo because pigment change always causes anaesthesia",
            "Definite sensory loss in a compatible patch is a cardinal sign of leprosy",
            "Leprosy requires fever and neutrophilia before a skin lesion is meaningful",
            "Only symmetrical lesions can meet a cardinal diagnostic sign",
        ),
        correct=1,
        explanation=(
            "Definite loss of sensation in a pale or reddish compatible skin patch is one of the cardinal signs of "
            "leprosy. Sensation should be compared carefully with nearby normal skin; fever, symmetry, and systemic "
            "inflammation are not required for this sign."
        ),
        rationales=(
            "Vitiligo changes pigmentation but should not produce definite multimodal sensory loss in the patch.",
            "Objective sensory impairment within a compatible patch is a cardinal leprosy sign.",
            "Leprosy is a chronic infection and does not require acute inflammatory blood findings.",
            "Leprosy lesions may be asymmetric or solitary, so bilateral symmetry is not mandatory.",
        ),
        difficulty="0.44",
    ),
    _cq(
        114,
        stem=(
            "A patient has a palpably thickened common peroneal nerve with sensory loss over the dorsum of the foot and "
            "weak ankle dorsiflexion. No clear skin patch is visible. Which statement is correct?"
        ),
        options=(
            "A skin patch is mandatory, so this pattern cannot support leprosy",
            "Nerve enlargement proves leprosy even if sensation and power are completely normal",
            "A thickened peripheral nerve with corresponding sensory or motor deficit is a cardinal sign of leprosy",
            "A routine bacterial blood culture is the required confirmatory test",
        ),
        correct=2,
        explanation=(
            "Peripheral-nerve enlargement accompanied by sensory or motor loss in that nerve's distribution is a "
            "cardinal sign of leprosy, even when an obvious skin patch is absent. Thickening without functional deficit "
            "is less specific and requires careful evaluation."
        ),
        rationales=(
            "A compatible nerve-based cardinal sign can establish the diagnosis without a visible skin patch.",
            "Nerve palpability alone is not equivalent to the required corresponding functional impairment.",
            "The anatomically matched nerve thickening and deficit satisfy a recognized cardinal sign.",
            "Leprosy is not established through routine bacterial blood culture.",
        ),
        difficulty="0.48",
    ),
    _cq(
        115,
        stem=(
            "A child has nocturnal itch, wrist burrows, and microscopy-confirmed scabies. Parents and two siblings share "
            "the household but currently have no itch. What contact measure best reduces reinfestation?"
        ),
        options=(
            "Treat contacts only if they develop a bacterial fever",
            "Wait several weeks because asymptomatic contacts cannot carry scabies",
            "Give contacts prophylactic antibiotics instead of scabicidal treatment",
            "Treat all household contacts at the same time as the child, even if asymptomatic",
        ),
        correct=3,
        explanation=(
            "Scabies can be transmitted before symptoms become evident, and untreated close contacts can reinfest the "
            "index patient. Household and other close contacts should receive simultaneous appropriate scabicidal "
            "treatment, together with correctly timed environmental measures."
        ),
        rationales=(
            "Fever is not the criterion for treating close scabies contacts.",
            "The incubation period allows asymptomatic infestation and ongoing household transmission.",
            "Antibiotics do not eradicate the scabies mite and do not prevent reinfestation.",
            "Simultaneous contact treatment closes the untreated reservoir that commonly causes reinfestation.",
        ),
        difficulty="0.41",
    ),
    _cq(
        116,
        stem=(
            "Seven days after correctly completed scabies therapy, a patient has residual generalized itch but no new "
            "burrows or papules. Every household contact was treated simultaneously. What is the best next interpretation?"
        ),
        options=(
            "Short-term post-treatment itch can persist; look for new lesions or reinfestation before declaring failure",
            "Any itch after 24 hours proves drug resistance and requires antibiotics",
            "The absence of immediate itch relief excludes the original diagnosis",
            "All household members require hospital isolation until every symptom disappears",
        ),
        correct=0,
        explanation=(
            "Pruritus reflects a hypersensitivity response and may persist or transiently worsen after mites have been "
            "successfully eradicated. In the absence of new typical lesions or an untreated exposure, supportive care "
            "and reassessment are more appropriate than automatically labeling treatment failure."
        ),
        rationales=(
            "Residual itch alone at one week is expected and should be interpreted alongside new-lesion and exposure findings.",
            "Antibiotics do not treat post-scabetic hypersensitivity or scabies resistance.",
            "Symptom persistence for a short period does not retrospectively rule out scabies.",
            "Routine hospital isolation is unnecessary after coordinated appropriate household treatment.",
        ),
        difficulty="0.46",
    ),
)

if len(QUESTIONS) != len(ORIGINAL_QUESTIONS) or len(QUESTIONS) != 58:
    raise ValueError("Medicine/allied companion block must contain exactly 58 paired items")
if any(
    question.companion_for != original.slug
    for question, original in zip(QUESTIONS, ORIGINAL_QUESTIONS, strict=True)
):
    raise ValueError("Medicine/allied companions must retain one-to-one original bindings")


__all__ = ("QUESTIONS",)

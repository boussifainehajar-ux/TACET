/*  TACET knowledge base: WHAT is known about drugs and kidneys.
    Facts and rules only. How they are reasoned with lives in engine.pl.

    Every rule carries the sentence of the official FDA label it comes from.
    tests/test_kb.py fails if a quote is not found word for word in data/corpus. */
:- module(kb, [drug/1, drug_class/2, isa/2, rule/7, support/5, severity/2, fact_info/3]).

% ---------- 1. Drugs and their taxonomy ----------
drug_class(metformin, biguanide).
drug_class(sitagliptin, dpp4_inhibitor).
drug_class(empagliflozin, sglt2_inhibitor).
drug_class(ibuprofen, nsaid).
drug_class(naproxen, nsaid).
drug_class(meloxicam, nsaid).
drug_class(celecoxib, nsaid).
drug_class(lisinopril, ace_inhibitor).
drug_class(enalapril, ace_inhibitor).
drug_class(losartan, arb).
drug_class(valsartan, arb).
drug_class(hydrochlorothiazide, thiazide).
drug_class(chlorthalidone, thiazide).
drug_class(furosemide, loop_diuretic).
drug_class(spironolactone, potassium_sparing_diuretic).
drug_class(potassium_chloride, potassium_supplement).
drug_class(gabapentin, gabapentinoid).
drug_class(pregabalin, gabapentinoid).
drug_class(rivaroxaban, anticoagulant).
drug_class(apixaban, anticoagulant).
drug_class(allopurinol, xanthine_oxidase_inhibitor).
drug_class(colchicine, gout_agent).
drug_class(digoxin, cardiac_glycoside).
drug_class(lithium, mood_stabiliser).
drug_class(nitrofurantoin, antibiotic).
drug_class(trimethoprim_sulfa, antibiotic).
drug_class(alendronate, bisphosphonate).
drug_class(atenolol, beta_blocker).
drug_class(famotidine, h2_blocker).
drug_class(tramadol, opioid).
drug_class(methotrexate, antimetabolite).
drug_class(amlodipine, calcium_channel_blocker).

subclass(ace_inhibitor, ras_blocker).
subclass(arb, ras_blocker).
subclass(thiazide, diuretic).
subclass(loop_diuretic, diuretic).
subclass(potassium_sparing_diuretic, diuretic).

drug(D) :- drug_class(D, _).

%  isa(+Drug, ?Category): a drug belongs to itself, its class and every superclass.
isa(D, D) :- drug(D).
isa(D, C) :- drug_class(D, C0), up(C0, C).
up(C, C).
up(C0, C) :- subclass(C0, C1), up(C1, C).

severity(contraindicated, 4).
severity(avoid, 3).
severity(adjust, 2).
severity(monitor, 1).

%  fact_info(Fact, Label, Question)
fact_info(creatinine, 'Serum creatinine', 'What is the serum creatinine, in mg/dL?').
fact_info(egfr, 'eGFR', 'What is the reported eGFR, in mL/min/1.73 m2?').
fact_info(crcl, 'Creatinine clearance', 'What is the creatinine clearance, in mL/min?').
fact_info(age, 'Age', 'How old is the patient, in years?').
fact_info(sex, 'Sex', 'What sex should the kidney equations use (female or male)?').
fact_info(weight, 'Weight', 'What is the body weight, in kg?').
fact_info(potassium, 'Serum potassium', 'What is the serum potassium, in mmol/L?').
fact_info(pregnant, 'Pregnancy', 'Is the patient pregnant (yes or no)?').
fact_info(dialysis, 'Dialysis', 'Is the patient on dialysis (yes or no)?').
fact_info(diabetes, 'Diabetes', 'Does the patient have diabetes (yes or no)?').
fact_info(heart_failure, 'Heart failure', 'Does the patient have heart failure (yes or no)?').
fact_info(otc_nsaid, 'Over-the-counter painkillers',
          'Does the patient take ibuprofen or naproxen bought without a prescription (yes or no)?').

% ---------- 2. Rules ----------
%  rule(Id, Trigger, Condition, Verdict, Message, Basis, source(Doc, Quote))
%    Trigger    drugs or classes that must all be taken, each by a different drug
%    Condition  always | lt(F,N) | ge(F,N) | yes(F) | is(F,V) | and(L) | or(L) | renal(F,N)
%               renal(F,N) reads "F is below N, or the patient is on dialysis"
%    Basis      explicit     the label states this threshold
%               interpreted  the label uses words ("advanced renal disease"); the number is ours

% -- Metformin
rule(metformin_severe, [metformin], renal(egfr, 30), contraindicated,
     'Metformin is contraindicated at this kidney function.', explicit,
     source('fda-metformin', 'are contraindicated in patients with an estimated glomerular filtration rate (eGFR) below 30 mL/minute/1.73 m 2')).
rule(metformin_moderate, [metformin], and([ge(egfr, 30), lt(egfr, 45)]), adjust,
     'Reassess the benefit and risk of continuing metformin; do not start it.', explicit,
     source('fda-metformin', 'whose eGFR later falls below 45 mL/min/1.73 m 2 , assess the benefit risk of continuing therapy')).

% -- Other glucose-lowering drugs
rule(sitagliptin_dose, [sitagliptin], renal(egfr, 45), adjust,
     'Sitagliptin needs a lower dose.', explicit,
     source('fda-sitagliptin', 'Dosage adjustment is recommended for patients with eGFR less than 45 mL/min/1.73 m 2')).
rule(empagliflozin_glycaemic, [empagliflozin], renal(egfr, 30), avoid,
     'Empagliflozin is not recommended for glucose control at this kidney function.', explicit,
     source('fda-empagliflozin', 'Use for glycemic control is not recommended in patients with an eGFR less than 30 mL/min/1.73 m 2')).
rule(empagliflozin_volume, [empagliflozin], and([ge(egfr, 30), lt(egfr, 60)]), monitor,
     'Higher risk of volume depletion or low blood pressure.', explicit,
     source('fda-empagliflozin', 'Patients with impaired renal function (eGFR less than 60 mL/min/1.73 m 2 ), elderly patients, or patients on loop diuretics may be at increased risk for volume depletion or hypotension')).

% -- NSAIDs
rule(ibuprofen_advanced, [ibuprofen], renal(egfr, 30), avoid,
     'Ibuprofen is not recommended in advanced kidney disease.', interpreted,
     source('fda-ibuprofen', 'treatment with ibuprofen tablets is not recommended in these patients with advanced renal disease')).
rule(naproxen_severe, [naproxen], renal(crcl, 30), avoid,
     'Naproxen is not recommended below a clearance of 30.', explicit,
     source('fda-naproxen', 'severe renal impairment (creatinine clearance < 30 mL/min)')).
rule(meloxicam_severe, [meloxicam], renal(egfr, 30), avoid,
     'Meloxicam is not recommended in severe renal impairment.', interpreted,
     source('fda-meloxicam', 'The use of Meloxicam tablets in subjects with severe renal impairment is not recommended')).
rule(celecoxib_advanced, [celecoxib], renal(egfr, 30), avoid,
     'Avoid celecoxib in advanced kidney disease.', interpreted,
     source('fda-celecoxib', 'Avoid the use of celecoxib capsules in patients with advanced renal disease')).
rule(nsaid_pregnancy, [nsaid], yes(pregnant), avoid,
     'NSAIDs should be avoided from about 30 weeks of pregnancy. Check gestational age.', explicit,
     source('fda-naproxen', 'in pregnant women at about 30 weeks of gestation and later')).

% -- Drugs acting on the renin-angiotensin system
rule(ras_pregnancy, [ras_blocker], yes(pregnant), contraindicated,
     'Drugs acting on the renin-angiotensin system can harm the fetus: stop as soon as possible.', explicit,
     source('fda-losartan', 'When pregnancy is detected, discontinue losartan potassium tablets as soon as possible')).
rule(lisinopril_dose, [lisinopril], renal(crcl, 30), adjust,
     'Lisinopril should start at a reduced dose.', explicit,
     source('fda-lisinopril', 'reduce the initial dose of lisinopril to half of the usual recommended dose')).
rule(enalapril_dose, [enalapril], renal(crcl, 30), adjust,
     'Enalapril should start at a reduced dose.', explicit,
     source('fda-enalapril', 'For patients with creatinine clearance less than or equal to 30 mL/min')).
rule(dual_ras, [ace_inhibitor, arb], always, avoid,
     'Two drugs block the same system: more risk of kidney injury, low blood pressure and high potassium.', explicit,
     source('fda-losartan', 'Dual Inhibition of the Renin-Angiotensin System: Increased risk of renal impairment, hypotension, syncope, and hyperkalemia')).

% -- Interactions
rule(triple_whammy, [nsaid, ras_blocker, diuretic], always, avoid,
     'NSAID, renin-angiotensin blocker and diuretic together: the "triple whammy" for acute kidney injury.', interpreted,
     source('fda-celecoxib', 'volume-depleted (including those on diuretic therapy), or have renal impairment, co-administration of an NSAID with ACE inhibitors or ARBs may result in deterioration of renal function, including possible acute renal failure')).
rule(nsaid_ras, [nsaid, ras_blocker], always, monitor,
     'Check kidney function periodically while these are combined.', explicit,
     source('fda-losartan', 'Monitor renal function periodically in patients receiving losartan and NSAID therapy')).
rule(potassium_sparing_supplement, [potassium_supplement, potassium_sparing_diuretic], always, contraindicated,
     'Potassium chloride is contraindicated with a potassium-sparing diuretic.', explicit,
     source('fda-potassium_chloride', 'Potassium chloride is contraindicated in patients on potassium sparing diuretics')).
rule(potassium_ras, [potassium_supplement, ras_blocker], always, monitor,
     'Both raise potassium: monitor it closely.', explicit,
     source('fda-potassium_chloride', 'Closely monitor potassium in patients receiving concomitant')).
rule(spironolactone_ras, [spironolactone, ras_blocker], always, monitor,
     'Both raise potassium: severe hyperkalaemia is possible.', explicit,
     source('fda-spironolactone', 'Concomitant administration of spironolactone with potassium supplementation or drugs that can increase potassium may lead to severe hyperkalemia')).
rule(trimethoprim_potassium, [trimethoprim_sulfa, ras_blocker], always, monitor,
     'This combination can raise potassium: monitor it closely.', interpreted,
     source('fda-trimethoprim_sulfa', 'if drugs known to induce hyperkalemia are given concomitantly. Close monitoring of serum potassium is warranted')).
rule(lithium_diuretic, [lithium, diuretic], always, avoid,
     'Diuretics reduce lithium clearance, with a high risk of lithium toxicity.', explicit,
     source('fda-hydrochlorothiazide', 'Diuretic agents reduce the renal clearance of lithium and add a high risk of lithium toxicity')).
rule(lithium_nsaid, [lithium, nsaid], always, adjust,
     'Lithium levels may rise: monitor frequently and adjust the dose when necessary.', explicit,
     source('fda-lithium', 'Diuretics, NSAID, renin-angiotensin system antagonists, or metronidazole may increase lithium serum concentrations')).
rule(lithium_ras, [lithium, ras_blocker], always, adjust,
     'Lithium levels may rise: monitor frequently and adjust the dose when necessary.', explicit,
     source('fda-lithium', 'Recommend frequent monitoring of serum lithium concentration and adjust dosage when necessary')).

% -- Potassium
rule(spironolactone_hyperkalaemia, [spironolactone], ge(potassium, 5.5), contraindicated,
     'Spironolactone is contraindicated in hyperkalaemia.', interpreted,
     source('fda-spironolactone', 'Spironolactone tablets are contraindicated in the patients with: Hyperkalemia')).
rule(spironolactone_start, [spironolactone], and([ge(egfr, 30), lt(egfr, 50)]), adjust,
     'Consider a lower starting frequency because of the risk of hyperkalaemia.', explicit,
     source('fda-spironolactone', 'In patients with an eGFR between 30 and 50 mL/min/1.73 m 2 , consider initiating therapy at 25 mg every other day')).
rule(spironolactone_low, [spironolactone], renal(egfr, 30), adjust,
     'The label gives no starting dose below an eGFR of 30. Silence is not approval: this needs specialist review.', interpreted,
     source('fda-spironolactone', 'In patients with an eGFR between 30 and 50 mL/min/1.73 m 2 , consider initiating therapy at 25 mg every other day')).

% -- Lithium
rule(lithium_severe, [lithium], renal(crcl, 30), avoid,
     'Lithium is not recommended in severe renal impairment.', explicit,
     source('fda-lithium', 'Lithium is not recommended for use in patients with severe renal impairment (creatinine clearance less than 30 mL/min evaluated by Cockcroft-Gault)')).

% -- Pain and nerve drugs
rule(gabapentin_dose, [gabapentin], renal(crcl, 60), adjust,
     'Gabapentin dose must follow creatinine clearance.', interpreted,
     source('fda-gabapentin', 'Dosage adjustment in patients 12 years of age and older with renal impairment or undergoing hemodialysis is recommended')).
rule(pregabalin_dose, [pregabalin], renal(crcl, 60), adjust,
     'Pregabalin dose must follow creatinine clearance.', explicit,
     source('fda-pregabalin', 'for a patient with normal renal function (CLcr greater than or equal to 60 mL/min)')).
rule(tramadol_interval, [tramadol], renal(crcl, 30), adjust,
     'Tramadol: 12-hour interval, 200 mg per day at most.', explicit,
     source('fda-tramadol', 'In all patients with creatinine clearance less than 30 mL/min, it is recommended that the dosing interval of tramadol hydrochloride tablets be increased to 12 hours')).

% -- Anticoagulants
rule(rivaroxaban_very_low, [rivaroxaban], renal(crcl, 15), avoid,
     'No clinical data below a clearance of 15 for clot treatment: avoid. The dose for atrial fibrillation differs.', explicit,
     source('fda-rivaroxaban', 'There are no clinical data in patients with CrCl <15 mL/min (including patients on dialysis); therefore, avoid the use of XARELTO in these patients')).
rule(rivaroxaban_low, [rivaroxaban], and([ge(crcl, 15), lt(crcl, 30)]), monitor,
     'Limited data at this clearance: watch closely for blood loss.', explicit,
     source('fda-rivaroxaban', 'There are limited clinical data in patients with CrCl 15 to <30 mL/min')).
rule(apixaban_dose, [apixaban],
     or([and([ge(age, 80), le(weight, 60)]), and([ge(age, 80), ge(creatinine, 1.5)]), and([le(weight, 60), ge(creatinine, 1.5)])]),
     adjust, 'Two of three criteria met: the reduced apixaban dose applies in atrial fibrillation.', explicit,
     source('fda-apixaban', 'age greater than or equal to 80 years, body weight less than or equal to 60 kg, or serum creatinine greater than or equal to 1.5 mg/dL, the recommended dose is 2.5 mg orally twice daily')).

% -- Gout, heart, stomach, bone, infection, immune
rule(allopurinol_dose, [allopurinol], renal(egfr, 60), adjust,
     'Allopurinol should start at a lower dose.', explicit,
     source('fda-allopurinol', '> 60 mL/minute No dosage modification > 30 to 60 mL/minute 50 mg daily')).
rule(colchicine_severe, [colchicine], renal(egfr, 30), adjust,
     'Reduce the colchicine dose or consider an alternative.', interpreted,
     source('fda-colchicine', 'Dose reduction or alternatives should be considered for the prophylaxis of gout flares in patients with severe renal impairment')).
rule(digoxin_renal, [digoxin], renal(egfr, 60), adjust,
     'Reduced kidney function predisposes to digoxin toxicity: review the dose.', interpreted,
     source('fda-digoxin', 'Low body weight, advanced age or impaired renal function, hypokalemia, hypercalcemia, or hypomagnesemia may predispose to digoxin toxicity')).
rule(digoxin_hypokalaemia, [digoxin], lt(potassium, 3.5), adjust,
     'Low potassium predisposes to digoxin toxicity: correct it.', interpreted,
     source('fda-digoxin', 'hypokalemia, hypercalcemia, or hypomagnesemia may predispose to digoxin toxicity')).
rule(atenolol_dose, [atenolol], renal(crcl, 35), adjust,
     'Atenolol accumulates: a maximum dose applies.', explicit,
     source('fda-atenolol', 'No significant accumulation of atenolol occurs until creatinine clearance falls below 35 mL/min/1.73m 2')).
rule(famotidine_dose, [famotidine], renal(crcl, 60), adjust,
     'Famotidine needs a lower dose.', explicit,
     source('fda-famotidine', 'moderate or severe renal impairment (creatinine clearance less than 60 mL/minute)')).
rule(alendronate_low, [alendronate], renal(crcl, 35), avoid,
     'Alendronate is not recommended at this clearance.', explicit,
     source('fda-alendronate', 'is not recommended for patients with creatinine clearance less than 35 mL/min')).
rule(nitrofurantoin_low, [nitrofurantoin], renal(crcl, 60), contraindicated,
     'Nitrofurantoin is contraindicated at this clearance.', explicit,
     source('fda-nitrofurantoin', 'significant impairment of renal function (creatinine clearance under 60 mL per minute or clinically significant elevated serum creatinine) are contraindications')).
rule(trimethoprim_low, [trimethoprim_sulfa], renal(crcl, 15), avoid,
     'Not recommended below a clearance of 15.', explicit,
     source('fda-trimethoprim_sulfa', 'Below 15 Use not recommended')).
rule(trimethoprim_half, [trimethoprim_sulfa], and([ge(crcl, 15), lt(crcl, 30)]), adjust,
     'Half the usual regimen applies.', explicit,
     source('fda-trimethoprim_sulfa', 'Above 30 Usual standard regimen')).
rule(methotrexate_renal, [methotrexate], renal(crcl, 90), adjust,
     'Monitor closely; reduce the dose or stop as appropriate.', explicit,
     source('fda-methotrexate', 'Closely monitor patients with renal impairment [creatinine clearance (CLcr) less than 90 mL/min, Cockcroft-Gault] for adverse reactions')).
rule(methotrexate_pregnancy, [methotrexate], yes(pregnant), contraindicated,
     'Methotrexate is contraindicated in pregnancy for non-cancer diseases.', explicit,
     source('fda-methotrexate', 'Methotrexate tablets are contraindicated in pregnant women with non-neoplastic diseases')).

% ---------- 3. Reasons to KEEP a drug ----------
%  When one of these holds together with an objection above, the engine reports
%  a tension instead of silently picking a winner.
support(empagliflozin_ckd, empagliflozin, and([ge(egfr, 20), lt(egfr, 60)]),
        'Empagliflozin is also indicated to slow chronic kidney disease.',
        source('fda-empagliflozin', 'Reduce the risk of sustained decline in eGFR, end-stage kidney disease, cardiovascular death, and hospitalization in adults with chronic kidney disease at risk of progression')).
support(losartan_nephropathy, losartan, and([yes(diabetes), lt(egfr, 60)]),
        'Losartan is indicated for diabetic kidney disease with proteinuria.',
        source('fda-losartan', 'treatment of diabetic nephropathy with an elevated serum creatinine and proteinuria')).
support(lisinopril_hf, lisinopril, yes(heart_failure),
        'Lisinopril is indicated in systolic heart failure.',
        source('fda-lisinopril', 'heart failure')).
support(spironolactone_hf, spironolactone, yes(heart_failure),
        'Spironolactone is indicated in heart failure with reduced ejection fraction.',
        source('fda-spironolactone', 'heart failure')).

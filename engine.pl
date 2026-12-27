/*  TACET inference engine: HOW the knowledge base is reasoned with.

    Three ideas:
    1. Three truth values (Kleene): true, false, unknown. A missing value is
       never read as "no problem".
    2. A fact may have several readings (reported twice, or reported and
       computed). A comparison is true only if EVERY reading makes it true, and
       false only if every reading makes it false. Otherwise it is unknown.
    3. For whatever stays unknown, the engine works back to the facts that
       would settle it, and asks for those only. */
:- module(engine, [reported/3, takes/2, clear_patient/1, readings/3, fact_status/3,
                   eval/4, finding/5, verdict/3, ceiling/3, settled/2, question/5,
                   contradiction/3, tension/4, assumption/3, out_of_scope/1, stage/2]).
:- use_module(kb).
:- use_module(library(lists)).
:- use_module(library(apply)).
:- use_module(library(aggregate)).

:- dynamic reported/3.   % reported(Patient, Fact, Value)
:- dynamic takes/2.      % takes(Patient, Drug)

clear_patient(P) :- retractall(reported(P, _, _)), retractall(takes(P, _)).

% ---------- Readings: every value we have for a fact, with its source ----------
readings(P, F, Rs) :-
    findall(r(V, reported), ( reported(P, F, V), \+ implausible(F, V, _) ), Rep),
    findall(r(V, S), derived(P, F, V, S), Der),
    exclude(agrees_with_any(F, Rep), Der, New),
    append(Rep, New, All),
    ( All == [], default(F, V, S) -> Rs = [r(V, S)] ; sort(All, Rs) ).

%  CKD-EPI 2021 creatinine equation (race-free), rounded as laboratories do.
derived(P, egfr, V, computed('CKD-EPI 2021')) :-
    plausible(P, creatinine, Cr), plausible(P, age, Age), plausible(P, sex, Sex),
    sex_terms(Sex, K, A, S, _),
    V is round(142 * min(Cr/K, 1)**A * max(Cr/K, 1)**(-1.200) * 0.9938**Age * S).
%  Cockcroft-Gault creatinine clearance.
derived(P, crcl, V, computed('Cockcroft-Gault')) :-
    plausible(P, creatinine, Cr), plausible(P, age, Age), plausible(P, sex, Sex),
    plausible(P, weight, W), sex_terms(Sex, _, _, _, G),
    V is round((140 - Age) * W * G / (72 * Cr)).
derived(P, pregnant, no, inferred('sex is male')) :- plausible(P, sex, male).
derived(P, pregnant, no, inferred('age over 55')) :-
    \+ plausible(P, sex, male), plausible(P, age, A), A > 55.
%  A normal eGFR is evidence against being on dialysis.
derived(P, dialysis, no, inferred('eGFR is 60 or more')) :-
    reported(P, dialysis, yes), readings(P, egfr, [R|Rs]),
    forall(member(r(E, _), [R|Rs]), E >= 60).

%  sex_terms(Sex, Kappa, Alpha, CKD-EPI factor, Cockcroft-Gault factor)
sex_terms(female, 0.7, -0.241, 1.012, 0.85).
sex_terms(male,   0.9, -0.302, 1.0,   1.0).

plausible(P, F, V) :- reported(P, F, V), \+ implausible(F, V, _).

%  Closed-world default, always listed among the assumptions.
default(dialysis, no, assumed('not mentioned, so taken as no')).

agrees_with_any(F, Rs, r(V, _)) :- member(r(V0, _), Rs), agree(F, V0, V), !.

%  Two readings agree if equal, or within 25 % or 5 units for kidney estimates.
agree(_, V, V) :- !.
agree(F, A, B) :- memberchk(F, [egfr, crcl]), D is abs(A - B),
    ( D =< 5 -> true ; D =< 0.25 * max(A, B) ).

range(creatinine, 0.1, 20).
range(egfr, 1, 200).
range(crcl, 1, 300).
range(age, 0, 120).
range(weight, 20, 350).
range(potassium, 1.5, 10).

implausible(creatinine, V, Hint) :- number(V), V > 20, !, Mg is V / 88.4,
    format(atom(Hint), 'Serum creatinine of ~w mg/dL is not plausible. If it was measured in umol/L, it is ~2f mg/dL.', [V, Mg]).
implausible(F, V, Hint) :- range(F, Lo, Hi), \+ ( number(V), V >= Lo, V =< Hi ),
    fact_info(F, L, _), format(atom(Hint), '~w of ~w is outside the plausible range (~w to ~w).', [L, V, Lo, Hi]).

%  fact_status(+P, +F, -Status): missing, conflict, assumed or known.
fact_status(P, F, Status) :-
    readings(P, F, Rs),
    ( Rs == [] -> Status = missing
    ; Rs = [r(_, assumed(_))] -> Status = assumed
    ; member(r(A, _), Rs), member(r(B, _), Rs), \+ agree(F, A, B) -> Status = conflict
    ; Status = known ).

% ---------- Three-valued evaluation ----------
%  eval(+P, +Condition, -Truth, -Leaves). Leaves are the comparisons made: the proof.
eval(_, always, true, []).
eval(P, renal(F, N), T, L) :- eval(P, or([lt(F, N), yes(dialysis)]), T, L).
eval(P, and(Cs), T, L) :- maplist(eval(P), Cs, Ts, Ls), append(Ls, L), all_of(Ts, T).
eval(P, or(Cs), T, L)  :- maplist(eval(P), Cs, Ts, Ls), append(Ls, L), any_of(Ts, T).
eval(P, yes(F), T, L)  :- eval(P, is(F, yes), T, L).
eval(P, C, T, [leaf(F, Op, N, T, Rs)]) :-
    C =.. [Op, F, N], memberchk(Op, [lt, le, ge, is]),
    readings(P, F, Rs),
    findall(X, ( member(r(V, _), Rs), ( test(Op, V, N) -> X = true ; X = false ) ), Xs),
    sort(Xs, Set),
    ( Set = [T0] -> T = T0 ; T = unknown ).   % none, or readings that disagree

test(lt, V, N) :- V < N.
test(le, V, N) :- V =< N.
test(ge, V, N) :- V >= N.
test(is, V, V).

all_of(Ts, T) :- ( memberchk(false, Ts) -> T = false ; memberchk(unknown, Ts) -> T = unknown ; T = true ).
any_of(Ts, T) :- ( memberchk(true, Ts) -> T = true ; memberchk(unknown, Ts) -> T = unknown ; T = false ).

% ---------- Matching a rule's trigger to the medication list ----------
%  Each category must be filled by a different drug. The prescription list is
%  taken as complete, except for painkillers bought without a prescription.
match(P, Cats, Drugs, T, Leaves) :-
    match_(P, Cats, [], Ds, Ts, Ls), sort(Ds, Drugs), all_of(Ts, T), append(Ls, Leaves).
match_(_, [], _, [], [], []).
match_(P, [C|Cs], Used, [D|Ds], [T|Ts], [L|Ls]) :-
    fills(P, C, D, T, L), \+ memberchk(D, Used),
    match_(P, Cs, [D|Used], Ds, Ts, Ls).

fills(P, C, D, true, []) :- takes(P, D), isa(D, C).
fills(P, nsaid, otc_nsaid, T, L) :-
    \+ ( takes(P, D), isa(D, nsaid) ), takes(P, _),
    eval(P, yes(otc_nsaid), T, L), T \== false.

%  finding(+P, ?Rule, -Drugs, -Truth, -Leaves)
finding(P, Id, Drugs, T, Leaves) :-
    rule(Id, Trigger, Cond, _, _, _, _),
    distinct_match(P, Trigger, Drugs, T1, L1),
    eval(P, Cond, T2, L2),
    all_of([T1, T2], T), append(L1, L2, Leaves).
distinct_match(P, Trigger, Drugs, T, L) :-
    findall(m(Ds, T0, L0), match(P, Trigger, Ds, T0, L0), Ms), sort(Ms, Set), member(m(Drugs, T, L), Set).

rule_severity(Id, S) :- rule(Id, _, _, V, _, _, _), severity(V, S).

% ---------- Verdicts ----------
%  verdict(+P, +Drug, -Severity): worst rule that certainly applies (0 = none did).
verdict(P, D, S) :- worst(P, D, true, S).
%  ceiling(+P, +Drug, -Severity): worst rule that might still apply.
ceiling(P, D, S) :- worst(P, D, true, A), worst(P, D, unknown, B), S is max(A, B).
worst(P, D, T, S) :-
    findall(X, ( finding(P, Id, Ds, T, _), memberchk(D, Ds), rule_severity(Id, X) ), Xs),
    max_list([0|Xs], S).
%  settled(+P, +Drug): nothing still unknown could make the verdict worse.
settled(P, D) :- verdict(P, D, S), ceiling(P, D, S).

% ---------- Working back from "unknown" to the question worth asking ----------
%  question(+P, -Fact, -Reason, -Gain, -Unlocks), best first.
%  Gain adds up how far each open verdict could move if the fact were known.
question(P, F, Reason, Gain, Unlocks) :-
    findall(q(F0, R0, u(D, Id, G)), open_need(P, F0, R0, D, Id, G), Qs0), sort(Qs0, Qs),
    findall(g(G1, F1, R1, Us), ( bagof(U, member(q(F1, R1, U), Qs), Us), gain(Us, G1) ), Gs),
    sort(1, @>=, Gs, Sorted),
    member(g(Gain, F, Reason, Unlocks), Sorted).

gain(Us, G) :-
    findall(D-X, aggregate(max(Y), I^member(u(D, I, Y), Us), X), Ps),
    foldl([_-X, A, B]>>(B is A + X), Ps, 0, G).

open_need(P, F, Reason, D, Id, Gain) :-
    finding(P, Id, Ds, unknown, Leaves), rule_severity(Id, S),
    member(D, Ds), D \== otc_nsaid, verdict(P, D, V), Gain is S - V, Gain > 0,
    member(leaf(F0, _, _, unknown, _), Leaves),
    root(P, F0, F, Reason).

%  root(+P, +Fact, -Root, -Reason): the thing a person can actually go and find out.
root(P, F, F, conflict) :- fact_status(P, F, conflict), !.
root(P, F, I, missing) :- inputs(F, Is), !, member(I, Is), fact_status(P, I, S), memberchk(S, [missing, conflict]).
root(_, F, F, missing).

inputs(egfr, [creatinine, age, sex]).
inputs(crcl, [creatinine, age, sex, weight]).

% ---------- Contradictions, tensions, assumptions ----------
contradiction(P, F, Text) :- reported(P, F, V), implausible(F, V, Text).
contradiction(P, F, Text) :-
    fact_info(F, L, _), fact_status(P, F, conflict), readings(P, F, Rs),
    maplist(reading_text, Rs, Ts), atomic_list_concat(Ts, ' versus ', T),
    format(atom(Text), '~w has readings that cannot all be right: ~w.', [L, T]).

reading_text(r(V, S), T) :- source_text(S, ST), format(atom(T), '~w (~w)', [V, ST]).
source_text(S, T) :- ( atom(S) -> T = S ; S =.. [K, X], format(atom(T), '~w: ~w', [K, X]) ).

%  tension(+P, -Drug, -SupportId, -RuleIds): a reason to keep a drug meets a reason not to.
tension(P, D, Sid, Ids) :-
    support(Sid, D, Cond, _, _), takes(P, D), eval(P, Cond, true, _),
    findall(Id, ( finding(P, Id, Ds, true, _), memberchk(D, Ds), rule_severity(Id, S), S >= 2 ), Is),
    sort(Is, Ids), Ids \== [].

assumption(P, F, Text) :- fact_info(F, _, _), readings(P, F, [r(_, assumed(Text))]).

%  The labels quoted in kb.pl are read for adults.
out_of_scope(P) :- readings(P, age, [R|Rs]), member(r(A, _), [R|Rs]), A < 18, !.

stage(E, S) :- member(Lo-S, [90-'G1', 60-'G2', 45-'G3a', 30-'G3b', 15-'G4', 0-'G5']), E >= Lo, !.

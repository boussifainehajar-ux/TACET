/*  JSON in on stdin, JSON out on stdout. This is how Python talks to the engine:
      swipl prolog/bridge.pl < request.json
    Requests: {"mode":"assess","patients":[..]}, {"mode":"sweep","patient":..,"creatinine":[..]}, {"mode":"kb"} */
:- use_module(kb).
:- use_module(engine).
:- use_module(library(http/json)).

main :-
    set_stream(user_input, encoding(utf8)), set_stream(user_output, encoding(utf8)),
    json_read_dict(user_input, Raw), atoms(Raw, Req),
    answer(Req.mode, Req, Ans),
    json_write_dict(user_output, Ans, [width(0)]), nl.

%  JSON strings become Prolog atoms, at any depth.
atoms(X, Y) :- string(X), !, atom_string(Y, X).
atoms(X, Y) :- is_list(X), !, maplist(atoms, X, Y).
atoms(X, Y) :- is_dict(X), !, dict_pairs(X, T, Ps), maplist(atoms_pair, Ps, Qs), dict_pairs(Y, T, Qs).
atoms(X, X).
atoms_pair(K-V, K-W) :- atoms(V, W).

answer(assess, Req, _{results: Rs}) :- maplist(assess, Req.patients, Rs).
answer(sweep, Req, _{points: Ps}) :- maplist(sweep_point(Req.patient), Req.creatinine, Ps).
answer(kb, _, _{rules: Rs, drugs: Ds, facts: Fs}) :-
    findall(R, rule_dict(_, R), Rs),
    findall(_{drug: D, class: C}, drug_class(D, C), Ds),
    findall(_{fact: F, label: L, question: Q}, fact_info(F, L, Q), Fs).

load(P, Dict) :-
    clear_patient(P),
    forall(get_dict(F, Dict.facts, V0), ( is_list(V0) -> forall(member(V, V0), assertz(reported(P, F, V))) ; assertz(reported(P, F, V0)) )),
    sort(Dict.drugs, Drugs),
    forall(( member(D, Drugs), drug(D) ), assertz(takes(P, D))).

assess(Dict, _{id: Dict.id, scope: Scope, facts: Fs, stage: Stage, drugs: Ds, unrecognised: Un, findings: Fi,
               questions: Qs, contradictions: Cs, tensions: Ts, assumptions: As}) :-
    P = p, load(P, Dict),
    findall(_{fact: F, label: L, status: S, readings: Rs},
            ( fact_info(F, L, _), fact_status(P, F, S), readings(P, F, R0), maplist(reading, R0, Rs) ), Fs),
    findall(D, ( member(D, Dict.drugs), \+ drug(D) ), Un),
    findall(X, ( readings(P, egfr, R1), member(r(E, _), R1), stage(E, X) ), Stages), sort(Stages, Stage),
    findall(_{fact: F, text: T}, contradiction(P, F, T), Cs),
    findall(_{fact: F, text: T}, assumption(P, F, T), As),
    ( out_of_scope(P)
    -> Scope = 'under_18', Ds = [], Fi = [], Qs = [], Ts = []
    ;  Scope = ok,
       findall(D, drug_result(P, D), Ds),
       findall(F, finding_dict(P, F), Fi),
       findall(_{fact: F, label: L, question: Q, reason: R, gain: G, unlocks: Us},
               ( question(P, F, R, G, U0), fact_info(F, L, Q), maplist(unlock_dict, U0, Us) ), Qs),
       findall(_{drug: D, support: Sid, message: M, doc: Doc, quote: Qt, against: Ids},
               ( tension(P, D, Sid, Ids), support(Sid, _, _, M, source(Doc, Qt)) ), Ts) ).

unlock_dict(u(D, I, N), _{drug: D, rule: I, gain: N}).

drug_result(P, _{drug: D, class: C, severity: S, verdict: V, ceiling: Ce, worst_case: W, settled: Se}) :-
    takes(P, D), drug_class(D, C), verdict(P, D, S), ceiling(P, D, Ce),
    name_of(S, V), name_of(Ce, W), ( S =:= Ce -> Se = true ; Se = false ).
name_of(0, none) :- !.
name_of(S, V) :- severity(V, S).

finding_dict(P, Dict) :-
    finding(P, Id, Drugs, T, Leaves), rule_dict(Id, R), maplist(leaf_dict, Leaves, Because),
    Dict = R.put(_{drugs: Drugs, truth: T, because: Because}).
rule_dict(Id, _{id: Id, trigger: Tr, condition: CT, verdict: V, severity: S, message: M, basis: B, doc: Doc, quote: Q}) :-
    rule(Id, Tr, C, V, M, B, source(Doc, Q)), severity(V, S), term_to_atom(C, CT).

leaf_dict(leaf(F, Op, N, T, Rs), _{fact: F, label: L, op: Op, value: N, truth: T, readings: Ds}) :-
    fact_info(F, L, _), maplist(reading, Rs, Ds).
reading(r(V, S), _{value: V, source: K, detail: X}) :- ( atom(S) -> K = S, X = '' ; S =.. [K, X] ).

%  Same patient, creatinine replaced by each value in turn.
sweep_point(Dict, Cr, _{creatinine: Cr, egfr: E, crcl: C, drugs: Ds}) :-
    del(egfr, Dict.facts, F1), del(crcl, F1, F2), P = p,
    load(P, Dict.put(facts, F2.put(creatinine, Cr))),
    first(P, egfr, E), first(P, crcl, C), findall(D, drug_result(P, D), Ds).
del(K, D0, D) :- ( del_dict(K, D0, _, D) -> true ; D = D0 ).
first(P, F, V) :- ( readings(P, F, [r(V, _)|_]) -> true ; V = null ).

:- initialization(main, main).

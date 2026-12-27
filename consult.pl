/*  Module 1 on its own: a question-and-answer expert system in the terminal.
      swipl prolog/consult.pl
      ?- consult.                  start a new consultation
      ?- demo(amina).              run a ready-made case
      ?- why(amina, metformin).    show the proof behind a verdict             */
:- use_module(kb).
:- use_module(engine).
:- use_module(library(readutil)).

% ---------- Fictional cases ----------
case(amina, [age-71, sex-female, weight-68, diabetes-yes, otc_nsaid-yes], [metformin, lisinopril, hydrochlorothiazide]).
case(karim, [age-66, sex-male, weight-82, creatinine-3.1, egfr-88, heart_failure-no], [metformin, allopurinol]).
case(sofia, [age-34, sex-female, weight-61, creatinine-0.7, otc_nsaid-no], [losartan]).

demo(P) :- case(P, Facts, Drugs), clear_patient(P),
    forall(member(F-V, Facts), assertz(engine:reported(P, F, V))),
    forall(member(D, Drugs), assertz(engine:takes(P, D))),
    format('~nCase ~w: ~w~nMedicines: ~w~n', [P, Facts, Drugs]), report(P).

consult :- clear_patient(you),
    format('~nMedicines known to the system:~n  '), forall(drug(D), format('~w ', [D])),
    format('~n~nType the medicines, separated by spaces: '), words(Ws),
    partition(drug, Ws, Known, Other), sort(Known, Ds),
    forall(member(W, Other), format('  "~w" is not in the knowledge base: no rule will be applied to it.~n', [W])),
    forall(member(D, Ds), assertz(engine:takes(you, D))),
    ( Ds == [] -> format('Nothing to check.~n') ; ask([]), report(you) ).

%  Ask only while an answer could still change a verdict.
ask(Skipped) :-
    ( question(you, F, missing, _, _), \+ memberchk(F, Skipped)
    -> fact_info(F, _, Q), format('~w (Enter if unknown) ', [Q]), words(Ws),
       ( Ws = [V|_], valid(F, V, X) -> assertz(engine:reported(you, F, X)), ask([F|Skipped])
       ; Ws = [_|_] -> format('  That is not a usable answer.~n'), ask(Skipped)
       ; ask([F|Skipped]) )
    ; true ).

valid(sex, V, V) :- !, memberchk(V, [female, male]).
valid(F, V, V) :- memberchk(F, [pregnant, dialysis, diabetes, heart_failure, otc_nsaid]), !, memberchk(V, [yes, no]).
valid(F, V, N) :- atom_number(V, N), ( engine:implausible(F, N, T) -> format('  ~w~n', [T]), fail ; true ).

words(Ws) :- read_line_to_string(user_input, L), ( L == end_of_file -> Ws = []
    ; string_lower(L, S), split_string(S, " ,", " ,\t\r", Ps), exclude(==(""), Ps, Qs), maplist([X, A]>>atom_string(A, X), Qs, Ws) ).

report(P) :- out_of_scope(P), !, format('The rules cover adults only.~n').
report(P) :-
    forall(contradiction(P, _, T), format('  ! ~w~n', [T])),
    forall(takes(P, D), ( verdict(P, D, S), ceiling(P, D, C), label(S, V), label(C, W),
        ( S =:= C -> format('  ~w: ~w~n', [D, V]) ; format('  ~w: ~w so far, could become ~w~n', [D, V, W]) ))),
    forall(question(P, F, R, G, _), ( fact_info(F, L, _), format('  ? ~w (~w, gain ~w)~n', [L, R, G]) )),
    format('Educational prototype. "No rule applies" does not mean "safe".~n').
label(0, 'no rule applies') :- !.
label(S, V) :- severity(V, S).

why(P, D) :- forall(( finding(P, Id, Ds, T, Ls), memberchk(D, Ds), T \== false ),
    ( rule(Id, Tr, _, V, M, B, source(Doc, Q)),
      format('~n~w [~w] is ~w~n  ~w~n  triggered by ~w: ~w~n', [Id, V, T, M, Tr, Ds]),
      forall(member(leaf(F, Op, N, LT, Rs), Ls), format('  ~w ~w ~w is ~w, from ~w~n', [F, Op, N, LT, Rs])),
      format('  source (~w threshold), ~w: "~w"~n', [B, Doc, Q]) )).

:- initialization(format('~nTACET consultation. Try:  ?- demo(amina).  or  ?- consult.~n~n')).

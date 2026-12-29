% Predicados dinámicos controlados por Python
:- dynamic sintoma/1.
:- dynamic regla/2.

% Verifica que TODOS los síntomas requeridos en una lista estén activos
todos_presentes([]).
todos_presentes([H|T]) :-
    sintoma(H),
    todos_presentes(T).

% Busca todas las fallas cuyas reglas se cumplan
falla(Codigo) :-
    regla(Codigo, Requeridos),
    todos_presentes(Requeridos).

% Fallback cuando ninguna regla coincide
falla(desconocida).
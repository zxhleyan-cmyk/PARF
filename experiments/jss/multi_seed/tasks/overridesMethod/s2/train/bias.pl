% Auto-generated NS-HRL rich bias for Popper
head_pred(overridesMethod,2).
body_pred(package,1).
body_pred(class,1).
body_pred(method,1).
body_pred(containsPackage,2).
body_pred(containsClass,2).
body_pred(containsMethod,2).
body_pred(importsClass,2).
body_pred(extendsClass,2).
body_pred(implementsInterface,2).
body_pred(inheritsClass,2).
body_pred(callsMethod,2).
body_pred(methodName,2).
body_pred(methodArity,2).
body_pred(sameMethodName,2).
body_pred(sameMethodArity,2).

type(overridesMethod,(method,method)).
type(package,(package,)).
type(class,(class,)).
type(method,(method,)).
type(containsPackage,(package,package)).
type(containsClass,(package,class)).
type(containsMethod,(class,method)).
type(importsClass,(class,class)).
type(extendsClass,(class,class)).
type(implementsInterface,(class,class)).
type(inheritsClass,(class,class)).
type(callsMethod,(method,method)).
type(methodName,(method,name)).
type(methodArity,(method,arity)).
type(sameMethodName,(method,method)).
type(sameMethodArity,(method,method)).

max_vars(8).
max_body(8).
max_clauses(4).

import java
import semmle.code.java.DependencyCounts
import PolicyExemptions

string callableName(Callable c) {
  exists(string signature |
    if c instanceof Constructor
    then signature = "<init>" + c.getSignature().regexpCapture("^[^(]*(\\(.*)$", 1)
    else signature = c.getSignature()
  |
    result = c.getDeclaringType().getSourceDeclaration().getQualifiedName() + "." + signature
  )
}

predicate exemptElement(RefType source, RefType target, Element e) {
  exists(MethodCall call |
    e = call and source = call.getEnclosingCallable().getDeclaringType() and
    target = call.getMethod().getSourceDeclaration().getDeclaringType() and
    policyExempt(callableName(call.getEnclosingCallable()), "call", callableName(call.getMethod().getSourceDeclaration()))
  )
  or
  exists(FieldAccess access |
    e = access and source = access.getEnclosingCallable().getDeclaringType() and
    target = access.getField().getDeclaringType() and
    policyExempt(callableName(access.getEnclosingCallable()), "field", access.getField().getQualifiedName())
  )
}

from RefType source, RefType target, int dependencies, int exemptions
where
  source.fromSource() and source.getPackage().getName() = "com.puppycrawl.tools.checkstyle.api" and
  target.getPackage().getName() = ["com.puppycrawl.tools.checkstyle.utils", "com.puppycrawl.tools.checkstyle.checks.javadoc.utils"] and
  numDepends(source, target, dependencies) and
  exemptions = count(Element e | exemptElement(source, target, e)) and
  dependencies > exemptions
select source.getQualifiedName() as sourceClass, target.getQualifiedName() as targetClass,
  dependencies, exemptions, source.getFile().getRelativePath() as file

import java

/** Static method invocation, not runtime target dispatch or constructor calls. */
predicate projectCall(MethodCall call, RefType source, RefType target) {
  source = call.getEnclosingCallable().getDeclaringType().getSourceDeclaration() and
  target = call.getMethod().getSourceDeclaration().getDeclaringType().getSourceDeclaration() and
  source.fromSource() and
  source.getQualifiedName().matches("com.puppycrawl.tools.checkstyle.%") and
  target.getQualifiedName().matches("com.puppycrawl.tools.checkstyle.%")
}

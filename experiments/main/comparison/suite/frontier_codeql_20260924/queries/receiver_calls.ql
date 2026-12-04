import java

/** Frontend diagnostic: qualifier/implicit receiver type rather than method declaration owner.
 * Excludes CodeQL's synthetic initializer calls. Does not predict dynamic dispatch.
 */
from MethodCall call, RefType source, RefType target
where
  source = call.getEnclosingCallable().getDeclaringType().getSourceDeclaration() and
  target = call.getReceiverType().getSourceDeclaration() and
  source.fromSource() and not call.getMethod().getName().matches("<%") and
  source.getQualifiedName().matches("com.puppycrawl.tools.checkstyle.%") and
  target.getQualifiedName().matches("com.puppycrawl.tools.checkstyle.%")
select source.getQualifiedName() as sourceClass, target.getQualifiedName() as targetClass,
  source.getPackage().getName() as sourcePackage, target.getPackage().getName() as targetPackage,
  call.getFile().getRelativePath() as file, call.getLocation().getStartLine() as line,
  call.getEnclosingCallable().getSignature() as caller, call.getMethod().getSignature() as callee

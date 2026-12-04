import Calls

from MethodCall call, RefType source, RefType target
where projectCall(call, source, target)
select source.getQualifiedName() as sourceClass, target.getQualifiedName() as targetClass,
  call.getFile().getRelativePath() as file, call.getLocation().getStartLine() as line,
  call.getEnclosingCallable().getSignature() as caller, call.getMethod().getSignature() as callee

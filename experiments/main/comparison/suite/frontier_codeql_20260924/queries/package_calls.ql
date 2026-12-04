import Calls

from MethodCall call, RefType source, RefType target
where projectCall(call, source, target)
select source.getPackage().getName() as sourcePackage, target.getPackage().getName() as targetPackage,
  source.getQualifiedName() as sourceClass, target.getQualifiedName() as targetClass,
  call.getFile().getRelativePath() as file, call.getLocation().getStartLine() as line

import java

from MethodCall call, RefType source, RefType declaration, RefType receiver
where
  source = call.getEnclosingCallable().getDeclaringType().getSourceDeclaration() and
  declaration = call.getMethod().getSourceDeclaration().getDeclaringType().getSourceDeclaration() and
  (
    receiver = call.getReceiverType().getSourceDeclaration()
    or
    not exists(call.getReceiverType()) and receiver = declaration
  ) and
  source.fromSource() and
  source.getQualifiedName().matches("org.springframework.%")
select source.getQualifiedName(), declaration.getQualifiedName(), receiver.getQualifiedName(),
  source.getPackage().getName(), declaration.getPackage().getName(), receiver.getPackage().getName()

import java

from Method method
where
  method.fromSource() and
  method.getDeclaringType().getQualifiedName().matches("org.springframework.%")
select method.getDeclaringType().getQualifiedName(), method.getName(),
  method.getNumberOfParameters(), method.getSignature()

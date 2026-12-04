import java

from Method child, Method parent
where
  child.fromSource() and parent = child.getASourceOverriddenMethod() and
  child.getDeclaringType().getQualifiedName().matches("org.springframework.%")
select child.getDeclaringType().getQualifiedName(), child.getName(), child.getNumberOfParameters(),
  parent.getDeclaringType().getQualifiedName(), parent.getName(), parent.getNumberOfParameters(),
  child.getSignature(), parent.getSignature()

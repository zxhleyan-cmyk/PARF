import java

from RefType type
where type.fromSource() and type.getQualifiedName().matches("org.springframework.%")
select type.getQualifiedName(), type.getPackage().getName(), type.getName()

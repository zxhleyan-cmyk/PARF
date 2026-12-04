import java

from ImportType imp
where imp.getCompilationUnit().getPackage().getName().matches("org.springframework.%")
select imp.getCompilationUnit().getPackage().getName(), imp.getImportedType().getPackage().getName()

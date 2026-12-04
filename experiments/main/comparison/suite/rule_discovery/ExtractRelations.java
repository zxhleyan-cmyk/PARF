import java.nio.file.*;
import java.util.*;
import com.google.gson.GsonBuilder;
import com.tngtech.archunit.core.domain.*;
import com.tngtech.archunit.core.importer.ClassFileImporter;

/** Bytecode relations, not runtime dispatch or architecture-policy inference. */
public class ExtractRelations {
    static final String PREFIX = "com.puppycrawl.tools.checkstyle.";

    public static void main(String[] args) throws Exception {
        var imported = new ClassFileImporter().importPath(Path.of(args[0]));
        var classes = new TreeMap<String, Map<String,Object>>();
        var methods = new TreeMap<String, Map<String,Object>>();
        var calls = new TreeMap<String, Map<String,Object>>();
        var dependencies = new TreeMap<String, Map<String,Object>>();
        var classPairs = new TreeSet<String>();
        var packagePairs = new TreeSet<String>();
        for (var owner : imported) {
            if (!owner.getName().startsWith(PREFIX)) continue;
            classes.put(owner.getName(), Map.of("name", owner.getName(), "package", owner.getPackageName(),
                "public", owner.getModifiers().contains(JavaModifier.PUBLIC), "interface", owner.isInterface()));
            for (var call : owner.getMethodCallsFromSelf()) {
                var target = call.getTarget().getOwner();
                if (!target.getName().startsWith(PREFIX)) continue;
                classes.putIfAbsent(target.getName(), Map.of("name", target.getName(), "package", target.getPackageName(),
                    "public", target.getModifiers().contains(JavaModifier.PUBLIC), "interface", target.isInterface()));
                var originName = call.getOrigin().getFullName();
                var targetName = call.getTarget().getFullName();
                methods.put(originName, Map.of("name", originName, "owner", owner.getName()));
                methods.put(targetName, Map.of("name", targetName, "owner", target.getName()));
                calls.put(call.getDescription(), Map.of("from", originName, "to", targetName,
                    "from_class", owner.getName(), "to_class", target.getName(),
                    "line", call.getSourceCodeLocation().getLineNumber(), "description", call.getDescription()));
                classPairs.add(owner.getName() + "\t" + target.getName());
                packagePairs.add(owner.getPackageName() + "\t" + target.getPackageName());
            }
            for (var dep : owner.getDirectDependenciesFromSelf()) {
                if (dep.getTargetClass().getName().startsWith(PREFIX))
                    dependencies.put(dep.getDescription(), Map.of("from", owner.getName(),
                        "to", dep.getTargetClass().getName(), "description", dep.getDescription()));
            }
        }
        var output = Map.of("classes", classes.values(), "methods", methods.values(), "calls", calls.values(),
            "dependencies", dependencies.values(), "reference_class_pairs", classPairs,
            "reference_package_pairs", packagePairs, "imported_classes", imported.size());
        Files.writeString(Path.of(args[1]), new GsonBuilder().setPrettyPrinting().create().toJson(output));
        System.out.printf("classes=%d methods=%d calls=%d packagePairs=%d%n", classes.size(), methods.size(), calls.size(), packagePairs.size());
    }
}

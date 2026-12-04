import java.nio.file.*;
import java.util.*;
import javax.tools.*;
import com.sun.source.tree.*;
import com.sun.source.util.*;
import com.google.gson.GsonBuilder;
import com.tngtech.archunit.core.domain.*;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

/** Runs the existing Checkstyle policy and records dependency-level evidence. */
public class AuditCheckstyle {
    static final String API = "com.puppycrawl.tools.checkstyle.api";
    static final String[] UTILS = {"com.puppycrawl.tools.checkstyle.utils",
        "com.puppycrawl.tools.checkstyle.checks.javadoc.utils"};

    static String constant(ExpressionTree node) {
        if (node instanceof LiteralTree literal) return (String) literal.getValue();
        if (node instanceof BinaryTree binary && node.getKind() == Tree.Kind.PLUS)
            return constant(binary.getLeftOperand()) + constant(binary.getRightOperand());
        throw new IllegalArgumentException("Nonconstant suppression: " + node);
    }

    static List<String> suppressions(Path source) throws Exception {
        var compiler = ToolProvider.getSystemJavaCompiler();
        try (var files = compiler.getStandardFileManager(null, null, null)) {
            var task = (JavacTask) compiler.getTask(null, files, null, List.of("-proc:none"), null,
                files.getJavaFileObjects(source.toFile()));
            var values = new ArrayList<String>();
            for (var unit : task.parse()) new TreeScanner<Void, Void>() {
                public Void visitVariable(VariableTree node, Void unused) {
                    if (node.getName().contentEquals("API_PACKAGE_SUPPRESSION_DETAILS")) {
                        var init = (MethodInvocationTree) node.getInitializer();
                        for (var arg : init.getArguments()) values.add(constant(arg));
                    }
                    return super.visitVariable(node, unused);
                }
            }.scan(unit, null);
            if (values.isEmpty()) throw new IllegalStateException("Missing policy exemptions");
            return values;
        }
    }

    public static void main(String[] args) throws Exception {
        var exceptions = suppressions(Path.of(args[1]));
        var api = new ClassFileImporter().importPath(Path.of(args[0]).resolve(API.replace('.', '/')));
        var rule = noClasses().should().dependOnClassesThat().resideInAnyPackage(UTILS);
        var raw = rule.evaluate(api);
        var checked = raw.filterDescriptionsMatching(d -> exceptions.stream().noneMatch(d::startsWith));
        var rawDetails = new TreeSet<>(raw.getFailureReport().getDetails());
        var checkedDetails = new TreeSet<>(checked.getFailureReport().getDetails());
        var edges = new ArrayList<Map<String, Object>>();
        var reconstructed = new TreeSet<String>();
        for (var owner : api) for (var dep : owner.getDirectDependenciesFromSelf()) {
            if (!dep.getTargetClass().getName().startsWith("com.puppycrawl.tools.checkstyle.")) continue;
            boolean internal = Arrays.asList(UTILS).contains(dep.getTargetClass().getPackageName());
            boolean exempt = exceptions.stream().anyMatch(dep.getDescription()::startsWith);
            if (internal && !exempt) reconstructed.add(dep.getDescription());
            edges.add(Map.of("from", owner.getName(), "to", dep.getTargetClass().getName(),
                "description", dep.getDescription(), "line", dep.getSourceCodeLocation().getLineNumber(),
                "internal_utility", internal, "exempt", exempt));
        }
        if (!reconstructed.equals(checkedDetails))
            throw new IllegalStateException("Dependency evidence disagrees with native ArchUnit violations");
        edges.sort(Comparator.comparing(e -> (String)e.get("description")));
        var output = Map.of("imported_api_classes", api.size(), "suppression_prefixes", exceptions,
            "raw_violations", rawDetails, "violations", checkedDetails, "dependencies", edges,
            "policy", rule.getDescription(), "native_fact_agreement", true);
        Files.writeString(Path.of(args[2]), new GsonBuilder().setPrettyPrinting().create().toJson(output));
        System.out.printf("API classes=%d; raw=%d; after existing exemptions=%d%n",
            api.size(), rawDetails.size(), checkedDetails.size());
    }
}

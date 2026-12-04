import com.sun.source.tree.*;
import com.sun.source.util.*;
import java.nio.file.*;
import java.util.*;
import javax.tools.*;
import com.google.gson.GsonBuilder;

/** Parse the real project's existing policy configuration, not experiment labels. */
public class ExtractExemptions {
    static String constant(ExpressionTree node) {
        if (node instanceof LiteralTree literal) return (String) literal.getValue();
        if (node instanceof BinaryTree binary && node.getKind() == Tree.Kind.PLUS)
            return constant(binary.getLeftOperand()) + constant(binary.getRightOperand());
        throw new IllegalArgumentException("Nonconstant policy setting: " + node);
    }

    public static void main(String[] args) throws Exception {
        var compiler = ToolProvider.getSystemJavaCompiler();
        var values = new ArrayList<String>();
        try (var files = compiler.getStandardFileManager(null, null, null)) {
            var task = (JavacTask) compiler.getTask(null, files, null, List.of("-proc:none"), null,
                files.getJavaFileObjects(Path.of(args[0]).toFile()));
            for (var unit : task.parse()) new TreeScanner<Void, Void>() {
                public Void visitVariable(VariableTree node, Void unused) {
                    if (node.getName().contentEquals("API_PACKAGE_SUPPRESSION_DETAILS")) {
                        var init = (MethodInvocationTree) node.getInitializer();
                        for (var arg : init.getArguments()) values.add(constant(arg));
                    }
                    return super.visitVariable(node, unused);
                }
            }.scan(unit, null);
        }
        if (values.isEmpty()) throw new IllegalStateException("No policy exemptions found");
        Files.writeString(Path.of(args[1]), new GsonBuilder().setPrettyPrinting().create().toJson(values));
        System.out.println("Parsed " + values.size() + " existing exemptions");
    }
}

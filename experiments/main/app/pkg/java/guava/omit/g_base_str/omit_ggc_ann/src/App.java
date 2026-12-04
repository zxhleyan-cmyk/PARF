// Check Guava string splitting, joining, and repetition.
import com.google.common.base.Joiner;
import com.google.common.base.Splitter;
import com.google.common.base.Strings;

public class App {
    public static void main(String[] args) {
        String joined = Joiner.on("|").join(Splitter.on(",").trimResults().split("a, b,c"));
        if (!"a|b|c".equals(joined) || !"xx".equals(Strings.repeat("x", 2))) {
            throw new IllegalStateException("Guava base mismatch: " + joined);
        }
        System.out.println("OK guava_base_strings " + joined);
    }
}

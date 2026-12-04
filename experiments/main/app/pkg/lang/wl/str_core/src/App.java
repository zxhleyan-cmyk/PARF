// Check string capitalization and blank-string detection.
import org.apache.commons.lang3.StringUtils;

public class App {
    public static void main(String[] args) {
        String value = StringUtils.capitalize("proof slice");
        if (!"Proof slice".equals(value) || !StringUtils.isBlank("  ")) {
            throw new IllegalStateException("StringUtils behavior mismatch");
        }
        System.out.println("OK string_core " + value);
    }
}

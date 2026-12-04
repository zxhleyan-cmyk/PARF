// Compute a string's SHA-256 hash and check its hex length.
import com.google.common.hash.Hashing;
import java.nio.charset.StandardCharsets;

public class App {
    public static void main(String[] args) {
        String hash = Hashing.sha256().hashString("para", StandardCharsets.UTF_8).toString();
        if (hash.length() != 64) {
            throw new IllegalStateException("Guava hash mismatch");
        }
        System.out.println("OK guava_hashing " + hash.substring(0, 8));
    }
}

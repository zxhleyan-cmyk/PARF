// Create an immutable pair and check both elements.
import org.apache.commons.lang3.tuple.ImmutablePair;
import org.apache.commons.lang3.tuple.Pair;

public class App {
    public static void main(String[] args) {
        Pair<String, Integer> pair = ImmutablePair.of("left", 7);
        if (!"left".equals(pair.getLeft()) || pair.getRight() != 7) {
            throw new IllegalStateException("Pair behavior mismatch");
        }
        System.out.println("OK tuple_pair " + pair.getLeft() + pair.getRight());
    }
}

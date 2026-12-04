// Create immutable collections and check their set difference.
import com.google.common.collect.ImmutableList;
import com.google.common.collect.ImmutableMap;
import com.google.common.collect.Sets;
import java.util.LinkedHashSet;
import java.util.Set;

public class App {
    public static void main(String[] args) {
        ImmutableList<String> list = ImmutableList.of("a", "b", "c");
        ImmutableMap<String, Integer> map = ImmutableMap.of("a", 1, "b", 2);
        Set<String> input = new LinkedHashSet<>();
        input.add("a");
        input.add("c");
        Set<String> diff = Sets.difference(input, map.keySet());
        if (list.size() != 3 || !diff.contains("c")) {
            throw new IllegalStateException("Guava collect mismatch");
        }
        System.out.println("OK guava_collect_immutable " + diff.iterator().next());
    }
}

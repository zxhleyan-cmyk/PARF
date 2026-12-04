// Declare the Kotlin reflection interface needed for compilation.
package kotlin.reflect;
import java.util.*;
public interface KClass<T> {
    List<KFunction<T>> getConstructors();
}

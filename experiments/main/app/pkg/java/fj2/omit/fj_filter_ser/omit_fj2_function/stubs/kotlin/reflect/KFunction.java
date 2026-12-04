// Declare the Kotlin reflection interface needed for compilation.
package kotlin.reflect;
import java.util.*;
public interface KFunction<T> {
    List<KParameter> getParameters();
}

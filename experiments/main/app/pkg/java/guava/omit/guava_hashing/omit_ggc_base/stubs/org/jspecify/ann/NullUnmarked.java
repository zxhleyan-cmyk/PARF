// Declare the NullUnmarked annotation used during compilation.
package org.jspecify.annotations;
import java.lang.annotation.*;
@Retention(RetentionPolicy.CLASS)
@Target({ElementType.TYPE, ElementType.METHOD, ElementType.CONSTRUCTOR, ElementType.FIELD, ElementType.PARAMETER, ElementType.PACKAGE, ElementType.TYPE_USE})
public @interface NullUnmarked {
    String[] value() default {};
    String explanation() default "";
    String link() default "";
    String replacement() default "";
    String[] imports() default {};
    String allowlistAnnotations() default "";
}

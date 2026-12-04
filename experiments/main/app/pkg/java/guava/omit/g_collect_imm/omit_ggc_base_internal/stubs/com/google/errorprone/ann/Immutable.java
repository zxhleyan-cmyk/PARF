// Declare the Immutable annotation used during compilation.
package com.google.errorprone.annotations;
import java.lang.annotation.*;
@Retention(RetentionPolicy.CLASS)
@Target({ElementType.TYPE, ElementType.TYPE_USE})
public @interface Immutable {
    String[] containerOf() default {};
}

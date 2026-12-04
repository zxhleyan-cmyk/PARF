// Declare the GuardedBy annotation used during compilation.
package com.google.errorprone.annotations.concurrent;
import java.lang.annotation.*;
@Retention(RetentionPolicy.CLASS)
@Target({ElementType.TYPE, ElementType.METHOD, ElementType.CONSTRUCTOR, ElementType.FIELD, ElementType.PARAMETER, ElementType.PACKAGE, ElementType.TYPE_USE})
public @interface GuardedBy {
    String[] value() default {};
    String explanation() default "";
    String link() default "";
    String replacement() default "";
    String[] imports() default {};
    String allowlistAnnotations() default "";
}

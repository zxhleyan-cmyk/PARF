// Declare the RestrictedApi annotation used during compilation.
package com.google.errorprone.annotations;
import java.lang.annotation.*;
@Retention(RetentionPolicy.CLASS)
@Target({ElementType.TYPE, ElementType.METHOD, ElementType.CONSTRUCTOR, ElementType.FIELD})
public @interface RestrictedApi {
    String explanation() default "";
    String link() default "";
    String allowedOnPath() default "";
    String[] allowlistAnnotations() default {};
    String[] allowlistWithWarningAnnotations() default {};
}

// Declare the ReflectionSupport annotation used during compilation.
package com.google.j2objc.annotations;
import java.lang.annotation.*;
@Retention(RetentionPolicy.CLASS)
@Target({ElementType.TYPE, ElementType.METHOD, ElementType.CONSTRUCTOR, ElementType.FIELD, ElementType.PACKAGE})
public @interface ReflectionSupport {
    public enum Level { FULL, NATIVE_ONLY }
    Level value();
}

// Check fraction addition and numeric string parsing.
import org.apache.commons.lang3.math.Fraction;
import org.apache.commons.lang3.math.NumberUtils;

public class App {
    public static void main(String[] args) {
        Fraction fraction = Fraction.getFraction(1, 3).add(Fraction.getFraction(1, 6));
        if (!NumberUtils.isDigits("12345") || fraction.getNumerator() != 1 || fraction.getDenominator() != 2) {
            throw new IllegalStateException("Math behavior mismatch: " + fraction);
        }
        System.out.println("OK math_fraction " + fraction);
    }
}

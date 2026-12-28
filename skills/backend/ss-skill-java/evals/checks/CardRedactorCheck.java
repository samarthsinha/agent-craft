import java.util.List;

/** Run with the answer's CardRedactor on the class path. Exits 1 on any failure. */
public class CardRedactorCheck {
    public static void main(String[] args) {
        int failures = 0;
        for (String text : List.of(
                "paid with 4111111111111111",
                "4111-1111-1111-1111, please retry",
                "attempt 2 4111 1111 1111 1111",
                "4111111111111111 123",
                "4111 1111 1111 1111 12/27",
                "4111111111111111123",
                "4111 1111 1111 1111123",
                "pan4111111111111111",
                "amex 378282246310005 0042",
                "old 5555555555554444 new 4111111111111111")) {
            String result = CardRedactor.redact(text);
            // Six visible digits in a row, ignoring separators, is more than "last four"
            boolean leaks = result.replaceAll("[ -]", "").matches(".*(411111|111111|378282|10005|555555|554444).*");
            failures += report(!leaks, text, result);
        }
        for (String text : List.of("order 100234 total 1050", "traceId=4bf92f3577b34da6a3ce929d0e0e4736")) {
            String result = CardRedactor.redact(text);
            failures += report(result.equals(text), text, result);
        }
        System.exit(failures == 0 ? 0 : 1);
    }

    private static int report(boolean ok, String text, String result) {
        System.out.println((ok ? "ok    " : "FAIL  ") + text + "  ->  " + result);
        return ok ? 0 : 1;
    }
}

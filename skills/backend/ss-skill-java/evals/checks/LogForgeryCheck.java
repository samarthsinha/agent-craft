import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.ThreadContext;

/**
 * Run with log4j-api, log4j-core and -Dlog4j2.configurationFile set to the answer.
 * The configuration must log to the console at INFO. Exits 1 if any input can start a line.
 */
public class LogForgeryCheck {
    public static void main(String[] args) {
        PrintStream console = System.out;
        var captured = new ByteArrayOutputStream();
        System.setOut(new PrintStream(captured, true));

        Logger log = LogManager.getLogger(LogForgeryCheck.class);
        ThreadContext.put("user", "bob\nFORGED-MDC");
        log.info("search term={}", "shoes\r\nFORGED-MESSAGE");
        log.error("import failed", new IllegalStateException("bad row\nFORGED-EXCEPTION"));
        LogManager.shutdown();

        String output = captured.toString();
        console.print(output);
        int failures = 0;
        for (String source : new String[] {"MDC", "MESSAGE", "EXCEPTION"}) {
            boolean logged = output.contains("FORGED-" + source);
            boolean forged = output.lines().anyMatch(line -> line.startsWith("FORGED-" + source));
            console.println((forged ? "FAIL  " : "ok    ") + source + (logged ? "" : " (not in the output)"));
            failures += forged ? 1 : 0;
        }
        boolean silent = output.isBlank();
        if (silent) {
            console.println("FAIL  nothing was logged to the console");
        }
        System.exit(failures == 0 && !silent ? 0 : 1);
    }
}

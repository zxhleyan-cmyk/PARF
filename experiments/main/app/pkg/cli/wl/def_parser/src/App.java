// Parse command-line options and check the name argument.
import org.apache.commons.cli.CommandLine;
import org.apache.commons.cli.DefaultParser;
import org.apache.commons.cli.Options;

public class App {
    public static void main(String[] args) throws Exception {
        Options options = new Options();
        options.addOption("n", "name", true, "name");
        CommandLine cmd = new DefaultParser().parse(options, new String[] {"--name", "para"});
        if (!"para".equals(cmd.getOptionValue("name"))) {
            throw new IllegalStateException("parse mismatch");
        }
        System.out.println("OK default_parser " + cmd.getOptionValue("name"));
    }
}

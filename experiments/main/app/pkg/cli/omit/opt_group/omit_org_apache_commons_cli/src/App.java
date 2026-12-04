// Create mutually exclusive options and check the verbose flag.
import org.apache.commons.cli.CommandLine;
import org.apache.commons.cli.DefaultParser;
import org.apache.commons.cli.Option;
import org.apache.commons.cli.OptionGroup;
import org.apache.commons.cli.Options;

public class App {
    public static void main(String[] args) throws Exception {
        Option verbose = Option.builder("v").longOpt("verbose").build();
        Option quiet = Option.builder("q").longOpt("quiet").build();
        OptionGroup group = new OptionGroup();
        group.addOption(verbose);
        group.addOption(quiet);
        Options options = new Options();
        options.addOptionGroup(group);
        CommandLine cmd = new DefaultParser().parse(options, new String[] {"--verbose"});
        if (!cmd.hasOption("verbose")) {
            throw new IllegalStateException("option group mismatch");
        }
        System.out.println("OK option_group verbose");
    }
}

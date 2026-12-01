import org.thesis.voice.VoiceCore;
import java.nio.file.*;
import java.io.*;
import java.util.*;

public final class CoreTest {
    private static int checks;
    private static void check(boolean value) { ++checks; if (!value) throw new AssertionError("check " + checks); }
    public static void main(String[] args) throws Exception {
        Path root=Path.of(args[0]);
        VoiceCore core=new VoiceCore(Files.newInputStream(root.resolve("grammar.tsv")));
        List<String> phrases=new ArrayList<>();
        for (String row : Files.readAllLines(root.resolve("grammar.tsv"))) {
            if (row.startsWith("#") || row.isEmpty()) continue;
            String[] f=row.split("\t"); phrases.add(f[0]);
            VoiceCore.Command c=core.parse(" \t" + f[0].toUpperCase(Locale.ROOT) + ".\n");
            check(c.intent.name().equals(f[1])); check(c.distanceMm==Integer.parseInt(f[2]));
            check(c.angleDeg==Integer.parseInt(f[3]));
            check(core.parse(f[0]+"!").json().equals(c.json()));
        }
        List<String> rejected=new ArrayList<>(Files.readAllLines(root.resolve("rejected.txt")));
        rejected.addAll(Arrays.asList("", "  ", null, "stop\u0000", "ſtop", "x".repeat(161)));
        for (String a : phrases) for (String b : phrases) {
            rejected.add(a+" and "+b); rejected.add(a+". "+b);
        }
        for (String value : rejected) {
            if (value != null && value.startsWith("#")) continue;
            VoiceCore.Session s=new VoiceCore.Session(core, () -> 0);
            check(s.recognize(value)==null); check(!s.confirm(s.id)); check(s.outputs.isEmpty());
        }
        long[] now={1000};
        VoiceCore.Session s=new VoiceCore.Session(core, () -> now[0]);
        s.recognize("move forward half a meter"); check(s.outputs.isEmpty());
        check(s.confirm(s.id)); check(!s.confirm(s.id)); check(s.outputs.size()==1);
        check(s.outputs.get(0).equals("MOCK_ONLY {\"intent\":\"FORWARD\",\"distance_mm\":500}"));
        s.recognize("go backward two meters"); now[0]+=10000;
        check(!s.confirm(s.id)); check(s.state.equals("TIMED_OUT"));
        s.recognize("go backward two meters"); long old=s.id;
        s.recognize("turn left ninety degrees"); check(!s.confirm(old)); check(!s.confirm(s.id));
        s.recognize("go backward two meters"); old=s.id; s.stop();
        check(!s.confirm(old)); check(s.outputs.get(1).contains("STOP"));
        s.recognize("go backward two meters"); s.recognize("garbage"); check(!s.confirm(s.id));
        s.recognize("go backward two meters"); s.cancel(); check(!s.confirm(s.id));
        s.recognize("go backward two meters"); s.fail("ASR failed"); check(!s.confirm(s.id));
        s.recognize("stop the wheelchair"); check(s.pending==null); check(s.outputs.size()==3);
        try { new VoiceCore.Command(VoiceCore.Intent.FORWARD, 4000, 0); throw new AssertionError(); }
        catch (IllegalArgumentException expected) { ++checks; }
        System.out.println("Java core PASS: " + checks + " checks; " + phrases.size() + " shared grammar rows");
    }
}

package org.thesis.voice;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.function.LongSupplier;

/** Pure Java, no Android dependencies. Same table and normalization as Python. */
public final class VoiceCore {
    public enum Intent { FORWARD, BACKWARD, TURN_LEFT, TURN_RIGHT, STOP }

    public static final class Command {
        public final Intent intent;
        public final boolean continuous;
        public final int angleDeg; // 0 = absent, never sent on wire
        public Command(Intent intent, boolean continuous, int angle) {
            this.intent = intent; this.continuous = continuous; angleDeg = angle;
            validate();
        }
        public void validate() {
            if (intent == null) throw new IllegalArgumentException("unknown intent");
            switch (intent) {
                case FORWARD: case BACKWARD:
                    if (!continuous || angleDeg != 0)
                        throw new IllegalArgumentException("continuous=true required");
                    break;
                case TURN_LEFT: case TURN_RIGHT:
                    if (angleDeg != 90 || continuous) throw new IllegalArgumentException("invalid angle");
                    break;
                case STOP:
                    if (angleDeg != 0 || continuous) throw new IllegalArgumentException("STOP parameters");
                    break;
            }
        }
        public String json() {
            validate();
            return "{\"intent\":\"" + intent + "\"" +
                (continuous ? ",\"continuous\":true" : "") +
                (angleDeg == 0 ? "" : ",\"angle_deg\":" + angleDeg) + "}";
        }
    }

    public static String normalize(String text) {
        if (text == null || text.length() > 160) throw new IllegalArgumentException("invalid length");
        for (char c : text.toCharArray())
            if (c > 127 || (c < 32 && c != '\t' && c != '\r' && c != '\n'))
                throw new IllegalArgumentException("ASCII English only");
        text = text.replaceAll("[ \\t\\r\\n]+", " ").trim().toLowerCase(Locale.ROOT);
        if (text.endsWith(".") || text.endsWith("!")) text = text.substring(0, text.length()-1).trim();
        if (text.isEmpty() || !text.matches("[a-z0-9. ]+")) throw new IllegalArgumentException("invalid characters");
        return text;
    }

    private final Map<String, Command> grammar = new HashMap<>();
    public VoiceCore(InputStream source) throws IOException {
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(source, StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] fields = line.split("\t", -1);
                if (fields.length != 4 || !fields[0].equals(normalize(fields[0])))
                    throw new IOException("invalid grammar row");
                if (!fields[2].equals("0") && !fields[2].equals("1")) throw new IOException("invalid continuous flag");
                Command command = new Command(Intent.valueOf(fields[1]), fields[2].equals("1"), Integer.parseInt(fields[3]));
                if (grammar.put(fields[0], command) != null) throw new IOException("duplicate phrase");
            }
        }
    }
    public Command parse(String text) {
        Command result = grammar.get(normalize(text));
        if (result == null) throw new IllegalArgumentException("not one complete supported command");
        result.validate();
        return result;
    }

    /** Main/UI thread only, monotonic milliseconds; bounded lifetime and no replay. */
    public static final class Session {
        private final VoiceCore parser;
        private final LongSupplier clock;
        public String state = "IDLE", error = "";
        public Command pending;
        public long id, deadline;
        public final List<String> outputs = new ArrayList<>();
        public final List<String> history = new ArrayList<>();
        public Session(VoiceCore parser, LongSupplier clock) { this.parser=parser; this.clock=clock; set("IDLE"); }
        private void set(String next) {
            state=next;
            if (history.size() == 128) history.remove(0);
            history.add(next);
        }
        public void cancel() { pending=null; deadline=0; set("CANCELLED"); }
        public void fail(String message) { cancel(); error=message; set("ERROR"); }
        public void tick() {
            if (pending != null && clock.getAsLong() >= deadline) { cancel(); set("TIMED_OUT"); }
        }
        public Command recognize(String text) {
            cancel(); error=""; set("RECOGNIZED");
            try {
                Command command=parser.parse(text); set("PARSED"); command.validate(); set("VALIDATED");
                if (command.intent == Intent.STOP) stop();
                else { pending=command; ++id; deadline=clock.getAsLong()+10000; set("PENDING_CONFIRMATION"); }
                return command;
            } catch (IllegalArgumentException exc) { error=exc.getMessage(); set("REJECTED"); return null; }
        }
        public boolean confirm(long token) {
            tick();
            if (pending == null) return false;
            if (token != id) { cancel(); set("REJECTED"); return false; }
            Command command=pending; pending=null; deadline=0;
            command.validate(); set("CONFIRMED"); output(command); return true;
        }
        private void output(Command command) {
            // Small local history only. Never transmit or retry.
            if (outputs.size() == 20) outputs.remove(0);
            outputs.add("MOCK_ONLY " + command.json()); set("MOCK_OUTPUT");
        }
        public void stop() { cancel(); output(new Command(Intent.STOP, false, 0)); }
    }
}

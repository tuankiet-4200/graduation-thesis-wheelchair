import org.thesis.voice.*;
import javax.sound.sampled.*;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.concurrent.*;

/** Linux JNI smoke only. Does not exercise Android/AudioRecord/NDK. */
public final class NativeTest {
    public static void main(String[] args) throws Exception {
        float[] pcm;
        try (AudioInputStream input=AudioSystem.getAudioInputStream(new File(args[1]))) {
            byte[] bytes=input.readAllBytes();
            ShortBuffer samples=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();
            pcm=new float[samples.remaining()];
            for (int i=0; i<pcm.length; ++i) pcm[i]=samples.get()/32768.0f;
        }
        NativeWhisper.prepare(args[0]);
        NativeWhisper.setGeneration(1);
        long started=System.nanoTime();
        String text=NativeWhisper.transcribe(args[0], pcm, 1);
        VoiceCore parser=new VoiceCore(Files.newInputStream(Path.of(args[2])));
        VoiceCore.Command command=parser.parse(text);
        if (command.intent != VoiceCore.Intent.FORWARD || !command.continuous) throw new AssertionError(text);
        System.out.println("Linux JNI transcription PASS: " + text + " elapsed_s=" + (System.nanoTime()-started)/1e9);
        try { NativeWhisper.transcribe(args[0], pcm, 0); throw new AssertionError("stale request accepted"); }
        catch (IllegalStateException expected) { }
        try { NativeWhisper.transcribe(args[0], new float[16000], 1); throw new AssertionError("silence accepted"); }
        catch (IllegalStateException expected) { }
        try { NativeWhisper.transcribe(args[0], new float[10], 1); throw new AssertionError("short audio accepted"); }
        catch (IllegalStateException expected) { }
        ExecutorService pool=Executors.newSingleThreadExecutor();
        try {
            Future<String> future=pool.submit(() -> NativeWhisper.transcribe(args[0], pcm, 1));
            Thread.sleep(100);
            NativeWhisper.setGeneration(2);
            try { future.get(10, TimeUnit.SECONDS); throw new AssertionError("cancellation ignored"); }
            catch (ExecutionException expected) {
                if (!(expected.getCause() instanceof IllegalStateException)) throw expected;
            }
        } finally { pool.shutdownNow(); }
        System.out.println("Linux JNI stale/silence/length/in-flight cancellation PASS");
    }
}

import org.thesis.voice.*;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import javax.sound.sampled.*;
/** Retained PCM only; no microphone/network. Device timing is a separate measurement. */
public class PerformanceTest {
    public static void main(String[] args)throws Exception{
        VoiceCore parser=new VoiceCore(Files.newInputStream(Path.of(args[2],"grammar.tsv")));
        NativeWhisper.prepare(args[0]);NativeWhisper.setGeneration(1);
        for(Path p:Files.list(Path.of(args[1])).filter(q->q.toString().endsWith(".wav")).sorted().toList()){
            float[] samples;
            try(AudioInputStream a=AudioSystem.getAudioInputStream(p.toFile())){
                ShortBuffer b=ByteBuffer.wrap(a.readAllBytes()).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();samples=new float[b.remaining()];for(int i=0;i<samples.length;i++)samples[i]=b.get()/32768f;
            }
            if(args.length>3)NativeWhisper.setThreads(Integer.parseInt(args[3]));
            long start=System.nanoTime();String text=NativeWhisper.transcribe(args[0],samples,1);
            String expected=p.getFileName().toString().replaceAll("^[0-9]_","").replace(".wav","");
            String parsed;try{parsed=parser.parse(text).intent.name();}catch(IllegalArgumentException ex){parsed="REJECTED";}
            if(!parsed.equals(expected))System.out.println("SAFE_REJECTION_OR_MISMATCH "+p+":"+text);
            System.out.printf(Locale.ROOT,"%s\t%.3f\t%s%n",expected,(System.nanoTime()-start)/1e6,text);
            if(args.length>3)System.out.println(NativeWhisper.metrics());
        }
    }
}

import org.thesis.voice.NativeWhisper;
/** Exact JNI with a fake decoder result; no recognition/model performance claim. */
public final class SpeechOutputTest {
    public static void main(String[] args){
        float[] pcm=new float[8000];java.util.Arrays.fill(pcm,.1f);
        NativeWhisper.setGeneration(1);NativeWhisper.setThreads(4);
        NativeWhisper.prepare("MOCK_NATURAL");
        if(!NativeWhisper.transcribe("MOCK_NATURAL",pcm,1).equals("Forward"))throw new AssertionError();
        for(String which:new String[]{"MOCK_CAP_PREFIX","MOCK_NO_EOT","MOCK_MULTI","MOCK_EMPTY","MOCK_OVERSIZED"}){
            NativeWhisper.prepare(which);
            try{NativeWhisper.transcribe(which,pcm,1);throw new AssertionError("Unsafe partial decode accepted: "+which);}
            catch(NativeWhisper.UnrecognizedSpeechException expected){}
        }
        NativeWhisper.prepare("MOCK_ENGINE_FAIL");
        try{NativeWhisper.transcribe("MOCK_ENGINE_FAIL",pcm,1);throw new AssertionError();}
        catch(IllegalStateException expected){}
        NativeWhisper.prepare("MOCK_NATURAL");NativeWhisper.setGeneration(2);
        try{NativeWhisper.transcribe("MOCK_NATURAL",pcm,1);throw new AssertionError();}
        catch(IllegalStateException expected){}
        System.out.println("PASS exact JNI: no token-capped/missing-EOT/multisegment/oversized prefix; engine and stale worker remain failures");
    }
}

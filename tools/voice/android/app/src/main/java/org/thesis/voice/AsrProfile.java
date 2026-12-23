package org.thesis.voice;
import java.util.*;
/** Local non-actuating inference selection; never forwards probe text to controller. */
public final class AsrProfile {
    public static final int DEADLINE_MS=2000;
    public static final int[] THREADS={2,4,6};
    private int selected=0; private long best=Long.MAX_VALUE;
    public void measured(int threads,long elapsedMs,boolean recognizedStop){
        if(!Arrays.stream(THREADS).anyMatch(n->n==threads))throw new IllegalArgumentException("thread profile");
        if(recognizedStop&&elapsedMs>=0&&elapsedMs<DEADLINE_MS&&elapsedMs<best){selected=threads;best=elapsedMs;}
    }
    public int selected(){if(selected==0)throw new IllegalStateException("No local speech profile completed within2s; do not listen");return selected;}
    public long measuredMs(){return best;}
}

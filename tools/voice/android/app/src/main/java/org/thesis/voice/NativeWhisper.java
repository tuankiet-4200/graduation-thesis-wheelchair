package org.thesis.voice;

public final class NativeWhisper {
    static { System.loadLibrary("voice_whisper"); }
    public static void ensureLoaded() { }
    public static native void prepare(String modelPath);
    public static native void setThreads(int count);
    public static native String metrics();
    public static native void setGeneration(long generation);
    public static native String transcribe(String modelPath, float[] pcm, long generation);
}

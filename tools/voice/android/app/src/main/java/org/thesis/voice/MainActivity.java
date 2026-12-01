package org.thesis.voice;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.View;
import android.widget.*;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.Arrays;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

/** Foreground-only local mock. No network, Bluetooth, serial or motor interface. */
public final class MainActivity extends Activity {
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final AtomicBoolean recording = new AtomicBoolean(false);
    private volatile long generation;
    private boolean busy, nativeReady, foreground;
    private VoiceCore.Session session;
    private TextView transcript, parsed, state, outputs;
    private Button talk, confirm;
    private EditText textInput;
    private long displayedId;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (16 * getResources().getDisplayMetrics().density);
        layout.setPadding(pad, pad, pad, pad);
        ScrollView scroll = new ScrollView(this); scroll.addView(layout); setContentView(scroll);
        label(layout, "English voice — LOCAL MOCK ONLY\nSTOP does not stop physical hardware.");
        transcript=label(layout, "Transcript: —"); parsed=label(layout, "Parsed: —");
        state=label(layout, "IDLE"); outputs=label(layout, "No mock output");
        try {
            session=new VoiceCore.Session(new VoiceCore(getAssets().open("grammar.tsv")), SystemClock::elapsedRealtime);
        } catch (Exception exc) { state.setText("Grammar error: " + exc.getMessage()); return; }
        try { NativeWhisper.ensureLoaded(); nativeReady=true; }
        catch (LinkageError exc) { session.fail("Native library unavailable; text demo only"); }

        Button stop=button(layout, "STOP (local)");
        stop.setOnClickListener(v -> { invalidate(); session.stop(); parsed.setText("Parsed: STOP"); render(); });
        talk=button(layout, "Hold to talk (English, max 8 seconds)");
        talk.setOnTouchListener((v, event) -> {
            if (event.getActionMasked() == MotionEvent.ACTION_DOWN) { startRecording(); return true; }
            if (event.getActionMasked() == MotionEvent.ACTION_UP) {
                recording.set(false); v.performClick(); return true;
            }
            if (event.getActionMasked() == MotionEvent.ACTION_CANCEL) {
                invalidate(); session.cancel(); render(); return true;
            }
            return true;
        });
        confirm=button(layout, "Confirm displayed command");
        confirm.setOnClickListener(v -> { session.confirm(displayedId); render(); });
        Button cancel=button(layout, "Cancel");
        cancel.setOnClickListener(v -> { invalidate(); session.cancel(); render(); });
        textInput=new EditText(this);
        textInput.setSingleLine(true); textInput.setHint("Text demo: Move forward half a meter.");
        layout.addView(textInput);
        Button parse=button(layout, "Parse text (mock demo)");
        parse.setOnClickListener(v -> {
            invalidate(); session.cancel(); recognized(textInput.getText().toString());
        });
        label(layout, "Model: bundled tiny.en. Offline. A new input, STOP or leaving the app cancels pending confirmation.");
        render();
    }

    private TextView label(LinearLayout layout, String value) {
        TextView view=new TextView(this); view.setText(value); view.setTextSize(17);
        view.setPadding(0, 10, 0, 10); layout.addView(view); return view;
    }
    private Button button(LinearLayout layout, String text) {
        Button button=new Button(this); button.setText(text); layout.addView(button); return button;
    }
    private void invalidate() {
        recording.set(false); ++generation;
        if (nativeReady) NativeWhisper.setGeneration(generation);
    }
    private void render() {
        if (session == null) return;
        session.tick();
        state.setText(session.state + (session.error.isEmpty() ? "" : "\n" + session.error));
        if (confirm != null) {
            confirm.setEnabled(session.pending != null);
            displayedId=session.id;
        }
        if (talk != null) talk.setEnabled(nativeReady && foreground && (!busy || recording.get()));
        outputs.setText(session.outputs.isEmpty() ? "No mock output" : String.join("\n", session.outputs));
    }
    private void recognized(String text) {
        transcript.setText("Transcript: " + text);
        VoiceCore.Command command=session.recognize(text);
        parsed.setText("Parsed: " + (command == null ? "REJECTED" : command.json()));
        render();
    }
    private final Runnable tick = new Runnable() {
        @Override public void run() { if (foreground) { render(); ui.postDelayed(this, 100); } }
    };

    private void startRecording() {
        if (busy || !foreground || !nativeReady) return;
        invalidate(); session.cancel();
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            session.fail("Microphone permission required. Grant permission, then hold the button again.");
            render();
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
            return; // never start automatically after a permission dialog
        }
        final long ticket=generation;
        busy=true; recording.set(true); render();
        // Keep the pressed view enabled until release; the worker cannot be started twice.
        talk.setEnabled(true);
        transcript.setText("Recording English (release to transcribe)…"); parsed.setText("Parsed: —");
        worker.execute(() -> {
            try {
                float[] pcm=capture(ticket);
                recording.set(false);
                if (ticket != generation) return;
                ui.post(() -> {
                    if (ticket == generation) { transcript.setText("Transcribing English offline…"); render(); }
                });
                File model=prepareModel();
                if (ticket != generation) return;
                long started=SystemClock.elapsedRealtime();
                String result=NativeWhisper.transcribe(model.getAbsolutePath(), pcm, ticket);
                long elapsed=SystemClock.elapsedRealtime()-started;
                ui.post(() -> {
                    if (foreground && ticket == generation) {
                        recognized(result);
                        transcript.append("\nASR including model load: " + elapsed + " ms");
                    }
                });
            } catch (Exception | LinkageError exc) {
                ui.post(() -> { if (foreground && ticket == generation) { session.fail(exc.getMessage()); render(); } });
            } finally {
                recording.set(false);
                ui.post(() -> { busy=false; if (foreground) render(); });
            }
        });
    }

    private float[] capture(long ticket) throws Exception {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
            throw new SecurityException("microphone permission revoked");
        int minimum=AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
        if (minimum <= 0) throw new IOException("16000 Hz mono PCM16 unavailable");
        AudioRecord mic=new AudioRecord(MediaRecorder.AudioSource.MIC, 16000,
            AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(minimum, 4096));
        boolean started=false;
        try {
            if (mic.getState() != AudioRecord.STATE_INITIALIZED) throw new IOException("microphone initialization failed");
            mic.startRecording(); started=true;
            if (mic.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) throw new IOException("microphone start failed");
            float[] pcm=new float[128000]; short[] block=new short[1024]; int count=0;
            long deadline=SystemClock.elapsedRealtime()+8000;
            while (recording.get() && ticket == generation && count < pcm.length && SystemClock.elapsedRealtime() < deadline) {
                int n=mic.read(block, 0, Math.min(block.length, pcm.length-count), AudioRecord.READ_NON_BLOCKING);
                if (n < 0) throw new IOException("microphone read failed: " + n);
                for (int i=0; i<n; ++i) pcm[count++]=block[i]/32768.0f;
                if (n == 0) Thread.sleep(10);
            }
            if (ticket != generation) throw new IOException("cancelled");
            if (count < 4000) throw new IOException("hold to talk for at least 0.25 seconds");
            return Arrays.copyOf(pcm, count);
        } finally {
            try { if (started) mic.stop(); } finally { mic.release(); }
        }
    }
    private File prepareModel() throws IOException {
        File destination=new File(getFilesDir(), "ggml-tiny.en.bin");
        // Recopy on each app instance's first run/update using an atomic temporary file.
        if (!modelReady) {
            File temporary=new File(getFilesDir(), "model.tmp");
            try (InputStream source=getAssets().open("models/ggml-tiny.en.bin")) {
                Files.copy(source, temporary.toPath(), StandardCopyOption.REPLACE_EXISTING);
            }
            Files.move(temporary.toPath(), destination.toPath(), StandardCopyOption.REPLACE_EXISTING);
            modelReady=true;
        }
        return destination;
    }
    private boolean modelReady; // worker thread owns this field

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == 1 && session != null) {
            session.cancel();
            if (results.length == 0 || results[0] != PackageManager.PERMISSION_GRANTED)
                session.fail("Microphone permission denied; use text demo or grant it in Settings.");
            else session.error="Permission granted. Hold to talk again.";
            render();
        }
    }

    @Override protected void onResume() { super.onResume(); foreground=true; ui.post(tick); }
    @Override protected void onStop() {
        foreground=false; ui.removeCallbacks(tick); invalidate();
        if (session != null) session.cancel();
        super.onStop();
    }
    @Override protected void onDestroy() {
        invalidate(); worker.shutdown(); ui.removeCallbacks(tick); super.onDestroy();
    }
}

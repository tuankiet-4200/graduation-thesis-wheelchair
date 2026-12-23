#include <jni.h>
#include <whisper.h>
#include <atomic>
#include <chrono>
#include <cmath>
#include <memory>
#include <mutex>
#include <string>
#include <vector>
#include <sstream>
#include "speech_output.h"

static std::atomic<jlong> generation{0};
static std::mutex model_mutex;
static std::unique_ptr<whisper_context, decltype(&whisper_free)> context(nullptr, whisper_free);
static std::string loaded_model;
static std::atomic<int> threads{4};
static std::mutex metrics_mutex;
static std::string metrics="{}";
static void save_metrics(const std::string & value) { std::lock_guard<std::mutex> lock(metrics_mutex); metrics=value; }
using Clock = std::chrono::steady_clock;
struct Request { jlong token; Clock::time_point deadline; };
static bool aborted(void * data) {
    const auto * request = static_cast<Request *>(data);
    return generation.load() != request->token || Clock::now() >= request->deadline;
}
static jstring fail(JNIEnv * env, const char * message) {
    env->ThrowNew(env->FindClass("java/lang/IllegalStateException"), message);
    return nullptr;
}
static jstring reject_speech(JNIEnv * env, const char * message) {
    env->ThrowNew(env->FindClass("org/thesis/voice/NativeWhisper$UnrecognizedSpeechException"), message);
    return nullptr;
}
extern "C" JNIEXPORT void JNICALL
Java_org_thesis_voice_NativeWhisper_setGeneration(JNIEnv *, jclass, jlong token) {
    generation.store(token);
}
extern "C" JNIEXPORT jstring JNICALL
Java_org_thesis_voice_NativeWhisper_transcribe(JNIEnv * env, jclass, jstring path,
                                            jfloatArray audio, jlong token) {
    try {
        save_metrics("{\"phase\":\"input_validation\"}");
        if (!path || !audio) return fail(env, "missing model/audio");
        const jsize count = env->GetArrayLength(audio);
        if (count < 4000 || count > 32000) return fail(env, "audio must be 0.25 to 2 seconds");
        Request request{token, Clock::now() + std::chrono::seconds(2)};
        if (aborted(&request)) return fail(env, "cancelled");
        std::vector<float> pcm(count);
        env->GetFloatArrayRegion(audio, 0, count, pcm.data());
        if (env->ExceptionCheck()) return nullptr;
        double energy = 0;
        for (float sample : pcm) {
            if (!std::isfinite(sample) || std::abs(sample) > 1.0f) return fail(env, "invalid PCM");
            energy += sample * sample;
        }
        if (std::sqrt(energy / count) < 0.001) return fail(env, "silent audio");
        std::lock_guard<std::mutex> lock(model_mutex);
        if (!context) return fail(env, "model not prepared");
        if (aborted(&request)) return fail(env, "cancelled or timed out");
        auto params = whisper_full_default_params(WHISPER_SAMPLING_GREEDY);
        // Complete input is <=2 seconds: 256 encoder tokens span5.12s, not the
        // default1500 tokens/30s. No input truncation and no deadline extension.
        params.audio_ctx = 256;
        // Short complete English commands only. Cap repetitive decoder output,
        // but NEVER authorize from a truncated prefix: require a natural EOT below.
        params.single_segment = true;
        params.max_tokens = speech_output::max_tokens;
        params.greedy.best_of = 1;
        params.temperature = 0.0f;
        params.temperature_inc = 0.0f; // one deterministic decode, no fallback sampling
        params.n_threads = threads.load();
        params.language = "en";
        params.translate = false;
        params.no_context = true;
        params.no_timestamps = true;
        params.print_progress = params.print_realtime = params.print_timestamps = params.print_special = false;
        params.abort_callback = aborted;
        params.abort_callback_user_data = &request;
        whisper_reset_timings(context.get());
        const auto infer_start=Clock::now();
        const int code=whisper_full(context.get(), params, pcm.data(), count);
        const auto * timing=whisper_get_timings(context.get());
        const int segments=whisper_full_n_segments(context.get());
        int output_tokens=0;
        bool complete=false;
        for(int i=0;i<segments;++i){
            const int n=whisper_full_n_tokens(context.get(),i);output_tokens+=n;
            if(i==segments-1 && n>0)complete=whisper_full_get_token_id(context.get(),i,n-1)==whisper_token_eot(context.get());
        }
        std::ostringstream metric;
        metric << "{\"samples\":" << count << ",\"threads\":" << params.n_threads
               << ",\"audio_ctx\":256,\"strategy\":\"greedy1\",\"max_tokens\":" << params.max_tokens
               << ",\"single_segment\":true,\"segments\":" << segments << ",\"output_tokens\":" << output_tokens
               << ",\"natural_eot\":" << (complete?"true":"false") << ",\"code\":" << code
               << ",\"wall_ms\":" << std::chrono::duration<double,std::milli>(Clock::now()-infer_start).count()
               << ",\"encode_ms\":" << timing->encode_ms << ",\"decode_ms\":" << timing->decode_ms
               << ",\"prompt_ms\":" << timing->prompt_ms << ",\"batch_ms\":" << timing->batchd_ms
               << ",\"cancelled\":" << (generation.load()!=token?"true":"false") << "}";
        save_metrics(metric.str());
        if (code != 0 || aborted(&request)) return fail(env, "inference failed, cancelled or timed out");
        if(!speech_output::complete(segments,output_tokens,complete))
            return reject_speech(env,"Incomplete/repetitive speech; no complete command");
        std::string text;
        for (int i = 0; i < whisper_full_n_segments(context.get()); ++i) {
            text += whisper_full_get_segment_text(context.get(), i);
            if (text.size() > 160) return reject_speech(env, "oversized transcript");
        }
        if (text.empty()) return reject_speech(env, "empty transcript");
        return env->NewStringUTF(text.c_str());
    } catch (const std::exception & exc) { return fail(env, exc.what()); }
}

extern "C" JNIEXPORT void JNICALL
Java_org_thesis_voice_NativeWhisper_prepare(JNIEnv * env, jclass, jstring path) {
    if (!path) { fail(env, "missing model"); return; }
    const char * chars = env->GetStringUTFChars(path, nullptr);
    if (!chars) return;
    std::string model(chars); env->ReleaseStringUTFChars(path, chars);
    std::lock_guard<std::mutex> lock(model_mutex);
    if (context && loaded_model == model) return;
    auto config = whisper_context_default_params(); config.use_gpu=false; config.flash_attn=true;
    context.reset(whisper_init_from_file_with_params(model.c_str(), config));
    if (!context) { fail(env, "could not load offline model"); return; }
    loaded_model=model;
}

extern "C" JNIEXPORT void JNICALL
Java_org_thesis_voice_NativeWhisper_setThreads(JNIEnv * env, jclass, jint count) {
    if (count!=2 && count!=4 && count!=6) { fail(env,"threads must be2,4,6"); return; }
    threads.store(count);
}
extern "C" JNIEXPORT jstring JNICALL
Java_org_thesis_voice_NativeWhisper_metrics(JNIEnv * env, jclass) {
    std::lock_guard<std::mutex> lock(metrics_mutex); return env->NewStringUTF(metrics.c_str());
}

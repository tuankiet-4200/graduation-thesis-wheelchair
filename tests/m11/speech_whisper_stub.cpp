// Exact JNI output/failure tests, no model/audio/network/hardware implementation.
#include <whisper.h>
#include <cassert>
#include <string>
struct whisper_context {};
static whisper_context ctx;
static std::string which;
static whisper_timings timings{};
whisper_context_params whisper_context_default_params(){return whisper_context_params{};}
whisper_context * whisper_init_from_file_with_params(const char *path,whisper_context_params){which=path;return &ctx;}
void whisper_free(whisper_context *){}
whisper_full_params whisper_full_default_params(whisper_sampling_strategy){return whisper_full_params{};}
void whisper_reset_timings(whisper_context *){}
whisper_timings * whisper_get_timings(whisper_context *){return &timings;}
int whisper_full(whisper_context *,whisper_full_params p,const float *,int){
    assert(p.single_segment && p.max_tokens==16 && p.audio_ctx==256 && p.n_threads==4);
    assert(p.temperature_inc==0 && p.no_context && p.no_timestamps && p.abort_callback);
    return which=="MOCK_ENGINE_FAIL"?-9:0;
}
int whisper_full_n_segments(whisper_context *){return which=="MOCK_MULTI"?2:which=="MOCK_EMPTY"?0:1;}
int whisper_full_n_tokens(whisper_context *,int){return which=="MOCK_CAP_PREFIX"?17:3;}
whisper_token whisper_token_eot(whisper_context *){return 50256;}
whisper_token whisper_full_get_token_id(whisper_context *,int,int token){return which!="MOCK_CAP_PREFIX"&&which!="MOCK_NO_EOT"&&token==2?50256:1;}
const char * whisper_full_get_segment_text(whisper_context *,int){
    static const std::string oversized(161,'x');
    return which=="MOCK_OVERSIZED"?oversized.c_str():"Forward";
}

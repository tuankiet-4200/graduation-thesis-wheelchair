#pragma once
namespace speech_output {
// Existing <=2s utterances, maximum phrase in the shared table is three words.
// Include punctuation +EOT margin; cap hits are rejected, never truncated commands.
constexpr int max_tokens=16;
inline bool complete(int segments,int tokens,bool natural_eot) {
    return segments==1 && tokens>0 && tokens<=max_tokens && natural_eot;
}
}

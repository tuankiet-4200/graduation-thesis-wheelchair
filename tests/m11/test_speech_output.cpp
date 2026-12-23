#include "../../tools/voice/android/app/src/main/cpp/speech_output.h"
#include <cassert>
#include <cstdio>
int main(){
    // Natural EOS is mandatory. A token-capped "Forward..." prefix must never
    // reach the whole-utterance grammar, even if its visible prefix is a command.
    assert(speech_output::complete(1,3,true));
    assert(speech_output::complete(1,16,true));
    assert(!speech_output::complete(1,16,false));
    assert(!speech_output::complete(1,17,false));
    assert(!speech_output::complete(1,17,true));
    assert(!speech_output::complete(2,4,true));
    assert(!speech_output::complete(0,0,false));
    assert(!speech_output::complete(1,0,true));
    puts("PASS output bound: natural EOT/full segment only; no truncated command prefix");
}

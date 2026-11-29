#include "prefault_trace.h"
#include <stdio.h>
int main(void)
{
    unsigned side_effect=0;
    PFT_CALL(++side_effect; pft_event(0,0,0));
    PFT_INIT(++side_effect);
    if(side_effect) return 1;
    puts("RESULT: pre-fault trace OFF eliminates hooks and argument side effects PASS");
    return 0;
}

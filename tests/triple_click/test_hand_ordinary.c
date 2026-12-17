/* Exercise the actual candidate Hand loop with retained ordinary V2 IO cases. */
#define main retained_main
#include "../icr_lite/test_hand_rf_app.c"
#undef main
bool rl_idle(void){return true;}
int main(int argc,char **argv){return retained_main(argc,argv);}

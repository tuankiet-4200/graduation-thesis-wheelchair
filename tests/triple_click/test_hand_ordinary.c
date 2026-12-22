/* Exercise the actual candidate Hand loop with retained ordinary V2 IO cases. */
#define main retained_main
#include "../icr_lite/test_hand_rf_app.c"
#undef main
bool rl_idle(void){return true;}
#ifdef CONFIG_HAND_MANUAL_CALIBRATION
void mpu6050_calibration_control(uint32_t generation,uint8_t action,bool permitted,uint32_t started,uint32_t now)
{
    (void)generation;(void)permitted;(void)started;(void)now;
    assert(action==HC_CAL_NONE || action==HC_CAL_CANCEL); /* Ordinary HAND must not launch calibration. */
}
#endif
int main(int argc,char **argv){return retained_main(argc,argv);}

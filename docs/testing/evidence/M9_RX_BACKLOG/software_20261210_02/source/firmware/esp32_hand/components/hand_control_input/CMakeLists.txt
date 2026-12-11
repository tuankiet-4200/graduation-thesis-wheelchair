idf_component_register(SRCS "hand_control_input.c" "hand_button.c"
                       INCLUDE_DIRS "include" "../../../common/input"
                       REQUIRES hand_gesture hand_policy)

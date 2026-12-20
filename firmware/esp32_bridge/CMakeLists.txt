cmake_minimum_required(VERSION 3.16)
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../esp32_components/icr"
                         "${CMAKE_CURRENT_LIST_DIR}/../esp32_components/espnow_bench"
                         "${CMAKE_CURRENT_LIST_DIR}/../esp32_components/espnow_link"
                         "${CMAKE_CURRENT_LIST_DIR}/../esp32_components/gesture_observation"
                         "${CMAKE_CURRENT_LIST_DIR}/../esp32_components/ap_sta")
option(VPD_DIAGNOSTICS "Bounded read-only Voice per-hop observer" OFF)
if(VPD_DIAGNOSTICS)
    add_compile_definitions(VPD_ENABLED=1)
endif()
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(wheelchair_bridge_m4_1)

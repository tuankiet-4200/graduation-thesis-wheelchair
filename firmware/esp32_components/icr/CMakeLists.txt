set(ICR "${CMAKE_CURRENT_LIST_DIR}/../../common/icr")
idf_component_register(SRCS "${ICR}/icr.c" INCLUDE_DIRS "${ICR}" "../../common/input" REQUIRES protocol)

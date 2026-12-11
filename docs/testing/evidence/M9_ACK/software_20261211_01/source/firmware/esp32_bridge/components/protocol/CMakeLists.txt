# Build the reviewed M1 source directly; never copy or fork its wire codec.
set(M1 "${CMAKE_CURRENT_LIST_DIR}/../../../common/protocol")
idf_component_register(SRCS "${M1}/protocol.c" "${M1}/cobs.c" "${M1}/uart_parser.c"
                       INCLUDE_DIRS "${M1}")

#ifndef WHEELCHAIR_RUNTIME_PROFILE_H
#define WHEELCHAIR_RUNTIME_PROFILE_H
#ifndef STM32_ICR_MOTION
#define STM32_ICR_MOTION 0
#endif
#ifndef B2_ALLOW_VM
#define B2_ALLOW_VM 0
#endif
#if STM32_ICR_MOTION && !STM32_ICR_RUNTIME
#error B2_requires_ICR_runtime
#endif
#ifndef STM32_ICR_RUNTIME
#define STM32_ICR_RUNTIME 0
#endif
#if STM32_ICR_RUNTIME && (STM32_DEMO_RUNTIME || STM32_M9_LOCAL_ACK || STM32_M9_M2_DIAGNOSTICS)
#error ICR_is_exclusive_of_legacy_runtime
#endif
#ifndef STM32_DEMO_RUNTIME
#define STM32_DEMO_RUNTIME 0
#endif
#ifndef STM32_M9_LOCAL_ACK
#define STM32_M9_LOCAL_ACK 0
#endif
#ifndef STM32_M9_RX_CHECKPOINTS
#define STM32_M9_RX_CHECKPOINTS 0
#endif
#ifndef STM32_M9_M2_DIAGNOSTICS
#define STM32_M9_M2_DIAGNOSTICS 0
#endif
#if STM32_M9_M2_DIAGNOSTICS != 0 && STM32_M9_M2_DIAGNOSTICS != 1
#error M9_M2_diagnostics_must_be_0_or_1
#endif
#if STM32_M9_M2_DIAGNOSTICS && (!STM32_DEMO_RUNTIME || !STM32_M9_LOCAL_ACK || !SF_ACK_DIAGNOSTICS)
#error M9_M2_diagnostics_require_M9_ACK_diagnostics
#endif
#ifndef SF_ACK_DIAGNOSTICS
#define SF_ACK_DIAGNOSTICS 0
#endif
#if SF_ACK_DIAGNOSTICS != 0 && SF_ACK_DIAGNOSTICS != 1
#error ACK_diagnostics_must_be_0_or_1
#endif
#if SF_ACK_DIAGNOSTICS && (!STM32_DEMO_RUNTIME || !STM32_M9_LOCAL_ACK)
#error ACK_diagnostics_require_inhibited_M9_Demo_profile
#endif
#if STM32_M9_RX_CHECKPOINTS != 0 && STM32_M9_RX_CHECKPOINTS != 1
#error M9_RX_CHECKPOINTS_must_be_0_or_1
#endif
#if STM32_M9_RX_CHECKPOINTS && (!STM32_DEMO_RUNTIME || !STM32_M9_LOCAL_ACK)
#error M9_RX_CHECKPOINTS_requires_inhibited_M9_Demo_profile
#endif
#if STM32_M9_LOCAL_ACK && !STM32_DEMO_RUNTIME
#error M9_ACK_requires_inhibited_Demo_runtime
#endif
#if STM32_DEMO_RUNTIME != 0 && STM32_DEMO_RUNTIME != 1
#error STM32_DEMO_RUNTIME_must_be_0_or_1
#endif
#if STM32_DEMO_RUNTIME
#if STM32_UART_DIAGNOSTIC_MODE || STM32_UART_PROFILE || STM32_PREFAULT_TRACE || STM32_RX_BACKLOG_TRACE
#error Demo_Comm_requires_runtime_mode0_and_all_optional_profilers_OFF
#endif
#endif
#endif

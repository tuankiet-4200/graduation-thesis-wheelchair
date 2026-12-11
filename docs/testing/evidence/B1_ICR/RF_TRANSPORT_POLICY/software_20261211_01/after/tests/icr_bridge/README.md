# Actual ICR Bridge entry-point host tests

`make -C tests/icr_bridge test sanitize` compiles the real `app_icr.c` with
bounded fake UART/ESP-NOW/clock APIs and the real ICR codec/parser/forwarder.
No serial, USB, target memory or hardware access occurs.

Fifteen distinct cases cover stable traffic, session synchronization, stale/
duplicate rejection and each LINK_FAULT generation group. UART queue/event/API/
residence/read/frame/partial failure, RF schema/unhealthy transport and short/
broken TX remain latched. First reason is preserved over subsequent errors;
console diagnostics occur once after LINK_FAULT UART completion, or after the
unchanged200ms safety timeout bound if UART itself cannot send the notification.
`notified=1` means local UART TX complete; it is not an STM32 application ACK.

Fixtures use synthetic milliseconds and fake peripheral events. They verify
software branches and log ordering, not actual radio timing or electrical UART
faults. The separate actual RF adapter tests in `tests/icr` reproduce the49/50ms
callback deadline bug and preserve genuine timeout/loss validation.

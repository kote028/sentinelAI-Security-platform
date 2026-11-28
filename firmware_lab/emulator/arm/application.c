#include "uart.h"

/* Linked at a fixed executable address in the educational board memory map. */
__attribute__((section(".entry"), noreturn))
void firmware_main(void) {
    uart_write("SentinelAI application: telemetry ready\n");
    for (;;) { __asm volatile("wfi"); }
}

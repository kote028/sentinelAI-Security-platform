#include <stdio.h>
#include <string.h>

/* Review fixture. A device label comes from the caller. */
void report_device(const char *label) {
    char display[24];
    strcpy(display, label);
    printf(display);
}

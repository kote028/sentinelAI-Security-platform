#include <stdio.h>

int report_device(const char *label) {
    if (label == NULL) return -1;
    char display[24];
    int used = snprintf(display, sizeof display, "%s", label);
    if (used < 0 || (size_t)used >= sizeof display) return -1;
    return puts(display);
}

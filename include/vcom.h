// vcom.h: the ULP program that toggles the display's EIN pin (src/vcom.c).
#pragma once
#include <stdint.h>

void vcom_start(void);
uint32_t vcom_ticks(void);   // toggles so far, two per second
int vcom_level(void);        // actual level on the EIN pin

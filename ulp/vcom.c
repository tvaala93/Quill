// ulp/vcom.c: runs on the ULP RISC-V every 500 ms,
// whether the main CPU is awake or in deep sleep.
#include <stdint.h>
#include "ulp_riscv_gpio.h"
#include "board.h"      // PIN_DISP_EIN

volatile uint32_t level;
volatile uint32_t ticks;   // read by the self-test as ulp_ticks

int main(void)
{
    level ^= 1;
    ulp_riscv_gpio_output_level((gpio_num_t)PIN_DISP_EIN, level);
    ticks++;
    return 0;                         // halt until next wake
}

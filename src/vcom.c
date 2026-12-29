// src/vcom.c: loads and starts the ULP program in ulp/vcom.c.
// It stays in src/ because the ULP binary is embedded by src/CMakeLists.txt.
#include "driver/rtc_io.h"
#include "esp_err.h"
#include "esp_rom_sys.h"
#include "ulp_riscv.h"
#include "ulp_common.h"
#include "ulp_main.h"   // generated: ULP variables as ulp_<name>
#include "board.h"
#include "vcom.h"

extern const uint8_t ulp_main_bin_start[] asm("_binary_ulp_main_bin_start");
extern const uint8_t ulp_main_bin_end[]   asm("_binary_ulp_main_bin_end");

// The ULP toggles EIN every 500 ms (1 Hz), awake or in deep sleep.
void vcom_start(void)
{
    ulp_riscv_timer_stop();     // it may still run from before a reset
    esp_rom_delay_us(1000);     // let a pass in progress finish
    ESP_ERROR_CHECK(rtc_gpio_init(PIN_DISP_EIN));
    ESP_ERROR_CHECK(rtc_gpio_set_direction(PIN_DISP_EIN,
                                           RTC_GPIO_MODE_INPUT_OUTPUT));
    ESP_ERROR_CHECK(ulp_riscv_load_binary(ulp_main_bin_start,
                    ulp_main_bin_end - ulp_main_bin_start));
    ESP_ERROR_CHECK(ulp_set_wakeup_period(0, 500 * 1000));  // us
    ESP_ERROR_CHECK(ulp_riscv_run());
}

uint32_t vcom_ticks(void)
{
    return *(volatile uint32_t *)&ulp_ticks;
}

int vcom_level(void) { return (int)rtc_gpio_get_level(PIN_DISP_EIN); }

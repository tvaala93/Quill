// src/main.c: boot, then hand off to the app manager.
// Keep this file short. Real work lives in lib/.
#include <stdio.h>
#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "apps.h"
#include "audio_out.h"
#include "display.h"
#include "toolbox.h"
#include "vcom.h"

static const char *TAG = "quill";

// After a microSD update the bootloader runs the new version on trial.
// Reaching this point proves it boots, so keep it.
static void keep_this_version(void)
{
    esp_ota_img_states_t state;
    const esp_partition_t *self = esp_ota_get_running_partition();
    if (esp_ota_get_state_partition(self, &state) == ESP_OK &&
        state == ESP_OTA_IMG_PENDING_VERIFY)
        esp_ota_mark_app_valid_cancel_rollback();
}

void app_main(void)
{
    const esp_app_desc_t *app = esp_app_get_description();
    ESP_LOGI(TAG, "Quill %s", app->version);

    // Boot order (docs/ARCHITECTURE.md, sections 4 and 7).
    audio_out_safe();                  // 1. audio rail and amp off
    esp_err_t lcd = display_init();    // 2. DISP low, all-clear
    vcom_start();                      // 3. VCOM, then DISP high
    if (lcd == ESP_OK) {
        char version[48];
        snprintf(version, sizeof version, "Version %s", app->version);
        tb_draw_splash(version);
        display_flush(tb_buffer());
        display_on();
    } else {
        ESP_LOGE(TAG, "Display setup failed: %s", esp_err_to_name(lcd));
    }

    // Both return once their first screen is up and their tasks run. The
    // board test runs after Cmd+Shift+B, or if the display setup failed.
    if (shell_wants_board_test() || lcd != ESP_OK) bringup_start(lcd);
    else shell_start();
    keep_this_version();
}

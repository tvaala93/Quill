// board.h: TypeWriter rev 1 pin map, as built (checked against
// TypeWriter.net, December 14, 2026).
//
// Plain integers only, with no ESP-IDF headers, so this file can be
// included by the main firmware, the ULP program, and native tests.
// A board respin should only change this file and lib/hal/.
#pragma once

// I2C bus 0: TCA9555 keyboard expander (U1)
#define PIN_I2C_SDA       16
#define PIN_I2C_SCL       15
#define PIN_KEY_INT        6   // ~I2C_INT, active low, R10 100K pull-up
#define TCA9555_ADDR    0x20   // A2, A1, A0 all tied to GND

// Sharp LS027B7DH01 memory LCD (J1)
#define PIN_DISP_CLK      14
#define PIN_DISP_DI       21
#define PIN_DISP_CS       47   // active high, R12 100K pull-down
#define PIN_DISP_EIN       4   // VCOM toggle, owned by the ULP
#define PIN_DISP_ON        5   // DISP: high shows the image

// microSD (J5), SDMMC 4-bit
#define PIN_SD_CLK        41
#define PIN_SD_CMD        42
#define PIN_SD_D0         40
#define PIN_SD_D1         39
#define PIN_SD_D2          1
#define PIN_SD_D3          2
#define PIN_SD_DET        38   // DET_B card detect
#define PIN_SD_GATE       48   // Q2 gate: low powers the card

// Audio: PCM5102A (U4), LM4811 (U6), RT9080 DAC rail (U7)
#define PIN_I2S_BCLK      10
#define PIN_I2S_LRCK       8
#define PIN_I2S_DOUT       9
#define PIN_DAC_MUTE      18   // XSMT, ~MUTE, R26 100K pull-down
#define PIN_DAC_EN        17   // U7 enable, R35 100K pull-down
#define PIN_AMP_SHDN      12   // AMP net, active high, R11 100K pull-up
#define PIN_AMP_UPDN      11
#define PIN_AMP_CLK       13

// Power
#define PIN_BATT_ADC       7   // BATT_LVL, 1M/1M divider from VDC
#define PIN_USB_PWR        3   // VBUS through R37/R36 100K/100K (strapping pin)

// Buttons, USB, and UART
#define PIN_BOOT           0
#define PIN_USB_DN        19
#define PIN_USB_DP        20
#define PIN_UART_TX       43   // J4
#define PIN_UART_RX       44   // J4

// Off-limits: 35-37 (octal PSRAM). Unused strapping pins: 45, 46.

// Keyboard matrix as built (see docs/ARCHITECTURE.md section 6)
#define KEY_COLS_USED      7   // COL0-COL6; COL7 is free
#define KEY_COL_JOYSTICK   5
#define KEY_COL_WHEEL      6

/* pins.h — GENERATED FILE, DO NOT EDIT.
 * Source: hardware/kicad/pin_assignments.csv (Rev C, released 2026-12-19)
 * Regenerate: python3 scripts/gen_pins_header.py
 *
 * ASIF | HANDHELD V1 — ESP32 38-pin DevKit carrier pin map.
 */
#pragma once

#include <stdint.h>

/* ---- ESP32 module nets (J2) -------------------------------------------- */
#define PIN_ESP_RX             16u  /* J2 GPIO16 -> ESP_RX */
#define PIN_ESP_TX             17u  /* J2 GPIO17 -> ESP_TX */
#define PIN_EXP_GPIO14         14u  /* J2 GPIO14 -> EXP_GPIO14 */
#define PIN_EXP_GPIO4          4u  /* J2 GPIO4 -> EXP_GPIO4 */
#define PIN_EXP_IN36           36u  /* J2 VP_GPIO36 -> EXP_IN36 */
#define PIN_EXP_IN39           39u  /* J2 VN_GPIO39 -> EXP_IN39 */
#define PIN_FAN_GATE_CTRL      26u  /* J2 GPIO26 -> FAN_GATE_CTRL */
#define PIN_I2C_SCL            22u  /* J2 GPIO22 -> I2C_SCL */
#define PIN_I2C_SDA            21u  /* J2 GPIO21 -> I2C_SDA */
#define PIN_JOY_L_X            32u  /* J2 GPIO32 -> JOY_L_X */
#define PIN_JOY_L_Y            33u  /* J2 GPIO33 -> JOY_L_Y */
#define PIN_JOY_R_X            34u  /* J2 GPIO34 -> JOY_R_X */
#define PIN_JOY_R_Y            35u  /* J2 GPIO35 -> JOY_R_Y */
#define PIN_PI_ENABLE          25u  /* J2 GPIO25 -> PI_ENABLE */
#define PIN_POWER_KEY          27u  /* J2 GPIO27 -> POWER_KEY */
#define PIN_SD_CS              13u  /* J2 GPIO13 -> SD_CS */
#define PIN_SD_MISO            19u  /* J2 GPIO19 -> SD_MISO */
#define PIN_SD_MOSI            23u  /* J2 GPIO23 -> SD_MOSI */
#define PIN_SD_SCK             18u  /* J2 GPIO18 -> SD_SCK */

/* ---- Raspberry Pi BCM reference (J1) — Pi-side software only ----------- */
#define PI_PIN_MOSI        10u
#define PI_PIN_MISO        9u
#define PI_PIN_SCLK        11u
#define PI_PIN_CS          8u
#define PI_PIN_RESET       24u
#define PI_PIN_DC          25u
#define PI_PIN_BACKLIGHT   23u   /* active-LOW: 0 = backlight on (Rev C Q2 net) */
#define PI_PIN_I2S_BCLK    18u
#define PI_PIN_I2S_LRCLK   19u
#define PI_PIN_I2S_DOUT    21u
#define PI_PIN_UART_TX     14u
#define PI_PIN_UART_RX     15u

/* ---- MCP23017 (U1) button map, I2C address 0x20 (A0-A2 = GND) --------- */
#define MCP23017_ADDR      0x20
#define MCP_BTN_UP_BIT     0   /* GPA0 */
#define MCP_BTN_DOWN_BIT   1   /* GPA1 */
#define MCP_BTN_LEFT_BIT   2   /* GPA2 */
#define MCP_BTN_RIGHT_BIT  3   /* GPA3 */
#define MCP_BTN_A_BIT      4   /* GPA4 */
#define MCP_BTN_B_BIT      5   /* GPA5 */
#define MCP_BTN_X_BIT      6   /* GPA6 */
#define MCP_BTN_Y_BIT      5   /* GPB5 */
#define MCP_BTN_START_BIT  0   /* GPB0 */
#define MCP_BTN_SELECT_BIT 1   /* GPB1 */
#define MCP_BTN_MENU_BIT   2   /* GPB2 */
#define MCP_BTN_L3_BIT     3   /* GPB3 */
#define MCP_BTN_R3_BIT     4   /* GPB4 */
#define MCP_PORT_A         0x12  /* GPIOA register */
#define MCP_PORT_B         0x13  /* GPIOB register */

/* ---- Board-level constants -------------------------------------------- */
#define ESP_ADC_JOY_L_X    32   /* ADC1_CH4 */
#define ESP_ADC_JOY_L_Y    33   /* ADC1_CH5 */
#define ESP_ADC_JOY_R_X    34   /* ADC1_CH6 (input-only) */
#define ESP_ADC_JOY_R_Y    35   /* ADC1_CH7 (input-only) */

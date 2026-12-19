# Asif | Handheld V1 • Rev C
Routed engineering preview. Do not fabricate or power.
Two layers, minimum trace 0.16 mm and clearance 0.15 mm. These rules changed from V1. Confirm fabrication tolerances. See erc.txt and drc.txt for checks and exclusions. Passive schematic pins limit electrical validation. USB data uses opposite layers without controlled impedance. Review return paths, antenna keepouts, voltage drop and thermal/current limits. Firmware is required.
Open Pin_Guide.html offline. Pad_locations.csv uses the front view for both sides. No joystick screw locations assumed.

1. Extract the entire ZIP to a folder. Do not separate the symbol/footprint library files.
2. Open `Handheld_V1.kicad_pro` with KiCad 10.
3. Open the schematic editor or PCB editor from the project manager.
4. F.svg and B.svg show routed review views.
5. See `pin_assignments.csv` for all connector/IC pin assignments, `BOM_draft.csv` for the draft carrier-board parts, and `Handheld_V1_schematic.pdf` for a zoomable schematic preview.

## Confirmed architecture

- Raspberry Pi Zero 2 W: Linux, retro emulation, 2.4-inch SPI TFT and mono I2S audio, USB host.
- Existing ESP32-WROOM-32 38-pin DevKit: joystick analog inputs, button scanning, independent SD card, battery telemetry and fan control.
- UART between the processors. TXU0202 is included to avoid back-powering the other processor through the UART when one of its rails is off.
- Two analog KY-023 joysticks, four D-pad buttons, ABXY, Start, Select, Menu, and one momentary power button. Both joystick clicks are mapped as L3/R3.
- MCP23017 GPIO expander handles thirteen active-low controls at address 0x20; firmware enables input pull-ups. The power button is separate on an ESP32 RTC-capable GPIO.
- SPI SD adapter on ESP32. The non-working SD socket on the TFT is intentionally left disconnected.
- The seven-pin SmartElex MAX98357A plugs onto the carrier. The single external speaker plugs into the amplifier's own speaker terminal; neither speaker terminal is board ground. Speaker impedance and rating are pending.
- Two-wire 5V fan with on/off temperature control and manual override. Actual speed control is not assumed.
- Pi and ESP32 use separately managed branches from one regulated 5V power system. The external USB-C charging port belongs to the protected power manager. The user wants to play while charging and aims for 4–5 hours of runtime.

## Power architecture boundary

The PCB draft intentionally contains **no raw LiPo terminals, charger IC, battery pack assembly, or bare-cell charging circuit**.
A finished protected power manager that supports the required regulated 5V output, controlled Pi branch, and operating while charging must be selected and reviewed before the design is finished. Use a compatible finished battery system and adult supervision for power system integration.

The J8/J9/J10 interfaces are provisional definitions for the external manager, not the pinout of a selected product.
J11 reserves a 3.3V I2C telemetry connection for a compatible battery percentage source; the exact gauge and power manager are pending. A gauge is not installed on the draft PCB. Do not attach a raw cell to this connector.
The Pi is shut down cleanly in software before the external manager disables its switched supply; unlike the ESP32, the Pi does not have a general-purpose deep-sleep mode equivalent to ESP32 deep sleep. The ESP32 can monitor a power-key wake event while in standby. The required firmware has not been written.
JP1 is a removable ESP32 supply isolation shunt. Programming power isolation must be verified for the real DevKit revision; do not power the board simultaneously through multiple unverified inputs.

The Pi documentation recommends a 5V 2.5A supply for the Zero series; that is a supply rating, not a measured operating current. The shared power budget also has to include the ESP32, amplifier, display, SD adapter, fan and USB peripherals. Runtime target and battery capacity remain estimates until the assembled electronics are characterized.

## Mechanical placement

- Provisional carrier outline: **184 x 102 mm** (including chamfered corners). This is a starting layout, not the final size; the enclosure is to be made after PCB fit is confirmed.
- Display, joystick modules and control switches face the user. Pi, ESP32, SD card adapter, amplifier and the small support parts are on the back.
- Plug-in module footprints in `Handheld.pretty` include representative header positions and clearance outlines. They are deliberately marked DRAFT.
- ESP32 reference spacing: 25.4 mm between header rows, 2.54 mm pitch. Some 38-pin clones have different spacing; measure the real board.
- Display reference module: approximately 77.18 x 42.72 mm; 14-pin header. Joystick board reference: approximately 34 x 26 mm plus header clearance. SD adapter approximately 42 x 24 mm. SmartElex amplifier uses a 25 x 25 mm clearance reservation only; this is not a verified board dimension.
- The button footprints are provisional four-hole tactile-switch footprints; determine whether appropriate individual receptacles/carriers can securely hold the actual switches, if removable buttons are required. Do not assume the bare switch legs fit an ordinary 2.54 mm strip.
- Module standoffs, mounting holes, right-angle socket types, exact USB connector orientation/outlet, antenna clearance and access to the Pi's microSD slot need physical confirmation. The board outline has not been drilled for mounting hardware.
- Pi USB host data comes from the Pi micro-USB OTG data connector over a short fitted internal harness to J14 and the board USB-A receptacle, not through the 40-pin GPIO header. Verify connector strain relief, USB routing and ESD before release.

## Remaining work prior to manufacture

- Select a compatible fully protected power system; verify its interface, current capability, standby consumption and safe charge/use behavior.
- Measure the actual ESP32 row spacing, TFT mounting coordinates and connector geometry, joystick and SD module mounting/connector locations, fan dimensions/current and speaker impedance/power.
- Confirm the Pi header/socket orientation, module clearance, ESP32/Raspberry Pi antenna keep-outs, and whether the button modules can be removed reliably.
- Verify the TFT LED pin current and backlight control polarity, speaker fit, I2C pull-up loading, MOSFETs and power connector ratings. The draft backlight high-side switch uses the Pi 3.3V domain; adjust after LED input characterization.
- Review the USB ESD/impedance layout, power distribution, decoupling, ground planes and all copper routing using actual parts. Add required mounting holes and final markings.
- Perform schematic electrical review, ERC/DRC and independent layout review before generating any fabrication outputs. The custom module symbols are primarily pin maps, so they are not a substitute for electrical validation.
- Create Raspberry Pi display, I2S audio and UART/gamepad software plus ESP32 firmware, fan control, power sequencing and battery telemetry.
- Bring up the logic with a suitable regulated external supply before battery integration.

## Reference documentation

- [Raspberry Pi Zero 2 W product brief](https://pip-assets.raspberrypi.com/categories/584-raspberry-pi-zero-2-w/documents/RP-008359-DS-1-raspberry-pi-zero-2-w-product-brief.pdf)
- [Raspberry Pi recommended supplies](https://www.raspberrypi.com/documentation/computers/getting-started.html)
- [Raspberry Pi UART documentation](https://www.raspberrypi.com/documentation/computers/configuration.html)
- [Broadcom peripheral GPIO functions](https://www.raspberrypi.com/app/uploads/2012/02/BCM2835-ARM-Peripherals.pdf)
- [Espressif ESP32-DevKitC guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html)
- [Espressif reference mechanical drawing](https://dl.espressif.com/dl/schematics/esp32_devkitc_v4_dimensions.pdf)
- [ILI9341 MSP240x module](https://www.lcdwiki.com/2.4inch_SPI_Module_ILI9341_SKU:MSP2402)
- [Joystick module reference](https://www.fabian.com.mt/viewer/39716/pdf.pdf)
- [SD adapter reference](https://www.wiltronics.com.au/wp-content/uploads/datasheets/ARD2-2096%20Data%20Sheet.pdf)
- [SmartElex MAX98357A manual](https://robu-prod-media.s3.ap-south-1.amazonaws.com/uploads/2025/01/SmartElex-I2S-Audio-Breakout-%E2%80%93-MAX98357A.pdf)
- [Microchip MCP23017 data sheet](https://ww1.microchip.com/downloads/en/DeviceDoc/20001952C.pdf)
- [TI TXU0202 data sheet](https://www.ti.com/lit/ds/symlink/txu0202.pdf)

Reference module dimensions identify a likely form factor, not proof of a physical match. All engineering decisions marked provisional must be reviewed before making a board.
## Rev C changes
- J6 rotated 180 degrees relative to Rev B. The six-pin header moved to the inboard side; the card opening is at the board edge, approximately 0.5 mm inside the nominal carrier outline. Confirm the exact module against this placement before ordering.
- All through-hole pads, including socket headers, are labeled on both faces. The 12 crowded SMD pads listed below use fabrication-layer reference/pin markings. Full names and nets for all pins are in Pin_Guide.html and pin_assignments.csv.
- Labels use at least 0.81 mm text, G followed by a number indicates GPIO. NC indicates unused pins; labels are pin names, and a name alone does not mean a connection is assigned.
- SMD pads with fabrication-layer fallback: R8.2; U1.18, .19, .20, .21, .22, .23, .25, .26, .28; U2.3, .7.
- Final configured checks: 0 ERC violations, 0 DRC violations, 0 unconnected pads, 0 schematic parity issues. Hardware, physical fit, USB integrity and power review remain outstanding.

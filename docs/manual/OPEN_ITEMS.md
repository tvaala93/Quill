# User manual open items

Companion to [USER_MANUAL.md](USER_MANUAL.md). Updated December 27, 2026, for
version 1.0.13. Quill was given on December 25 with version 1.0.11.

## To do

- **Try 1.0.13 on a board.** The manual describes 1.0.13, but neither 1.0.12
  nor 1.0.13 has been confirmed on a board. Do that before offering the update
  to the recipient. The steps are in the firmware's `docs/BRINGUP.md`.
- **Contact details:** replace `[YOUR CONTACT DETAILS]` in the README of the
  GitHub page.
- **GitHub page:** publish `github_page/upload_to_repo/`, and make a release
  with the files in `github_page/release_1.0.13/`. Mirror each release to
  archive.org so that the link lasts.
- **Key card:** the wheel text changed. A press now chooses, and two presses go
  back. A card printed from the older picture is out of date. Reprint
  `images/quill_key_card.png` at 100 percent (85.6 x 54 mm).

## Still to measure

| Item | What the manual says now |
| --- | --- |
| Charge time from empty | Estimate: 5 to 6 hours |
| Battery life | Estimates; see below |
| Charging from a USB-C to USB-C cable | No result on record |
| Cards over 32 GB | May not work; planned for 1.1 |

## Decisions

- **Contact:** the recipient finds Ted's contact details on the GitHub page,
  <https://github.com/tvaala93/Quill>.
- **Nothing extra in the box:** no microSD card, card reader, or hex key.
- **Alt legends:** the keycaps show only the main legend. The manual has an Alt
  table and a key card, and holding Alt shows the map on screen.
- **Symbols:** no key types `*`, `+`, `=`, or `%` in Notes. Password fields
  reach every symbol with the joystick.
- **Deleting a note:** Quill asks first, then moves it to a `Trash` folder on
  the card.
- **Right-side slots:** these are windows for the radio signal. The manual asks
  the user not to cover them.

## How the battery life was estimated

These are calculations, not measurements. They assume 1700 mAh usable from the
2000 mAh battery, with audio and Wi-Fi off.

| State | Estimated current | Result |
| --- | --- | --- |
| Awake | 38 to 55 mA | 30 to 45 hours |
| Asleep | 0.5 to 1 mA | 2 to 4 months |
| One hour awake a day | 50 to 78 mAh a day | 3 to 5 weeks |

- **Awake:** the ESP32-S3 datasheet gives 28 to 42 mA at 160 MHz with both
  cores idle. The rest is for the PSRAM, flash, microSD card, and screen.
- **Asleep:** the datasheet gives 0.24 mA for light sleep. The rest is for the
  PSRAM, the ULP, the microSD card, R11, and the wake every 30 seconds.
- **D1 (SS34A instead of MBR120):** its reverse leakage is allowed for at up
  to 0.1 mA. It varies by part and rises with heat.
- **SW34 pin 5 to 6 bridge:** the battery divider is always connected, which
  adds only 2 uA.
- **Charging:** R4 sets about 450 mA, so 2000 mAh takes 4.4 hours plus the
  slower finish.

To check the sleep figure, put a meter in series with the battery while Quill
is asleep.

## Pictures

The `screen_*.png` pictures were drawn on a PC by the 1.0.13 code with sample
content. They aren't photos of a device. The key card is drawn by
`source/key_card.py`. The labeled views come from Ted's CAD model.

To take a picture on Quill, press Cmd+Shift+P. It saves a 400 x 240 BMP in the
card's `Screens` folder.

## After every change

- Lint with `npx markdownlint-cli2 manual/USER_MANUAL.md`.
- Copy the manual and its pictures to `github_page/upload_to_repo/`. The two
  copies have to stay the same.

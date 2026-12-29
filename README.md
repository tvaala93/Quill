# Quill firmware

ESP-IDF 6.1 firmware built with PlatformIO (`espressif32 @ 8.0.0`). Today it
has the Home screen, Notes with folders, Tasks, Calendar, Mail, Music, Weather,
Settings, Help, a password lock, and updates from the microSD card. The current
version is in `CMakeLists.txt` (`PROJECT_VER`).

A board test that exercises every subsystem is one shortcut away. The steps for
all of them are in [docs/BRINGUP.md](docs/BRINGUP.md), and the design is in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

To change the code, start with
[docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md).

The other project documents are not firmware, so they are kept apart. In the
project files they sit next to the firmware folder. On Ted's PC they are in
`project_docs/` inside this folder; start with `project_docs/HANDOFF.md`.
PlatformIO ignores that folder.

## Folder layout

```text
firmware/
  platformio.ini      build settings (one env: quill)
  sdkconfig.defaults  ESP-IDF options: octal PSRAM, sleep, ULP
  partitions.csv      16 MB flash: two app slots (for updates) plus data
  CMakeLists.txt      ESP-IDF project file that PlatformIO needs
  src/                main.c (boot, then hand off) and the ULP loader
  include/            shared headers, including the pin map (board.h)
  lib/
    hal/              chip drivers (TCA9555, Sharp LCD, SD, DAC, amp)
    services/         input, display, storage, power, Wi-Fi, mail, music
    cjson/            cJSON 1.7.19 (MIT license), unmodified
    micro-mp3/        microMP3 0.6.2 (Apache 2.0), an MP3 decoder
    toolbox/          Quill UI kit: windows, menus, fonts, dithering
    apps/             one folder per app (notes/, tasks/, trash/, ...)
  ulp/                ULP RISC-V program: VCOM toggle and wake logic
  assets/             fonts, icons, splash art, and their converters
  data/               two sample songs that are built into the firmware
  test/               a place for tests; none here yet
  docs/               ARCHITECTURE, BRINGUP and DEVELOPER_GUIDE
```

## Rules

- Apps include only `toolbox.h`, `apps.h`, and service headers. They never
  touch drivers or GPIOs.
- Only `lib/hal/` and `include/board.h` know about pins and chips, so a board
  respin changes nothing else.
- Each folder under `lib/` is one PlatformIO library. Its public headers go
  in its `include/` folder, and its `library.json` sets that up.
- Build output goes to `.pio/`, which `.gitignore` excludes. Keep scratch
  files out of the tree.

## Build

```text
pio run                  build
pio run -t upload        flash over the USB-C port
pio device monitor       serial console on the USB-C port
```

## License

Quill uses a different license for each kind of work:

| What | License | Full text |
| --- | --- | --- |
| Firmware and build scripts | MIT | `LICENSE` |
| Hardware and CAD files | CERN-OHL-P-2.0 | `LICENSES/CERN-OHL-P-2.0.txt` |
| Documents, icons and artwork | CC BY 4.0 | `LICENSES/CC-BY-4.0.txt` |

The hardware files are the KiCad project, the Gerbers, and the enclosure and
keycap models.

The name "Quill" and the quill logo are not covered by these licenses. Use a
different name and logo for your own version.

### Third-party parts

These keep their own licenses, including any converted copies, such as the
bitmap fonts in `lib/toolbox/gen/`:

| Part | License |
| --- | --- |
| cJSON 1.7.19 | MIT |
| microMP3 0.6.2 | Apache 2.0 |
| Courier Prime font | SIL Open Font License |
| ChicagoFLF font | Public domain |

ESP-IDF, which the firmware is built on, has its own licenses.

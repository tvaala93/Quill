# Tests

There are no tests in this folder yet, so `pio test` has nothing to run. The
tests that exist run the real app and service code on a Linux PC. They are in
`firmware_dist/host_tests/` in the project files.

If you add tests here, PlatformIO runs each `test_*` folder as one program:

- `test_native_*`: run on the PC. Use them for logic with no ESP-IDF
  headers, such as the Toolbox, keymap decoding, and text editing. They
  need a `[env:native]` section in `platformio.ini`.
- `test_device_*`: run on the board, for drivers and services. The console is
  on the USB-C port.

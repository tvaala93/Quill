# TypeWriter firmware architecture

Describes version 1.0.13, December 2026. Home, Notes, Tasks, Calendar, Mail,
Music, Weather, Settings, Help, the password lock, Wi-Fi, microSD updates and
light sleep are written. Files, Journal, Search, a Trash app, deep sleep and
the card as a USB drive are planned, not built. The folder layout is described
in [../README.md](../README.md).

## Design constraints (from the project rules)

- **Display:** 400 × 240, 1 bit per pixel. Black, white, and three dithered
  grays (25%, 50%, 75%). Grays are used for fills only, never behind text.
- **Look:** inspired by the 1984 Macintosh (menu bar, striped title bars,
  inverted selection) and the Pocket Mage PDA (keyboard first, dense text).
- **Fonts:** bitmap Chicago generated from ChicagoFLF, a public-domain
  revival of Apple's Chicago, for the UI. The text being written uses
  bitmap Courier Prime (SIL Open Font License), a free typewriter font.
- **Apps:** Home shows eight apps in a 4 x 2 grid: Notes, Tasks, Calendar,
  Mail, Music, Weather, Files and Settings. Files still shows a "coming soon"
  box. Journal, Search and Trash are not built; they will live in the Quill
  menu or behind key shortcuts.
- **Parts:** any part the firmware adds comes from Adafruit, SparkFun,
  Digi-Key, Mouser, Jameco or Amazon. So far it adds none. The VBUS divider
  (R36 and R37, 100K 0805) is on the rev 1 board; the BOM's 100K line
  covers them.

## 1. Block diagram

Apps never touch hardware. They use the Toolbox (a small Mac-style UI
framework) for the screen and input, and they call services for data, files
and sound. Only services own drivers.

```text
APPS      Home, Notes, Tasks, Calendar, Mail, Music, Weather,
          Settings, Lock
          (planned: Files, Journal, Search, Trash)
             | events, keys ^          v draw, open, save
TOOLBOX   Event loop | Windows and menus | Controls
          Canvas (1-bit, dither, Chicago) | Row diff
             | input events ^          v service calls
SERVICES  Input | Display | Storage | Audio | Power
          Clock | Network | Mail | Music | Planner | Lock
          Settings | Update (planned: search index, USB drive)
             | interrupts, data ^      v register I/O
DRIVERS   tca9555 (I2C, INT IO6) | sharp_lcd (SPI, CS IO47)
          sdmmc 4-bit (gate IO48) | i2s_std (IO8-10)
          lm4811 (IO11/13) | battery adc (IO7) | vbus sense (IO3)
          rails (DAC_EN, SHDN, MUTE) | esp_wifi
HARDWARE  U1 matrix | J1 LCD | J5 microSD | U4/U6/U7 audio
          U2 + R13/R14 | J3 USB-C

LIGHT SLEEP TODAY, DEEP SLEEP PLANNED (section 4)
  ULP RISC-V:   toggles EIN (IO4) at 1 Hz, DISP (IO5) held high,
                so the screen stays visible
  Wake sources: TCA9555 INT on IO6 (key, stick, wheel)
                planned: VBUS on IO3, RTC timer (alarms)
  RTC memory:   planned: app and cursor to resume, next alarm
```

## 2. Framework

Use PlatformIO in VSCode with `framework = espidf` on the official
`espressif32` platform, pinned to **8.0.0** (which builds with ESP-IDF 6.1).
ESP-IDF is the better choice for three reasons:

- The ULP RISC-V program needs the IDF build.
- Light sleep needs `sdkconfig` options.
- Octal PSRAM needs them too.

Move to a newer version only on purpose, and test the ULP, sleep and the
microSD card again afterward.

Main files: [`platformio.ini`](../platformio.ini),
[`sdkconfig.defaults`](../sdkconfig.defaults) and
[`partitions.csv`](../partitions.csv). The pin map is
[`board.h`](../include/board.h).

Libraries:

- [microMP3](../lib/micro-mp3) 0.6.2, an MP3 decoder without floating point
  (Apache 2.0 license, from Android's OpenCore)
- cJSON 1.7.19 (MIT license), for the weather replies
- `esp_tinyusb`, planned, for the SD card as a USB drive

The drivers, the Toolbox and the rest of the player are written for this project.

## 3. Tasks

| Task  | Core | Priority | Stack | Job                                      |
| ----- | ---- | -------- | ----- | ---------------------------------------- |
| watch | 0    | 12       | 4 KB  | Restarts Quill if the UI hangs for 20 s  |
| input | 0    | 10       | 4 KB  | Wait on INT, scan while held, debounce   |
| sound | 1    | 9        | 6 KB  | Decode MP3 and feed I2S DMA              |
| ui    | 1    | 6        | 12 KB | Event loop, drawing, saving, power, card |
| net   | 0    | 4        | 10 KB | On demand: Wi-Fi, time, weather, mail    |

Saving, battery checks and the sleep timer all run in `ui`. There is no
separate storage, power or search index task.

## 4. Power states

**Built today:** after two minutes without a key (**Settings > Auto-lock** can
make that 15 seconds, 30 seconds or 1 minute), or when **Sleep** is chosen in
the quill menu, Quill saves, turns the card off, and enters light sleep
([`sleep.c`](../lib/services/power/sleep.c)). Light sleep keeps memory, so an
unsaved note survives and waking is instant. A key wakes it through IO6. USB
can't wake the chip directly, so it checks for USB every 30 seconds. On USB
power, the chip stays on behind the sleep screen, so it can be flashed. Only
a key ends the sleep screen. The table below is the longer-term plan, with deep
sleep added once battery tests show that it is worth it.

```text
Off --switch on--> Boot --> Active <--play/stop--> Playing
                    ^        |  ^
                    |        |  | no input 2 s / key INT
                    |        v  |
                    |       Idle (auto light sleep)
                    |        |
                    |        | idle 2 min, no music, no USB
                    |        v
                    +----- Deep sleep (ULP keeps VCOM)

Deep sleep wakes on a key, a USB plug or an alarm, then resumes.
```

| State      | CPU             | Screen           | SD       | Wakes on      |
| ---------- | --------------- | ---------------- | -------- | ------------- |
| Active     | 160 MHz         | Updating         | On       | n/a           |
| Idle       | Light sleep     | Static           | On       | Key, timers   |
| Playing    | 80 MHz minimum  | Either           | On       | n/a           |
| Deep sleep | Off, ULP runs   | Last image held  | Gate off | IO6, IO3, RTC |
| Off        | Unpowered       | Blank            | Off      | Slide switch  |

Audio chain in each state:

- **Playing:** DAC_EN high, SHDN low, XSMT high. Holds a power-management
  lock so the CPU stays at 80 MHz or above.
- **Deep sleep:** DAC_EN low, SHDN high, SD gate off (IO48 high).
- **All other states:** off unless music is playing.

## 5. Toolbox (UI framework)

- **Rendering:** after each event, the app redraws its window into a back
  buffer (400 × 240 × 1 bit = 12,000 bytes). The Toolbox compares it row by
  row with the front buffer and sends only the rows that changed. Typing one
  character sends about 14 rows.
- **Modules:** event, window, menu, controls, canvas and font. The canvas
  has five fills: white, 25%, 50% and 75% dithers, and black. The font module
  holds bitmap Chicago (from ChicagoFLF) for menus, titles and lists, and
  monospaced Courier Prime for the text being written. Every Courier Prime
  glyph has the same width, so the editor places the cursor and wraps lines
  by column count.
- **Keys:** the modifiers are SHIFT, ALT (each letter key's second legend)
  and **Cmd**. Left to right, the bottom row is Cmd (SW29), Alt (SW31),
  Space, Enter, matching a full-size keyboard. There is no Tab character.
- **API:** [`toolbox.h`](../lib/toolbox/include/toolbox.h). A complete small
  app as an example: [`trash.c`](../lib/apps/trash/trash.c).

Screen layout:

| Element                         | Height |
| ------------------------------- | ------ |
| Menu bar                        | 14 px  |
| Striped title bar               | 16 px  |
| Content (14 list rows of 14 px) | 196 px |
| Optional hint bar               | 14 px  |

## 6. Input service

The service waits on TCA9555 INT (IO6). While anything is held, it scans
every 10 ms. When everything is released, it goes back to waiting.

The keymap below comes from `TypeWriter.net`. Each letter key shows its ALT
legend after it. COL5 is the joystick and COL6 is the wheel.

|      | COL0  | COL1 | COL2  | COL3 | COL4  | COL5  | COL6  |
| ---- | ----- | ---- | ----- | ---- | ----- | ----- | ----- |
| ROW1 | Enter |      | Cmd   | ALT  | Space |       |       |
| ROW2 | M #   |      | Z .   | C ?  | B '   |       |       |
| ROW3 | K &   |      | S /   | F ;  | H )   | Push  | pin 4 |
| ROW4 | N "   | Bksp | Shift | X ,  | V !   | Right | pin 5 |
| ROW5 | J $   | L @  | A -   | D :  | G (   | Down  | pin 2 |
| ROW6 | I 8   | P 0  | W 2   | R 4  | Y 6   | Left  | pin 1 |
| ROW7 | U 7   | O 9  | Q 1   | E 3  | T 5   | Up    | pin 3 |

ROW0 and COL7 are unused. Wheel pin 3 is the push contact.

- **Debounce:** a change must read the same on two scans.
- **Key repeat:** 500 ms delay, then 20 per second.
- **Wheel:** a shallow turn scrolls one line, and a deep turn scrolls one
  page, repeating while held. One closed contact means shallow and two mean
  deep, so it does not matter which contact closes first.
- **Wheel push:** Enter. It waits 200 ms after the release for a second push,
  which makes it Back (350 ms until 1.0.11). Where Back does nothing, such as on
  Home, it is Enter as soon as it is felt. In the text of a note or a message a
  single push does nothing, so that a push while scrolling adds no blank line.
  Holding the wheel in for 1 s goes
  Home.
- **Cmd+Backspace:** Back. Cmd+Shift+Backspace deletes.
- **Cmd+Shift+L:** Sleep, in every app. With a password, this locks Quill.
- **Wake key:** the key that wakes the device is swallowed and does not type.
- **Bench check:** the December 19 log shows pin 5 closing before pin 4 on
  the way down. The board test logs the order for pins 1 and 2.

Code: [`scan.c`](../lib/services/input/scan.c).

## 7. Display service

The front buffer is stored in the LCD's own wire format: 240 rows, each an
address byte, 50 pixel bytes and a dummy byte. A run of changed rows goes out
over SPI with no extra copying. SPI runs at 2 MHz, LSB first, with CS
active-high on IO47.

| Update           | Rows | Time   |
| ---------------- | ---- | ------ |
| One character    | 14   | ~3 ms  |
| Selection moves  | 32   | ~7 ms  |
| Scroll one line  | 196  | ~41 ms |
| Full screen      | 240  | ~50 ms |

The ULP owns EIN at all times, awake or asleep, toggling every 500 ms for a
1 Hz VCOM. At startup the order is: DISP low, all-clear, start the ULP, DISP
high. After waking from deep sleep, the clear is skipped.

Code: [`flush.c`](../lib/services/display/flush.c) and
[`vcom.c`](../ulp/vcom.c).

### Wi-Fi, settings and weather

Wi-Fi is off except while a job runs. [`net.c`](../lib/services/network/net.c)
starts the radio, scans, joins or fetches one HTTPS page, and stops the radio
before it reports the result. Its task never touches the UI: an app starts a
job and asks for the result on a timer. Sleep waits until the radio is off.

Settings are in the `nvs` flash partition, not on the card, because they
include the Wi-Fi password. The password is not encrypted there. **Forget
Network** erases it from the settings.

The weather is from [Open-Meteo](https://open-meteo.com/). It needs no
account or key. It is free for non-commercial use and asks for a credit, which
is the hint line of the Weather window. If Quill is ever sold, it needs their
paid plan. Quill sends it the town or ZIP code being looked up, and then that
place's coordinates. The last forecast is kept in flash.

### Password

Settings > Password sets it, and [`lock.c`](../lib/services/settings/lock.c)
checks it. Only a salted hash is stored, in the `nvs` partition. Quill asks for
the password after every sleep and at power-on.
[`lock_screen.c`](../lib/apps/lock/lock_screen.c) covers the app that was open,
which is still there afterward. The lock screen falls asleep after 30 seconds, or
sooner if **Auto-lock** is set to 15.

- **What it doesn't do:** nothing on the card is encrypted, and neither is the
  flash. Any computer can read the card.
- **Forgotten password:** a file named `quill-unlock.txt` at the top of the card,
  or a capital `L` on the USB console, removes it. Both also erase the Wi-Fi
  password and the Mail account, so they don't open someone's mail.

### Notes folders

Folders are folders in `/Notes`, one level deep.
[`notes.c`](../lib/apps/notes/notes.c) never renames one, for the reason given
under "Saving files". It makes a new folder and moves the notes one by one, on a
timer, so that Quill keeps answering. Deleting a folder moves its notes to
`/Notes`. A moved note keeps its date, and so its place in the list.

### Mail

[`mail.c`](../lib/services/mail/mail.c) sends the Outbox over SMTP and then
fetches the newest 30 messages over IMAP, both with TLS, in one Wi-Fi job. The
net task works on its own copy of the data, and `mail_tick()` merges the result
in the UI task. `imap.c`, `smtp.c` and `mime.c` have no ESP-IDF code, so they
run in the PC tests.

- **Sign-in:** an app password, kept in flash next to the Wi-Fi password.
  Gmail and Yahoo work this way. Outlook.com wants OAuth, which is not built.
- **Certificates:** Google's servers send a chain that ends at a GlobalSign
  root that ESP-IDF no longer lists. `CROSS_SIGNED_VERIFY` in
  `sdkconfig.defaults` accepts the newer Google root in the middle of it.
- **On the server:** Quill only marks messages as read. It never deletes or
  moves them.
- **On the card:** `/Mail/inbox.dat` is the copy of the inbox, not encrypted.
  Drafts and the Outbox are text files in `/Mail/Drafts` and `/Mail/Outbox`.
- **Limits:** the first 48 KB of a message is loaded and 16 KB of its text is
  kept. Attachments are named, not opened. HTML is reduced to its text.
- **Dates:** messages use the zone described under "Date and time".
- **Sending twice:** if the link breaks after the server took a message but
  before it said so, the message is sent again. SMTP can't rule this out.

### Date and time

Quill has no battery-backed clock, so it doesn't know the time after the power
switch goes on. It does keep time while asleep.
[`clock.c`](../lib/services/clock/clock.c) gets it in one of three ways:

- **Any Wi-Fi job:** the time server `pool.ntp.org`, or the date in a web
  server's reply if that server is blocked.
- **By itself:** the shell starts a short Wi-Fi job when the time is unknown or
  was last checked over 6 hours ago. After a failure it waits 10 minutes, then
  longer, up to 2 hours.
- **By hand:** Settings > Date and time.

The zone comes with each weather report, so it follows daylight saving time a
report later. Without a weather place, setting the time by hand sets the zone.
The rest of the firmware never uses the system clock for this, because the file
dates below depend on it.

### Tasks and Calendar

Both keep one plain text file on the card, so other software can read and
write them. [`doc.c`](../lib/services/storage/doc.c) keeps a copy in memory. It
compares that copy with the card before each save, and refuses to overwrite a
file that was changed somewhere else.

- **Tasks** ([`tasks.c`](../lib/services/planner/tasks.c)):
  `/Tasks/todo.txt`, in the [todo.txt](https://github.com/todotxt/todo.txt)
  format, with `due:2026-12-24` for due dates. High priority is `(A)`.
- **Calendar** ([`cal.c`](../lib/services/planner/cal.c)):
  `/Calendar/calendar.ics`, in the iCalendar format that Google, Apple and
  Outlook export. An edit replaces only the lines that it changes, so notes,
  guests and alarms from elsewhere stay in the file.
- **Tasks in the Calendar:** the Calendar reads the task list itself, so there is
  only one copy of a task. An open task shows on its due day. Once that day has
  passed, it shows on today instead, until it is done.
- **Repeats:** daily, weekly, monthly and yearly, with intervals, counts, end
  dates, weekdays, "second Tuesday", skipped days, and moved days.
- **Limits:** one calendar file, up to 1 MB, with no syncing. There are no
  reminders yet. Times in other time zones are shown as if they were local.
  Times in UTC use today's zone, so they can be an hour off on the far side of
  a daylight saving change.

### Help

Settings > Help reads its pages from
[`help.c`](../lib/apps/settings/help.c). They are part of the firmware, so they
work without a card. Update them whenever a menu or a shortcut changes.

### Music

The Music app plays MP3 files from the card's `Music` folder and its
subfolders. The code is in [`lib/services/music`](../lib/services/music).

- **Finding songs:** `library.c` reads each file's tags (ID3 versions 1 and 2)
  in steps of 25 ms, so the UI never waits. It keeps the result on the card in
  `/Music/.quill-songs.txt` and later reads only new or changed files. A song
  without tags is listed by its file name and folder. The limit is 5,000 songs.
- **Playing:** the UI task fills a 512 KB ring in PSRAM from the card, which is
  13 seconds of music at 320 kbps and 32 at 128. The sound task on core 1
  decodes it. The next song follows in the same ring, so there is no gap.
- **Sample rates:** 8 to 48 kHz. U4 makes its own clock from BCLK, so anything
  below 32 kHz is sent at 2 or 4 times its rate.
- **Volume:** 16 steps of 3 dB, from the headphone level of -6 dB down to
  -51 dB. The amp does the first 9 steps, and the samples get smaller below
  that. The first start is at step 8.
- **Pausing:** the sound fades over 6 ms, because stopping at once clicks. After
  10 seconds the DAC and the amp turn off.
- **Sleep:** Quill doesn't fall asleep by itself while music plays. Choosing
  Sleep pauses it.
- **Card pulled out:** the music goes on until the ring is empty, then pauses.
  Play continues from the same place once the card is back.
- **Not built:** cover art, playlists, going on with a song after Quill was
  switched off, and formats other than MP3.

The two sample songs are in [`data/music`](../data/music). They are old tunes
in the public domain, and `make_samples.py` makes the recordings. They are part
of the firmware, so music can be tested without a computer that writes cards.

### Saving files

Cards are FAT32, from 4 to 32 GB. Cards over 32 GB use exFAT and are put off
to version 1.1 (Ted, December 23). Version 1.0.2 had a first attempt at them:
FatFs with exFAT turned on, and a slower start in `sdcard.c`. That start made
an empty slot take over a second to check, so it was removed.

[`files.c`](../lib/services/storage/files.c) assumes the power switch can go
off at any moment. A save writes a journal (`/quill-save.tmp`, with a
checksum), then the real file, then deletes the journal. The next mount
finishes or drops an interrupted save. Files are never renamed, because half
of a FAT rename can leave two names on the same data. Renaming and moving to
the Trash are saves that also delete the old name.

File dates on the card are made up. At each boot they start from the newest
note's date, so the "newest first" order in Notes is right even when Quill
doesn't know the time. The list shows no dates for that reason.

## 8. Hardware notes

- **VBUS sense on IO3** reads VBUS through the R37/R36 100K/100K divider
  (net USB_PWR). IO3 is a strapping pin, but it only selects the JTAG
  source when an eFuse is burned, so VBUS on it at reset is harmless.
  Read it with the ADC, not as a digital input: half of VBUS is about
  2.5 V, right at the 2.48 V input threshold. For the same reason, waking
  from deep sleep on a USB plug-in needs a bench test.
- **Charge status can't be read.** MCP73831 STAT only drives its LED, so
  [`charge.c`](../lib/services/power/charge.c) infers it from VBUS and the
  battery voltage. On battery, the percentage comes from the voltage and only
  counts down. While charging, it takes off the rise that the current causes,
  and near 4.2 V it counts up by the clock. In simulation it stays within
  10 points if the ADC is exact, and within 35 if the ADC is 3% off. For rev
  2, connect STAT to a spare GPIO.
- **The clock resets when the slide switch is off.** Time is restored over
  NTP or USB.
- **Logs and flashing use the USB-C port.** J4 is not reachable, so the
  console is the S3's built-in USB Serial/JTAG. TinyUSB (the SD drive) needs
  the same USB pins, so start it only while a "USB drive" screen is open and
  restart when it closes. BOOT plus RESET always gets back to flashing.
- **Flash layout is fixed after USB flashing.** `partitions.csv` has two 6 MB
  app slots with rollback. A microSD update can replace the app, but not the
  partition table or the bootloader.
- **KiCad values are stale.** Rename SW29 from ALT to Cmd and SW31 from TAB
  to Alt (Alt and Cmd were swapped on 2026-12-19; no copper change).

## 9. Decisions

- **Mail:** real IMAP/SMTP over Wi-Fi with TLS, syncing on demand.
- **Sync:** the SD card as a USB drive (planned, not built).
- **Sleep:** 2 min to light sleep. The 2 s idle sleep and deep sleep are
  not built.
- **Cmd key:** SW29 (ROW1 COL2). **Alt key:** SW31 (ROW1 COL3).
- **Writing font:** Courier Prime, monospaced; Chicago stays for the UI
  (Ted, December 21). Courier New itself can't be bundled, because it is
  licensed by Monotype.
- **Text size:** try not to go below the menu bar's font, `tb_chicago12`
  (Ted, December 25). Tasks headings and two lines in Music still do.
- **Album art (planned, not built):** three ready-made files in each album
  folder, above any CD1 or CD2 folders: `cover-240.bmp` for the lock and sleep
  screens, `cover-120.bmp` for a larger Now Playing, and `cover-64.bmp` for
  today's Now Playing layout. All are 1-bit uncompressed BMP with palette 0
  black and 1 white, dithered at each size from the color original.
- **Cards over 32 GB (planned for 1.1):** exFAT was tried in 1.0.2 and taken
  out again.

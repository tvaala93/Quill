# Quill firmware developer guide

This guide is for the person who writes the next version of the firmware. It
explains how the code is organized, what happens when it runs, and how to add
to it. It describes version 1.0.13.

Three other documents go with it:

- [ARCHITECTURE.md](ARCHITECTURE.md): why things are the way they are, app by
  app. Some of it is still a plan, and is marked that way. See
  [Where the documents and the code differ](#where-the-documents-and-the-code-differ).
- [BRINGUP.md](BRINGUP.md): what to check on a real board after a change.
- [README.md](../README.md): the folder map and the build commands.

Paths are relative to the firmware folder, the one with `platformio.ini`.

## Contents

- [The short version](#the-short-version)
- [Build, flash, and watch](#build-flash-and-watch)
- [From power-on to Home](#from-power-on-to-home)
- [Tasks and who owns what](#tasks-and-who-owns-what)
- [From a key press to pixels](#from-a-key-press-to-pixels)
- [Writing an app](#writing-an-app)
- [Services](#services)
- [Drivers and pins](#drivers-and-pins)
- [Flash layout and updates](#flash-layout-and-updates)
- [Debugging](#debugging)
- [Tests on a PC](#tests-on-a-pc)
- [Recipes](#recipes)
- [Traps](#traps)
- [Where the documents and the code differ](#where-the-documents-and-the-code-differ)
- [Good first projects](#good-first-projects)

## The short version

The code has four layers. Each one calls only the layers below it.

```text
lib/apps/       Home, Notes, Tasks, Calendar, Mail, Music, Weather, Settings
                plus the shell, which runs them
lib/toolbox/    windows, menus, lists, fonts, drawing (no hardware)
lib/services/   input, display, storage, network, clock, mail, music, power
lib/hal/        one driver per chip; the only layer that talks to them
```

If you remember five things, make it these:

1. **The whole UI runs in one task.** Every app function is called from it, one
   at a time. Apps need no locks, but an app that takes a second to return
   freezes Quill for a second.
2. **An app is one `tb_app` struct** with a few function pointers: `open`,
   `event`, `draw`, and maybe `close`.
3. **Apps draw into a memory buffer, never to the screen.** After each event,
   the shell sends only the rows that changed.
4. **Only the UI task uses the microSD card.** Slow work runs in a task of its
   own and hands its result back.
5. **Power can go off at any moment.** Save files with `st_save()` or
   `st_doc_save()`, which survive that.

To learn the code by reading it, take the files in this order. Together they
are about 1,000 lines.

| File | What it shows |
| --- | --- |
| `lib/toolbox/include/toolbox.h` | Everything an app can do on screen |
| `lib/apps/home/home.c` | A small, complete app |
| `lib/apps/weather/weather_app.c` | An app that uses the network |
| `lib/apps/shell/shell.c` | The main loop, sleep, and updates |

`lib/toolbox/window.c` is the next one. It decides which events reach an app.

## Build, flash, and watch

The project uses ESP-IDF 6.1 through PlatformIO, pinned to
`espressif32 @ 8.0.0`. There is one build environment, `typewriter`.

```text
pio run                  build
pio run -t upload        flash over USB-C
pio device monitor       serial console, same cable
```

- **Close the serial monitor before an upload.** They use the same port, and
  the upload fails while the monitor is open.
- **If the port doesn't answer,** hold BOOT, tap RESET, release BOOT, and upload
  again. Then tap RESET once.
- **After changing `sdkconfig.defaults`,** delete `sdkconfig.typewriter`. ESP-IDF
  reads the defaults only when it creates that file.
- **Raise `PROJECT_VER`** in `CMakeLists.txt` for every build that goes on a
  board. The splash and About Quill show it.
- **Keep `.pio/build/typewriter/firmware.elf`** for every version you give to
  someone. Without it, a crash report from that version can't be read.

New `.c` files under `lib/apps/`, `lib/services/`, `lib/toolbox/`, and
`lib/hal/` are compiled without being listed anywhere. Each of those folders is
one PlatformIO library, and its public headers go in its `include/` folder.

### Use version control

The firmware folder is not a Git repository yet. Make it one before your first
change, so that you can always go back to a version that works:

```text
git init
git add .
git commit -m "Quill 1.0.13 as received"
```

`.gitignore` already leaves out the build output. Look at `git status` before
the commit, and leave out any `.zip` files. The source holds no passwords,
because those are only in the flash of each device.

## From power-on to Home

`app_main()` in `src/main.c` is short on purpose:

1. `audio_out_safe()` turns the audio parts off, so that they can't pop.
2. `display_init()` sets up the display and clears it, with the image still off.
3. `vcom_start()` loads the ULP program. The ULP is a tiny second processor. It
   toggles the display's EIN pin every 500 ms, awake or asleep, because a Sharp
   memory LCD needs that.
4. The splash is drawn, and `display_on()` shows it.
5. `shell_start()` takes over. If the display setup failed, or Cmd+Shift+B was
   pressed before the restart, `bringup_start()` runs the board test instead.
6. `keep_this_version()` tells the bootloader that this version works. A new
   version that crashes before this line is rolled back.

`shell_start()` sets up the battery ADC, the settings, and the keyboard. Then it
creates the UI task and waits for the first screen. In the UI task, `ui()`
installs an update from the card if there is one, opens Home, shows the lock
screen if a password is set, and enters the main loop.

## Tasks and who owns what

These are all the tasks that the firmware creates. A higher number wins.

| Task | Core | Priority | Stack | Created in | Life |
| --- | --- | --- | --- | --- | --- |
| `watch` | 0 | 12 | 4 KB | `shell.c` | Always |
| `input` | 0 | 10 | 4 KB | `scan.c` | Always |
| `sound` | 1 | 9 | 6 KB | `output.c` | From the first song on |
| `ui` | 1 | 6 | 12 KB | `shell.c` | Always |
| `net` | 0 | 4 | 10 KB | `net.c` | From the first Wi-Fi job on |

- **`ui`** runs the Toolbox, every app, all card access, and all settings.
- **`input`** reads the keyboard chip and puts events in a queue.
- **`net`** runs one Wi-Fi job at a time.
- **`sound`** decodes MP3 and feeds the DAC.
- **`watch`** restarts Quill if the UI task stops for 20 seconds.

### How they talk to each other

| From, to | How |
| --- | --- |
| `input` to `ui` | A queue of 32 `tb_event`. A full queue drops events. |
| `ui` to `net` | `net_get()`, `net_run()`, and so on start a job |
| `net` to `ui` | The UI asks with `net_poll()` from a timer |
| `ui` to `sound` | A 512 KB ring in PSRAM, guarded by `player_lock()` |
| `ui` to `watch` | `alive_at`, set on every pass of the main loop |

No other task ever calls the Toolbox or an app. Keep it that way. A header says
so when its functions may only be called from the UI task. A few functions are
made for other tasks too, such as `clock_utc()`.

### The main loop

This is the loop in `ui()`, shortened:

```c
for (;;) {
    alive_at = xTaskGetTickCount();       // for the watch task
    if (input_next(&ev, tb_host_wait(100)))
        do handle(&ev);                   // up to 32 events, then draw once
        while (++n < 32 && input_next(&ev, 0));
    tb_host_tick(now);                    // app timers that are due
    mail_tick();                          // services that need the UI task
    clock_tick();
    music_tick();
    read_console();
    check_sleep();
    redraw();                             // only if something changed
}
```

It goes around at least every 100 ms. Anything that takes 300 ms or more prints
a `Slow:` line on the console.

## From a key press to pixels

Follow the letter A through the system:

1. The contact closes, and the keyboard chip (U1) pulls INT (IO6) low. That
   wakes the `input` task.
2. `scan()` reads the matrix every 10 ms while anything is held. A change counts
   when two scans in a row agree.
3. `key_edge()` in `scan.c` looks up the letter in `base[][]`, or in `alt[][]`
   when Alt is held. It queues `{ .type = TB_EV_CHAR, .ch = 'a' }`.
4. The main loop takes the event from the queue. `handle()` in `shell.c` keeps
   the shortcuts that belong to the shell and passes on the rest.
5. `tb_host_event()` in `window.c` picks who gets it: the lock screen, an open
   alert, an open menu, or the app, in that order.
6. The app's `event()` changes its data and calls `tb_invalidate()`.
7. `tb_host_draw()` clears the buffer, draws the window frame, calls the app's
   `draw()`, and adds the menu bar and any alert on top.
8. `display_flush()` compares the buffer with what the panel shows, and sends
   only the rows that differ.

The screen is drawn from scratch every time, so `draw()` never has to erase
anything. Step 8 is what makes that cheap.

## Writing an app

### The struct

```c
typedef struct tb_app {
  const char *name;                    // the first window title
  const uint8_t *icon;                 // not used by the Toolbox
  const tb_menu *menus; uint8_t n_menus;
  void (*open)(const char *path);      // path may be NULL
  bool (*event)(const tb_event *ev);   // true = handled
  void (*draw)(tb_rect content);
  size_t (*suspend)(void *rtc, size_t max);  // not used yet
  void (*close)(void);                 // may be NULL
  bool desktop;                        // no window, as on Home
} tb_app;
```

- **`open`** is called each time the app comes up. Static variables keep their
  values from last time, so set everything that should start fresh. `path` is a
  short message from whoever opened the app. For example,
  `tb_go(&app_notes, "new")` starts a new note.
- **`event`** gets everything that happens. Return `true` if you handled it.
- **`draw`** paints the content area. Don't read files or change data here.
- **`close`** is called before another app opens. It can't refuse. To save
  before leaving, or to stay open, handle `TB_EV_BACK` and `TB_SYS_HOME` in
  `event()`, as Notes does.

### Events

| Type | Field | When |
| --- | --- | --- |
| `TB_EV_CHAR` | `ch` | A typed character. Enter is `'\n'`, Backspace `'\b'`. |
| `TB_EV_CMD` | `ch` | Cmd plus a key, or a menu item. Capital: Shift too. |
| `TB_EV_NAV` | `dir` | Stick: `TB_UP`, `DOWN`, `LEFT`, `RIGHT`, `PUSH` |
| `TB_EV_SCROLL` | `delta` | Wheel: 1 or -1, or 12 or -12 for a deep turn |
| `TB_EV_BACK` | | Cmd+Backspace, or the wheel pressed twice |
| `TB_EV_TIMER` | `timer` | One of your four timers is due |
| `TB_EV_SYSTEM` | `sys` | `TB_SYS_HOME` or `TB_SYS_SLEEP` |
| `TB_EV_KEY` | `key` | `TB_KEY_STICK_UP`: a sideways push has ended |

`mods` holds Shift, Alt, and Cmd, plus two marks:

- `TB_MOD_WHEEL` is an Enter that came from the wheel. Text editors ignore it.
- `TB_MOD_REPEAT` is a key that is being held down.

When `event()` returns `false` for Back or Home, the Toolbox goes to the Home
screen. That is why most apps return `false` at the end. `TB_SYS_SLEEP` means
that Quill is about to sleep: save now, because nothing asks again.

### Shortcuts that are taken

These never reach your app as `TB_EV_CMD`:

| Keys | Taken by | Use |
| --- | --- | --- |
| Cmd+Shift+L, B, P | Shell | Sleep, board test, screenshot |
| Cmd+wheel | Shell | Volume, but only while a song is loaded |
| Cmd+H | Toolbox | Home |
| Cmd+Space | Toolbox | Opens the menus |
| Cmd+Backspace | Toolbox | Arrives as `TB_EV_BACK` |

Cmd+Shift+Backspace arrives as `TB_EV_CMD` with `ch == TB_CMD_DELETE`.

### Drawing

The screen is 400 x 240, with y going down. An app in a window gets the content
area `{ 5, 32, 389, 202 }`. A hint bar takes 14 px off its height. Always work
from the rectangle that `draw()` gets.

- **Text:** `tb_text(x, y, s, font)`, where **y is the baseline**, not the top.
  It returns the x after the last character. `tb_text_width()` measures.
- **Fonts:** `tb_chicago12` for the UI, `tb_courier` for writing (each character
  is 8 px wide), `tb_chicago9` for fine print, and `tb_chicago36` for big digits.
- **Shapes:** `tb_fill()` with white, black, or one of three grays, and
  `tb_frame()`, `tb_line()`, `tb_icon()`, and `tb_invert()` for a selected row.
- **Style:** the numbers for icons and Home are in `branding/STYLE_GUIDE.md`
  (on Ted's PC, `project_docs/branding/STYLE_GUIDE.md`). Keep text in
  `tb_chicago12`, the size of the menu bar, and keep grays away from text.

### Ready-made parts

| Part | Use |
| --- | --- |
| `tb_list` | A scrolling list. You draw each row in a callback. |
| `tb_field` | A one-line text field, with an optional strip of symbols |
| `tb_choice_draw()` | A value with arrows: `< Today >`. You change it. |
| `tb_alert()` | A message with one or two buttons, and a callback |
| `tb_menus()`, `tb_hint()`, `tb_title()` | Change them as pages change |
| `tb_timer()` | Four timers per app, numbered 0 to 3 |
| `ed_*()` and `ev_*()` | The text editor in `lib/apps/notes/`, also in Mail |

Most apps have several pages. They all do it the same way: a static `enum` named
`view`, a `show_...()` function for each page that sets the menus and the hint,
and a `switch` or `if` on `view` in `event()` and `draw()`.

### A complete example

This countdown timer is a whole app. It compiles without warnings and was run
on a PC against the real Toolbox, but not on a board. Save it as
`lib/apps/timer/timer_app.c`.

```c
// lib/apps/timer/timer_app.c: a countdown timer.
#include <stdio.h>
#include "toolbox.h"
#include "apps.h"

#define T_SECOND 0                     // our only toolbox timer

static int minutes = 5;                // kept until Quill is switched off
static int left;                       // seconds
static bool running;

static const tb_item items[] = {
    { "Start or Stop", 's', true }, { NULL, 0, false },
    { "Reset", 'r', true },
};
static const tb_menu menus[] = { { "Timer", items, 3 } };

static void set_running(bool on)
{
    running = on;
    tb_timer(T_SECOND, on ? 1000 : 0, true);
    tb_hint(on ? "Enter: Stop" : "Up, Down: Minutes     Enter: Start");
}

static void reset(void)
{
    left = minutes * 60;
    set_running(false);
}

static void open(const char *path) { reset(); }

static void change(int by)
{
    if (running) return;
    minutes += by;
    if (minutes < 1) minutes = 1;
    if (minutes > 60) minutes = 60;
    reset();
}

static bool event(const tb_event *ev)
{
    switch (ev->type) {
    case TB_EV_TIMER:
        if (--left <= 0) {
            reset();
            tb_alert("Time is up.", "OK", NULL, NULL);
        }
        break;
    case TB_EV_CMD:
        if (ev->ch == 's') set_running(!running);
        else if (ev->ch == 'r') reset();
        else return false;
        break;
    case TB_EV_CHAR:
        if (ev->ch == '\n') set_running(!running);
        break;
    case TB_EV_NAV:
        if (ev->dir == TB_UP) change(1);
        else if (ev->dir == TB_DOWN) change(-1);
        else if (ev->dir == TB_PUSH) set_running(!running);
        break;
    case TB_EV_SCROLL:
        change(ev->delta > 0 ? -1 : 1);
        break;
    default:
        return false;                  // Back, Home and Sleep
    }
    tb_invalidate();
    return true;
}

// tb_chicago36 has only the digits, so the colon is two squares.
static void draw(tb_rect c)
{
    char s[16];
    int mid = c.x + c.w / 2, y = c.y + 100;
    snprintf(s, sizeof s, "%d", left / 60);
    tb_text_right(mid - 8, y, s, &tb_chicago36);
    snprintf(s, sizeof s, "%02d", left % 60);
    tb_text(mid + 8, y, s, &tb_chicago36);
    tb_fill((tb_rect){ mid - 2, y - 18, 4, 4 }, TB_BLACK);
    tb_fill((tb_rect){ mid - 2, y - 6, 4, 4 }, TB_BLACK);
}

const tb_app app_timer = {
    .name = "Timer", .menus = menus, .n_menus = 1,
    .open = open, .event = event, .draw = draw,
};
```

![The Timer app: set, running, done, and its menu](images/timer_example.png)

To put it on Home, make two more changes:

1. In `lib/apps/include/apps.h`, add `extern const tb_app app_timer;`.
2. In `lib/apps/home/home.c`, find the line for Files in `apps[]`, and replace
   its `NULL` with `&app_timer`. Files isn't written yet, so its place on the
   grid is good for trying things out.

The timer stops when you leave the app, because `tb_timer()` belongs to the
open app. Something that must go on in the background needs a service with a
`..._tick()` function in the main loop, as Music and Mail have.

## Services

The headers in `lib/services/include/` are the reference. Each one starts with
its rules. This is the map:

| Header | Job | Code |
| --- | --- | --- |
| `input.h` | Keys, stick, and wheel | `input/scan.c` |
| `display.h` | Sends changed rows to the LCD | `display/flush.c` |
| `storage.h` | Files on the card | `storage/` |
| `settings.h` | What is kept in the chip's flash | `settings/settings.c` |
| `lock.h` | The password | `settings/lock.c` |
| `net.h` | Wi-Fi jobs | `network/net.c` |
| `clock.h` | Date, time, and words for them | `clock/` |
| `weather.h` | Open-Meteo addresses and replies | `weather/weather.c` |
| `tasks.h`, `cal.h` | The to-do list and the calendar file | `planner/` |
| `mail.h` | IMAP, SMTP, and the copy on the card | `mail/` |
| `music.h` | The song list and the player | `music/` |
| `power.h` | Battery estimate and light sleep | `power/` |
| `update.h` | Installing from the card | `update/update.c` |

### Storage

Paths start at the top of the card: `"/Notes/Soup.txt"`. Functions return 0 or
an `errno` value, except where the header says otherwise.

Call `st_mount()` first. It is cheap when the card is already mounted, and it
also finishes a save that was cut off. Then choose:

- **`st_load()` and `st_save()`** for whole files. `st_save()` writes a journal,
  then the file, then deletes the journal. After a power loss, you have the old
  text or the new text, never a mix. It can also rename: pass the old path as
  the last argument.
- **`st_doc_load()` and `st_doc_save()`** for a file that an app keeps in memory,
  such as the to-do list. Saving fails with `ESTALE` if the card's file is not
  the one that was loaded. That keeps a swapped card from being overwritten.
- **`st_stream_*()`** for files too big for memory, read piece by piece.
- **`st_list()`, `st_move()`, `st_delete()`** for folders and files.

If a call fails, the card may have been pulled out and put back. The usual
answer is to call `st_unmount()`, then `st_mount()`, and try once more.
`save()` in `notes.c` is the model.

Never use `rename()`. Half of a FAT rename can leave two names on one file.

### Settings

`settings` is a global struct. Change a field, then call `settings_save()`. It
is stored in flash as one block, so **only add fields at the end**. That way, a
block saved by an older version still loads. For data that can be lost without
harm, such as the last forecast, use `settings_put_data()`.

Passwords for Wi-Fi and Mail are in there, unencrypted. Never write them to the
card or the console.

### Network

Wi-Fi is off except while a job runs. A job never blocks the UI:

```c
static uint32_t job;

static void check(void)                // from a timer
{
    if (!job) job = net_get(url);      // 0: another job is still ending
    net_result r = job ? net_poll(job) : NET_WORKING;
    if (r == NET_WORKING) {
        tb_timer(T_NET, 200, false);   // look again soon
        return;
    }
    job = 0;
    if (r == NET_OK) use(net_body());  // valid until the next job starts
    else tb_alert(net_explain(r), "OK", NULL, NULL);
}
```

For anything other than one HTTPS page, `net_run(work)` joins Wi-Fi and calls
your function in the `net` task. There, blocking is fine, but the card, the
settings, and the Toolbox are off limits. Mail shows how: `mail_sync()` copies
what the job needs into `job`, `work()` touches only that, and `mail_tick()`
merges the result in the UI task.

### Clock

Quill doesn't know the time until Wi-Fi brings it or someone sets it. So
`clock_now()` can return `false`, and `clock_today()` can return -1. Handle both.
Days are whole numbers counted from January 1, 1970, which makes "tomorrow"
`day + 1`. `dates.c` turns them into words.

Don't use `time()` or change the system clock. Its date is made up, to keep the
notes in order, as `card.c` explains.

### Power and sleep

After a while without a key, or on request, `go_to_sleep()` in `shell.c` sends
`TB_SYS_SLEEP`, shows the sleep screen, stops the music, unmounts the card, and
calls `power_sleep()`. This is light sleep: memory stays, and the same line of
code goes on after waking. Then the lock screen comes up if there is a password.

The wait is `lock_seconds()`, which is the Auto-lock setting: 15 to 120 seconds.
Quill doesn't fall asleep by itself while music plays, and never while Wi-Fi or
Mail is busy.

On USB power, the sleep screen shows but the chip stays awake, so that it can
always be flashed.

## Drivers and pins

`include/board.h` holds the pin map. `lib/hal/` has one file per chip:

| File | Chip | Bus |
| --- | --- | --- |
| `tca9555.c` | Keyboard expander (U1) | I2C, 100 kHz |
| `sharp_lcd.c` | Memory LCD (J1) | SPI2, 2 MHz, LSB first |
| `sdcard.c` | microSD (J5) and its power switch (Q2) | SDMMC, 4-bit, 20 MHz |
| `audio_out.c` | DAC, amp, and their regulator (U4, U6, U7) | I2S |
| `battery.c` | Battery and USB voltage | ADC1 |

Four things about this board shape the drivers:

- **The amp's clock line runs beside the display's clock line.** Hold
  `sharp_lcd_lock()` while pulsing it, as `audio_out.c` does, or rows shift
  sideways.
- **USB is sensed with the ADC.** Half of VBUS is right at the threshold of a
  digital input.
- **Pins float in light sleep.** `power_sleep()` lists the ones that must hold
  their level. A new output that matters while asleep has to be added there.
- **GPIO 35 to 37 belong to the PSRAM.** Never use them.

Two files outside `lib/hal/` use pins too: `scan.c` for the keyboard interrupt
and `sleep.c` for waking up. The board test in `lib/apps/bringup/` talks to the
drivers directly, because testing them is its job. Other apps must not.

## Flash layout and updates

| Partition | Size | Holds |
| --- | --- | --- |
| `nvs` | 20 KB | Settings and small data |
| `otadata` | 8 KB | Which app slot to start |
| `ota_0`, `ota_1` | 6 MB each | Two versions of the firmware |
| `storage` | 3.9 MB | Nothing yet |
| `coredump` | 64 KB | Nothing yet |

Version 1.0.13 is about 1.7 MB, so there is plenty of room.

A file named `quill-update.bin` at the top of the card is installed at the next
start, into the slot that isn't running. It is just
`.pio/build/typewriter/firmware.bin` with another name. An update replaces only
the app. It can't change the partition table or the bootloader.

If the new version crashes before Home shows, the bootloader goes back to the
old one. After that point there is no way back, so test on your own board before
you send an update to someone else.

## Debugging

### The console

Type one letter in the serial monitor:

| Key | Action |
| --- | --- |
| `?` | Version, slot, battery, free memory, keyboard link, longest pause |
| `p` | Saves a screenshot to `/Screens` on the card |
| `u` | Tests an update with a copy of the running version |
| `b` | Restarts into the board test |
| `L` | Removes a forgotten password, and the Wi-Fi and Mail sign-ins |

Log with `ESP_LOGI(TAG, ...)`, `ESP_LOGW`, and `ESP_LOGE`. Code that should also
build on a PC must not include `esp_log.h`.

### Lock-ups and crashes

If the UI task doesn't come around for 20 seconds, `watch()` prints `LOCKED UP`
with a backtrace of every task and restarts. The monitor has a filter that turns
backtraces into file names and lines, if the `.elf` matches the running build.
By hand, use the `xtensa-esp32s3-elf-addr2line` tool from PlatformIO's
`toolchain-xtensa-esp-elf` package:

```text
xtensa-esp32s3-elf-addr2line -pfiaC -e firmware.elf 0x42012345 0x42006789
```

### The board test

Cmd+Shift+B restarts into a test of every part. Run it first when something
looks like a hardware problem. [BRINGUP.md](BRINGUP.md) lists the likely causes
for each failed line.

## Tests on a PC

The Toolbox, most of the apps, and much of the services include no ESP-IDF
headers. They compile with plain `gcc`. The test programs so far are in
`firmware_dist/host_tests/` in the project files, not in the firmware folder.
They run on Linux, or in WSL on Windows, and simulate the card, down to cutting
the power at every single write.

They were written for one release at a time, so expect to adjust paths before
they run. The `README.md` there lists the files to copy from ESP-IDF first.

The Toolbox is the easy part to try by itself. A test includes `tb_host.h` and
plays the part of the shell:

```c
tb_host_start(&app_home, now);                 // opens Home
tb_host_event(&(tb_event){ .type = TB_EV_CHAR, .ch = '\n' });
now += 1000;
tb_host_tick(now);                             // runs timers that are due
tb_host_draw();                                // then look at tb_buffer()
```

In the buffer, each row is 50 bytes, a 1 bit is white, and bit 0 is the leftmost
pixel. Build with `-fsanitize=address,undefined`. It finds mistakes in seconds
that take an evening on a board.

## Recipes

### Add a menu item

1. Add a line to the app's `tb_item` array, such as `{ "Sort", 't', true }`.
2. Raise the count in its `tb_menu`.
3. Handle `TB_EV_CMD` with `ch == 't'` in `event()`. The menu and the shortcut
   send the same event.
4. Add the shortcut to the app's page in `lib/apps/settings/help.c`.

### Add a setting

Auto-lock, new in 1.0.13, is a good one to copy. Search for `auto_lock`,
`ROW_AUTO`, and `lock_seconds`.

1. Add a field at the **end** of `quill_settings` in `settings.h`. On a device
   that updates, it starts at 0, so let 0 mean the old behavior.
2. In `settings_app.c`, add a `ROW_...` name to the enum, its label to `names[]`
   in the same place, its value in `main_row()`, and what Enter does in
   `choose()`.
3. Call `settings_save()` after the change.
4. Describe it in `lib/apps/settings/help.c`.

### Add a service

1. Write the header in `lib/services/include/`, and state which task may call it.
2. Put the code in a folder of its own under `lib/services/`.
3. If it has work to do while other apps are open, add a `..._tick()` call to the
   main loop in `shell.c`. Keep each call under about 25 ms, as `library.c` does.
4. Create a task only for work that blocks or can't wait. Log
   `uxTaskGetStackHighWaterMark(NULL)` once, to see that its stack is big enough.

### Change a font, an icon, or the splash

1. Change the PNG in `assets/`, or the font settings in
   `assets/tools/build_assets.py`. Small symbols are drawn as text in that file.
2. Run `python assets/tools/build_assets.py`. It needs Pillow.
3. For a new icon, declare it in `toolbox.h`.

The files in `lib/toolbox/gen/` are written by that script. Don't edit them.

### Release a version

1. Raise `PROJECT_VER`.
2. Build, upload to your own board, and go through the parts of
   [BRINGUP.md](BRINGUP.md) that your change touches.
3. Type `u` on the console to prove that this version can still update itself.
4. Save `firmware.bin` as `quill-update.bin`, and keep its `firmware.elf`.
5. Commit and tag it: `git tag v1.0.14`.

## Traps

These compile fine and fail later.

- **Strings and menus that aren't copied.** `tb_alert()` copies the message (up
  to 199 characters) but keeps pointers to the button labels. `tb_menus()` keeps
  a pointer to the array. Make those `static` or literals.
- **`tb_go()` waits.** It switches after the current event, so the code after it
  still runs. Called from `open()`, it waits until the next event or timer.
  Its `path` is cut at 63 characters.
- **Timers go on behind an alert, a menu, and the lock screen.** The app still
  gets `TB_EV_TIMER` there. Opening an app stops all timers.
- **`enabled = false` does less than it sounds.** The item can't be chosen in the
  menu, but it isn't grayed out, and its shortcut still reaches the app. Check in
  `event()` too.
- **`tb_chicago36` has only space to `9`.** Any other character, even a colon,
  reads past the end of the font's tables. The other fonts show `?` instead.
- **Fonts are ASCII.** Text from files or the network is UTF-8. Pass it through
  `tb_fold()` before drawing it.
- **Big local arrays overflow the stack.** The UI task has 12 KB for everything.
  Make buffers over about 1 KB `static`, or use `malloc()`.
- **`malloc()` over 16 KB gives you PSRAM.** That is good for text, but the card
  and the display need internal memory. Go through a small `static` buffer, as
  `files.c` does.
- **`net_cancel()` stops whatever is running,** even another app's job. Call it
  only when your own job is the one in progress. It never stops a `net_run()`.
- **`net_explain()` mentions the weather service** in two of its messages. A new
  network app needs its own words for `NET_NO_INTERNET` and `NET_BAD_REPLY`.
- **Don't rename the project.** `project(typewriter)` in `CMakeLists.txt` is
  checked by the updater. With another name, every existing Quill calls the
  update file damaged.
- **The two sample songs are listed twice,** in `platformio.ini` and in
  `src/CMakeLists.txt`. Another embedded file has to be in both as well.

## Where the documents and the code differ

ARCHITECTURE.md was brought up to date with 1.0.13 on December 27, 2026. It
still describes some things that are planned and marks them that way:

| Planned | In the code today |
| --- | --- |
| Deep sleep, and idle sleep after 2 s (section 4) | Only light sleep |
| `esp_tinyusb`, the card as a USB drive (section 2) | Not built |
| Album art, and cards over 32 GB (section 9) | Not built |
| Files, Journal, Search and a Trash app | Not built |

Nothing mounts the `storage` partition, and there are no tests in `test/` yet.

The code has leftovers as well:

- `tb_app.suspend` is never called. It was meant for deep sleep.
- `tb_app.icon` is never read. Home has its own table of icons.
- The Trash app is written, but nothing opens it.
- A `components/` folder, if your copy has one, is from an experiment with exFAT
  cards in 1.0.2. It is now the same as ESP-IDF's own FatFs, although its README
  says otherwise. Delete it together with `.pio/build`, and build again.

## Good first projects

From small to large:

1. **Open the Trash.** `trash.c` is done except for a way to reach it. Add an
   item to a menu, then add error messages for a card that is out. As it is, it
   doesn't check whether putting a note back worked.
2. **Make `tb_chicago36` safe.** In `glyph_index()` in `canvas.c`, fall back to
   the font's first character when it has no `?`.
3. **Files.** Home already has the icon and the space. `st_folder_*()` lists a
   folder, and `tb_list` shows it.
4. **Search.** Look through the notes in short steps on a timer, the way
   `library.c` reads songs, so that typing never waits.
5. **USB drive mode.** This is the hardest one. It takes over the USB port that
   the console and uploads use, and the card can't be mounted on both sides at
   once.

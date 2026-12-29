# Board bring-up

How to flash and run the board test on rev 1. Everything goes through the
USB-C port; the J4 header is not needed.

## Flash it

1. Open the project folder in VS Code.
2. Delete `sdkconfig.typewriter` if it exists. ESP-IDF rebuilds it from
   `sdkconfig.defaults`, and an old copy would keep the log on J4.
3. Plug in USB-C and slide the power switch **ON** (up).
4. Click **Upload** (the arrow in the status bar). If it can't connect, hold
   **BOOT**, tap **RESET**, release **BOOT**, and upload again. After an
   upload started that way, tap **RESET** once.
5. Click **Serial Monitor** (the plug icon), then type `?` to print the
   status. Messages from before the monitor opened are lost, so this is the
   reliable way to see the results.

## What you should see

The Quill splash shows for about 1.5 seconds, and then the Home screen opens.
The strip at the bottom shows the latest note. Without a microSD card, it
says "Insert a microSD card" and looks again every three seconds.

## Check Home

1. Move around the icons with the joystick. Enter or a push opens one.
   Everything works except Files, which shows a "coming soon" box.
2. Press the wheel to open Notes, and press it again to open a note. Press
   it twice quickly to go back to the list, and twice again to go Home.
   From an open note, hold the wheel for one second to save and go Home.
3. Hold **Alt** for half a second. The key map shows until you let go.

## Check Notes

1. Open Notes, press **Cmd+N**, type a few lines, and stop. The bottom right
   corner goes from "Editing" to "Saved" about 1.5 seconds after the last
   key.
2. Slide the power switch OFF without leaving the note, then ON. The note
   should be in the list, complete.
3. Open a note, pull the card out, and type. The corner should say "Not
   saved: check card". Put the card back; it should say "Saved" within a few
   seconds.
4. Read the card on a computer. Each note is a `.txt` file in `Notes`, named
   after its first line.

| Keys | Action |
| --- | --- |
| Cmd+N | New note |
| Enter, joystick push or wheel push | Open the selected note |
| Cmd+Backspace or double wheel push | Back: closes a box, a menu, or the note |
| Cmd+H or wheel held for 1 second | Go Home, from any app |
| Cmd+Space | Open the menus |
| Cmd+Shift+Backspace | Move the note to the card's `Trash` folder |
| Shift+joystick | Select text |
| Cmd+joystick | Move by word or by paragraph |
| Cmd+X, C, V, Z, A | Cut, copy, paste, undo, select all |
| Cmd+Shift+P | Save a screenshot to the card's `Screens` folder |
| Cmd+Shift+B | Save, then restart into the board test |

On the USB console, `?` prints the status, `p` takes a screenshot, `u`
tests an update, `b` starts the board test, and a capital `L` removes a
forgotten password.

## Check folders in Notes

1. In the list, press **Cmd+Shift+N** and type a name. The folder shows up on
   the left.
2. Push the stick right, choose a note, and press **Cmd+M** to move it.
3. Push the stick left and choose folders. The list follows.
4. **Cmd+R** renames the folder, and **Cmd+Shift+D** deletes it. Its notes must
   all still be in **All Notes**.
5. Open a note in a folder, type, and go back. It must stay in its folder.

## Check the battery symbol

1. On battery, the menu bar shows a percentage and a battery.
2. Plug in USB. A bolt appears within two seconds.
3. Leave it plugged in until it is full. The bolt turns into a plug at 100%.
   The green light by the switch should go off at about the same time. If it
   goes off much earlier or later, note both times; they set `TAIL_MS` in
   [`charge.c`](../lib/services/power/charge.c).
4. Without a battery fitted, it says "No battery" after a few seconds on USB.

`?` on the console prints the voltage, the exact percentage, and the state:
0 on battery, 1 charging, 2 charged, 3 no battery.

## Check Settings and Weather

1. Open **Settings** and choose **Wi-Fi**. The list shows 2.4 GHz networks,
   strongest first.
2. Choose yours, type the password, and press Enter. Push the stick left and
   right to reach symbols that no key has, and push it in to type one.
3. Try a wrong password once. It should say so within 20 seconds.
4. Open **Weather**, press Enter, and type a city or a ZIP code. Choose the
   place, and the forecast shows.
5. Turn the router off, or walk out of range, and press **Cmd+R**. A message
   explains what's wrong, and the last forecast stays.
6. Switch off and on. Open **Weather** with no Wi-Fi: the last forecast is
   there, with its date and time.
7. Unplug USB and choose **Sleep** while Weather says "Updating...". Quill
   should sleep once Wi-Fi is off, and wake on a key.

The console prints a `net:` line for each job, with the result number
(1 is good; the list is in [`net.h`](../lib/services/include/net.h)) and the
stack space left.

Settings also has **Help**: a page for each app, with its shortcuts. Turn the
wheel to scroll, and push the stick left or right for the other pages.

## Check Mail

1. Put a card in, set up Wi-Fi, and open **Mail**. Press **Enter** and choose
   Gmail. Type the address and an app password from
   <https://myaccount.google.com/apppasswords>.
2. The newest 30 messages show up. The first check takes the longest.
3. Read one, then press **Cmd+R** to answer it and **Cmd+Enter** to send it.
   "Outbox: 1 waiting" goes away once it is sent.
4. Turn the router off and send another. It must wait in the Outbox, and go
   out with the next **Cmd+R**.

The `net:` line on the console shows the stack space left. It should stay above
1000.

## Check the clock

1. Turn Quill off and on with Wi-Fi and a weather place set up. The time shows
   in the menu bar, left of the battery, within a minute.
2. In **Settings**, forget the network, then turn Quill off and on. The menu
   bar shows no time. Open **Date and time**, set it with the stick, and press
   **Enter**. The time shows up.
3. Let Quill sleep for 10 minutes and wake it. The time should still be right.

## Check Tasks

1. Put a card in, open **Tasks**, and type a few words. Push the stick down to
   **Due** and right to choose a day. Press **Enter** to save.
2. Push the stick in to check a task off, and again to undo it. Push it left or
   right to move a task between Today, Upcoming and Someday.
3. **Enter** edits a task, **Cmd+D** shows finished ones, and
   **Cmd+Shift+Backspace** deletes one.
4. Hold the wheel in for a second to go Home. The strip at the bottom counts the
   tasks due.
5. Pull the card out and check a task off. A message must say that it couldn't
   be saved. Put the card back in and try again.

## Check Calendar

1. Open **Calendar**. The stick moves by day, and the wheel by week, or by
   month when turned all the way.
2. Type a name for a new event, set its time, and press **Enter**. **Cmd+A**
   makes it last all day.
3. Press **Enter** on a day to see its hours, and **Enter** on an event to
   change it.
4. Make an event that repeats every week. In the day view, **Cmd+K** removes it
   from one day only.
5. Export a calendar from Google, name it `calendar.ics`, and put it in the
   card's `Calendar` folder. Its events show up.

6. Give a task a due date in Tasks. It shows up in the Calendar with a small
   box. In the day view, push the stick to check it off. Then open Tasks: it must
   be checked off there too.
7. **Cmd+Shift+N** makes a task for the selected day.

## Check Music

Start with the headphones off your ears. The volume has 16 steps and starts
at 8.

1. Open **Music**. With no songs on the card, press **Enter** to add two sample
   songs. On a card that has songs, they are listed after a short while.
2. Open **Songs** and press **Enter** on one. In the samples, the melody is
   louder on the left and the bass is louder on the right, so both sides can be
   checked.
3. On Now Playing, push the stick to pause. Left and right skip, and holding
   them winds through the song. Up, down and the wheel change the volume.
4. Hold the wheel in for 1 second to go Home, and open Notes. The music goes
   on, and a small note shows in the menu bar. Hold **Cmd** and turn the wheel
   to change the volume.
5. Type quickly, and save a note. The sound must not stutter.
6. Pull the card out. The music goes on for a while, then pauses. Put the card
   back in and press play.
7. Pause for 10 seconds and play again. Listen for pops when the amp turns off
   and on.
8. Choose **Sleep** from the quill menu while music plays. It must stop, and
   the song must still be there after waking.

When the sound turns off, the console prints a line with `stack left`. A number
below 1000 is worth reporting.

## Check sleep

1. Unplug USB. While it's plugged in, the sleep screen shows but the chip
   stays on, so that it can be flashed.
2. In a note, press **Cmd+Space**, move left to the quill menu, and choose
   **Sleep**. The welcome picture shows with "Asleep. Press any key." It must
   not fade or flicker.
3. Press a letter. The note comes back, but that letter is not typed. The
   next one is.
4. Leave Quill alone for two minutes, then press a letter twice. Only the
   second one is typed.
5. Let it sleep again and plug in USB. The sleep screen stays, and within 30
   seconds the computer sees the port again, and an upload works.
6. With USB in, choose **Sleep**, and also leave Quill alone for two minutes.
   The sleep screen must show both times, and a key must end it.
7. Choose **Sleep** with USB in, then unplug it. The sleep screen stays.

8. Press **Cmd+Shift+L** in a few apps. Quill must fall asleep each time.

To measure the sleep current, put a meter in series with the battery.

## Check the password

1. In **Settings**, choose **Password** and type one. Press **Cmd+Shift+L**, then
   any key. Quill asks for the password, and the right one brings back the same
   screen.
2. Type a wrong one three times. The screen explains what to do if it is
   forgotten.
3. Switch Quill off and on. It must ask again.
4. On the USB console, type a capital `L`. The password is gone, and so are the
   Wi-Fi network and the Mail account.
5. Set it again, put an empty file named `quill-unlock.txt` on the card, and
   switch Quill off and on. The result must be the same as in step 4.
6. In **Settings**, press Enter on **Auto-lock** until it says 15 seconds. Leave
   Quill alone. It must fall asleep after 15 seconds, and the setting must
   still be there after switching Quill off and on.

## Check the thumbwheel press

On Home, a press opens the app at once. In a list, it takes about a fifth of a
second after letting go. Press twice to go back. If two presses are often taken
for two single ones, raise `DOUBLE_MS` in
[`scan.c`](../lib/services/input/scan.c).

## Version numbers and lock-ups

The welcome screen and **About Quill** show the version, such as 1.0.3. Raise
the last number of `PROJECT_VER` in `CMakeLists.txt` for every build that goes
on a board, so it's clear which board runs what.

If Quill stops responding for 20 seconds, it prints `LOCKED UP` and a list of
backtraces on the USB console, restarts, and says so on the Home screen. Keep
the `firmware.elf` of that build, because the backtraces need it.

A pause of more than 0.3 seconds prints a `Slow:` line that names the part
that caused it, and `?` prints the longest one since power-on.

`?` also prints a `Keyboard link` line. All its counts should stay at 0. Each
failed read is tried again, so a few failures lose no keys, but they point to a
weak link: check the solder at U1 pins 2, 3 and 21 to 24, R8, R9, and U5 pads 8
and 9. If U1 stops answering, a `tca9555:` line names the joints to check.

## Check a microSD update

1. Copy `quill-update.bin` to the top level of the card, next to `Notes`.
2. Put the card in and turn Quill on. "Updating Quill" shows a progress bar.
3. Quill restarts. **About Quill**, in the quill menu, shows the new version,
   and the file is gone from the card.

If your computer can't write to cards, connect USB, put a card in, and type
`u` in the serial monitor. Quill copies itself to the card as
`quill-update.bin`, restarts, and installs it. Then type `?`: it should say
"running from ota_1" (or ota_0 if it said ota_1 before).

To make an update file, change `PROJECT_VER` in `CMakeLists.txt`, build, and
copy `.pio/build/typewriter/firmware.bin` to the card as `quill-update.bin`.
Uploading over USB always goes back to the first app slot, so it is safe to
mix the two ways.

## Board test

Press **Cmd+Shift+B**, or type `b` in the serial monitor. The report looks
like this:

```text
===== Quill board test =====
[ OK ] Memory    16 MB flash, 8 MB PSRAM
[ OK ] Display   on, judge by eye
[ OK ] VCOM      4 toggles in 2 s
[ OK ] Keyboard  press every key
[ OK ] Battery   4.02 V
[ OK ] USB       5.03 V
[ OK ] microSD   30436 MB, 4-bit, 20 MHz
[....] Audio     press Cmd+T
```

## Tests

1. **Keys:** press all 32 keys, the five joystick directions, and the wheel.
   Each box on the screen turns black. Stop at "42 of 42".
2. **Typing:** Shift gives capitals, and Alt gives the second character.
   Holding a letter repeats it. Enter clears the line.
3. **Wheel:** turn it slowly each way and watch the log. The contact that
   prints first is the light-turn one.
4. **microSD:** put in a FAT32 card and press **Cmd+S**. The test
   writes a 512 KB temporary file, reads it back, and deletes it. It never formats
   the card. The card is powered down afterward, so it is safe to remove.
5. **Audio:** plug in headphones, keep them off your ears, and press
   **Cmd+T**. A tone plays left, then right, then both.
   Nine notes follow. They must get louder four times, and then quieter four
   times. If all nine are the same, U6 doesn't step its volume: quiet notes
   point to UP/DN (U5 pad 19, U6 pin 6), and loud ones to CLOCK (U5 pad 21, U6
   pin 4). The test finds solder bridges on these pins by itself.
6. **Display:** press **Cmd+P** for the gray patterns, again for solid
   black, and again to return.
7. **Battery only:** unplug USB. The screen should stay on, and the USB line
   should read "not plugged in" within 10 seconds.

## Commands on the USB console

| Key | Action |
| --- | --- |
| `?` | Print the report |
| `t` | Play the tone |
| `s` | Test the microSD card |
| `p` | Next display pattern |
| `k` | Forget which keys were pressed |
| `r` | Restart into Quill |

## If something fails

| Line | Likely cause |
| --- | --- |
| Memory shows 0 MB PSRAM | Not an N16R8 module, or a module joint |
| Display "IO14 shorted to IO13" | Bridge between U5 pads 21 and 22 |
| VCOM shows 0 toggles | The ULP program did not start; send the log |
| VCOM says "pin stuck" | IO4 is shorted or bridged |
| Keyboard fails | U1 power, SDA or SCL joints, R8, R9 |
| Keyboard "no INT from U1" | Open joint at U1 pin 1 (INT) |
| Keyboard "IO6 not reaching R10" | Module pad 6 joint, or R10 |
| Battery under 2.5 V | No battery, or the SW34 pin 5 to 6 bridge |
| Tone pops only at the start or end | C1, C24, C21, or the amp powering up |
| Tone pops or cuts out while playing | U4, U6, C15, or J6 joints |
| microSD "no card" | Card not seated, Q2, or a J5 joint |
| microSD "is not FAT32" | Over 32 GB, or damaged; reformat it on a computer |

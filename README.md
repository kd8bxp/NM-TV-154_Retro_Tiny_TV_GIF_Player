
# NM-TV-154 Retro Tiny TV GIF Player (ESP32)

An interactive multi-channel GIF player for the **NM-TV-154** (ESP32 + 240×240 ST7789 TFT + capacitive top touch button). It loops full-screen animated clips from flash memory and plays a centered "channel-switch" static burst animation whenever you tap the top capacitive touch button.

## Features
* **Multi-Clip Playlist:** Cycles through multiple looping GIF animations stored in `PROGMEM`.
* **Channel-Switch Transition:** Tapping the top touch pad (`GPIO 32` / `T9`) interrupts the current clip, plays a short transition animation once, and automatically starts the next clip.
* **Auto-Centering for Smaller Transitions:** Automatically centers transition animations smaller than `240×240` (such as `220×165`) and clears the screen edges to black.
* **Noise-Filtered Capacitive Touch:** Auto-calibrates on boot and requires consecutive threshold reads to prevent SPI display noise from triggering false channel switches.
* **100% Open-Source Default Assets:** Includes a Python Pillow generator script (`scripts/make_tv_gifs.py`) and pre-built retro "off-air" broadcast test patterns (`transition.h`, `1.h`, `2.h`, `3.h`) so the project compiles and runs out of the box.

---

## Hardware & Pinout (NM-TV-154)

| Function | ESP32 GPIO | Notes |
| :--- | :--- | :--- |
| **TFT Power Enable** | `GPIO 21` | Active `LOW` |
| **TFT Backlight** | `GPIO 19` | Active `LOW` on this board revision |
| **Top Touch Button** | `GPIO 32` (`T9`) | Auto-calibrates baseline on boot (keep finger off during power-up) |
| **Display** | `240×240` SPI TFT | ST7789 driver (configure SPI pins in `TFT_eSPI` `User_Setup.h`) |

---

## Libraries & Partition Setup
* [TFT_eSPI](https://github.com) by Bodmer
* [AnimatedGIF](https://github.com) by Larry Bank

### Flash Partition Configuration
Because storing multiple animated GIFs in `PROGMEM` can exceed the default 1.3 MB ESP32 app partition when swapping in larger custom clips, configure PlatformIO to use `huge_app.csv` (~3.14 MB app space) in your `platformio.ini`:

```ini
[env:nm-tv-154]
board_build.partitions = huge_app.csv
```

---

## Quick Start
1. Clone this repository and open it in **PlatformIO** (or Arduino IDE).
2. Configure `TFT_eSPI` for your NM-TV-154 ST7789 pinout.
3. Build and upload—the project compiles out of the box using the included retro broadcast test cards (`transition.h`, `1.h`, `2.h`, `3.h`).
4. Keep your finger off the top touch pad for the first ~250 ms after power-on while the touch baseline calibrates.

---

## Using Your Own Custom GIFs

Want to load your own classic TV clips or custom animations for personal use? Replace `transition.h`, `1.h`, `2.h`, and `3.h` in your `src/` (or `include/`) folder:

### Option A: Regenerate / Customize the Retro Test Patterns (Python)
Requires [Pillow](https://python-pillow.org):
```bash
pip install pillow
python3 scripts/make_tv_gifs.py
```
This outputs `.gif` previews alongside ready-to-compile `transition.h`, `1.h`, `2.h`, and `3.h` files.

### Option B: Convert Any Existing GIF (GIMP + FileToCArray)
1. **Resize & Prepare in GIMP:**
   * Open your `.gif` in **GIMP**.
   * Go to **Image > Scale Image...** and set the size to `240×240` px (smaller dimensions like `220×165` also work for transitions and will auto-center on screen).
   * *(Optional)* Optimize frame deltas to save ESP32 flash space: **Filters > Animation > Optimize (for GIF)**.
     * *Tip:* If a GIF shows pixel artifacts during playback, use **Filters > Animation > Unoptimize** instead and convert to **Image > Mode > Indexed** with **Color dithering: None** before exporting.
   * Export via **File > Export As...** (`*.gif`) and make sure **As animation** is checked.
2. **Convert Each GIF to a C Byte Array:**
   * Open [File to C Style Array Converter](https://github.io).
   * Upload your `.gif` and set:
     * **Code Format:** `Hex (0x00)`
     * **Treat as binary:** Checked (`[x]`)
     * **static:** Unchecked (`[ ]`)
     * **const:** Checked (`[x]`)
     * **unsigned:** Unchecked (`[ ]`)
     * **Data type:** `uint8_t`
     * **PROGMEM:** Checked (`[x]`)
   * Rename the generated array inside each `.h` file to match what `main.cpp` expects:
     * `transition.h` → `const uint8_t gif_transition[] PROGMEM = { ... };`
     * `1.h` → `const uint8_t gif_1[] PROGMEM = { ... };`
     * `2.h` → `const uint8_t gif_2[] PROGMEM = { ... };`
     * `3.h` → `const uint8_t gif_3[] PROGMEM = { ... };`
   * Save the `.h` files in your `src/` (or `include/`) folder and re-flash.

---

## Example

![example.gif](example.gif)

---

## Disclaimer & Trademarks
* **Personal / Educational Use:** This project is an independent, open-source hobby firmware build for the NM-TV-154 development board. It is provided "as is" without warranty or ongoing support.
* **No Copyrighted Media Included:** Only original, procedurally generated broadcast test patterns are included in this repository. Users are responsible for ensuring they have the legal right to use any custom GIF animations they convert for personal use.
* **Trademarks:** Any references to retro television formats or classic shows are for descriptive context only. This project is not affiliated with, endorsed by, or connected to any television studio, copyright holder, or commercial novelty TV manufacturer.

## License
This project is licensed under the **GNU General Public License v3.0 (GPLv3)** — see the [LICENSE](LICENSE) file for details.

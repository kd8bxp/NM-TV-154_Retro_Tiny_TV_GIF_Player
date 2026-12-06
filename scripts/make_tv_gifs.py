import os
import io
import random
from PIL import Image, ImageDraw, ImageFont

def save_gif_and_header(frames, duration_ms, loop_count, gif_name, header_name, array_name):
    # Convert frames to 256-color palette without dithering for crisp LCD output
    p_frames = [f.convert("P", palette=Image.ADAPTIVE, colors=256, dither=Image.Dither.NONE) for f in frames]

    buf = io.BytesIO()
    p_frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=p_frames[1:],
        duration=duration_ms,
        loop=loop_count,
        optimize=False
    )
    gif_bytes = buf.getvalue()

    with open(gif_name, "wb") as f:
        f.write(gif_bytes)

    with open(header_name, "w") as f:
        f.write("#pragma once\n#include <Arduino.h>\n\n")
        f.write(f"const uint8_t {array_name}[] PROGMEM = {{\n")
        for i in range(0, len(gif_bytes), 16):
            chunk = ", ".join(f"0x{b:02X}" for b in gif_bytes[i:i+16])
            f.write(f"    {chunk},\n")
        f.write("};\n")
    print(f"Generated {header_name} ({len(gif_bytes)} bytes)")

# 1. Transition: 220x165 TV Static Snow Burst (plays once -> loop=1)
def make_static_transition():
    w, h = 220, 165
    frames = []
    shades = [(15, 15, 15), (70, 70, 70), (140, 140, 140), (210, 210, 210), (250, 250, 250)]
    for f_idx in range(10):
        img = Image.new("RGB", (w, h), (0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Draw 3x3 static blocks for fast generation and authentic chunky CRT noise
        for y in range(0, h, 3):
            for x in range(0, w, 3):
                c = random.choice(shades)
                draw.rectangle([x, y, x + 2, y + 2], fill=c)
        # Add a bright horizontal sync tear bar moving down
        tear_y = (f_idx * 18) % h
        draw.rectangle([0, tear_y, w, tear_y + 6], fill=(255, 255, 255))
        frames.append(img)
    save_gif_and_header(frames, 50, 1, "transition.gif", "transition.h", "gif_transition")

# 2. GIF 1: 240x240 SMPTE Color Bars with subtle rolling CRT refresh line
def make_color_bars():
    w, h = 240, 240
    top_colors = [
        (192, 192, 192), # White/Gray
        (192, 192, 0),   # Yellow
        (0, 192, 192),   # Cyan
        (0, 192, 0),     # Green
        (192, 0, 192),   # Magenta
        (192, 0, 0),     # Red
        (0, 0, 192)      # Blue
    ]
    mid_colors = [
        (0, 0, 192), (19, 19, 19), (192, 0, 192), (19, 19, 19),
        (0, 192, 192), (19, 19, 19), (192, 192, 192)
    ]

    base = Image.new("RGB", (w, h), (19, 19, 19))
    draw = ImageDraw.Draw(base)
    bar_w = w / 7.0

    for i, c in enumerate(top_colors):
        draw.rectangle([int(i * bar_w), 0, int((i + 1) * bar_w), 160], fill=c)
    for i, c in enumerate(mid_colors):
        draw.rectangle([int(i * bar_w), 160, int((i + 1) * bar_w), 182], fill=c)
    # Bottom PLUGE / black & white reference blocks
    draw.rectangle([0, 182, 42, 240], fill=(0, 33, 76))
    draw.rectangle([42, 182, 85, 240], fill=(255, 255, 255))
    draw.rectangle([85, 182, 128, 240], fill=(50, 0, 106))
    draw.rectangle([128, 182, 171, 240], fill=(19, 19, 19))
    draw.rectangle([171, 182, 195, 240], fill=(9, 9, 9))
    draw.rectangle([195, 182, 218, 240], fill=(29, 29, 29))
    draw.rectangle([218, 182, 240, 240], fill=(19, 19, 19))

    frames = []
    for f_idx in range(12):
        frame = base.copy()
        f_draw = ImageDraw.Draw(frame)
        scan_y = f_idx * 20
        f_draw.rectangle([0, scan_y, w, scan_y + 3], fill=(240, 240, 240))
        frames.append(frame)
    save_gif_and_header(frames, 80, 0, "1.gif", "1.h", "gif_1")

# 3. GIF 2: 240x240 "OFF AIR / PLEASE STAND BY" Retro Test Card
def make_standby_card():
    w, h = 240, 240
    frames = []
    for f_idx in range(8):
        img = Image.new("RGB", (w, h), (22, 24, 28))
        draw = ImageDraw.Draw(img)
        # Outer white broadcast border & corner crosshairs
        draw.rectangle([8, 8, w - 9, h - 9], outline=(220, 220, 220), width=3)
        draw.rectangle([16, 16, w - 17, h - 17], outline=(100, 100, 110), width=1)

        # Center circle & crosshairs
        draw.ellipse([50, 50, 190, 190], outline=(200, 200, 200), width=2)
        draw.line([(120, 16), (120, 224)], fill=(90, 90, 100), width=1)
        draw.line([(16, 120), (224, 120)], fill=(90, 90, 100), width=1)

        # Center banner box
        draw.rectangle([34, 96, 206, 144], fill=(180, 30, 30), outline=(255, 255, 255), width=2)
        draw.text((64, 106), "PLEASE STAND BY", fill=(255, 255, 255))
        draw.text((78, 124), "STATION OFF AIR", fill=(255, 220, 120))

        # Blinking live/carrier indicator dot
        dot_color = (255, 60, 60) if (f_idx % 4 < 2) else (70, 20, 20)
        draw.ellipse([114, 162, 126, 174], fill=dot_color, outline=(255, 255, 255))
        frames.append(img)
    save_gif_and_header(frames, 150, 0, "2.gif", "2.h", "gif_2")

# 4. GIF 3: 240x240 Monochrome Geometric Resolution Target
def make_mono_target():
    w, h = 240, 240
    frames = []
    for f_idx in range(12):
        img = Image.new("RGB", (w, h), (30, 30, 30))
        draw = ImageDraw.Draw(img)
        # Grid lines
        for g in range(0, 240, 24):
            draw.line([(g, 0), (g, 240)], fill=(75, 75, 75), width=1)
            draw.line([(0, g), (240, g)], fill=(75, 75, 75), width=1)
        # Concentric target rings
        for r in (35, 65, 95):
            draw.ellipse([120 - r, 120 - r, 120 + r, 120 + r], outline=(230, 230, 230), width=2)
        # Corner calibration circles
        for cx, cy in [(38, 38), (202, 38), (38, 202), (202, 202)]:
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline=(200, 200, 200), width=2)
            draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(230, 230, 230))
        # Animated center pulse ring
        pulse_r = 6 + (f_idx * 2)
        draw.ellipse([120 - pulse_r, 120 - pulse_r, 120 + pulse_r, 120 + pulse_r], outline=(255, 255, 255), width=2)
        frames.append(img)
    save_gif_and_header(frames, 90, 0, "3.gif", "3.h", "gif_3")
if __name__ == "__main__":
    make_static_transition()
    make_color_bars()
    make_standby_card()
    make_mono_target()
    print("Done! Copy transition.h, 1.h, 2.h, and 3.h into your src/ folder.")

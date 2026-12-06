
/* Dec 2026, LeRoy F. Miller and Gemini.
   Removed snow overlay; added transition animation and multi-GIF switching.

 Copyright (C) 2026 LeRoy F. Miller
 This program is free software: you can redistribute it and/or modify
 it under the terms of the GNU General Public License as published by
 the Free Software Foundation, either version 3 of the License, or
 (at your option) any later version.

 This program is distributed in the hope that it will be useful,
 but WITHOUT ANY WARRANTY; without even the implied warranty of
 MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 GNU General Public License for more details.
*/

#include <Arduino.h>
#include <SPI.h>
#include <TFT_eSPI.h>
#include <AnimatedGIF.h>

// Include your animation header files
// Ensure the array names inside match: gif_transition, gif_1, gif_2, gif_3
#include "transition.h"
#include "1.h"
#include "2.h"
#include "3.h"

#define TFT_PWR_PIN 21
#define TFT_BL_PIN  19
#define TOUCH_PIN   32  // Capacitive touch button (T9)

TFT_eSPI tft = TFT_eSPI();
AnimatedGIF gif;

// --- Animation Playlist Configuration ---
struct GifAsset {
    const uint8_t* data;
    size_t size;
};

const GifAsset mainGifs[] = {
    {gif_1, sizeof(gif_1)},
    {gif_2, sizeof(gif_2)},
    {gif_3, sizeof(gif_3)}
};
const int NUM_MAIN_GIFS = sizeof(mainGifs) / sizeof(mainGifs[0]);

int currentGifIndex = 0;
bool playingTransition = false;

// --- Timing & Touch State ---
unsigned long nextGifFrameTime = 0;

uint16_t touchBaseline = 40;
uint16_t touchThreshold = 35;
bool wasTouched = false;
unsigned long lastTouchTime = 0;
int touchStreak = 0;
int gifOffsetX = 0;
int gifOffsetY = 0;

void calibrateTouch() {
    uint32_t sum = 0;
    for (int i = 0; i < 20; i++) {
        sum += touchRead(TOUCH_PIN);
        delay(10);
    }
    touchBaseline = sum / 20;
    // Start at 88% of baseline (adjust up for MORE sensitive, down for LESS sensitive)
    touchThreshold = (uint16_t)(touchBaseline * 0.88f);
    Serial.printf("Touch Baseline: %d | Threshold: %d\n", touchBaseline, touchThreshold);
}

bool checkTouchButton() {
    uint16_t val = touchRead(TOUCH_PIN);

    if (val > 0 && val < touchThreshold) {
        touchStreak++;
        // Require 3 consecutive reads below threshold to ignore SPI noise spikes
        if (touchStreak == 3 && !wasTouched && (millis() - lastTouchTime > 300)) {
            wasTouched = true;
            lastTouchTime = millis();
            Serial.printf("TOUCHED! Val: %d / Baseline: %d\n", val, touchBaseline);
            return true;
        }
    } else {
        touchStreak = 0;
        wasTouched = false;
    }
    return false;
}

void GIFDraw(GIFDRAW *pDraw) {
    uint8_t *s = pDraw->pPixels;
    uint16_t *usPalette = pDraw->pPalette;
    int y = pDraw->iY + pDraw->y + gifOffsetY; // Added gifOffsetY
    int drawX = pDraw->iX + gifOffsetX;         // Added gifOffsetX
    int iWidth = pDraw->iWidth;

    if (y < 0 || y >= 240 || drawX < 0 || drawX >= 240 || iWidth < 1) return;
    if (iWidth + drawX > 240) iWidth = 240 - drawX;

    uint16_t lineBuf[240];

    if (pDraw->ucHasTransparency) {
        uint8_t ucTransparent = pDraw->ucTransparent;
        int x = 0;
        while (x < iWidth) {
            while (x < iWidth && s[x] == ucTransparent) x++;
            int runStart = x;
            while (x < iWidth && s[x] != ucTransparent) {
                lineBuf[x] = usPalette[s[x]];
                x++;
            }
            int runLen = x - runStart;
            if (runLen > 0) {
                tft.pushImage(drawX + runStart, y, runLen, 1, &lineBuf[runStart]);
            }
        }
    } else {
        for (int x = 0; x < iWidth; x++) {
            lineBuf[x] = usPalette[s[x]];
        }
        tft.pushImage(drawX, y, iWidth, 1, lineBuf);
    }
}

void setup() {
    Serial.begin(115200);

    // Pre-initialize power and backlight pins as OUTPUT for newer ESP32 Arduino cores
    pinMode(TFT_PWR_PIN, OUTPUT);
    digitalWrite(TFT_PWR_PIN, LOW);
    pinMode(TFT_BL_PIN, OUTPUT);
    digitalWrite(TFT_BL_PIN, LOW);

    tft.begin();
    tft.setRotation(0);
    tft.setSwapBytes(true);
    tft.fillScreen(TFT_BLACK);

    calibrateTouch();
    gif.begin(LITTLE_ENDIAN_PIXELS);
}

void loop() {
    // Select either the transition GIF or the active main GIF
    const uint8_t* activeData = playingTransition ? gif_transition : mainGifs[currentGifIndex].data;
    size_t activeSize = playingTransition ? sizeof(gif_transition) : mainGifs[currentGifIndex].size;

    if (gif.open((uint8_t *)activeData, activeSize, GIFDraw)) {

        gifOffsetX = (240 - gif.getCanvasWidth()) / 2;
        gifOffsetY = (240 - gif.getCanvasHeight()) / 2;
        if (gifOffsetX < 0) gifOffsetX = 0;
        if (gifOffsetY < 0) gifOffsetY = 0;

        // Clear screen so smaller GIFs don't leave old frames on the edges
        tft.fillScreen(TFT_BLACK);

        int frameDelayMs = 0;
        nextGifFrameTime = 0; // Render first frame immediately

        while (true) {
            unsigned long now = millis();

            // Check touch button (ignore touches while transition is already playing)
            if (!playingTransition && checkTouchButton()) {
                playingTransition = true;
                currentGifIndex = (currentGifIndex + 1) % NUM_MAIN_GIFS;
                Serial.printf("Playing transition -> switching to GIF #%d\n", currentGifIndex + 1);
                break; // Exit inner loop to close current GIF and start transition
            }

            if (now >= nextGifFrameTime) {
                if (!gif.playFrame(false, &frameDelayMs)) {
                    // Reached the end of the current GIF
                    if (playingTransition) {
                        playingTransition = false; // Transition done; next iteration loads new main GIF
                    }
                    break;
                }
                if (frameDelayMs <= 0) frameDelayMs = 80;
                nextGifFrameTime = now + frameDelayMs;
            }

            yield();
        }
        gif.close();
    } else {
        Serial.println("Failed to open GIF.");
        // Prevent getting stuck in a broken transition state if transition.h fails to open
        playingTransition = false;
        delay(2000);
    }
}
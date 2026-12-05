# 🎄 Smart Wi-Fi Christmas Tree (`Pico 2 W`)

![MicroPython](https://img.shields.io/badge/MicroPython-RP2350-2B2728?style=flat-square&logo=micropython&logoColor=white)
![Hardware](https://img.shields.io/badge/Board-Raspberry%20Pi%20Pico%202%20W-C51A4A?style=flat-square&logo=raspberrypi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

Converting a standard battery-powered (`3×AA`) Christmas tree LED string into a **Wi-Fi Smart IoT Christmas Tree** powered by a **Raspberry Pi Pico 2 W (RP2350)** and a low-side **`2N2222A` NPN BJT PWM driver** — with zero hardcoded Wi-Fi credentials, built-in **Captive Portal DNS**, **mDNS (`http://tree.local`)**, and an ultra-lightweight mobile web UI.

---

## 📸 Demo (Web UI & ON / OFF)

<p align="center">
  <img src="images/web_ui.png" alt="Christmas Tree Web UI at tree.local" width="600" />
</p>

| 🎄 Lights ON (100% PWM) | 🌑 Lights OFF |
| :---: | :---: |
| ![Christmas Tree ON](images/tree_on.jpg) | ![Christmas Tree OFF](images/tree_off.jpg) |

---

## ✨ Features

- **Zero-Config Captive Portal (`ChristmasTree-Setup`)**: On first boot (or if Wi-Fi fails), the Pico 2 W spawns an open AP with a custom DNS server that auto-opens an Apple-style Wi-Fi setup page on your phone.
- **mDNS Local Domain**: Access the control panel directly at `http://tree.local` (customizable during setup) without hunting for IP addresses.
- **Ultra-Lightweight Web UI (< 1.2 KB)**: Instant response with zero page reloads and a throttled brightness slider.
- **1 kHz Hardware PWM Dimmer & Effects**:
  - `ON` / `OFF`
  - Smooth `0–100%` Brightness Dimmer
  - `Breathe` (smooth sine-like fade loop)
  - `Blink` (500 ms toggle)
- **One-Click Wi-Fi Reset**: Change networks anytime directly from the web UI.

---

## 🔧 Hardware & Wiring

![Breadboard Circuit](images/circuit_breadboard.jpg)

### Components
- **Raspberry Pi Pico 2 W** (RP2350 + CYW43439 Wi-Fi)
- **2N2222A** NPN Transistor (TO-18 metal can)
- **Base Resistor** (`330 Ω – 1 kΩ`)
- **3×AA LED String** (Jumbo `JE-03184`, reusing the original battery box series resistor, powered from USB 5V `VBUS`)

<details>
<summary>Original 3×AA Battery Box Label (Jumbo JE-03184)</summary>
<br>
<img src="images/battery_box_label.jpg" alt="Original 3xAA Battery Box Label" width="420" />
</details>

### Pinout Table

| Pico 2 W Pin | Connection |
| :--- | :--- |
| **`GP15` (Pin 20)** | Base Resistor (`330 Ω – 1 kΩ`) → **Base (`B`)** of `2N2222A` |
| **`GND`** | **Emitter (`E`)** of `2N2222A` |
| **`VBUS` (5V)** | Positive (`+`) terminal of the LED string (via original limiting resistor) |
| **`2N2222A Collector (C)`** | Negative (`-`) terminal of the LED string (low-side PWM switch) |

```text
  VBUS (5V) ──► [ LED String + Series Resistor ] ──► Collector (C)
                                                          │
  GP15 (PWM 1kHz) ──► [ 330Ω–1kΩ ] ───────────────► Base (B)  2N2222A
                                                          │
  GND ◄───────────────────────────────────────────── Emitter (E)
```

---

## 🚀 Quick Start

### 1. Flash MicroPython on Pico 2 W
1. Hold the **BOOTSEL** button while plugging the Pico 2 W into USB.
2. Copy [`RPI_PICO2_W.uf2`](RPI_PICO2_W.uf2) onto the mounted `RP2350` drive.

### 2. Upload `main.py`
Using [`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html) (or Thonny):

```bash
mpremote cp main.py :main.py
mpremote reset
```

### 3. First-Time Wi-Fi Setup
1. Connect your phone or laptop to the open Wi-Fi network **`ChristmasTree-Setup`**.
2. The captive portal pops up automatically — select your Wi-Fi network, enter the password, and choose a hostname (default: `tree`).
3. After reboot, open **`http://tree.local`** in your browser!

---

## 📂 Repository Structure

```text
Pico2W-Christmas-Tree/
├── main.py              # Full MicroPython firmware (Captive Portal + Web UI + PWM)
├── RPI_PICO2_W.uf2      # MicroPython UF2 image for Raspberry Pi Pico 2 W
├── images/
│   ├── web_ui.png
│   ├── circuit_breadboard.jpg
│   ├── tree_on.jpg
│   ├── tree_off.jpg
│   └── battery_box_label.jpg
├── LICENSE
└── README.md
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

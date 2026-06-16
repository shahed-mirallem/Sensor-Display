# Sensor-Triggered Display System

A fullscreen Windows display application that reacts to an ESP32-C3 ultrasonic sensor over USB serial. Shows images and plays videos based on whether a person is detected.

## How It Works

| State | Display | Trigger to leave |
|---|---|---|
| IDLE | `pic1.jpg` | Person detected → play opening video |
| OPENING | `opening.mp4` (uninterruptible) | Video ends → show pic2 |
| SHOWING | `pic2.jpg` | Person leaves → play closing video |
| CLOSING | `closing.mp4` (interruptible) | Video ends → back to IDLE, or person returns → restart opening |

Press **Escape** to quit the app.

## Hardware Requirements

- ESP32-C3 SuperMini connected via USB-C to COM12
- Baud rate: 115200
- Sensor sends `1` (person detected) or `0` (person left) as plain text lines

## Software Requirements

- **VLC Media Player** — [Download from videolan.org](https://www.videolan.org/vlc/)
- **Python 3.10+** — [Download from python.org](https://www.python.org/)

## Installation

```bash
# Clone the repo
git clone <your-repo-url>
cd sensor-display

# Install Python dependencies
pip install -r requirements.txt
```

## Media Files

Create a `media/` folder in the project directory (or next to the `.exe`) with:

```
media/
├── pic1.jpg       # Idle image (shown when no one is around)
├── pic2.jpg       # Content image (shown after opening video)
├── opening.mp4    # Plays when person is detected
└── closing.mp4    # Plays when person leaves
```

## Running the App

```bash
python main.py
```

## Building the .EXE

Run `build.bat` (double-click it or run from Command Prompt):

```bat
build.bat
```

The resulting `SensorDisplay.exe` will be in the `dist/` folder. Copy your `media/` folder next to the `.exe` before running on another PC.

> The target PC needs **VLC installed** — but does NOT need Python.

## Changing the COM Port

Open `config.py` and change:

```python
COM_PORT = "COM12"  # Change to your actual COM port
```

## GitHub Actions

Every push to `main` automatically builds `SensorDisplay.exe` and uploads it as a downloadable artifact under the **Actions** tab.

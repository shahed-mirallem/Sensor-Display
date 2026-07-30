# Sensor-Triggered Display System

A fullscreen Windows display application that reacts to an ESP32-C3 ultrasonic sensor over USB serial. Shows images and plays videos based on whether a person is detected.

## How It Works

Videos always play to their natural end — they are never cut short by a sensor change mid-playback. The sensor is only checked once a video finishes, to decide what happens next.

| State | Display | Trigger to leave |
|---|---|---|
| IDLE | `pic1` | Person detected → play opening video |
| OPENING | `opening` video | Video ends: person still present → show pic2; person left → play closing video |
| SHOWING | `pic2` | Person leaves → play closing video |
| CLOSING | `closing` video | Video ends: nobody present → back to IDLE; person present → play opening video again |

Press **Escape** to quit the app.

A separate **operator status window** shows the current state, sensor connection status, live signal value, and a scrolling event log — useful for keeping an eye on things while testing.

## Hardware Requirements

- ESP32-C3 SuperMini (or similar) connected via USB serial
- Sensor sends `1` (person detected) or `0` (person left) as plain text lines

## Software Requirements

- **Python 3.10+** — [Download from python.org](https://www.python.org/)

Video playback uses `ffpyplayer`, which bundles its own decoder — no separate media player installation (e.g. VLC) is required.

## Installation

```bash
# Clone the repo
git clone <your-repo-url>
cd sensor-display

# Install Python dependencies
pip install -r requirements.txt
```

## Configuration

On first run, the app generates a `settings.ini` next to `main.py` (or next to the `.exe`) with defaults. Edit it to match your setup:

```ini
[sensor]
com_port = COM9
baud_rate = 9600
signal_timeout = 6

[display]
fullscreen = true
width = 1920
height = 1080
floor_monitor = 1
status_monitor = 0
```

- `com_port` / `baud_rate` — serial connection to the sensor
- `signal_timeout` — seconds without a `1` before the app treats the signal as `0`
- `floor_monitor` / `status_monitor` — indexes into the detected monitor list; the fullscreen display goes on `floor_monitor`, the operator status window on `status_monitor`

## Media Files

Create a `media/` folder in the project directory (or next to the `.exe`) with:

```
media/
├── pic1.png       # Idle image (shown when no one is around)
├── pic2.png       # Content image (shown after opening video)
├── opening.mp4    # Plays when person is detected
└── closing.mp4    # Plays when person leaves
```

Image formats: `.png`, `.jpg`, `.jpeg`, `.bmp`. Video formats: `.mp4`, `.avi`, `.mov`, `.mkv`.

## Running the App

```bash
python main.py
```

## Building the .EXE

Run `build.bat` (double-click it or run from Command Prompt):

```bat
build.bat
```

The resulting `SensorDisplay.exe` will be in the `dist/` folder. Copy your `media/` folder and `settings.ini` next to the `.exe` before running on another PC.

## GitHub Actions

Every push to `main` automatically builds `SensorDisplay.exe` and uploads it as a downloadable artifact under the **Actions** tab.

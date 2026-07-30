import os
import sys
import configparser
import ctypes
from ctypes import wintypes

_BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
MEDIA_FOLDER   = os.path.join(_BASE, "media")
_SETTINGS_FILE = os.path.join(_BASE, "settings.ini")


def _get_monitors():
    """Return list of monitor dicts sorted primary first."""
    monitors = []

    def _cb(hMon, hdcMon, lprcMon, dwData):
        r = lprcMon.contents
        monitors.append({"x": r.left, "y": r.top,
                         "w": r.right - r.left, "h": r.bottom - r.top})
        return 1

    try:
        PROC = ctypes.WINFUNCTYPE(
            ctypes.c_bool,
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(wintypes.RECT),
            ctypes.POINTER(ctypes.c_ulong),
        )
        ctypes.windll.user32.EnumDisplayMonitors(None, None, PROC(_cb), 0)
    except Exception:
        monitors = [{"x": 0, "y": 0, "w": 1366, "h": 768}]

    # Primary monitor (contains origin 0,0) first
    monitors.sort(key=lambda m: not (m["x"] <= 0 < m["x"] + m["w"] and
                                     m["y"] <= 0 < m["y"] + m["h"]))
    return monitors


MONITORS = _get_monitors()


def _load():
    cfg = configparser.ConfigParser()
    if os.path.exists(_SETTINGS_FILE):
        cfg.read(_SETTINGS_FILE)
    else:
        sec = MONITORS[1] if len(MONITORS) > 1 else MONITORS[0]
        cfg["sensor"]  = {
            "com_port":          "COM9",
            "baud_rate":         "9600",
            "signal_timeout":    "6",
        }
        cfg["display"] = {
            "fullscreen":        "true",
            "width":             str(sec["w"]),
            "height":            str(sec["h"]),
            "floor_monitor":     "1",   # index into MONITORS list
            "status_monitor":    "0",
            "mode":              "dual",  # "single" = 1 pic + 1 video, "dual" = 2 pics + 2 videos
        }
        with open(_SETTINGS_FILE, "w") as f:
            cfg.write(f)
    return cfg


_cfg = _load()

COM_PORT               = _cfg.get("sensor",  "com_port",       fallback="COM9")
BAUD_RATE              = int(_cfg.get("sensor",  "baud_rate",   fallback="9600"))
SIGNAL_TIMEOUT         = float(_cfg.get("sensor", "signal_timeout", fallback="6"))
FULLSCREEN             = _cfg.getboolean("display", "fullscreen",   fallback=True)
SCREEN_WIDTH           = int(_cfg.get("display", "width",           fallback="1920"))
SCREEN_HEIGHT          = int(_cfg.get("display", "height",          fallback="1080"))
SERIAL_RECONNECT_DELAY = 5

_floor_idx  = int(_cfg.get("display", "floor_monitor",  fallback="1"))
_status_idx = int(_cfg.get("display", "status_monitor", fallback="0"))

FLOOR_MONITOR  = MONITORS[_floor_idx]  if _floor_idx  < len(MONITORS) else MONITORS[-1]
STATUS_MONITOR = MONITORS[_status_idx] if _status_idx < len(MONITORS) else MONITORS[0]

DISPLAY_MODE = _cfg.get("display", "mode", fallback="dual").strip().lower()
if DISPLAY_MODE not in ("single", "dual"):
    DISPLAY_MODE = "dual"

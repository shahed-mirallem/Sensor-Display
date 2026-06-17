import os
import sys
import configparser

_BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
MEDIA_FOLDER = os.path.join(_BASE, "media")

_SETTINGS_FILE = os.path.join(_BASE, "settings.ini")

def _load():
    cfg = configparser.ConfigParser()
    if os.path.exists(_SETTINGS_FILE):
        cfg.read(_SETTINGS_FILE)
    else:
        cfg["sensor"] = {"com_port": "COM9", "baud_rate": "9600"}
        cfg["display"] = {"fullscreen": "true"}
        with open(_SETTINGS_FILE, "w") as f:
            cfg.write(f)
    return cfg

_cfg = _load()

COM_PORT             = _cfg.get("sensor",  "com_port",   fallback="COM3")
BAUD_RATE            = int(_cfg.get("sensor",  "baud_rate",  fallback="9600"))
FULLSCREEN           = _cfg.getboolean("display", "fullscreen", fallback=True)
SERIAL_RECONNECT_DELAY = 5

import os
import time
import threading
import logging
from config import MEDIA_FOLDER

logger = logging.getLogger(__name__)

IDLE    = "IDLE"
PLAYING = "PLAYING"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp")
VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv")


def _find(name, extensions):
    for ext in extensions:
        path = os.path.join(MEDIA_FOLDER, name + ext)
        if os.path.exists(path):
            return path
    return os.path.join(MEDIA_FOLDER, name + extensions[0])


PIC1  = _find("pic1",    IMAGE_EXTS)
VIDEO = _find("opening", VIDEO_EXTS)


class StateMachine:
    def __init__(self, display, sensor, status=None):
        self._display = display
        self._sensor  = sensor
        self._status  = status
        self._state   = IDLE

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        self._display.show_image(PIC1)
        logger.info("State machine started in IDLE")
        self._notify(IDLE, 0, False)

        last_signal = 0

        while True:
            self._display.pump_events()
            signal    = self._sensor.get_signal()
            connected = self._sensor.is_connected()

            rising = signal == 1 and last_signal == 0

            if self._status:
                self._status.update(self._state, signal, connected)

            if self._state == IDLE and rising:
                self._transition(IDLE, PLAYING, "person detected")
                self._play_full(VIDEO)
                self._display.show_image(PIC1)
                self._transition(PLAYING, IDLE, "video complete")
                signal = self._sensor.get_signal()

            last_signal = signal
            time.sleep(0.05)

    # ── Video helper ──────────────────────────────────────────────────────────

    def _play_full(self, path):
        """Play a video to its natural end, keeping the status window updated."""
        done = threading.Event()

        def _watch():
            while not done.is_set():
                if self._status:
                    self._status.update(self._state, self._sensor.get_signal(), self._sensor.is_connected())
                time.sleep(0.2)

        t = threading.Thread(target=_watch, daemon=True)
        t.start()
        self._display.play_video(path)
        done.set()
        t.join(timeout=1)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _transition(self, from_state, to_state, trigger):
        logger.info(f"STATE: {from_state} → {to_state}  (trigger: {trigger})")
        self._state = to_state
        if self._status:
            self._status.log_event(f"{from_state} → {to_state}  [{trigger}]", tag="state")
            self._status.update(to_state, self._sensor.get_signal(), self._sensor.is_connected())

    def _notify(self, state, signal, connected):
        if self._status:
            self._status.update(state, signal, connected)

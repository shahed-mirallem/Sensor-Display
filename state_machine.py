import os
import time
import threading
import logging
from config import MEDIA_FOLDER, DISPLAY_MODE

logger = logging.getLogger(__name__)

IDLE    = "IDLE"
OPENING = "OPENING"
SHOWING = "SHOWING"
CLOSING = "CLOSING"
PLAYING = "PLAYING"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp")
VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv")


def _find(name, extensions):
    for ext in extensions:
        path = os.path.join(MEDIA_FOLDER, name + ext)
        if os.path.exists(path):
            return path
    return os.path.join(MEDIA_FOLDER, name + extensions[0])


PIC1        = _find("pic1",    IMAGE_EXTS)
PIC2        = _find("pic2",    IMAGE_EXTS)
OPENING_VID = _find("opening", VIDEO_EXTS)
CLOSING_VID = _find("closing", VIDEO_EXTS)


class _BaseStateMachine:
    def __init__(self, display, sensor, status=None):
        self._display = display
        self._sensor  = sensor
        self._status  = status
        self._state   = IDLE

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


class DualStateMachine(_BaseStateMachine):
    """2 pics + 2 videos: IDLE(pic1) → OPENING → SHOWING(pic2) → CLOSING → IDLE(pic1)."""

    def run(self):
        self._display.show_image(PIC1)
        self._display.preload_video(OPENING_VID)
        logger.info("State machine started in IDLE (dual mode)")
        self._notify(IDLE, 0, False)

        last_signal = 0

        while True:
            self._display.pump_events()
            signal    = self._sensor.get_signal()
            connected = self._sensor.is_connected()

            rising  = signal == 1 and last_signal == 0
            falling = signal == 0 and last_signal == 1

            if self._status:
                self._status.update(self._state, signal, connected)

            if self._state == IDLE:
                if rising:
                    self._transition(IDLE, OPENING, "person detected")
                    self._state = self._run_cycle(opening_first=True)
                    signal = 1 if self._state == SHOWING else 0

            elif self._state == SHOWING:
                if falling:
                    self._transition(SHOWING, CLOSING, "person left")
                    self._state = self._run_cycle(opening_first=False)
                    signal = 1 if self._state == SHOWING else 0
                elif rising:
                    self._sensor.reset_signal_timeout()
                    signal = 1

            last_signal = signal
            time.sleep(0.02)

    def _run_cycle(self, opening_first):
        """
        Drive OPENING and CLOSING videos until a stable end state is reached.
        Every video always plays to its natural end — never cut short — and
        the sensor is only consulted once playback finishes to decide what's next.

        opening_first=True  → currently in OPENING (triggered from IDLE)
        opening_first=False → currently in CLOSING (triggered from SHOWING)

        Returns SHOWING if the cycle ended with the person still present.
        Returns IDLE    if the cycle ended with nobody on screen.
        """
        if opening_first:
            self._display.preload_video(CLOSING_VID)  # may be needed the instant opening ends
            self._play_full(OPENING_VID)
            if self._sensor.get_signal() == 1:
                self._display.show_image(PIC2)
                self._transition(OPENING, SHOWING, "opening complete")
                self._sensor.reset_signal_timeout()
                return SHOWING
            # Person had left by the time opening finished → play closing
            self._transition(OPENING, CLOSING, "person left during opening")

        while True:
            self._display.preload_video(OPENING_VID)  # may be needed the instant closing ends
            self._play_full(CLOSING_VID)
            if self._sensor.get_signal() == 0:
                self._display.show_image(PIC1)
                self._transition(CLOSING, IDLE, "closing complete")
                return IDLE

            # Person had returned by the time closing finished → play opening
            self._transition(CLOSING, OPENING, "person present after closing")
            self._display.preload_video(CLOSING_VID)  # may be needed the instant opening ends
            self._play_full(OPENING_VID)
            if self._sensor.get_signal() == 1:
                self._display.show_image(PIC2)
                self._transition(OPENING, SHOWING, "opening complete")
                self._sensor.reset_signal_timeout()
                return SHOWING
            self._transition(OPENING, CLOSING, "person left during opening")


class SingleStateMachine(_BaseStateMachine):
    """1 pic + 1 video: IDLE(pic1) → PLAYING(video) → IDLE(pic1)."""

    def run(self):
        self._display.show_image(PIC1)
        self._display.preload_video(OPENING_VID)
        logger.info("State machine started in IDLE (single mode)")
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
                self._play_full(OPENING_VID)
                self._display.show_image(PIC1)
                self._display.preload_video(OPENING_VID)  # ready for the next detection
                self._transition(PLAYING, IDLE, "video complete")
                signal = self._sensor.get_signal()

            last_signal = signal
            time.sleep(0.02)


def create_state_machine(display, sensor, status=None):
    if DISPLAY_MODE == "single":
        return SingleStateMachine(display, sensor, status)
    return DualStateMachine(display, sensor, status)

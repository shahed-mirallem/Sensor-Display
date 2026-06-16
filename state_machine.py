import os
import logging
from datetime import datetime
from config import MEDIA_FOLDER

logger = logging.getLogger(__name__)

IDLE = "IDLE"
OPENING = "OPENING"
SHOWING = "SHOWING"
CLOSING = "CLOSING"

PIC1 = os.path.join(MEDIA_FOLDER, "pic1.jpg")
PIC2 = os.path.join(MEDIA_FOLDER, "pic2.jpg")
OPENING_VID = os.path.join(MEDIA_FOLDER, "opening.mp4")
CLOSING_VID = os.path.join(MEDIA_FOLDER, "closing.mp4")


def _log_transition(from_state, to_state, trigger):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] STATE: {from_state} → {to_state} (trigger: {trigger})")


class StateMachine:
    def __init__(self, display, sensor):
        self._display = display
        self._sensor = sensor
        self._state = IDLE

    def run(self):
        self._display.show_image(PIC1)
        logger.info("State machine started in IDLE")

        while True:
            self._display.pump_events()

            signal = self._sensor.get_signal()

            if self._state == IDLE:
                if signal == 1:
                    self._transition(IDLE, OPENING, "person detected")
                    self._display.play_video(OPENING_VID, interruptible=False)
                    self._display.show_image(PIC2)
                    self._transition(OPENING, SHOWING, "video ended")

            elif self._state == SHOWING:
                if signal == 1:
                    # Person detected again while showing pic2 — restart opening
                    self._transition(SHOWING, OPENING, "person detected again")
                    self._display.play_video(OPENING_VID, interruptible=False)
                    self._display.show_image(PIC2)
                    self._transition(OPENING, SHOWING, "video ended")
                elif signal == 0:
                    self._transition(SHOWING, CLOSING, "person left")
                    # Closing video IS interruptible
                    self._play_closing_interruptible()

            # IDLE and OPENING are handled inline above; pump events keeps UI alive

    def _play_closing_interruptible(self):
        import threading

        interrupted = threading.Event()
        done = threading.Event()

        def _monitor():
            while not done.is_set():
                if self._sensor.get_signal() == 1:
                    interrupted.set()
                    self._display.stop_video()
                    return
                import time
                time.sleep(0.05)

        monitor_thread = threading.Thread(target=_monitor, daemon=True)
        monitor_thread.start()

        self._display.play_video(CLOSING_VID, interruptible=True)
        done.set()
        monitor_thread.join(timeout=1)

        if interrupted.is_set():
            self._transition(CLOSING, OPENING, "person detected during closing")
            self._display.play_video(OPENING_VID, interruptible=False)
            self._display.show_image(PIC2)
            self._transition(OPENING, SHOWING, "video ended")
        else:
            self._display.show_image(PIC1)
            self._transition(CLOSING, IDLE, "closing video ended")

    def _transition(self, from_state, to_state, trigger):
        _log_transition(from_state, to_state, trigger)
        self._state = to_state

import os
import time
import logging
from config import MEDIA_FOLDER, COM_PORT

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
    logger.info(f"STATE: {from_state} → {to_state}  (trigger: {trigger})")


class StateMachine:
    def __init__(self, display, sensor):
        self._display = display
        self._sensor = sensor
        self._state = IDLE

    def run(self):
        self._display.show_image(PIC1)
        logger.info("State machine started in IDLE")

        last_signal = 0
        last_connected = None
        last_overlay_signal = None

        while True:
            self._display.pump_events()
            signal = self._sensor.get_signal()
            connected = self._sensor.is_connected()

            rising = signal == 1 and last_signal == 0   # 0 → 1: person arrived
            falling = signal == 0 and last_signal == 1  # 1 → 0: person left

            # Show sensor connection status + live signal on idle screen
            if self._state == IDLE and (connected != last_connected or signal != last_overlay_signal):
                self._display.show_image(PIC1)
                if connected:
                    self._display.show_overlay(f"Sensor: COM9  |  Signal: {signal}")
                else:
                    self._display.show_overlay(f"Waiting for sensor on {COM_PORT}...")
                last_connected = connected
                last_overlay_signal = signal

            if self._state == IDLE:
                if rising:
                    self._transition(IDLE, OPENING, "person detected")
                    self._display.play_video(OPENING_VID, interruptible=False)
                    self._display.show_image(PIC2)
                    self._transition(OPENING, SHOWING, "video ended")
                    self._sensor.reset_signal_timeout()  # fresh 5s window while showing pic2
                    signal = 1

            elif self._state == SHOWING:
                if falling:
                    self._transition(SHOWING, CLOSING, "person left")
                    self._play_closing_interruptible()
                    signal = self._sensor.get_signal()
                elif rising:
                    self._transition(SHOWING, OPENING, "person detected again")
                    self._display.play_video(OPENING_VID, interruptible=False)
                    self._display.show_image(PIC2)
                    self._transition(OPENING, SHOWING, "video ended")
                    self._sensor.reset_signal_timeout()  # fresh 5s window while showing pic2
                    signal = 1

            last_signal = signal
            time.sleep(0.05)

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

import threading
import time
import serial
import logging
from config import COM_PORT, BAUD_RATE, SERIAL_RECONNECT_DELAY

logger = logging.getLogger(__name__)

SIGNAL_TIMEOUT = 5.0  # seconds of silence before signal resets to 0


class SensorReader:
    def __init__(self):
        self._signal = 0
        self._connected = False
        self._last_one_time = 0.0
        self._lock = threading.Lock()
        self._running = False
        self._thread = None

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def get_signal(self):
        with self._lock:
            # Auto-reset to 0 if no '1' received recently
            if self._signal == 1 and (time.time() - self._last_one_time) > SIGNAL_TIMEOUT:
                self._signal = 0
                logger.info("Signal timed out → 0")
            return self._signal

    def reset_signal_timeout(self):
        """Restart the silence timer — call when entering SHOWING so pic2 gets a fresh window."""
        with self._lock:
            self._signal = 1
            self._last_one_time = time.time()

    def is_connected(self):
        with self._lock:
            return self._connected

    def _set_signal(self, value):
        with self._lock:
            self._signal = value
            if value == 1:
                self._last_one_time = time.time()

    def _read_loop(self):
        while self._running:
            port = None
            try:
                port = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
                with self._lock:
                    self._connected = True
                logger.info(f"Connected to {COM_PORT}")
                while self._running:
                    line = port.readline().decode("utf-8", errors="ignore").strip()
                    if line:
                        logger.info(f"Received: {repr(line)}")
                    if line == "1":
                        self._set_signal(1)
                    elif line == "0":
                        self._set_signal(0)
            except serial.SerialException as e:
                logger.error(f"Serial error on {COM_PORT}: {e}. Retrying in {SERIAL_RECONNECT_DELAY}s...")
            finally:
                with self._lock:
                    self._connected = False
                if port and port.is_open:
                    port.close()
            if self._running:
                time.sleep(SERIAL_RECONNECT_DELAY)

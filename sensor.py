import threading
import time
import serial
import logging
from config import COM_PORT, BAUD_RATE, SERIAL_RECONNECT_DELAY

logger = logging.getLogger(__name__)


class SensorReader:
    def __init__(self):
        self._signal = 0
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
            return self._signal

    def _set_signal(self, value):
        with self._lock:
            self._signal = value

    def _read_loop(self):
        while self._running:
            port = None
            try:
                port = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
                logger.info(f"Connected to {COM_PORT}")
                while self._running:
                    line = port.readline().decode("utf-8", errors="ignore").strip()
                    if line == "1":
                        self._set_signal(1)
                    elif line == "0":
                        self._set_signal(0)
            except serial.SerialException as e:
                logger.error(f"Serial error on {COM_PORT}: {e}. Retrying in {SERIAL_RECONNECT_DELAY}s...")
            finally:
                if port and port.is_open:
                    port.close()
            if self._running:
                time.sleep(SERIAL_RECONNECT_DELAY)

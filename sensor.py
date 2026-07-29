import threading
import time
import serial
import logging
from config import COM_PORT, BAUD_RATE, SERIAL_RECONNECT_DELAY, SIGNAL_TIMEOUT

logger = logging.getLogger(__name__)

SENSOR_REFRESH_INTERVAL = 120  # reconnect every 2 minutes to prevent freeze


class SensorReader:
    def __init__(self):
        self._signal        = 0
        self._connected     = False
        self._last_one_time = 0.0
        self._lock          = threading.Lock()
        self._running       = False
        self._thread        = None

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def get_signal(self):
        with self._lock:
            if self._signal == 1 and (time.time() - self._last_one_time) > SIGNAL_TIMEOUT:
                self._signal = 0
                logger.info("Signal timed out → 0")
            return self._signal

    def reset_signal_timeout(self):
        with self._lock:
            self._signal        = 1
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
            scheduled = False
            port = None
            try:
                port = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
                with self._lock:
                    self._connected = True
                logger.info(f"Connected to {COM_PORT}")

                connect_time = time.time()
                last_line = None

                while self._running:
                    if time.time() - connect_time >= SENSOR_REFRESH_INTERVAL:
                        # Silently reset the timeout so signal state is preserved
                        # during the brief reconnect gap — no action triggered.
                        with self._lock:
                            if self._signal == 1:
                                self._last_one_time = time.time()
                        logger.info("Scheduled sensor refresh (2 min) — reconnecting")
                        scheduled = True
                        break

                    line = port.readline().decode("utf-8", errors="ignore").strip()
                    if line and line != last_line:
                        logger.info(f"Received: {repr(line)}")
                        last_line = line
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
                # Scheduled refresh: reconnect immediately (just flush the port)
                # Error reconnect: wait before retrying
                time.sleep(0.2 if scheduled else SERIAL_RECONNECT_DELAY)

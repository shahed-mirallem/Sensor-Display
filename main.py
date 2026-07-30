import logging
import sys
import os
from display import DisplayEngine
from sensor import SensorReader
from state_machine import create_state_machine
from status_window import StatusWindow
from config import STATUS_MONITOR

_BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
_LOG_FILE = os.path.join(_BASE, "sensor_display.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def main():
    display = DisplayEngine()
    sensor = SensorReader()

    try:
        display.init()
    except Exception as e:
        logger.critical(f"Failed to initialize display: {e}")
        sys.exit(1)

    sensor.start()

    status = StatusWindow()
    status.start(
        x=STATUS_MONITOR["x"],
        y=STATUS_MONITOR["y"],
        width=STATUS_MONITOR["w"],
        height=STATUS_MONITOR["h"],
    )

    machine = create_state_machine(display, sensor, status)

    try:
        machine.run()
    except SystemExit:
        logger.info("Exit requested — shutting down")
    except Exception as e:
        logger.critical(f"Unhandled error in main loop: {e}", exc_info=True)
    finally:
        sensor.stop()
        display.quit()


if __name__ == "__main__":
    main()

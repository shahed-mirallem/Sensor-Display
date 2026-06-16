import logging
import sys
from display import DisplayEngine
from sensor import SensorReader
from state_machine import StateMachine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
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

    machine = StateMachine(display, sensor)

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

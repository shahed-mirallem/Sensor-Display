import os
import logging
import pygame
import vlc
from config import SCREEN_WIDTH, SCREEN_HEIGHT, FULLSCREEN

logger = logging.getLogger(__name__)


class DisplayEngine:
    def __init__(self):
        self._screen = None
        self._player = None
        self._vlc_instance = None
        self._interrupt_flag = False

    def init(self):
        pygame.init()
        flags = pygame.FULLSCREEN | pygame.NOFRAME if FULLSCREEN else 0
        self._screen = pygame.display.set_mode((0, 0), flags)
        pygame.display.set_caption("Sensor Display")
        pygame.mouse.set_visible(False)

        try:
            self._vlc_instance = vlc.Instance("--no-xlib", "--quiet")
        except Exception as e:
            logger.error(f"VLC init failed: {e}. Is VLC installed? Download from https://www.videolan.org/")
            raise

        logger.info("Display engine initialized")

    def get_window_handle(self):
        import ctypes
        info = pygame.display.get_wm_info()
        return info.get("window", 0)

    def show_image(self, path):
        if not os.path.exists(path):
            logger.error(f"Image file not found: {path}")
            return
        try:
            w, h = self._screen.get_size()
            raw = pygame.image.load(path).convert()
            img_w, img_h = raw.get_size()

            # Cover mode: scale so image fills screen, crop if needed
            scale = max(w / img_w, h / img_h)
            new_w = int(img_w * scale)
            new_h = int(img_h * scale)
            scaled = pygame.transform.smoothscale(raw, (new_w, new_h))

            x = (w - new_w) // 2
            y = (h - new_h) // 2
            self._screen.fill((0, 0, 0))
            self._screen.blit(scaled, (x, y))
            pygame.display.flip()
        except Exception as e:
            logger.error(f"Failed to show image {path}: {e}")

    def play_video(self, path, interruptible=False):
        if not os.path.exists(path):
            logger.error(f"Video file not found: {path}")
            return

        self._interrupt_flag = False

        try:
            media = self._vlc_instance.media_new(path)
            self._player = self._vlc_instance.media_player_new()
            self._player.set_media(media)

            hwnd = self.get_window_handle()
            if hwnd:
                self._player.set_hwnd(hwnd)

            w, h = self._screen.get_size()
            self._player.video_set_scale(0)  # auto-fit

            self._player.play()

            clock = pygame.time.Clock()
            while True:
                state = self._player.get_state()
                if state in (vlc.State.Ended, vlc.State.Error, vlc.State.Stopped):
                    break
                if interruptible and self._interrupt_flag:
                    break
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self._player.stop()
                        raise SystemExit
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self._player.stop()
                        raise SystemExit
                clock.tick(30)

            self._player.stop()
            self._player.release()
            self._player = None

        except SystemExit:
            raise
        except Exception as e:
            logger.error(f"Video playback error for {path}: {e}")

    def stop_video(self):
        self._interrupt_flag = True
        if self._player:
            self._player.stop()

    def pump_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise SystemExit
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                raise SystemExit

    def show_text(self, message, color=(255, 255, 255)):
        self._screen.fill((0, 0, 0))
        font = pygame.font.SysFont("Arial", 36)
        text = font.render(message, True, color)
        w, h = self._screen.get_size()
        rect = text.get_rect(center=(w // 2, h // 2))
        self._screen.blit(text, rect)
        pygame.display.flip()

    def quit(self):
        if self._player:
            self._player.stop()
            self._player.release()
        pygame.quit()

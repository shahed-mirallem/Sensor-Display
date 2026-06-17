import os
import logging
import pygame
from ffpyplayer.player import MediaPlayer
from config import FULLSCREEN

logger = logging.getLogger(__name__)


class DisplayEngine:
    def __init__(self):
        self._screen = None
        self._interrupt_flag = False

    def init(self):
        pygame.init()
        flags = pygame.FULLSCREEN | pygame.NOFRAME if FULLSCREEN else 0
        self._screen = pygame.display.set_mode((0, 0), flags)
        pygame.display.set_caption("Sensor Display")
        pygame.mouse.set_visible(False)
        logger.info("Display engine initialized")

    def show_image(self, path):
        if not os.path.exists(path):
            logger.error(f"Image file not found: {path}")
            return
        try:
            w, h = self._screen.get_size()
            raw = pygame.image.load(path).convert()
            iw, ih = raw.get_size()
            scale = max(w / iw, h / ih)
            nw, nh = int(iw * scale), int(ih * scale)
            scaled = pygame.transform.smoothscale(raw, (nw, nh))
            x, y = (w - nw) // 2, (h - nh) // 2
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
        player = None

        try:
            player = MediaPlayer(path)
            sw, sh = self._screen.get_size()
            clock = pygame.time.Clock()

            while True:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        raise SystemExit
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        raise SystemExit

                if interruptible and self._interrupt_flag:
                    break

                frame, val = player.get_frame()

                if val == "eof":
                    break

                if frame is not None:
                    image, pts = frame
                    vw, vh = image.get_size()
                    img_bytes = bytes(image.to_bytearray()[0])
                    surface = pygame.image.frombuffer(img_bytes, (vw, vh), "RGB")
                    scale = max(sw / vw, sh / vh)
                    nw, nh = int(vw * scale), int(vh * scale)
                    scaled = pygame.transform.smoothscale(surface, (nw, nh))
                    x, y = (sw - nw) // 2, (sh - nh) // 2
                    self._screen.fill((0, 0, 0))
                    self._screen.blit(scaled, (x, y))
                    pygame.display.flip()

                if isinstance(val, float) and val > 0:
                    pygame.time.wait(min(int(val * 1000), 50))

                clock.tick(60)

        except SystemExit:
            raise
        except Exception as e:
            logger.error(f"Video playback error for {path}: {e}")
        finally:
            if player:
                player.close_player()

    def stop_video(self):
        self._interrupt_flag = True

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

    def show_overlay(self, message, color=(255, 220, 0)):
        font = pygame.font.SysFont("Arial", 24)
        surf = font.render(message, True, color)
        pad_x, pad_y = 12, 6
        bg = pygame.Surface((surf.get_width() + pad_x * 2, surf.get_height() + pad_y * 2))
        bg.set_alpha(180)
        bg.fill((0, 0, 0))
        self._screen.blit(bg, (10, 10))
        self._screen.blit(surf, (10 + pad_x, 10 + pad_y))
        pygame.display.flip()

    def quit(self):
        pygame.quit()

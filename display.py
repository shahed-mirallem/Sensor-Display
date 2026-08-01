import os
import logging
import pygame
from ffpyplayer.player import MediaPlayer
from config import FULLSCREEN, SCREEN_WIDTH, SCREEN_HEIGHT, FLOOR_MONITOR

logger = logging.getLogger(__name__)


class DisplayEngine:
    def __init__(self):
        self._screen = None
        self._image_cache = {}
        self._preloaded = {}

    def init(self):
        # Position pygame window on the floor (secondary) monitor
        os.environ["SDL_VIDEO_WINDOW_POS"] = f"{FLOOR_MONITOR['x']},{FLOOR_MONITOR['y']}"
        pygame.init()
        if FULLSCREEN:
            flags = pygame.FULLSCREEN | pygame.NOFRAME
            self._screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        else:
            self._screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Sensor Display")
        pygame.mouse.set_visible(False)
        logger.info(f"Display engine initialized at {SCREEN_WIDTH}x{SCREEN_HEIGHT}")

    def show_image(self, path):
        if not os.path.exists(path):
            logger.error(f"Image file not found: {path}")
            return
        try:
            cached = self._image_cache.get(path)
            if cached is None:
                w, h = self._screen.get_size()
                raw = pygame.image.load(path).convert()
                iw, ih = raw.get_size()
                scale = max(w / iw, h / ih)
                nw, nh = int(iw * scale), int(ih * scale)
                scaled = pygame.transform.smoothscale(raw, (nw, nh))
                pos = ((w - nw) // 2, (h - nh) // 2)
                cached = (scaled, pos)
                self._image_cache[path] = cached
            scaled, pos = cached
            self._screen.fill((0, 0, 0))
            self._screen.blit(scaled, pos)
            pygame.display.flip()
        except Exception as e:
            logger.error(f"Failed to show image {path}: {e}")

    def preload_video(self, path):
        """
        Open and start buffering a video in a paused state, ahead of time,
        so play_video() can start it with no decode/open latency.
        """
        if path in self._preloaded or not os.path.exists(path):
            return
        try:
            self._preloaded[path] = MediaPlayer(path, ff_opts={"out_fmt": "rgb24", "paused": True})
        except Exception as e:
            logger.error(f"Failed to preload video {path}: {e}")

    def play_video(self, path):
        if not os.path.exists(path):
            logger.error(f"Video file not found: {path}")
            return

        player = self._preloaded.pop(path, None)
        if player is not None:
            player.set_pause(False)

        try:
            if player is None:
                player = MediaPlayer(path, ff_opts={"out_fmt": "rgb24"})
            sw, sh = self._screen.get_size()
            clock = pygame.time.Clock()

            while True:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        raise SystemExit
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        raise SystemExit

                frame, val = player.get_frame()

                if val == "eof":
                    break

                if frame is not None:
                    image, pts = frame
                    vw, vh = image.get_size()
                    linesize = image.get_linesizes()[0]
                    stride_w = linesize // 3
                    img_bytes = bytes(image.to_bytearray()[0])
                    surface = pygame.image.frombuffer(img_bytes, (stride_w, vh), "RGB")
                    if stride_w != vw:
                        surface = surface.subsurface((0, 0, vw, vh))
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

    def pump_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise SystemExit
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                raise SystemExit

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
        for player in self._preloaded.values():
            player.close_player()
        self._preloaded.clear()
        pygame.quit()

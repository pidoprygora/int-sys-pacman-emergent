import random
import pygame

from settings import *
from maze import generate_maze
from pathing import manhattan
from actors import Pacman, Blinky, Inky, Clyde, Shadow

from settings import (
    TILE, GRID_W, GRID_H, SCREEN_W, SCREEN_H, FPS,
    BLACK, BLUE, YELLOW, WHITE, GREEN, RED, CYAN, ORANGE, PINK,
    EASY, MEDIUM, HARD,
    DEFAULT_SIGHT, FORGET_TIME, NUDGE_PERIOD,
    PAC_STEP, GHOST_STEP_EASY, GHOST_STEP_MED, GHOST_STEP_HARD
)


class KeyState:
    __slots__ = ("left","right","up","down")
    def __init__(self): self.left=self.right=self.up=self.down=False

class Game:
    def __init__(self):
        pygame.init()
        self.scr = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Pacman — emergent ghosts")
        self.font = pygame.font.SysFont("consolas", 16)
        self.clock = pygame.time.Clock()

        self.difficulty = EASY  # важливо до reset_level
        self.score = 0
        self.t = 0.0
        self._nudge_timer = 0.0

        self.reset_level()

    def reset_level(self):
        self.grid = generate_maze(GRID_W, GRID_H)
        self.pac = Pacman(*self._rand_floor(), color=YELLOW, step_period=PAC_STEP)
        self._open(self.pac.row, self.pac.col, radius=2)

        # пелети
        self.pellets = set()
        for r in range(1, len(self.grid)-1):
            for c in range(1, len(self.grid[0])-1):
                if self.grid[r][c] == 0 and manhattan((r,c), self.pac.pos()) > 3:
                    self.pellets.add((r,c))

        # старт привидів
        spots = [self._rand_floor() for _ in range(4)]
        self._all_ghosts = [
            Blinky(*spots[0], color=RED),
            Inky(*spots[1],   color=CYAN),
            Clyde(*spots[2],  color=ORANGE),
            Shadow(*spots[3], color=GREEN),
        ]
        self._apply_difficulty()
        self.alive = True

    def _apply_difficulty(self):
        if self.difficulty == EASY:
            self.ghosts = [g for g in self._all_ghosts if isinstance(g, (Blinky, Shadow))]
            for g in self.ghosts:
                g.move_period = GHOST_STEP_EASY
                g.sight = 5
        elif self.difficulty == MEDIUM:
            self.ghosts = [g for g in self._all_ghosts if isinstance(g, (Blinky, Shadow, Inky))]
            for g in self.ghosts:
                g.move_period = GHOST_STEP_MED
                g.sight = 7
        else:  # HARD
            self.ghosts = self._all_ghosts[:]
            for g in self.ghosts:
                g.move_period = GHOST_STEP_HARD
                g.sight = 8

    # утиліти
    def _rand_floor(self):
        h, w = len(self.grid), len(self.grid[0])
        while True:
            r, c = random.randrange(1, h-1), random.randrange(1, w-1)
            if self.grid[r][c] == 0:
                return (r, c)

    def _open(self, r, c, radius=2):
        for dr in range(-radius, radius+1):
            for dc in range(-radius, radius+1):
                rr, cc = r+dr, c+dc
                if 0 <= rr < len(self.grid) and 0 <= cc < len(self.grid[0]):
                    self.grid[rr][cc] = 0

    # цикл
    def run(self):
        keys = KeyState()
        while True:
            dt = self.clock.tick(FPS)/1000.0
            self.t += dt
            self._events(keys)
            self._update(keys, dt)
            self._draw()

    def _events(self, keys: KeyState):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); raise SystemExit
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_1: self.difficulty = EASY;   self._apply_difficulty()
                if e.key == pygame.K_2: self.difficulty = MEDIUM; self._apply_difficulty()
                if e.key == pygame.K_3: self.difficulty = HARD;   self._apply_difficulty()
                if e.key == pygame.K_r: self.score = 0; self.reset_level()

        pressed = pygame.key.get_pressed()
        keys.left  = pressed[pygame.K_LEFT]
        keys.right = pressed[pygame.K_RIGHT]
        keys.up    = pressed[pygame.K_UP]
        keys.down  = pressed[pygame.K_DOWN]

    def _update(self, keys: KeyState, dt: float):
        if not self.alive: return

        self.pac.update(self.grid, keys, dt)

        # їмо пелети
        if self.pac.pos() in self.pellets:
            self.pellets.remove(self.pac.pos())
            self.score += 10

        # невелика «нерівномірність» на hard (не швидкість, а випадковий крок одного привида)
        if self.difficulty == HARD:
            self._nudge_timer += dt
            if self._nudge_timer >= NUDGE_PERIOD:
                self._nudge_timer = 0.0
                random.choice(self.ghosts).random_step(self.grid)

        for g in self.ghosts:
            g.step(self.grid, self.pac, self.ghosts, dt)

        # зіткнення
        for g in self.ghosts:
            if g.pos() == self.pac.pos():
                self.alive = False
                break

    def _draw(self):
        self.scr.fill(BLACK)

        # лабіринт
        for r, row in enumerate(self.grid):
            for c, cell in enumerate(row):
                if cell == 1:
                    pygame.draw.rect(self.scr, BLUE, (c*TILE, r*TILE, TILE, TILE))
                else:
                    pygame.draw.rect(self.scr, (10,10,10), (c*TILE, r*TILE, TILE, TILE))

        # пелети
        for (r, c) in self.pellets:
            pygame.draw.circle(self.scr, WHITE, (c*TILE + TILE//2, r*TILE + TILE//2), 3)

        # пакмен і привиди
        self.pac.draw(self.scr, self.t)
        for g in self.ghosts:
            pygame.draw.rect(self.scr, g.color, (g.col*TILE+3, g.row*TILE+3, TILE-6, TILE-6), border_radius=6)

        # HUD
        diff_txt = ["Easy", "Medium", "Hard"][self.difficulty]
        info = self.font.render(f"Score: {self.score}  |  {diff_txt}  |  1/2/3 - level, R - restart", True, WHITE)
        self.scr.blit(info, (8, 6))
        if not self.alive:
            msg = self.font.render("Caught! Press R to retry.", True, PINK)
            self.scr.blit(msg, (8, 26))

        pygame.display.flip()

if __name__ == "__main__":
    Game().run()

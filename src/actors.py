import math
import random
from dataclasses import dataclass

from settings import (
    DEFAULT_SIGHT, FORGET_TIME,
    GHOST_STEP_EASY, GHOST_STEP_MED, GHOST_STEP_HARD,
    TILE, YELLOW, BLACK
)
from pathing import bfs_path, manhattan

# -------- базова сутність --------
@dataclass
class Agent:
    row: int
    col: int
    color: tuple

    def pos(self): return (self.row, self.col)

    def move_towards(self, grid, target):
        path = bfs_path(grid, self.pos(), target)
        if path and len(path) >= 2:
            self.row, self.col = path[1]
        else:
            self.random_step(grid)

    def random_step(self, grid):
        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        random.shuffle(dirs)
        for dr, dc in dirs:
            rr, cc = self.row + dr, self.col + dc
            if grid[rr][cc] == 0:
                self.row, self.col = rr, cc
                return

# -------- Пакмен --------
class Pacman(Agent):
    def __init__(self, *args, step_period=0.10, **kwargs):
        super().__init__(*args, **kwargs)
        self._timer = 0.0
        self.step_period = step_period
        self.last_dir = (0, 1)

    def update(self, grid, keys, dt):
        self._timer += dt
        if self._timer < self.step_period:
            return
        self._timer = 0.0

        dr = dc = 0
        if keys.left:  dc = -1
        if keys.right: dc = 1
        if keys.up:    dr = -1
        if keys.down:  dr = 1

        if dr or dc:
            nr, nc = self.row + dr, self.col + dc
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] == 0:
                self.row, self.col = nr, nc
                self.last_dir = (dr, dc)

    # малювання з «ротиком»
    def draw(self, surf, t):
        import pygame
        cx = self.col*TILE + TILE//2
        cy = self.row*TILE + TILE//2
        radius = TILE//2 - 2
        phase = (math.sin(t*10.0) + 1) / 2  # 0..1
        mouth_deg = 20 + int(phase * 40)
        dr, dc = self.last_dir
        if (dr, dc) == (0, 1): base = 0
        elif (dr, dc) == (0, -1): base = 180
        elif (dr, dc) == (1, 0): base = 90
        elif (dr, dc) == (-1, 0): base = 270
        else: base = 0
        pygame.draw.circle(surf, YELLOW, (cx, cy), radius)
        a1 = math.radians(base - mouth_deg)
        a2 = math.radians(base + mouth_deg)
        p1 = (cx, cy)
        p2 = (cx + int(radius*math.cos(a1)), cy + int(radius*math.sin(a1)))
        p3 = (cx + int(radius*math.cos(a2)), cy + int(radius*math.sin(a2)))
        pygame.draw.polygon(surf, BLACK, [p1, p2, p3])

# -------- Базовий привид --------
class Ghost(Agent):
    name = "Ghost"

    def __init__(self, *args, move_period=GHOST_STEP_MED, sight=DEFAULT_SIGHT, **kwargs):
        super().__init__(*args, **kwargs)
        self._timer = 0.0
        self.move_period = move_period
        self.sight = sight
        self.last_seen = None
        self._last_seen_timer = 0.0

    def _see_pac(self, grid, pac_pos):
        if manhattan(self.pos(), pac_pos) > self.sight:
            return False
        path = bfs_path(grid, self.pos(), pac_pos)
        return bool(path and len(path)-1 <= self.sight + 4)

    def _remember(self, pac_pos):
        self.last_seen = pac_pos
        self._last_seen_timer = FORGET_TIME

    def _memory_decay(self, dt):
        if self._last_seen_timer > 0:
            self._last_seen_timer -= dt
            if self._last_seen_timer <= 0:
                self.last_seen = None

    def step(self, grid, pac, squad, dt):
        self._timer += dt
        if self._timer < self.move_period:
            return
        self._timer = 0.0

        self._memory_decay(dt)
        if self._see_pac(grid, pac.pos()):
            self._remember(pac.pos())
        if self.last_seen:
            self.move_towards(grid, self.last_seen)
        else:
            self.random_step(grid)

# --- унікальні евристики ---
class Blinky(Ghost):      # пряме переслідування
    name = "Blinky"
    def step(self, grid, pac, squad, dt):
        self._timer += dt
        if self._timer < self.move_period: return
        self._timer = 0.0
        self._memory_decay(dt)
        if self._see_pac(grid, pac.pos()):
            self._remember(pac.pos())
            self.move_towards(grid, pac.pos())
        elif self.last_seen:
            self.move_towards(grid, self.last_seen)
        else:
            self.random_step(grid)

class Inky(Ghost):        # перехоплення (наближення до точки «попереду»)
    name = "Inky"
    def _predict(self, grid, pac):
        pr, pc = pac.pos()
        path = bfs_path(grid, self.pos(), (pr, pc))
        if path and len(path) > 4:
            return path[-min(4, len(path))]
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            rr, cc = pr + dr, pc + dc
            if grid[rr][cc] == 0:
                return (rr, cc)
        return (pr, pc)

    def step(self, grid, pac, squad, dt):
        self._timer += dt
        if self._timer < self.move_period: return
        self._timer = 0.0
        self._memory_decay(dt)
        if self._see_pac(grid, pac.pos()):
            self._remember(pac.pos())
            self.move_towards(grid, self._predict(grid, pac))
        elif self.last_seen:
            lr, lc = self.last_seen
            opts = [(lr+1, lc), (lr-1, lc), (lr, lc+1), (lr, lc-1)]
            opts = [p for p in opts if grid[p[0]][p[1]] == 0]
            self.move_towards(grid, random.choice(opts) if opts else self.last_seen)
        else:
            self.random_step(grid)

class Clyde(Ghost):       # координація/оточення
    name = "Clyde"
    def step(self, grid, pac, squad, dt):
        self._timer += dt
        if self._timer < self.move_period: return
        self._timer = 0.0
        self._memory_decay(dt)

        others = [g.pos() for g in squad if g is not self]
        pr, pc = pac.pos()
        if self._see_pac(grid, pac.pos()):
            self._remember(pac.pos())
            if others:
                avg_r = sum(r for r, _ in others)/len(others)
                avg_c = sum(c for _, c in others)/len(others)
                vr, vc = pr - avg_r, pc - avg_c
                tgt = _clamp_floor(grid, (int(pr + vr*0.6), int(pc + vc*0.6)))
                self.move_towards(grid, tgt)
            else:
                self.move_towards(grid, pac.pos())
        elif self.last_seen:
            self.move_towards(grid, self.last_seen)
        else:
            if others:
                avg_r = sum(r for r, _ in others)/len(others)
                avg_c = sum(c for _, c in others)/len(others)
                vr, vc = pr - avg_r, pc - avg_c
                tgt = _clamp_floor(grid, (int(pr + vr*0.6), int(pc + vc*0.6)))
                self.move_towards(grid, tgt)
            else:
                self.random_step(grid)

class Shadow(Ghost):      # «пам'ять останнього спостереження»
    name = "Shadow"
    pass

def _clamp_floor(grid, p):
    r, c = p
    h, w = len(grid), len(grid[0])
    r = max(1, min(h-2, r)); c = max(1, min(w-2, c))
    if grid[r][c] == 0: return (r, c)
    for d in range(1, 6):
        for dr in range(-d, d+1):
            for dc in range(-d, d+1):
                rr, cc = r + dr, c + dc
                if 0 <= rr < h and 0 <= cc < w and grid[rr][cc] == 0:
                    return (rr, cc)
    return (1,1)

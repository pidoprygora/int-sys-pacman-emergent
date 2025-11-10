import random

def generate_maze(width: int, height: int):
    """Проста генерація: каркаси + деякі «петлі», щоб було де маневрувати."""
    grid = [[1 for _ in range(width)] for _ in range(height)]

    def neighbors(r, c):
        for dr, dc in ((0, 2), (0, -2), (2, 0), (-2, 0)):
            rr, cc = r + dr, c + dc
            if 0 < rr < height - 1 and 0 < cc < width - 1:
                yield rr, cc

    start = (random.randrange(1, height, 2), random.randrange(1, width, 2))
    grid[start[0]][start[1]] = 0
    stack = [start]

    while stack:
        r, c = stack[-1]
        opts = [(rr, cc) for rr, cc in neighbors(r, c) if grid[rr][cc] == 1]
        if opts:
            rr, cc = random.choice(opts)
            grid[(r + rr)//2][(c + cc)//2] = 0
            grid[rr][cc] = 0
            stack.append((rr, cc))
        else:
            stack.pop()

    # прорізаємо інколи додаткові отвори для «петель»
    for _ in range((width * height)//30):
        r = random.randrange(1, height-1)
        c = random.randrange(1, width-1)
        if grid[r][c] == 1:
            around = sum(grid[r+dr][c+dc] == 0 for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)))
            if around >= 2:
                grid[r][c] = 0

    # межі — стіна
    for r in range(height):
        grid[r][0] = grid[r][-1] = 1
    for c in range(width):
        grid[0][c] = grid[-1][c] = 1
    return grid

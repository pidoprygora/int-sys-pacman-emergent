from collections import deque

def bfs_path(grid, start, goal):
    """Шлях по сітці (4-сусідність). Повертає список клітин або None."""
    if start == goal:
        return [start]
    h, w = len(grid), len(grid[0])
    q = deque([start])
    prev = {start: None}
    while q:
        r, c = q.popleft()
        for dr, dc in ((1,0), (-1,0), (0,1), (0,-1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < h and 0 <= cc < w and grid[rr][cc] == 0 and (rr, cc) not in prev:
                prev[(rr, cc)] = (r, c)
                if (rr, cc) == goal:
                    path = [(rr, cc)]
                    cur = (r, c)
                    while cur is not None:
                        path.append(cur)
                        cur = prev[cur]
                    path.reverse()
                    return path
                q.append((rr, cc))
    return None

def manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

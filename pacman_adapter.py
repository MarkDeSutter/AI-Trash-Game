"""Use team's original PacmanTrashBoard if present; local equivalent for preview otherwise."""
import random
from functools import lru_cache

GRID=10
TRASH_COUNT=10


def optimal_moves(start,trash,grid=GRID):
    """Exact minimum number of moves to collect items and reach bottom-right exit."""
    points=[start]+list(trash)+[grid*grid-1]
    def dist(a,b):return abs(a//grid-b//grid)+abs(a%grid-b%grid)
    n=len(trash)
    @lru_cache(None)
    def solve(pos,mask):
        if mask==(1<<n)-1:return dist(points[pos],points[-1])
        return min(dist(points[pos],points[i+1])+solve(i+1,mask|(1<<i))
                   for i in range(n) if not mask&(1<<i))
    return solve(0,0)


def new_board():
    try:
        from PacmanTrashBoard import create_pacman_board
    except ImportError:
        # Same 10x10 movement rules and collecting objective as teammate's supplied JS.
        trash=random.sample(range(1,GRID*GRID-1),TRASH_COUNT)
        return dict(grid=GRID,pos=0,trash=trash,optimal=optimal_moves(0,trash))
    board,cost=create_pacman_board(TRASH_COUNT)
    return dict(grid=int(board.GRID_SIZE),pos=int(board.initial[0]),
                trash=sorted(map(int,board.initial[1])),optimal=int(cost))

"""Maze and shared movement rules for the human player and AI agent."""

# Temporary maze: # = wall, . = path, S = start, T = trash.
# Replace this layout with the team's campus map when it is ready.
DEFAULT_LAYOUT = (
    "###########",
    "#S..T.....#",
    "#.#.###.#.#",
    "#T#.....#T#",
    "#...###...#",
    "#..T.....T#",
    "###########",
)

DIRECTIONS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}


class Board:
    def __init__(self, layout=DEFAULT_LAYOUT):
        self.layout = tuple(layout)
        if not self.layout or not self.layout[0]:
            raise ValueError("The board cannot be empty.")
        self.rows = len(self.layout)
        self.cols = len(self.layout[0])
        if any(len(row) != self.cols for row in self.layout):
            raise ValueError("All rows must have the same length.")

        self.walls = set()
        self.trash = set()
        self.position = None
        self.blocked = set()  # The environment team may supply closed cells.

        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.layout[row][col]
                if cell == "#":
                    self.walls.add((row, col))
                elif cell == "T":
                    self.trash.add((row, col))
                elif cell == "S":
                    if self.position is not None:
                        raise ValueError("Use only one starting position.")
                    self.position = (row, col)
                elif cell != ".":
                    raise ValueError("Unknown board symbol: " + cell)
        if self.position is None:
            raise ValueError("The board needs a starting position (S).")

    def is_valid_move(self, position):
        row, col = position
        return (0 <= row < self.rows and 0 <= col < self.cols
                and position not in self.walls
                and position not in self.blocked)

    def next_position(self, direction):
        row, col = self.position
        dr, dc = DIRECTIONS[direction]
        return row + dr, col + dc

    def get_legal_actions(self):
        return [direction for direction in DIRECTIONS
                if self.is_valid_move(self.next_position(direction))]

    def move(self, direction):
        """Return True for a successful move; collect trash at the destination."""
        if direction not in DIRECTIONS:
            return False
        target = self.next_position(direction)
        if not self.is_valid_move(target):
            return False
        self.position = target
        self.trash.discard(target)  # Removes trash only once.
        return True

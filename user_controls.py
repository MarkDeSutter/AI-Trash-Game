"""Translate keyboard input and agent actions into the same board movement."""

KEY_TO_DIRECTION = {
    "w": "up", "up": "up",
    "s": "down", "down": "down",
    "a": "left", "left": "left",
    "d": "right", "right": "right",
}


def handle_key(board, key):
    """Handle a key name, e.g. pygame.key.name(event.key)."""
    direction = KEY_TO_DIRECTION.get(key.lower())
    if direction is None:
        return False
    return board.move(direction)


def move_agent(board, direction):
    """Apply an action chosen by a teammate's AI to its own board instance."""
    return board.move(direction)

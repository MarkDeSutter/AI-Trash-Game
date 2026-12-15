
from board import Board
from user_controls import handle_key

board = Board()

def display_board():
    for row in range(board.rows):
        line = ""
        for col in range(board.cols):
            position = (row, col)

            if position == board.position:
                line += "P "
            elif position in board.walls:
                line += "# "
            elif position in board.trash:
                line += "T "
            else:
                line += ". "

        print(line)

while True:
    print()
    display_board()
    print("Remaining trash:", len(board.trash))

    if not board.trash:
        print("All trash collected! You win!")
        break

    key = input("Move (W/A/S/D) or Q to quit: ").lower()

    if key == "q":
        break

    if not handle_key(board, key):
        print("Invalid movement")


# AI-Trash-Game

General board - Requirements filled: 2 datasets, uncertianty, exam 2
Full information board
adversarial environment - using adversarial search to change the environment, blocking the best path from the user some of the time
use 2 datasets

Pacman board - Requirements filled: exam 1, probably education
Full information board
use A* to solve, then calcuate final user score based on that score

Simulation mode - 2 different sampling methods being compared.


TODO
- Think about way to implement simulation mode
- Think about questions to ask about sustainability and how to implement them
- Implement General board
- Implement user interaction - will likely be splitting game up into files for user controls, ai controls, and game board
- Implement UI
- Implement simulation mode

DELETE ABOVE BEFORE TURNING IN
## How To Play:

To run the game download the repository and run 

```
python -m pip install -r requirements.txt
```
to install all dependencies and then run main.py
```
python main.py
```

To play the game you start off at the library and must travel to each available node and pickup trash in the least amount of moves possible. You also want to try and go through the different buildings with the least amount of back tracking possible.

## Team Contributions:
-Evan Dahl:

-Mark DeSutter

-Kristina Hildebrandt  
- Built the expectimax route game with Evan's graph plot script
- Loaded given dataset & joined tables for final dataset
- Using Navin's doc and the given energy assets data, created quiz & building data
- Generated frontend (quiz -> context -> route -> Mark's Pacman -> Final score & quiz)
- Uploaded image assets

-Navin San Min Phyo
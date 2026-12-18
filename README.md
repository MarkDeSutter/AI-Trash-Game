# AI-Trash-Game
## How To Play:

To run the game download the repository and run 

```
python -m pip install -r requirements.txt
```
to install all dependencies and then run main.py
```
python main.py
```

Once you run the previous command, you will take a short quiz to asses your current knowledge about St. Thomas sustainability. From there you can play the game, or run a simulation to compare a strategy that uses a more optimal Expectimax algorithm, compared to an algorithm that simply chooses random nodes. Keep in mind when you're running the simulation, you will not be able to play the game.

To play the game you start off at the library and must travel to each available node and pickup trash in the least amount of moves possible. You also want to try and go through the different buildings with the least amount of back tracking possible.

## Team Contributions:
-Evan Dahl:
- Built the main pacman board heuristic and problem
- Created the function to randomly generate edges between buildings
- Added the function to make sure the adversary doesn't make the route impossible
- Helped create and clean up a lot of the text files

-Mark DeSutter:
- Created the initial Pacman UI
- Implemented Bayesian network for attack probability
- Implement simulation mode

-Kristina Hildebrandt  
- Built the expectimax route game with Evan's graph plot script
- Loaded given dataset & joined tables for final dataset
- Using Navin's doc and the given energy assets data, created quiz & building data
- Generated frontend (quiz -> context -> route -> Mark's Pacman -> Final score & quiz)
- Uploaded image assets

-Navin San Min Phyo
- Created the game's storyline and context.
- Developed quiz questions about sustainability at St. Thomas.
- Prepared information about campus sustainability for the game.
- Worked on and tested an early version of the user movement controls, didn't integrate into the final version

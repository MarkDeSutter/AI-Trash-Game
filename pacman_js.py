"""Pacman trash board where the moves run in the browser's JavaScript.

Bottle serves the page once with a random board. After that, every move
happens in the browser, so the page never reloads and the server is not
called again.
"""
import json
import os
import webbrowser
from queue import Queue
from threading import Thread, Timer

from bottle import Bottle, request
from PacmanTrashBoard import create_pacman_board
from wsgiref.simple_server import make_server

GRID = 10
TRASH_COUNT = 10
app = Bottle()
game_results = None

PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Pacman Trash Board</title>
<style>
  body { font-family: sans-serif; text-align: center; background: #1b1b2f; color: #eee; }
  table { margin: auto; border-collapse: collapse; }
  td { width: 48px; height: 48px; border: 1px solid #444; font-size: 26px; background: #2a2a40; }
  td.exit { background: #1f5f3f; }
  #pad { margin-top: 16px; }
  #pad button { width: 64px; height: 64px; font-size: 24px; margin: 3px;
                border: none; border-radius: 8px; background: #ffd166; cursor: pointer; }
  #pad button:disabled { background: #555; cursor: default; }
  .new { padding: 8px 14px; font-size: 1rem; border: none; border-radius: 8px;
         background: #06d6a0; cursor: pointer; }
</style>
<link rel="icon" href="/assets/sust-shield.png"/>
</head>
<body>
<h2>Pacman Trash Board</h2>
<p id="status"></p>
<table id="board"></table>
<div id="pad">
  <button data-dir="UP">▲</button><br>
  <button data-dir="LEFT">◀</button><button data-dir="RIGHT">▶</button><br>
  <button data-dir="DOWN">▼</button>
</div>
<p><button class="new" onclick="location.reload()">New game</button></p>
<p>Use the arrow keys, WASD, or the buttons. Collect all the trash, then reach the 🚪 to win.</p>

<script>
  const START = __START__;
  const N = START.grid;
  const EXIT = N * N - 1;
  const DELTA = { UP: [1, 0], DOWN: [-1, 0], LEFT: [0, -1], RIGHT: [0, 1] };
  const KEYS = { ArrowUp: 'UP', ArrowDown: 'DOWN', ArrowLeft: 'LEFT', ArrowRight: 'RIGHT',
                 w: 'UP', s: 'DOWN', a: 'LEFT', d: 'RIGHT' };

  let pos = START.pos;
  let trash = new Set(START.trash);
  let moves = 0;

  const boardEl = document.getElementById('board');
  const statusEl = document.getElementById('status');

  function won() {
    return pos === EXIT && trash.size === 0;
  }

  function legalMoves(p) {
    const r = Math.floor(p / N), c = p % N;
    return Object.keys(DELTA).filter(d => {
      const nr = r + DELTA[d][0], nc = c + DELTA[d][1];
      return nr >= 0 && nr < N && nc >= 0 && nc < N;
    });
  }

  function move(dir) {
    if (won() || !legalMoves(pos).includes(dir)) return;
    const r = Math.floor(pos / N) + DELTA[dir][0];
    const c = (pos % N) + DELTA[dir][1];
    pos = r * N + c;
    trash.delete(pos);
    moves++;
    render();
    if (won()) reportWin();
  }

  async function reportWin() {
    try {
      const response = await fetch('/win', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ moves: moves }),
      });
      if (!response.ok) throw new Error('Could not retrieve game results.');
      const result = await response.json();
      statusEl.textContent = `You win in ${result.moves} moves! Optimal: ${result.optimal_cost}`;
    } catch (error) {
      statusEl.textContent = 'You won, but the game results could not be retrieved.';
    }
  }

  function render() {
    let html = '';
    for (let r = N - 1; r >= 0; r--) {
      html += '<tr>';
      for (let c = 0; c < N; c++) {
        const cell = r * N + c;
        let sym = '';
        if (cell === pos) sym = '🟡';
        else if (trash.has(cell)) sym = '🗑️';
        else if (cell === EXIT) sym = '🚪';
        html += `<td class="${cell === EXIT ? 'exit' : ''}">${sym}</td>`;
      }
      html += '</tr>';
    }
    boardEl.innerHTML = html;

    const legal = won() ? [] : legalMoves(pos);
    document.querySelectorAll('#pad button').forEach(b => {
      b.disabled = !legal.includes(b.dataset.dir);
    });

    statusEl.textContent = won()
      ? `You win in ${moves} moves!`
      : `Moves: ${moves}   Trash left: ${trash.size}`;
  }

  document.querySelectorAll('#pad button').forEach(b => {
    b.addEventListener('click', () => move(b.dataset.dir));
  });

  document.addEventListener('keydown', e => {
    const dir = KEYS[e.key] || KEYS[e.key.toLowerCase()];
    if (!dir) return;
    e.preventDefault();
    move(dir);
  });

  render();
</script>
</body>
</html>
"""

@app.route('/')
def index():
    global optimal_cost
    board, optimal_cost = create_pacman_board(TRASH_COUNT)
    start = {
        'grid': board.GRID_SIZE,
        'pos': board.initial[0],
        'trash': sorted(board.initial[1]),
    }
    return PAGE.replace('__START__', json.dumps(start))


RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.txt')


@app.post('/win')
def win():
    moves = int(request.json['moves'])
    result = {'moves': moves, 'optimal_cost': optimal_cost}
    if game_results is not None:
        game_results.put(result)
    return result


def run_game():
    global game_results
    game_results = Queue()
    url = 'http://127.0.0.1:8080/'
    server = make_server('127.0.0.1', 8080, app)
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    Timer(1, webbrowser.open, args=(url,)).start()
    result = game_results.get()
    server.shutdown()
    server.server_close()
    server_thread.join()
    return result['moves'], result['optimal_cost']


if __name__ == '__main__':
    run_game()

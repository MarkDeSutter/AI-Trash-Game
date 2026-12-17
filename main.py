"""Run: python web_app.py. Uses a single Bottle server and PacmanTrashBoard.py."""
from pathlib import Path
from secrets import token_urlsafe
import webbrowser
from threading import Timer
import traceback

from bottle import Bottle, HTTPError, request, response, static_file
from route_engine import RouteGame, load_buildings
from simulation import (
    RESULTS_PATH,
    SIMULATION_RUNS,
    SIMULATION_SEED,
    run_simulation,
    write_results_csv,
)

ROOT = Path(__file__).resolve().parent
BUILDINGS = load_buildings(ROOT / 'data' / 'final_sust_dataset.csv')
if 'Library' not in BUILDINGS:
    raise ValueError('The building dataset must include Library')

app = Bottle()
sessions = {}


def session():
    sid = request.get_cookie('route_sid')
    if not sid or sid not in sessions:
        sid = token_urlsafe(24)
        game = RouteGame(BUILDINGS)
        sessions[sid] = dict(game=game, state=game.initial, pacman_penalty=0,
                             pending=None, removed=[], last_attack=None)
        response.set_cookie('route_sid', sid, httponly=True, samesite='Lax', path='/')
    return sessions[sid]


def get_json():
    body = request.json
    if not isinstance(body, dict):
        raise HTTPError(400, 'Expected a JSON object')
    return body


def is_over(sess):
    return sess['pending'] is None and sess['game'].terminal_test(sess['state'])


def public_state(sess):
    game, state = sess['game'], sess['state']
    edges = []
    for source, neighbors in state.edges.items():
        for target, cost in neighbors.items():
            if source < target:
                edges.append(dict(source=source, target=target, cost=cost))
    initial_edges = [dict(source=a, target=b, cost=cost)
                     for a, neighbors in game.all_edges.items()
                     for b, cost in neighbors.items() if a < b]
    return dict(
        buildings=BUILDINGS, edges=edges, original_edges=initial_edges,
        removed=[list(edge) for edge in sess['removed']],
        current=state.current_loc, current_name=BUILDINGS[state.current_loc]['name'],
        unvisited=sorted(state.unvisited), available=[] if sess['pending'] or is_over(sess)
        else game.actions(state),
        visited=len(BUILDINGS) - 1 - len(state.unvisited),
        required=len(BUILDINGS) - 1,
        remaining=len(state.unvisited), route_score=state.score,
        total_score=state.score + sess['pacman_penalty'],
        pending_pacman=bool(sess['pending']), finished=is_over(sess),
        won=is_over(sess) and not state.unvisited,
        last_attack=list(sess['last_attack']) if sess['last_attack'] else None,
    )


def handle_turn_end(sess):
    if sess['game'].terminal_test(sess['state']):
        sess['last_attack'] = None
        return
    state, edge = sess['game'].determine_attack(sess['state'])
    sess['state'] = state
    sess['last_attack'] = edge
    if edge:
        sess['removed'].append(edge)


def run_preset_simulation():
    try:
        records, summaries = run_simulation()
        write_results_csv(records)
        seed_records = [
            {
                name: row[name] if name == 'trial' else str(row[name])
                for name in (
                    'trial', 'scenario_seed', 'route_seed', 'board_seed', 'policy_seed'
                )
            }
            for row in records
            if row['strategy'] == 'random'
        ]
    except Exception as exc:
        traceback.print_exc()
        raise HTTPError(500, f'Simulation failed: {str(exc) or exc.__class__.__name__}')

    return {
        'total': SIMULATION_RUNS,
        'seed': SIMULATION_SEED,
        'summaries': summaries,
        'seeds': seed_records,
        'results_url': '/api/simulation/results',
    }


@app.get('/')
def index():
    session()
    return static_file('index.html', root=str(ROOT / 'static'))


@app.get('/static/<filename:path>')
def assets(filename):
    return static_file(filename, root=str(ROOT / 'static'))


@app.get('/api/state')
def state_api():
    return public_state(session())


@app.post('/api/simulation/run')
def simulation_run():
    return run_preset_simulation()


@app.get('/api/simulation/results')
def simulation_results():
    if not RESULTS_PATH.is_file():
        raise HTTPError(404, 'No simulation results are available yet')
    return static_file(RESULTS_PATH.name, root=str(RESULTS_PATH.parent),
                       download=RESULTS_PATH.name)


@app.post('/api/new')
def new_game():
    sid = request.get_cookie('route_sid')
    if sid:
        sessions.pop(sid, None)
    return public_state(session())


@app.post('/api/move')
def choose_move():
    sess = session()
    if sess['pending']:
        raise HTTPError(409, 'Finish Pacman before choosing another building')
    if is_over(sess):
        raise HTTPError(409, 'Game is finished')
    move = get_json().get('building')
    old = sess['state']
    if not isinstance(move, str) or move not in sess['game'].actions(old):
        raise HTTPError(400, 'Not a connected building')
    first_visit = move in old.unvisited
    # Generate the round before committing a move, so a missing teammate
    # dependency never advances the route into an unplayable state.
    pending = None
    if first_visit and move != 'Library':
        # Board generator is part of teammate's existing code.
        try:
            from PacmanTrashBoard import create_pacman_board
        except ImportError as exc:
            raise HTTPError(500, f'Copy your PacmanTrashBoard.py next to web_app.py: {exc}')
        board, optimal_cost = create_pacman_board(10)
        pending = dict(grid=int(board.GRID_SIZE), pos=int(board.initial[0]),
                       trash=sorted(map(int, board.initial[1])),
                       optimal=int(optimal_cost), turn=token_urlsafe(16))
    sess['state'] = sess['game'].result(old, move)
    sess['last_attack'] = None
    sess['pending'] = pending
    if pending is None:
        handle_turn_end(sess)
    return public_state(sess)


@app.get('/api/pacman')
def pacman_start():
    pending = session()['pending']
    if not pending:
        raise HTTPError(409, 'No pending Pacman round')
    return dict(grid=pending['grid'], pos=pending['pos'], trash=pending['trash'],
                turn=pending['turn'])


@app.post('/api/pacman/finish')
def pacman_finish():
    sess = session()
    pending = sess['pending']
    if not pending:
        raise HTTPError(409, 'No pending Pacman round')
    body = get_json()
    moves = body.get('moves')
    if body.get('turn') != pending['turn'] or type(moves) is not int or not (0 <= moves <= 1000000):
        raise HTTPError(400, 'Invalid Pacman result')
    # This is a local class project: client reports completion. No tamper-proof
    # verification of the browser's moves occurs on the server.
    penalty = moves - pending['optimal']
    sess['pacman_penalty'] += penalty
    sess['pending'] = None
    handle_turn_end(sess)
    return dict(moves=moves, optimal_cost=pending['optimal'], penalty=penalty,
                state=public_state(sess))


if __name__ == '__main__':
    print('Open http://127.0.0.1:8080/ (Ctrl+C to stop)')
    Timer(1.0, lambda: webbrowser.open('http://127.0.0.1:8080/')).start()
    app.run(host='127.0.0.1', port=8080, debug=True, reloader=False)

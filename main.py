"""Campus Quest V2. Run `python web_app.py` from ANY working directory."""
from pathlib import Path
from secrets import token_urlsafe
from threading import Timer
import json
import traceback
import webbrowser

from bottle import Bottle, HTTPError, request, response, static_file
from route_engine import RouteGame, load_buildings
from simulation import (
    RESULTS_PATH,
    SIMULATION_RUNS,
    SIMULATION_SEED,
    run_simulation,
    write_results_csv,
)
from pacman_adapter import new_board

ROOT=Path(__file__).resolve().parent
BUILDINGS=load_buildings(ROOT/'data'/'final_sust_dataset.csv')
QUIZ=json.loads((ROOT/'data'/'quiz.json').read_text(encoding='utf-8'))
LESSONS=json.loads((ROOT/'data'/'building_lessons.json').read_text(encoding='utf-8'))
assert len(QUIZ)==10 and all(set('abcd').issubset(item) and item['ans'] in 'abcd' for item in QUIZ)
assert set(BUILDINGS)==set(LESSONS)
app=Bottle()
sessions={}


def fail(message,code=400):
    response.status=code
    return {'error':message}


def make_session(skip_intro=False,pre=None):
    game=RouteGame(BUILDINGS)
    return dict(game=game,state=game.initial,phase='route' if skip_intro else 'welcome',
                pending=None,removed=[],last_attack=None,pacman_penalty=0,pre=pre,post=None)


def session():
    token=request.get_cookie('campus_quest')
    if token not in sessions:
        token=token_urlsafe(32)
        sessions[token]=make_session()
        response.set_cookie('campus_quest',token,path='/',samesite='Lax',httponly=True)
    return sessions[token]


def payload():
    candidate=request.json
    return candidate if isinstance(candidate,dict) else {}


def quiz_public():
    return [{k:v for k,v in item.items() if k in ('id','q','a','b','c','d')} for item in QUIZ]


def grade(candidate):
    if not isinstance(candidate,dict) or set(candidate)!={x['id'] for x in QUIZ}:
        return None
    if any(candidate[x['id']] not in ('a','b','c','d') for x in QUIZ):
        return None
    return {'answers':candidate,'score':sum(candidate[x['id']]==x['ans'] for x in QUIZ)}


def review(attempt):
    if not attempt:return None
    return dict(score=attempt['score'],answers=attempt['answers'],
                corrections=[dict(id=x['id'],correct=x['ans'],exp=x['exp']) for x in QUIZ])


def finished(s):
    return s['game'].terminal_test(s['state'])


def public(s):
    g,st=s['game'],s['state']
    edges=[dict(source=a,target=b,cost=w) for a,adj in st.edges.items() for b,w in adj.items() if a<b]
    initial=[dict(source=a,target=b,cost=w) for a,adj in g.all_edges.items() for b,w in adj.items() if a<b]
    visited=len(BUILDINGS)-1-len(st.unvisited)
    data=dict(phase=s['phase'],buildings=BUILDINGS,edges=edges,original_edges=initial,
              removed=[list(edge) for edge in s['removed']],last_attack=list(s['last_attack']) if s['last_attack'] else None,
              current=st.current_loc,current_name=BUILDINGS[st.current_loc]['name'],
              available=g.actions(st) if s['phase']=='route' and not finished(s) else [],
              unvisited=sorted(st.unvisited),visited=visited,required=len(BUILDINGS)-1,
              remaining=len(st.unvisited),route_score=st.score,total_score=st.score+s['pacman_penalty'],
              pacman_penalty=s['pacman_penalty'],path=list(st.path),
              finished=finished(s),won=finished(s) and not st.unvisited,
              pre=review(s['pre']) if s['phase'] in ('pre_review','briefing','route','building','pacman','results','post_review') else None,
              post=review(s['post']) if s['phase']=='post_review' else None,
              quiz=quiz_public())
    if s['phase']=='building':
        current=st.current_loc
        data['lesson']={**LESSONS[current],**BUILDINGS[current], 'id':current,
                        'leed':BUILDINGS[current]['role'].strip().lower()=='green building'}
    if s['phase']=='pacman':
        pending=s['pending']
        data['pacman']={k:pending[k] for k in ('grid','pos','trash','turn')}
    return data


def next_after_route(s):
    if finished(s):s['phase']='results';s['last_attack']=None;return
    state,edge=s['game'].determine_attack(s['state'])
    s['state']=state;s['last_attack']=edge
    if edge:s['removed'].append(edge)
    s['phase']='results' if finished(s) else 'route'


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
    return static_file('index.html',root=str(ROOT/'static'))


@app.get('/assets/<filename:path>')
def assets(filename):
    return static_file(filename,root=str(ROOT/'assets'))


@app.get('/static/<filename:path>')
def static(filename):
    return static_file(filename,root=str(ROOT/'static'))


@app.get('/api/state')
def state():return public(session())


@app.post('/api/simulation/run')
def simulation_run():
    return run_preset_simulation()


@app.get('/api/simulation/results')
def simulation_results():
    if not RESULTS_PATH.is_file():
        raise HTTPError(404, 'No simulation results are available yet')
    return static_file(RESULTS_PATH.name, root=str(RESULTS_PATH.parent),
                       download=RESULTS_PATH.name)


@app.post('/api/pre-quiz')
def pre_quiz():
    s=session()
    if s['phase']!='welcome':return fail('Pre-quiz is not available',409)
    g=grade(payload().get('answers'))
    if not g:return fail('Answer each of the ten questions')
    s['pre']=g;s['phase']='pre_review';return public(s)


@app.post('/api/continue')
def continue_page():
    s=session()
    if s['phase']=='pre_review':s['phase']='briefing'
    elif s['phase']=='briefing':s['phase']='route'
    elif s['phase']=='building':s['phase']='pacman'
    elif s['phase']=='results':
        # Post quiz is displayed in results; grading changes to post_review.
        return fail('Submit the final quiz before continuing',409)
    else:return fail('This transition is not available',409)
    return public(s)


@app.post('/api/move')
def move():
    s=session()
    if s['phase']!='route' or finished(s):return fail('You cannot move right now',409)
    dest=payload().get('building')
    prior=s['state']
    if not isinstance(dest,str) or dest not in s['game'].actions(prior):return fail('Select a connected building')
    first=dest in prior.unvisited
    # Prepare board before changing route state; failure won't leave an inconsistent turn.
    pending=None
    if first and dest!='Library':
        board=new_board()
        pending={**board,'turn':token_urlsafe(16)}
    s['state']=s['game'].result(prior,dest)
    s['last_attack']=None
    s['pending']=pending
    if pending:s['phase']='building'
    else:next_after_route(s)
    return public(s)


@app.post('/api/pacman/finish')
def pacman_finish():
    s=session()
    if s['phase']!='pacman' or s['pending'] is None:return fail('No Pacman round is pending',409)
    body=payload();p=s['pending'];moves=body.get('moves')
    if body.get('turn')!=p['turn'] or type(moves) is not int or moves<0 or moves>1000000:
        return fail('Invalid Pacman result')
    # Trusted local classroom game; browser self-reports moves and win status.
    s['pacman_penalty']+=moves-p['optimal']
    result=dict(moves=moves,optimal_cost=p['optimal'],penalty=moves-p['optimal'])
    s['pending']=None
    next_after_route(s)
    page=public(s)
    return {'round':result,'state':page}


@app.post('/api/post-quiz')
def post_quiz():
    s=session()
    if s['phase']!='results' or s['post'] is not None:return fail('Post-game quiz is unavailable',409)
    g=grade(payload().get('answers'))
    if not g:return fail('Answer each of the ten questions')
    s['post']=g;s['phase']='post_review'
    return public(s)


@app.post('/api/play-again')
def play_again():
    s=session()
    if s['phase']!='post_review':return fail('Complete the post-game quiz first',409)
    token=request.get_cookie('campus_quest')
    # Keep the first pre-quiz as baseline; replay skips both story screens.
    sessions[token]=make_session(skip_intro=True,pre=s['pre'])
    return public(sessions[token])


if __name__=='__main__':
    print('Campus Quest V2 at http://127.0.0.1:8080/')
    Timer(1,lambda:webbrowser.open('http://127.0.0.1:8080/')).start()
    app.run(host='127.0.0.1',port=8080,reloader=False,debug=False)

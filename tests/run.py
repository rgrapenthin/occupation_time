#!/usr/bin/env python3
"""Automated checks for Occupation Time. They play ../index.html in headless Chromium.

    pip install playwright numpy scipy && playwright install chromium
    python3 tests/run.py                 # everything except vmod
    python3 tests/run.py forecast touch  # only these
    python3 tests/run.py vmod --vmod ~/src/vmod   # needs a clone of github.com/uafgeotools/vmod

Tests: load, forecast, ridge, fly, trips, touch, vmod. The whole set takes a minute or two.
Weather, bears and rockfall are random, so a bot can lose a trip now and then: rerun before suspecting the code.
"""
import argparse, importlib.util, pathlib, re, sys, types
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE.parent / 'index.html').as_uri()
WORLDS = ['Tumult Peak', 'Kettle Caldera', 'Farewell Dome']
GL = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
bad = []


def js(name):
    return re.sub(r'^//.*\n', '', (HERE / name).read_text())


def check(ok, text):
    print(('  ok    ' if ok else '  FAIL  ') + text, flush=True)
    if not ok:
        bad.append(text)


def game(browser, world=0, size=(1280, 720), touch=False):
    """Open the game with its draw loop stopped. Tests advance it with game.step(seconds)."""
    ctx = browser.new_context(viewport={'width': size[0], 'height': size[1]}, has_touch=touch, is_mobile=touch)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: check(False, f'script error: {e}'))
    pg.add_init_script('window.__stop=1')
    pg.goto(PAGE)
    pg.wait_for_function('window.game', timeout=90000)
    if world:
        pg.evaluate(f'()=>{{window.game=null;pickWorld({world})}}')
        pg.wait_for_function('window.game', timeout=90000)
    return ctx, pg


def t_load(b):
    for w, name in enumerate(WORLDS):
        ctx, pg = game(b, w)
        for m in range(3):
            pg.evaluate('m=>{game.begin(m);for(let i=0;i<30;i++)game.step(.033);game.draw()}', m)
        check(pg.evaluate('()=>game.W.name') == name, f'{name} starts in all three modes')
        ctx.close()


def t_forecast(b):
    """The forecast range must always contain the true eruption time."""
    for w, name in enumerate(WORLDS):
        ctx, pg = game(b, w)
        n, out = pg.evaluate(r'''()=>{const g=game;let n=0,out=0;
        const cov=()=>{const m=document.querySelector('#fc b').innerText.match(/(\d+):(\d+) ± (\d+):(\d+)/).slice(1).map(Number);n++;if(Math.abs(m[0]*60+m[1]-(g.G.T-g.G.t))>m[2]*60+m[3]+1)out++;};
        for(const m of[0,1,2]){g.begin(m);for(let i=0;i<4;i++)g.step(.033);cov();for(const s of g.G.st){s.ok=true;s.dat={hE:1,ex:.3,ez:.3,cen:.4,az:.9,tel:.95,stab:.9};g.G.ob.push(g.obsOf(s.s.id,s.s.x,s.s.z,s.dat));g.G.done++;g.model();g.step(.12);cov();}}return [n,out]}''')
        check(out == 0, f'{name}: true time inside the forecast range {n - out} of {n} times')
        ctx.close()


def t_ridge(b):
    ctx, pg = game(b)
    for m, fell, n, sec in pg.evaluate(js('ridge.js'), {'LEAD': .15, 'DL': 12}):
        check(fell <= 4, f'mode {m}: 0.4 s reaction time falls {fell} of {n} crossings, {sec} s on the edge')
    ctx.close()


def t_fly(b):
    for w, name in enumerate(WORLDS):
        ctx, pg = game(b, w)
        for m, poor in ((0, 0), (1, 0), (1, 1), (2, 1)):
            over, eng, t = pg.evaluate(js('bot_pilot.js'), {'MODE': m, 'BAD': poor})
            check(over == 'home', f"{name} mode {m}{', poor model' if poor else ''}: {over}, engine {eng}%, {t} s")
        ctx.close()


def t_trips(b):
    ctx, pg = game(b)
    for m, order in ((0, ['MOSS', 'RIM1', 'RIDG']), (1, ['MOSS', 'TLUS', 'RIM1', 'RIDG', 'SLMN'])):
        r = pg.evaluate(js('bot_cone.js'), {'ORDER': order, 'MODE': m})
        heli = next(x for x in r if isinstance(x, list) and x[0] == 'heli')
        check(r[-1][0] == 'home' and heli[2] == f'{len(order)}/{len(order)}', f'Tumult Peak mode {m}: {heli[2]} stations, {r[-1][0]}')
    ctx.close()
    runs = [(1, 0, ['RIMS', ['rope', 1], 'POOL', 'GRBN', ['rope', 2]]),
            (1, 1, ['RIMS', ['rope', 1], 'POOL', 'ALDR', 'GRBN', 'CONE', ['rope', 2]]),
            (2, 0, ['NUNA', 'ICEF', 'SUMT', ['ski', 0, 248]]),
            (2, 1, ['NUNA', 'HEAD', [-20, 118, 6], [14, 80, 6], 'SUMT', 'SADL', 'ICEF', ['ski', 0, 248]])]
    for w, m, order in runs:
        ctx, pg = game(b, w)
        r = pg.evaluate(js('bot_worlds.js'), {'W': w, 'MODE': m, 'ORDER': order, 'BLUN': []})
        end = next(x for x in r if x.startswith('board'))
        n = sum(isinstance(o, str) for o in order)
        check(end.startswith('board fly') and f'done {n}/{n}' in end, f"{WORLDS[w]} mode {m}: {end.split(' ev ')[0]}")
        ctx.close()


def t_touch(b):
    """Finish levelling and cabling with real touch events on four phone sizes."""
    for size in ((390, 844), (375, 667), (844, 390), (740, 360)):
        ctx, pg = game(b, 0, size, touch=True)
        cdp, E = ctx.new_cdp_session(pg), pg.evaluate
        T = lambda kind, *q: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y} for x, y in q]})
        tap = lambda q: (T('touchStart', q), T('touchEnd'))
        step = lambda n: E('n=>{for(let i=0;i<n;i++)game.step(.033)}', n)
        mid = lambda sel, i=0: E("([s,i])=>{const r=document.querySelectorAll(s)[i].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}", [sel, i])
        cv = lambda x, y: E("([x,y])=>{const r=document.getElementById('bc').getBoundingClientRect();return [r.left+x/600*r.width,r.top+y/400*r.height]}", [x, y])

        def at(k):
            E("k=>{const g=game;g.begin(1);g.G.nq=g.G.nr=g.G.nb=9999;g.G.bears.forEach(b=>{b.x=b.hx=-300});const s=g.G.st[0];s.step=k;s.dat={hE:1,ex:.3,ez:.3,cen:.4,az:.9,lev:1,tel:.95,stab:.9};g.G.x=s.s.x+1.5;g.G.z=s.s.z+1.5;g.openBook(s);for(let i=0;i<4;i++)g.step(.03)}", k)

        fits = True
        for k in range(6):
            at(k)
            fits &= E("()=>{const e=document.getElementById('book'),r=e.getBoundingClientRect(),z=document.querySelector('#bb button:last-child').getBoundingClientRect();return r.top>=0&&e.scrollHeight<=e.clientHeight+1&&z.bottom<=innerHeight}")
        check(fits, f'{size}: all six setup steps fit on the screen')
        at(1)
        for _ in range(60):
            f = E('()=>game.book.f')
            k = max(range(3), key=lambda i: abs(f[i]))
            if abs(f[k]) < .6:
                break
            tap(mid('#tb button', k))
            T('touchStart', mid('#tb button', 4 if f[k] < 0 else 3)); step(max(1, round(abs(f[k]) / 7 / .033))); T('touchEnd'); step(1)
        for _ in range(20):
            q = E('()=>[game.book.cx,game.book.cy]')
            if abs(q[0]) + abs(q[1]) < 2:
                break
            lim = lambda v: max(-90, min(90, v * 3.1 / .6))
            T('touchStart', cv(185, 200)); T('touchMove', cv(185 + lim(q[0]), 200 + lim(q[1]))); T('touchEnd'); step(1)
        tap(mid('#bb button'))
        check(E('()=>game.book.s.step') == 2, f'{size}: levelled and clamped by touch')
        at(4)
        for _ in range(4):
            step(2)
            tap(cv(*E('()=>game.book.so[game.book.sel.k]')))
        step(330)
        check(E('()=>game.book.s.step') == 5, f'{size}: receiver cabled by touch')
        ctx.close()


def t_vmod(b, path):
    """The game's Yang spheroid and Okada dike against VMOD, in mm."""
    import numpy as np
    base = pathlib.Path(path).expanduser() / 'vmod'
    pk = types.ModuleType('vmod'); pk.__path__ = [str(base)]; pk.util = types.ModuleType('vmod.util')
    sp = types.ModuleType('vmod.source'); sp.__path__ = [str(base / 'source')]; sp.Source = object
    sys.modules.update({'vmod': pk, 'vmod.util': pk.util, 'vmod.source': sp})

    def load(n):
        s = importlib.util.spec_from_file_location('vmod.source.' + n, base / 'source' / f'{n}.py')
        m = importlib.util.module_from_spec(s); sys.modules['vmod.source.' + n] = m; s.loader.exec_module(m)
        return m
    ok = load('okada').Okada(); ok.type = 'open'
    Y = load('yang').Yang; ya = Y.__new__(Y)
    for w, name in enumerate(WORLDS):
        ctx, pg = game(b, w)
        r = pg.evaluate("()=>{const g=game,S=g.SM,o=[];for(const p of[0,.35,.7,1]){const m=S.tr(p);for(const s of [...g.W.sites,...g.W.perm])o.push([s.x*10,-s.z*10,S.disp(m,s.x*10,-s.z*10),m]);}return{o,A:S.A,B:S.B,LEN:S.LEN}}")
        worst = 0
        for x, y, u, m in r['o']:
            X, Z = np.array([float(x)]), np.array([float(y)])
            if m['t'] == 'dike':
                v = ok.model(X, Z, m['x'], m['y'], m['d'] + 800, r['LEN'], 1600, m['op'], m['az'], 90.)
            else:
                v = ya.model(X, Z, m['x'], m['y'], m['d'], m['P'] * 1e6 / 4e9, r['A'], r['B'], m['az'], m['dip'])
            worst = max(worst, max(abs(float(q[0]) * 1000 - g) for q, g in zip(v, u)))
        check(worst < 1e-3, f"{name}: largest difference from VMOD {worst:.1e} mm over {len(r['o'])} points")
        ctx.close()


if __name__ == '__main__':
    tests = ['load', 'forecast', 'ridge', 'fly', 'touch', 'trips']
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tests', nargs='*', help='default: all except vmod')
    ap.add_argument('--vmod', help='path to a clone of uafgeotools/vmod')
    a = ap.parse_args()
    want = a.tests or tests
    if set(want) - set(tests + ['vmod']):
        ap.error('tests are: ' + ', '.join(tests + ['vmod']))
    if 'vmod' in want and not a.vmod:
        ap.error('the vmod test needs --vmod PATH')
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for t in want:
            print(t)
            globals()['t_' + t](*((b, a.vmod) if t == 'vmod' else (b,)))
        b.close()
    print(f'\n{len(bad)} failed' if bad else '\nall passed')
    sys.exit(bool(bad))

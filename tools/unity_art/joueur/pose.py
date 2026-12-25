"""Posture du joueur, recopiée de unity/Assets/Scripts/Skater.cs (Pose) : mêmes repères, mêmes nombres.
Repère Unity : +x à sa droite, +y en haut, +z devant lui. Sert à modeler la tenue et à contrôler le résultat sans Unity."""
import os, sys, importlib.util
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); GARDIEN = os.path.join(ICI, '../gardien')
sp = importlib.util.spec_from_file_location('pose_gardien', f'{GARDIEN}/pose.py'); g = importlib.util.module_from_spec(sp); sp.loader.exec_module(g)
A, norm, lerp, ease, euler, frame, from_to = g.A, g.norm, g.lerp, g.ease, g.euler, g.frame, g.from_to

# Squelette d'un joueur d'1,80 m debout sur ses patins (cheville à 18,5 cm de la glace). Écrit dans player.bytes par export.py.
CHEVILLE = .185
J = dict(waist=A(0, 1.07, 0), neck=A(0, 1.60, .0))
for n, s in (('L', -1), ('R', 1)):
    J.update({'sh' + n: A(s * .195, 1.535, -.02), 'el' + n: A(s * .235, 1.25, -.03), 'ha' + n: A(s * .25, .945, .02), 'hip' + n: A(s * .1, 1.03, 0), 'kn' + n: A(s * .1, .605, .01), 'an' + n: A(s * .1, .185, -.01)})
MAIN = A(-.20, .92, .42); U = norm(A(.722, 0, .692)); TALON = A(MAIN[0], 0, MAIN[2]) + U * .83
clamp = lambda x, a=0, b=1: min(b, max(a, x))

def pose(speed=0, phase=0, swing=0, lift=0, twist=0, lean=0, load=0, haut=0, ecart=0):
    """Renvoie {nom: (R, t)} dans le repère du joueur ; os et pièces portent les noms de Skater.cs."""
    out = {}; go = clamp(speed / 5)
    def pousse(s):
        u = (phase + (.5 if s > 0 else 0)) % 1
        if u < .45: return ease(u / .45), 0
        if u < .8: return 1 - ease((u - .45) / .35), np.sin((u - .45) / .35 * np.pi) * .08
        return 0, 0
    P = {s: pousse(s) for s in (-1, 1)}; push = {s: P[s][0] * go for s in P}
    pied = lambda s: A(s * (.17 + ecart + .33 * push[s] - .1 * push[-s]), P[s][1] * go, .03 - .45 * push[s])
    sway = (push[-1] - push[1]) * .08; hips = J['waist'] + A(sway, -(.23 - haut + .03 * go + .04 * load), -.13); tilt = 42 + 6 * go
    pelvis = euler(tilt * .5, twist * 15, -sway * 60); chest = euler(tilt, -18 + twist * 57, -6 + sway * 40)
    out['pelvis'] = (pelvis, hips); out['chest'] = (chest, hips); out['head'] = (euler(8, twist * 8, 0), hips + chest @ (J['neck'] - J['waist']))
    def reach(names, js, o, target, pole):
        a, b, c = (J[k] for k in js); la, lb = np.linalg.norm(b - a), np.linalg.norm(c - b); d = target - o; ln = clamp(np.linalg.norm(d), .08, (la + lb) * .995); d = norm(d)
        c_ = clamp((la * la + ln * ln - lb * lb) / (2 * la * ln), -1); side = norm(pole - d * (pole @ d)); mid = o + d * la * c_ + side * la * np.sqrt(1 - c_ * c_); end = o + d * ln
        out[names[0]] = (from_to(b - a, mid - o), o); out[names[1]] = (from_to(c - b, end - mid), mid); return end, mid
    for n, s in (('L', -1), ('R', 1)):
        f = pied(s); p = push[s]; th = np.radians(p * 14); f = f + A(0, CHEVILLE * (np.cos(th) - 1) + .2 * np.sin(th), 0)  # talon levé : la pointe reste sur la glace
        end, _ = reach(('thigh' + n, 'shin' + n), ('hip' + n, 'kn' + n, 'an' + n), hips + pelvis @ (J['hip' + n] - J['waist']), f + A(0, CHEVILLE, 0), A(s * .3, 0, 1))
        out['foot' + n] = (euler(-P[s][1] * go * 160 + p * 14, s * (8 + 34 * p), s * p * 14), end)
    turn = euler(0, np.degrees(swing), 0); ax = np.cross(A(0, 1, 0), U); K = A([0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]); w = -lift
    stick = turn @ (np.eye(3) + np.sin(w) * K + (1 - np.cos(w)) * K @ K); top = MAIN - A(0, .02, 0); axis = stick @ norm(TALON - MAIN); out['stick'] = (stick, top)
    sh = {n: hips + chest @ (J['sh' + n] - J['waist']) for n in 'LR'}
    grip = .42; far = (np.linalg.norm(J['elR'] - J['shR']) + np.linalg.norm(J['haR'] - J['elR'])) * .985
    while grip > .16 and np.linalg.norm(top + axis * grip - sh['R']) > far: grip -= .01
    # main du haut : paume vers le bas sur le bout de la crosse ; main du bas : paume vers l'avant, elle pousse le manche. `dos` : où regarde le dos de la main
    for n, s, t, pole, dos in (('L', -1, top, A(-.75, -.2, -.7), A(-.25, 1, .1)), ('R', 1, top + axis * grip, A(.75, -.5, -.45), A(.35, -.45, -.8))):
        end, mid = reach(('up' + n, 'fore' + n), ('sh' + n, 'el' + n, 'ha' + n), sh[n], t, pole); bras = norm(mid - end)
        d = turn @ dos; x = s * norm(d - axis * (d @ axis)); y = np.cross(axis, x); k = np.clip(np.arctan2(bras @ axis, bras @ y), -.6, .6)  # le manche passe en biais dans la paume
        y = y * np.cos(k) + axis * np.sin(k); R = np.stack([x, y, np.cross(x, y)], 1); out['palm' + n] = (R, end)
        x = norm(x - bras * (x @ bras)); out['cuff' + n] = (np.stack([x, bras, np.cross(x, bras)], 1), end + R @ A(s * .012, .074, 0))  # la manchette suit l'avant-bras
    return out

DEBOUT = dict(waist=A(0, 1.05, 0), neck=A(0, 1.706, -.034), sh=A(.215, 1.49, -.035), el=A(.335, 1.225, -.06), ha=A(.44, .985, .01), hip=A(.1, 1.0, 0), kn=A(.176, .60, -.012), an=A(.226, .185, -.06))
def tour():
    """Debout, bras écartés, articulations relevées sur la planche planches/tour.png : posture dans laquelle la tenue est modelée puis attachée aux os."""
    I = np.eye(3); D = DEBOUT; out = dict(pelvis=(I, D['waist']), chest=(I, D['waist']), head=(I, D['neck']), stick=(I, A(0, 0, 0)))
    for n, s in (('L', -1), ('R', 1)):
        p = {k: v * A(s, 1, 1) for k, v in D.items()}
        for nom, a, b in (('thigh', 'hip', 'kn'), ('shin', 'kn', 'an'), ('up', 'sh', 'el'), ('fore', 'el', 'ha')): out[nom + n] = (from_to(J[b + n] - J[a + n], p[b] - p[a]) if nom != 'shin' else from_to(A(0, -1, 0), p[b] - p[a]), p[a])
        out['foot' + n] = (euler(0, s * 5, 0), p['an']); y = norm(p['el'] - p['ha']); dos = A(s, 0, .35); x = s * norm(dos - y * (dos @ y)); R = np.stack([x, y, np.cross(x, y)], 1); out['palm' + n] = (R, p['ha']); out['cuff' + n] = (R, p['ha'] + R @ A(s * .012, .074, 0))
    return out

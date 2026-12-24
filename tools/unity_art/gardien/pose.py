"""Posture du gardien, recopiée de unity/Assets/Scripts/Goalie.cs (Pose) : mêmes repères, mêmes nombres.
Repère Unity : +x à sa droite, +y en haut, +z vers le tireur. Sert à modeler la tenue et à contrôler le résultat sans Unity."""
import json, struct, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
A = lambda *v: np.array(v, float)
norm = lambda v: v / (np.linalg.norm(v) or 1)
lerp = lambda a, b, t: a + (b - a) * min(1, max(0, t))
ease = lambda x: x * x * (3 - 2 * x)

def euler(x, y, z):  # degrés, ordre d'Unity : z, puis x, puis y
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return A([cy, 0, sy], [0, 1, 0], [-sy, 0, cy]) @ A([1, 0, 0], [0, cx, -sx], [0, sx, cx]) @ A([cz, -sz, 0], [sz, cz, 0], [0, 0, 1])

def frame(along, face):  # y le long de `along`, z tourné vers `face`
    u = norm(along); f = norm(face - u * (face @ u))
    return np.stack([np.cross(u, f), u, f], 1)

def from_to(a, b):
    a, b = norm(a), norm(b); v = np.cross(a, b); c = a @ b
    K = A([0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0])
    return np.eye(3) + K + K @ K / (1 + c)

def slerp(P, Q, t):
    D = P.T @ Q; a = np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1))
    if a < 1e-6: return P
    w = A(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]) / (2 * np.sin(a)); a *= t
    K = A([0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0])
    return P @ (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K)

def joints():
    d = open(f'{ROOT}/unity/Assets/Resources/Models/goalie.bytes', 'rb').read()
    n = struct.unpack('<i', d[:4])[0]
    return {k: A(-v[0], v[1], v[2]) for k, v in json.loads(d[4:4 + n])['joints'].items()}

GRIP = 0.7
RECUL = .16
SOL = {}  # sommets des jambières et des patins (droits), pour les poser au ras de la glace

def lowest(n, r, s, k=1):  # point le plus bas de la pièce ainsi tournée ; k=0 : le plus à gauche si s=1, à droite si s=-1
    if not SOL:
        import pickle
        try: P = pickle.load(open(os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien') + '/pieces.pkl', 'rb')); SOL.update({k: P[k]['v'] for k in ('jambiere', 'patin')})
        except OSError: return A(0, -.1, 0)  # première fabrication : la crosse et le maillot n'en dépendent pas
    v = SOL[n] * [s, 1, 1] @ r.T; return v[(v[:, k] * (1 if k else s)).argmin()]

def pose(down=0.0, cover=(1, 1, 1, 1, 1), droite=None):
    """Renvoie {nom: (R, t)} dans le repère du gardien ; os et pièces portent les noms de Goalie.cs."""
    J = joints(); out = {}
    block, glove, _, _, five = cover; b = ease(down)
    hips = lerp(A(0, .47, -.24), A(0, .43, -.15), b); pitch = lerp(20, 3, b)
    pelvis = euler(lerp(8, -4, b), 0, 0); chest = euler(pitch, 0, 0); head = euler(lerp(10, 8, b), 0, 0)
    out['pelvis'] = (pelvis, hips); out['chest'] = (chest, hips)
    out['head'] = (head, hips + chest @ (J['neck'] - J['waist']))
    # jambières, cuisses, patins
    for n, s, side in (('L', -1, cover[3]), ('R', 1, cover[2])):
        foot = A(s * lerp(.42, .62, side), .1, .03); top = A(s * lerp(.3, .05, five), .61, .46)
        stand = frame(top - foot, A(s * .16, 0, 1)); far = lerp(.72, .8, side); gap = lerp(.12, -.02, five)
        toe = A(s * (far + gap), 0, 0); lie = frame(A(-s, 0, .2 if s > 0 else .15), A(0, .13, 1))
        p = lerp(foot, toe, b); r = slerp(stand, lie, b); low = lowest('jambiere', r, s); p[1] = -low[1]
        inner = s * (p + lowest('jambiere', r, s, 0))[0]; limit = lerp(.001, -.1, (b - .8) / .2)
        if inner < limit: p[0] += s * (limit - inner)
        out['pad' + n] = (r, p)
        knee = p + r @ A(0, .47, -.09); hip = hips + pelvis @ A(s * .095, -.05, .01)
        out['thigh' + n] = (frame(knee - hip, A(0, 0, 1)), hip, np.linalg.norm(knee - hip))
        # patin caché derrière la jambière : debout, lame dans le coin posé sur la glace ; couché, couché avec elle
        up = r @ A(s, 1, 0); up = norm(A(up[0], up[1], 0)); q = slerp(frame(up, A(0, 0, 1)), r @ euler(62, 0, 0), b)
        ankle = lerp(p + low + up * .115 - A(0, 0, RECUL), p + r @ A(-s * .09, .225, -.1), b); ankle[1] = max(ankle[1], -lowest('patin', q, s)[1]); out['boot' + n] = (q, ankle)
    # bras
    gl = lerp(A(-.32, .46, .42), A(-.43, .66, .38), glove); gr = lerp(A(.32, .5, .4), A(.47, .62, .37), block)
    gl = lerp(gl, A(-.44, lerp(.46, .72, glove), .33), b); gr = lerp(gr, A(.4, lerp(.42, .55, block), .33), b)
    if droite is not None: gr = A(*droite)  # main du bouclier imposée (arrêt)
    def reach(n, target, pole):
        sh, el, ha = J['sh' + n], J['el' + n], J['ha' + n]; o = hips + chest @ (sh - J['waist'])
        la, lb = np.linalg.norm(el - sh), np.linalg.norm(ha - el); d = target - o; ln = np.clip(np.linalg.norm(d), .08, (la + lb) * .995); d = norm(d)
        c = np.clip((la * la + ln * ln - lb * lb) / (2 * la * ln), -1, 1); side = norm(pole - d * (pole @ d))
        mid = o + d * la * c + side * la * np.sqrt(1 - c * c); end = o + d * ln
        out['up' + n] = (from_to(el - sh, mid - o), o); out['fore' + n] = (from_to(ha - el, end - mid), mid); out['palm' + n] = (out['fore' + n][0], end)
        out['cuff' + n] = (frame(end - mid, A(0, 0, 1)), mid, np.linalg.norm(end - mid))
        return end, mid
    hL, _ = reach('L', gl, A(-.75, -.85, -.35)); hR, eR = reach('R', gr, A(.75, -.85, -.35))
    m = euler(lerp(4, -6, glove), 8, lerp(74, 58, glove)); out['mitt'] = (m, hL + m @ A(0, .07, .055))
    u, v = norm(eR - hR), norm(A(-.7, 1, 0)); w = np.arccos(np.clip(u @ v, -1, 1)); up = (np.sin(.55 * w) * u + np.sin(.45 * w) * v) / np.sin(w)
    # crosse
    aim = A(lerp(.26, .0, five), .03, lerp(.56, .6, b)); drop = hR[1] - aim[1]; flat = norm(A(aim[0] - hR[0], 0, aim[2] - hR[2]))
    heel = A(hR[0], aim[1], hR[2]) + flat * np.sqrt(GRIP**2 - drop**2) if drop < GRIP * .985 else hR + norm(aim - hR) * GRIP
    d = norm(hR - heel); face = A(.12, 0, 1); face = norm(face - d * (face @ d)); out['blocker'] = (frame(up - face * (up @ face), face), hR)  # planche parallèle au manche
    out['shaft'] = (frame(hR - heel, A(0, 0, 1)), heel - A(0, .012, 0)); out['blade'] = (euler(0, lerp(6, 0, b), 0), A(heel[0], max(0, heel[1] - .03), heel[2]))
    return out

if __name__ == '__main__':
    for d in (0, 1):
        P = pose(d); print('papillon' if d else 'debout')
        for k in ('pelvis', 'chest', 'head', 'upL', 'foreL', 'palmL', 'upR', 'foreR', 'palmR', 'padL', 'padR', 'thighL', 'mitt', 'blocker', 'shaft', 'blade', 'bootR'): print(f'  {k:8}', np.round(P[k][1], 3))

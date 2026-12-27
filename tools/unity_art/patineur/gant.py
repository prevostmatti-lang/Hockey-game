"""Gants du joueur, sculptés fermés sur le manche d'après les planches position, tour et foulée : python3 gant.py [L|R] -> sculptes/gantL.pkl et gantR.pkl (2 min).
Repère de la main : voir gants.py (x vers la palette, y le dos, z le poignet ; le manche suit x et passe à l'origine)."""
from commun import *
ga = ici('gants'); unit, cale, W_ = ga.unit, ga.cale, ga.POIGNET
MAR, ANT, DOU, FILM = map(hexa, ('1d2c4c', '403f3c', '191817', '101a30'))                # cuir marine, dessus anthracite, doublure, piqûres
XD = [.043, .0150, -.0125, -.0385]                                                      # index, majeur, annulaire, petit doigt : place le long du manche
pol = lambda x, a, r: A_(x, r * np.sin(np.radians(a)), r * np.cos(np.radians(a)))       # autour du manche : 0 le poignet, 90 le dos, 180 le bout des doigts, 270 la paume
def squelette(n):
    a = ga.axe_m(n); lat = unit(A_(1, 0, 0) - a * a[0]); D = []
    for i, x in enumerate(XD):
        r = [1, 1.04, 1., .92][i]; D.append([W_ - a * .006 + lat * (.026 - .0175 * i), pol(x, 92, .047 * r), pol(x - .002, 178, .042 * r), pol(x - .001, 250, .034 * r), pol(x + .002, 312, .030)])
    return a, lat, D
POUCE = dict(L=[A_(-.022, .004, .054), A_(.038, -.031, .037), A_(.085, -.045, .013)], R=[A_(-.030, -.004, .054), A_(.030, -.047, .027), A_(.071, -.063, .002)])        # couché sur le manche, vers la palette ; places relevées sur la planche position
def morceaux(q, n, fin):
    """Distance à chaque pièce du gant ; la plus proche donne la matière."""
    a, lat, D = squelette(n); P = {}; rel = 1. if fin else 0.
    # dessous : la main elle-même, d'un seul tenant
    d = cap(q, W_ + a * .015, W_ + a * .004, .033)
    for i, (w, m, p, t, b) in enumerate(D):
        d = smin(d, cap(q, w, m, .020, .0165), .012); d = np.minimum(d, smin(smin(cap(q, m, p, .0130, .0115), cap(q, p, t, .0115, .0110), .004), cap(q, t, b, .0110, .0105), .004))
        if i: d = smin(d, cap(q, (w + D[i - 1][0]) / 2, (m + D[i - 1][1]) / 2, .018, .015), .006)
    paume = smin(ell(q, A_(-.012, -.006, .036), (.050, .026, .022)), cap(q, W_ + A_(0, -.012, 0), POUCE[n][1] + A_(-.008, .010, 0), .026, .018), .010); P['paume'] = smin(d, paume, .006)
    # dessus de la main : deux rangs de blocs par doigt, puis les phalanges
    dos, mar = np.full(q.shape[:-1], 9.), np.full(q.shape[:-1], 9.)
    for i, (w, m, p, t, b) in enumerate(D):
        s = m - w; ax = pol(m[0], 0, 0) * A_(1, 0, 0); o = unit(np.cross(lat, -a)); o = o * np.sign(o[1]); g = [unit(o + lat * k) for k in (.45, .1, -.1, -.4)][i]; hw = [.0136, .0134, .0132, .0126][i]
        k1, k2 = cale(q, w + s * .04, w + s * .50, g, hw, .0085, .0165, .0055)[0], cale(q, w + s * .54, m + unit(s) * .010, g, hw, .0085, .0155, .0055)[0]
        c = np.minimum(k1, k2); ph = cale(q, m, p, (m + p) / 2 * A_(0, 1, 1), hw, .0080, .0085, .0050, (.001, .001))[0]
        if i == 3: mar = np.minimum(mar, c)
        else: dos = np.minimum(dos, c)
        mar = np.minimum(mar, np.minimum(ph, cale(q, p, t, (p + t) / 2 * A_(0, 1, 1), hw - .0004, .0075, .0070, .0055, (.002, .001))[0])); mar = np.minimum(mar, cap(q, t, b, .0132, .0122))
    # côté index : une grande plaque anthracite entre le pouce et les doigts
    w, m, p0 = D[0][:3]; pl = cale(q, A_(-.032, .038, .078), A_(.026, .028, .008), A_(.48, -.45, .72), .0340, .0110, .0085, .0080); P['plaque'] = pl[0] + rel * (pl[3] > 0) * (joint((pl[2] - .30) * .034, .0009, .0016) + joint((pl[1] - .22) * .048, .0009, .0016) * (pl[2] < .30)); cote = cale(q, m, p0, A_(1, -.1, .4), .0190, .0090, .0110, .0060, (.002, -.002))[0]
    P['dos'], P['doigts'] = dos, np.minimum(mar, cote)
    # pouce : deux gros blocs marine
    b0, b1, b2 = POUCE[n]; o1, o2 = A_(.30, -1, .85), A_(.35, -1, .75); u1, u2 = cale(q, b0, b1, o1, .0330, .0150, .0065, .0110, (.024, .006)), cale(q, b1, b2, o2, .0275, .0165, .0020, .0130, (.014, .016))
    bout = smax(u2[0], cap(q, b1 - (b2 - b1) * .5, b2 + (b2 - b1) * .15, .0350, .0200), .012); d = np.minimum(u1[0], smin(bout, cap(q, b1, b2, .0190, .0165), .004))
    if fin: d = d + (u1[3] > .002) * (joint((abs(u1[1]) - .80) * .035, .0007, .0006) * (abs(u1[2]) < .82) + joint((abs(u1[2]) - .82) * .030, .0007, .0006) * (abs(u1[1]) < .80))
    P['pouce'] = d
    # manchette : gros anneau rembourré, doublure noire qui dépasse
    v = q - W_; t = v @ a; e2 = np.cross(a, lat); e2 = e2 * np.sign(e2[1]); x, y = v @ lat, v @ e2; an = np.arctan2(x, y); f = sm(t, -.01, .07); hx, hy = .045 + .008 * f, .040 + .007 * f; k = ((abs(x) / hx)**2.4 + (abs(y) / hy)**2.4 + 1e-9)**(1 / 2.4); r = (k - 1) * .044
    lo, hi = -.012 + .003 * np.cos(2 * an), .046 + .003 * np.cos(an); h = (hi - lo) / 2; tm = t - (lo + hi) / 2; e = np.stack([abs(tm) - (h - .0085), abs(r - .0045) - .0010], -1); P['anneau'] = np.linalg.norm(np.maximum(e, 0), axis=-1) + np.minimum(e.max(-1), 0) - .0085 - .0030 * np.clip(1 - (tm / h)**2, 0, 1) + rel * .0010 * np.exp(-((abs(tm) - h + .0085) / .0010)**2)
    hd = .070 + .004 * np.cos(an - .6); td = t - (hd + .015) / 2; hh = (hd - .015) / 2; e = np.stack([abs(td) - (hh - .0050), abs(r + .0015) - .0005], -1); seg = abs((an / (2 * np.pi) * 7) % 1 - .5) * .042; P['doublure'] = np.linalg.norm(np.maximum(e, 0), axis=-1) + np.minimum(e.max(-1), 0) - .0048 + rel * (.0022 * bosse(seg, .0016))
    return P
def gant_f(n): return lambda q, fin: np.min(np.stack(list(morceaux(q, n, fin).values())), 0) + (.00005 * bruit3(q, .0030, 61) + .00006 * bruit3(q, .040, 62) if fin else 0)
def gant_c(n):
    def c(q, no, cr):
        P = morceaux(q, n, True); k = np.argmin(np.stack(list(P.values())), 0); nom = np.array(list(P))[k]; T = dict(paume=(ANT * .80, .22), plaque=(ANT, .34), dos=(ANT, .34), doigts=(MAR, .50), pouce=(MAR, .50), anneau=(MAR, .52), doublure=(DOU, .16)); col = np.stack([T[x][0] for x in T]); br = np.array([T[x][1] for x in T]); j = np.array([list(T).index(x) for x in nom]); c_ = col[j] * (1 + .04 * np.clip(bruit3(q, .035, 63), -1.5, 1.5) + .02 * bruit3(q, .006, 64))[:, None]
        return c_, br[j] + .03 * bruit3(q, .02, 65)
    return c
def fait(n):
    import pickle; p = float(os.environ.get('PAS', .0016)); t = int(os.environ.get('IMG', 760)); M, o = ga.repere(n); a = ga.axe_m(n)
    q, im, pl = sculpte(gant_f(n), (-.160, -.100, -.070), (.125, .150, .150), p, 9000, gant_c(n), (t, t), 60); v = q['v'] @ M.T + o; T = q['t'] if np.linalg.det(M) > 0 else q['t'][:, ::-1]
    os.makedirs(f'{OUT}/sculptes', exist_ok=True); pickle.dump((dict(q, v=v, t=T, n=q['n'] @ M.T), im), open(f'{OUT}/sculptes/gant{n}.pkl', 'wb')); return f'gant{n} {len(v)} points {len(T)} triangles, planche {pl} %'
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex: print(*ex.map(fait, sys.argv[1:] or 'LR'), sep='\n')

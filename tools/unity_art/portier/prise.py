"""Prise de la crosse, d'après la planche : la main juste au-dessus de la partie large, cachée derrière le bas du bouclier.
Mêmes calculs que Goalie.Pose (main droite, crosse, bouclier) ; python3 prise.py met os-debout.txt à jour avant que Unity ne l'écrive lui-même."""
import numpy as np
from posture import lit, D
u_ = lambda v: v / np.linalg.norm(v)
def de_a(a, b):  # Quaternion.FromToRotation
    a, b = u_(a), u_(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def cadre(le_long, face): y = u_(le_long); z = u_(face - y * (face @ y)); return np.stack([np.cross(y, z), y, z], 1)   # Goalie.Frame
def slerp(a, b, t): a, b = u_(a), u_(b); w = np.arccos(np.clip(a @ b, -1, 1)); return (np.sin((1 - t) * w) * a + np.sin(t * w) * b) / np.sin(w)
MAIN, GRIP, VISE = np.array([.39, .70, .245]), .72, np.array([.18, .03, .52])
def prise(B):
    (Ra, s), (Rb, e), (_, h) = B['upR'], B['foreR'], B['palmR']; dA, dB = Ra.T @ (e - s), Rb.T @ (h - e); la, lb = np.linalg.norm(dA), np.linalg.norm(dB)
    d = MAIN - s; L = min(np.linalg.norm(d), (la + lb) * .995); d = u_(d); c = np.clip((la * la + L * L - lb * lb) / (2 * la * L), -1, 1); p = np.array([.5, -1, -.4]); q = u_(p - d * (p @ d)); e2 = s + d * la * c + q * la * np.sqrt(1 - c * c); h2 = s + d * L
    R1, R2 = de_a(dA, e2 - s), de_a(dB, h2 - e2); drop = h2[1] - VISE[1]; plat = u_((VISE - h2) * [1, 0, 1]); talon = np.array([h2[0], VISE[1], h2[2]]) + plat * np.sqrt(GRIP**2 - drop**2); di = u_(h2 - talon)
    haut = slerp(e2 - h2, np.array([-.35, 1, 0]), .7); f = np.array([.12, 0, 1.]); f = f - di * (f @ di); Rm = cadre(haut - u_(f) * (haut @ u_(f)), f)
    return dict(upR=(R1, s), foreR=(R2, e2), palmR=(R2, h2), Manche=(cadre(di, np.array([0, 0, 1.])), talon - [0, .012, 0]), Palette=(__import__('crosse').Rb, talon * [1, 0, 1]), bouclier=(Rm, h2)), di
if __name__ == '__main__':
    B = lit('os-debout'); N, di = prise(B); l = N['bouclier'][0].T @ di; print('talon', N['Palette'][1].round(3), 'coude', N['foreR'][1].round(3), 'main', N['palmR'][1].round(3)); print('manche vu du bouclier', l.round(3), 'angle', np.degrees(np.arctan2(l[0], l[1])).round(1), '; haut du bouclier de face', N['bouclier'][0][:, 1].round(2)); print('main sur le manche, depuis le talon (m)', np.linalg.norm(N['palmR'][1] - N['Manche'][1]).round(3))
    T = [q if q.split()[0] not in N else ' '.join([q.split()[0]] + [f'{v:.6g}' for v in np.column_stack(N[q.split()[0]]).ravel()]) for q in open(f'{D}/os-debout.txt').read().splitlines()]; open(f'{D}/os-debout.txt', 'w').write('\n'.join(T) + '\n')

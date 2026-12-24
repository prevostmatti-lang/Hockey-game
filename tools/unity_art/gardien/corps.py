"""Volume du gardien équipé (plastron, épaulières, coudières) en posture debout, par distances signées."""
import numpy as np
from pose import pose, A, norm
P = pose(0)
def loc(bone, p): R, t = P[bone][:2]; return R @ np.array(p, float) + t
def cap(X, a, b, ra, rb):  # capsule effilée
    ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def ell(X, c, R, r):  # ellipsoïde tourné
    q = (X - c) @ R; r = np.array(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
C = P['chest'][0]; H = P['pelvis'][0]
S = {n: P['up' + n][1] for n in 'LR'}; E = {n: P['fore' + n][1] for n in 'LR'}; W = {n: P['palm' + n][1] for n in 'LR'}
def torso(X):
    d = ell(X, loc('chest', (0, .33, .035)), C, (.215, .215, .15))          # plastron
    d = smin(d, ell(X, loc('chest', (0, .13, .035)), C, (.2, .2, .15)), .09)  # ventre
    d = smin(d, ell(X, loc('pelvis', (0, -.02, .0)), H, (.205, .15, .165)), .08)  # bassin
    d = smin(d, cap(X, loc('chest', (0, .4, .03)), loc('chest', (0, .53, .075)), .1, .068), .06)  # cou
    for s in (-1, 1): d = smin(d, cap(X, loc('chest', (s * .1, .43, .02)), loc('chest', (s * .235, .435, .0)), .095, .085), .07)  # épaulières
    return d
def bras(X, n):
    s = -1 if n == 'L' else 1; sh = S[n] + C @ A(-s * .035, .0, 0)
    d = cap(X, sh, S[n] * .45 + E[n] * .55, .083, .078); d = smin(d, cap(X, S[n] * .45 + E[n] * .55, E[n], .076, .07), .04)
    d = smin(d, ell(X, E[n], P['fore' + n][0], (.072, .072, .072)), .03); return smin(d, cap(X, E[n], W[n], .066, .05), .03)
def volume(X, k=.05): d = torso(X); return smin(smin(d, bras(X, 'L'), k), bras(X, 'R'), k)

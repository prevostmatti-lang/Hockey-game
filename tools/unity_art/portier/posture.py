"""Posture de base relevée dans Unity (HockeyBuild.Shots -quoi gardien écrit Captures/os-*.txt ; copies ici). Les habits sont modelés directement dans cette posture."""
import os, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
def lit(nom):
    P = {}
    for l in open(f'{D}/{nom}.txt'):
        q = l.split()
        if len(q) != 13: continue
        m = np.array(q[1:], float).reshape(3, 4); k = q[0] + ('_d' if q[0] in P else ''); P[k] = (m[:, :3], m[:, 3])   # jambiere : gauche, jambiere_d : droite
    return P
B = lit(os.environ.get('POSTURE', 'os-debout'))
OS = ['pelvis', 'chest', 'head', 'upL', 'foreL', 'palmL', 'upR', 'foreR', 'palmR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
vers = lambda X, n: (X - B[n][1]) @ B[n][0]      # point du corps -> repère de l'os

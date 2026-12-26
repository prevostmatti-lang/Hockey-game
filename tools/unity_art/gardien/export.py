"""Écriture des pièces du gardien (pour web.py ; la version Unity est faite par ../unity.py).
bytes : int32 longueur du JSON, JSON {parts: [{name, nv, nt, at, skin}]}, puis par pièce :
position int16 x3 (1/16000 m), normale int8 x3, uv uint16 x2, ombre uint8 (ombre.py), [poids uint8 x6 ; os du maillot : pelvis chest upL foreL upR foreR, de la crosse : crosse palette], triangles uint16 x3."""
import json, os, pickle, struct, numpy as np
OUT = os.environ.get('SORTIE', '/tmp/claude-0/s/383232972230/scratchpad/gardien')
def ecris(nom, P, O, f, **extra):
    """Pièces {nom: {v, n, uv, t[, w]}} et ombres -> fichier `f`."""
    parts, raw = [], b''
    for n, q in P.items():
        assert abs(q['v']).max() < 2 and len(q['v']) < 65536 and q['t'].max() < len(q['v']), n
        parts.append(dict(name=n, nv=len(q['v']), nt=len(q['t']), at=len(raw), skin='w' in q))
        raw += np.round(q['v'] * 16000).astype('<i2').tobytes() + np.round(q['n'] * 127).astype('i1').tobytes() + np.round(np.clip(q['uv'], 0, 1) * 65535).astype('<u2').tobytes() + np.round(np.clip(O[n] * 1.2, 0, 1) * 255).astype('u1').tobytes()
        if 'w' in q: raw += np.round(np.pad(q['w'], ((0, 0), (0, 6 - q['w'].shape[1]))) * 255).astype('u1').tobytes()
        raw += q['t'].astype('<u2').tobytes()
    j = json.dumps(dict(parts=parts, **extra), separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); open(f, 'wb').write(struct.pack('<i', len(j)) + j + raw); print(f'{nom}.bytes', (len(raw) + len(j)) // 1024, 'Ko'); return parts

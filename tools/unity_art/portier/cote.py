"""Le casque sous les trois angles de la planche : planche en haut, modèle en dessous."""
import subprocess, sys; from outils import OUT; from PIL import Image
V = (('262,82,402,275', 0), ('792,82,956,280', 90), ('1480,82,1628,220', 180)); P = []
for i, (z, a) in enumerate(V): P.append(subprocess.Popen([sys.executable, 'face.py', 'masque', f'{OUT}/c{i}.png', z, str(a), '0', '0'], stdout=-3, stderr=-3))
for p in P: p.wait()
I = [Image.open(f'{OUT}/c{i}.png') for i in range(3)]; I = [i.resize((int(i.width * 620 / i.height), 620)) for i in I]; w = Image.new('RGB', (max(I[0].width + I[1].width + 10, 1), 1250)); w.paste(I[0], (0, 0)); w.paste(I[1], (I[0].width + 10, 0)); w.paste(I[2], (0, 630)); v = Image.open(f'{OUT}/v-masque.png').convert('RGB'); v = v.crop((v.width // 5, 0, v.width * 2 // 5, v.height)); v = v.resize((int(v.width * 620 / v.height), 620)); w.paste(v, (I[2].width + 10, 630)); w.save(f'{OUT}/cote-masque.png')

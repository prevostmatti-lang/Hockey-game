"""Image détourée -> modèle 3D par TRELLIS.2 (Hugging Face) : python generer3d.py image.png sortie.glb graine (demande gradio_client).
La page de Microsoft réserve trop de calcul pour un compte gratuit ; cette copie du même modèle réserve 45 s.
HF_TOKEN : valeur factice si la clé est rangée dans les « Network secrets » de l'environnement (le réseau met la vraie)."""
import os, sys, shutil
from gradio_client import Client, handle_file
r = Client('https://upsampler-trellis-2.hf.space', token=os.environ.get('HF_TOKEN'), verbose=False, httpx_kwargs={'timeout': 120}).predict(handle_file(sys.argv[1]), int(sys.argv[3]), '1024', 300000, 2048, api_name='/image_to_glb')
shutil.copy(r if isinstance(r, str) else r.get('value') or r['path'], sys.argv[2]); print(sys.argv[2])

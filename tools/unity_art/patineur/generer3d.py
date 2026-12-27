"""Image détourée -> modèle 3D par TRELLIS.2 (Hugging Face, compte gratuit) : python generer3d.py image.png sortie.glb graine (demande gradio_client)."""
import sys,shutil,time
from gradio_client import Client,handle_file
t=time.time(); c=Client('microsoft/TRELLIS.2',verbose=False,httpx_kwargs={'timeout':120}); c.predict(api_name='/start_session')
im=c.predict(handle_file(sys.argv[1]),api_name='/preprocess_image'); print('image',im,round(time.time()-t))
r=c.predict(handle_file(im if isinstance(im,str) else im['path']),int(sys.argv[3]),'1024',decimation_target=300000,texture_size=2048,api_name='/generate_glb'); print(r,round(time.time()-t))
p=r if isinstance(r,str) else r.get('value') or r.get('path'); shutil.copy(p,sys.argv[2]); print('ok')

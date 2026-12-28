#!/bin/bash
# Bygger 3D-modellen på nytt, omtrent to minutter. Krever Python 3 og Node.
#   pip install numpy scipy numba opencv-python-headless trimesh embreex pillow
#   npm i three@0.188.0 esbuild @gltf-transform/cli
set -e
cd "$(dirname "$0")"; UT=..
K=1 python3 shape.py                    # mønsterdeler sys sammen og simuleres på en kropp som beveger seg -> sim.npz
python3 tex.py & python3 vask.py; wait  # sømmer, rynker og slitasje, og vaskemønsteret (sew.py er mønsteret)
python3 parts.py                        # tett nett, linning, hemper, knapp, nagler, tråd og skygge -> deler.npz
python3 glb.py                          # samler alt -> jeans_raw.glb
npx gltf-transform meshopt jeans_raw.glb $UT/jeans.glb --level medium --quantize-position 16 --quantize-normal 10 --quantize-texcoord 16
npx esbuild klesskap3d.js --bundle --minify --format=esm --outfile=$UT/visning.js --legal-comments=eof
python3 - <<'P'
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
for n, ut, stor, q in (('slit', 'maske', (6144, 4608), 86), ('nx', 'normal', (4096, 3072), 86), ('ny', 'normal-y', (4096, 3072), 86), ('hul', 'skygge', (2048, 1536), 86), ('vask', 'vask', (1024, 768), 94)):
    im = Image.open(n + '.png')
    liten = stor if n == 'vask' else (stor[0] // 2, stor[1] // 2)
    im.resize(stor, Image.LANCZOS).save(f'../jeans-{ut}-4k.webp', quality=q, method=4)
    im.resize(liten, Image.LANCZOS).save(f'../jeans-{ut}-2k.webp', quality=q, method=4)
P
# Øk VERSJON i klesskap3d.js og ?v= i index.html når noe er endret, så nettleseren henter de nye filene.

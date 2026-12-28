#!/bin/bash
# Bygger 3D-modellen på nytt. Krever Python 3 og Node.
#   pip install numpy scipy numba opencv-python-headless pycairo trimesh embreex pillow
#   npm i three@0.188.0 esbuild @gltf-transform/cli
set -e
cd "$(dirname "$0")"; UT=..
python3 shape.py   # stoffsimulering av snittet        -> sim.npz
python3 tex.py     # sømmer, lommer, vask og relieff   -> nrm.png, msk.png, atlas.json
python3 parts.py   # linning, hemper, knapp, nagler    -> parts.npz
python3 glb.py     # samler alt                        -> jeans_raw.glb
npx gltf-transform meshopt jeans_raw.glb $UT/jeans.glb --level medium --quantize-position 16 --quantize-normal 10 --quantize-texcoord 14
npx esbuild klesskap3d.js --bundle --minify --format=esm --outfile=$UT/visning.js --legal-comments=eof
python3 - <<'P'
from PIL import Image
for a, b, q in (('nrm', 'normal', 90), ('msk', 'maske', 88)):
    im = Image.open(a + '.png')
    im.save(f'../jeans-{b}-4k.webp', quality=q, method=4)
    im.resize((2048, 1664), Image.LANCZOS).save(f'../jeans-{b}-2k.webp', quality=q, method=4)
P

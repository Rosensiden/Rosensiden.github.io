#!/bin/bash
# Bygger alle 3D-modellene på nytt, omtrent et kvarter med fire kjerner. Krever Python 3 og Node.
#   ./bygg.sh            alt
#   FRA=4 ./bygg.sh      fra steg 4 og ut, når de første stegene er kjørt før
#   DEL=js ./bygg.sh     bare visningen (visning.js), når farger eller kode er endret
# Alt regnes ut i en arbeidsmappe (ARB), og de ferdige filene legges i klesskap/ (eller i MAAL).
set -e
K="$(cd "$(dirname "$0")" && pwd)"; MAAL="${MAAL:-$(dirname "$K")}"; ARB="${ARB:-$HOME/klesskap-bygg}"; PY="${PY:-python3}"
mkdir -p "$ARB"; cp "$K"/* "$ARB"/; cd "$ARB"
[ -d node_modules ] || npm i --silent three@0.188.0 esbuild @gltf-transform/cli @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer
steg() { [ "${FRA:-1}" -le "$1" ]; }
js() { npx esbuild klesskap3d.js --bundle --minify --format=esm --outfile="$MAAL/visning.js" --legal-comments=eof; }
if [ "$DEL" = js ]; then js; exit; fi
$PY -c 'import numpy, scipy, numba, cv2, trimesh, embreex, PIL, fast_simplification' || { echo 'Mangler: pip install numpy scipy numba opencv-python-headless trimesh embreex pillow fast-simplification'; exit 1; }
# kroppsformen kommer fra MakeHuman (CC0) og følger med pakken anny på PyPI
[ -d mh ] || { mkdir -p anny; $PY -m pip download --no-deps -q -d anny anny==0.6.2; (cd anny; unzip -qo ./*.whl || tar xzf ./*.tar.gz); ln -sfn "$(dirname "$(find "$PWD/anny" -type d -name 3dobjs | head -1)")" mh; }
gltf() { npx gltf-transform meshopt "$1" "$MAAL/$2.glb" --level medium --quantize-position 16 --quantize-normal 10 --quantize-texcoord 16 | tail -1; }

# 1. Bukser: mønsterdeler sys sammen og simuleres (shape), så kommer sømmer og slitasje (sew, tex), vask (vask) og tett nett med knapper og tråd (parts)
bukse() { mkdir -p $1; (cd $1; export SNITT=$1 AH=$2; K=1 $PY ../shape.py; $PY ../sew.py; $PY ../tex.py & $PY ../vask.py; wait; $PY ../parts.py; $PY ../glb.py) > $1.log 2>&1; echo "ferdig: $1"; }
if steg 1; then bukse chris 1.112; bukse alex 1.145; fi

# 2. Figuren: MakeHuman-formen gjøres om til en glatt utstillingsdukke, og kroppen regnes ut i alle stillingene klærne sys på i
if steg 2; then $PY flate.py; $PY baner.py; fi

# 3. Buksene på figuren, med samme mønster og teksturer som i skapet
paa() { mkdir -p $1_paa; SNITT=$1 AH=$2 TR=4 $PY bukse_paa.py $1/sim.npz $1_paa.npz; cp $1_paa.npz $1_paa/sim.npz; cp $1/{H.npy,kanter.npz,sting.npz} $1_paa/; (cd $1_paa; export SNITT=$1 AH=$2 PAA=../$1/liv.json H0=6.6; $PY ../parts.py; $PY ../glb.py) > $1_paa.log 2>&1; echo "ferdig: $1 på figuren"; }
if steg 3; then paa chris 1.112; paa alex 1.145; $PY fellesfelt.py; fi

# 4. Overdeler: mønster (monster), simulering (overdel) og ferdig plagg med ribb, sømmer, glidelås og merker (lag)
TOPPER="scuba teddy ellos dressmann cubus merino barkley selected luca luca_under"
if steg 4; then TR=4 $PY overdel.py $TOPPER; for n in $TOPPER; do echo $n; done | xargs -P 2 -I{} $PY lag.py {}; fi

# 5. Figuren i ferdig utgave, hvor klærne dekker den, og skyggen på gulvet
if steg 5; then $PY fig.py; $PY dekke.py alex_paa/jeans_raw.glb chris_paa/jeans_raw.glb; $PY gulv.py; fi
$PY -c "from PIL import Image; Image.open('gulv_chris.png').convert('L').save('$MAAL/gulv.webp', quality=90, method=6)"

# 6. Pakking
gltf chris/jeans_raw.glb jeans; gltf chris_paa/jeans_raw.glb jeans-paa; gltf alex/jeans_raw.glb kord; gltf alex_paa/jeans_raw.glb kord-paa
for n in figur $TOPPER; do node pakk.mjs raa_$n.glb "$MAAL/${n/_/-}.glb" .10; done
$PY - "$MAAL" <<'P'
import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
for mappe, navn, maske in (('chris', 'jeans', (6144, 4608)), ('alex', 'kord', (4096, 3072))):
    for n, ut, stor, q in (('slit', 'maske', maske, 86 if navn == 'jeans' else 84), ('nx', 'normal', (4096, 3072), 86), ('ny', 'normal-y', (4096, 3072), 86), ('hul', 'skygge', (2048, 1536), 86), ('vask', 'vask', (1024, 768), 94)):
        im = Image.open(f'{mappe}/{n}.png'); liten = stor if n == 'vask' else (stor[0] // 2, stor[1] // 2)
        im.resize(stor, Image.LANCZOS).save(f'{sys.argv[1]}/{navn}-{ut}-4k.webp', quality=q, method=4)
        im.resize(liten, Image.LANCZOS).save(f'{sys.argv[1]}/{navn}-{ut}-2k.webp', quality=q, method=4)
P
js
# Trykket på T-skjorta tegnes i en nettleser (krever playwright). Slett luca-trykk-4k.webp først for å tegne det på nytt
if [ ! -f "$MAAL/luca-trykk-4k.webp" ]; then
  mkdir -p skrift; for f in leckerlione/LeckerliOne-Regular:Leckerli pacifico/Pacifico-Regular:Pacifico norican/Norican-Regular:Norican dosis/Dosis%5Bwght%5D:Dosis cabin/Cabin%5Bwdth%2Cwght%5D:Cabin; do curl -sSfL -o "skrift/${f##*:}.ttf" "https://raw.githubusercontent.com/google/fonts/main/ofl/${f%%:*}.ttf"; done
  node trykk.js skrift "$MAAL"
fi
# Bildene i listen: node bilder.js (krever playwright og pillow). Øk VERSJON i klesskap3d.js og V3D i index.html når noe er endret, så nettleseren henter de nye filene.

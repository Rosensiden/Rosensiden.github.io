# 3D-klesskapet og prøverommet

Klærne i «Mitt klesskap» er egne 3D-modeller. De er sydd av mønsterdeler og simulert på en 3D-figur, så foldene kommer av seg selv. Ingen bilder fra butikkene er brukt på siden, bare sammenlignet med mens modellene ble laget.

## Filer

- `visning.js`: 3D-visningen (three.js, MIT-lisens), bygget fra `kilde/klesskap3d.js`.
- `figur.glb`: figuren klærne prøves på. `gulv.webp` er skyggen under føttene.
- `jeans.glb` og `kord.glb`: buksene slik de henger i skapet. `jeans-paa.glb` og `kord-paa.glb`: de samme buksene på figuren.
- `scuba.glb`, `teddy.glb`, `dressmann.glb`, `ellos.glb`, `barkley.glb`, `cubus.glb`, `merino.glb`, `selected.glb`, `luca.glb`: overdelene. De er simulert på figuren og brukes både alene og på. `luca-under.glb` er halsen og nederste kant på T-skjorta når den ligger under en genser.
- `jeans-*.webp` og `kord-*.webp`: slitasje (`maske`), relieff (`normal`, `normal-y`), skygge i sømmene (`skygge`) og hvor buksa er lys og mørk (`vask`). `4k` er til PC, `2k` til mobil. Vev, strikk, kordfløyel og teddy tegnes av skjermkortet, så stoffet er skarpt også helt nær.
- `luca-trykk-4k.webp` og `luca-trykk-2k.webp`: trykket på T-skjorta. Det er en egen, forenklet strektegning, laget av `kilde/trykk.js`.
- `plagg/<id>.webp` og `plagg/<id>-liten.webp`: bilder av modellene, til listen og til nettlesere uten 3D.

## Legge til et plagg

1. Legg plagget i listen `klesskap` i `index.html`. `type` bestemmer hvor det sorteres: `genser`, `tskjorte` eller `bukse`.
2. Ny farge på en bukse som finnes: legg fargene i `VASK` i `kilde/utseende.js` og bruk `modell` og `vask` i `index.html`.
3. Ny overdel: legg målene i `PLAGG` i `kilde/overdel.py`, oppskriften i `kilde/lag.py` hvis den har glidelås, krage eller spesielle sømmer, og farge og strikk i `TOPP` i `kilde/utseende.js`.
4. Kjør `kilde/bygg.sh`. Er bare farger eller kode endret, holder det med `DEL=js kilde/bygg.sh`. Ta bilder med `node kilde/bilder.js <id>=<modell>`.
5. Øk `VERSJON` i `kilde/klesskap3d.js` og `V3D` i `index.html`, så nettleseren henter de nye filene.

Visningen senker oppløsningen selv på trege maskiner.

## Lisenser

- Kroppsformen til figuren bygger på grunnmodellen fra [MakeHuman](http://www.makehumancommunity.org) (CC0), hentet fra Python-pakken `anny`.
- Skriften i broderiet på teddygenseren er tegnet av [Damion](https://fonts.google.com/specimen/Damion) (SIL Open Font License), lagt inn som omriss.
- Bokstavene i trykket på T-skjorta er tegnet med [Leckerli One](https://fonts.google.com/specimen/Leckerli+One), [Pacifico](https://fonts.google.com/specimen/Pacifico), [Norican](https://fonts.google.com/specimen/Norican), [Dosis](https://fonts.google.com/specimen/Dosis) og [Cabin](https://fonts.google.com/specimen/Cabin) (alle SIL Open Font License).

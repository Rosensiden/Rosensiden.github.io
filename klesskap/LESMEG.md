# 3D-klesskapet

- `visning.js`: 3D-visningen (three.js, MIT-lisens), bygget fra `kilde/klesskap3d.js`.
- `jeans.glb`: modellen. Buksa er sydd av fire mønsterdeler og simulert på en kropp som bøyer knærne og reiser seg, så foldene er ekte.
- `jeans-maske-*` (slitasje), `jeans-normal-*` og `jeans-normal-y-*` (relieff), `jeans-skygge-*` (skygge i sømmene) og `jeans-vask-*` (hvor buksa er lys og mørk). `4k` er til PC, `2k` til mobil. Veven og trådene tegnes av skjermkortet, så de er skarpe også helt nær.
- Samme modell brukes for alle vaskene. Fargene står i `VASK` i `kilde/klesskap3d.js`.
- `jeans-<vask>.webp` og `-liten.webp`: stillbilder av modellen, vist mens 3D lastes og i listen.
- `kilde/bygg.sh`: bygger modellen på nytt.

Visningen senker oppløsningen selv på trege maskiner. Modellen er laget fra bunnen av og inneholder ingen bilder fra butikken.

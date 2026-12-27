#!/bin/bash
# Gros plans du gardien assemblé, trois à la fois (environ 40 s) : ./gros.sh <image> <angle,x,y,largeur> <…> <…>
O=${SORTIE:-/tmp/claude-0/s/383232972230/scratchpad/gardien3}; S=$1; shift; i=0
for v in "$@"; do i=$((i+1)); python3 entier.py $O/gp$i.png $v >/dev/null 2>&1 & done; wait
python3 -c "
from PIL import Image
w=Image.new('RGB',(800*$i,1000))
for k in range($i): w.paste(Image.open(f'$O/gp{k+1}.png').resize((800,1000)),(k*800,0))
w.save('$S')"

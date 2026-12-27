#!/bin/bash
# les vues demandées, côte à côte : voir_tout.sh <image> <vue>… (face profil dos trois, ou angle,x,y,hauteur)
S=${SORTIE:-/tmp/claude-0/s/383232972230/scratchpad/patineur}; cd "$(dirname "$0")"; O=$1; shift; rm -f $O $S/_?.png; i=0; L=()
for v in "$@"; do python3 entier.py $S/_$i.png $v > $S/_$i.log 2>&1 & L+=($S/_$i.png); i=$((i+1)); done; wait; grep -h Error $S/_?.log
python3 -c "
import sys; from PIL import Image
L=[Image.open(p).convert('RGB') for p in sys.argv[2:]]; w=Image.new('RGB',(sum(i.width for i in L),max(i.height for i in L))); x=0
for i in L: w.paste(i,(x,0)); x+=i.width
w.thumbnail((2500,1400)); w.save(sys.argv[1])" $O "${L[@]}"

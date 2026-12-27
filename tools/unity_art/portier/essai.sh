#!/bin/bash
# essai.sh <pièce> <netteté> <angles…> : sculpte puis photographie
O=${SORTIE:-/tmp/claude-0/s/383232972230/scratchpad/gardien3}; n=$1; k=$2; shift 2
NETTETE=$k python3 atelier.py $n 2>&1 | grep -E "points|Error|line"; python3 voir.py $n $O/v-$n.png "$@" 2>&1 | grep -E "Error"; true

# usage: posebuild.sh folder  (whole build for one still pose)
cd $1; PY=../rome/bl/bin/python; N=$(python3 -c "import json;print(json.load(open('person.json'))['name'])"); g(){ grep -E "rror|line [0-9]|stride|outside|lamp|hidden|GLB|glb|done"; }
timeout 100 $PY stageA.py 2>&1 | g; timeout 150 $PY sim.py tunic .0155 95 2>&1 | g; timeout 100 $PY sim.py cloak .019 60 2>&1 | g; timeout 100 $PY build2.py 2>&1 | g; rm -f s2_nohair.blend; timeout 100 $PY smooth.py 2>&1 | g; timeout 80 $PY exp.py 2>&1 | g
for v in f r b c; do timeout 100 $PY view.py $N.blend V 14 $v >/dev/null 2>&1; done

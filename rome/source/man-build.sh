cd $1; PY=../rome/bl/bin/python; g(){ grep -E "rror|line [0-9]|bulk|tones|lifted|done|gather"|grep -v "Read\|Deprec"; }
timeout 60 $PY tex_man.py 2>&1 | g; timeout 100 $PY stageA.py 2>&1 | g; timeout 150 $PY sim.py tunic .0155 95 2>&1 | g; timeout 100 $PY build2.py 2>&1 | g


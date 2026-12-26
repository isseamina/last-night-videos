PY=python
timeout 80 $PY stageA.py 2>&1 | grep -E "faces|rror|line"; timeout 80 $PY sim.py tunic .0165 95 | tail -1; timeout 50 $PY sim.py cloak .017 60 | tail -1
timeout 100 $PY build2.py 2>&1 | grep -E "rror|line |saved"; timeout 60 $PY hair_livia.py 2>&1 | grep -E "strands|rror|line"; timeout 60 $PY exp.py 2>&1 | grep -E "^##|rror|line"

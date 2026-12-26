# Cassius in Rome, year 80

A realistic Roman character in a sunset street, made to run in a phone browser. Serve this folder with any static web server and open `index.html`.

- `assets/cassius.js`: the finished character (GLB stored as text). Animations: `idle`, `talk`, `talk2`, `listen`. Face controls for blinking, brows and speech.
- `scene.js`: the street, light, camera, dialogue and lip movement. His lines are in `LINES`.
- `source/`: the Blender and cloth simulation scripts that built him, in order: `stageA.py`, `sim.py tunic .0155 85`, `sim.py cloak .019 60`, `build2.py`, `mats.py`, `exp.py`, `opt.mjs`.

Credits: body, face and animations from [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT; keep `licenses/microsoft-rocketbox-MIT.txt` with the game). Fabrics, stone, sky and props from [Poly Haven](https://polyhaven.com) (CC0). [three.js](https://threejs.org) (MIT). Clothing made for this project.

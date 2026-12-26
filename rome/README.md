# Cassius in Rome, year 80

A realistic Roman character in a sunset street, made to run in a phone browser. Serve this folder with any static web server and open `index.html`.

- `assets/cassius.js`: the finished character (GLB stored as text). Animations: `idle`, `talk`, `talk2`, `listen`. Face controls for blinking, brows and speech.
- `scene.js`: the street, light, camera, dialogue and lip movement. His lines are in `LINES`.
- `handoff/`: the full model (`Cassius.glb`, `Cassius.blend`) and `INSTRUCTIONS.md` for posing him, rebuilding him and making more people.
- `source/`: the scripts that built him.

Credits: body, face and animations from [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT; keep `licenses/microsoft-rocketbox-MIT.txt` with the game). Fabrics, stone, sky and props from [Poly Haven](https://polyhaven.com) (CC0). [three.js](https://threejs.org) (MIT). Clothing made for this project.

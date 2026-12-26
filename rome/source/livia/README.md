# Livia
Copy the scripts in `source/` and in this folder into one empty folder. Then get these files:
- into `rbx/`: `Female_Adult_02_facial.fbx`, `Sports_Female_01_facial.fbx`, and the color and normal textures `f002_head`, `f021_body`, `f021_head`, `m018_head` (Rocketbox; paths are in `tree.txt`)
- into `an/`: `f_idle_neutral_01`, `f_gestic_talk_neutral_01`, `f_gestic_talk_relaxed_01`, `f_gestic_listen_neutral_01` (saved as `.fbx`, without `.max`)
- into `tx/`: the linen, wool and leather textures that `fetch.py` downloads

Run `python tex.py`, then `bash go.sh`. `person.json` holds her measurements and clothing choices.
Her wrinkles come from the skin of `Business_Male_07`, fitted onto her face by `age.py`. Same licenses as Cassius.

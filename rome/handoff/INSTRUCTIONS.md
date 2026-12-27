# Cassius: how to use him, and how to make more people

## Files
- `Cassius.glb`: the finished model, textures inside. About 1.8 m tall, real-world meters.
- `Cassius.blend`: the same model for Blender 5.3 (textures packed inside).
- `default-face.jpg`: how he should normally look.
- `moods.jpg`: optional angry, sad, scared, happy, in that order.
- `source/`: every script. The large original downloads are not included; `fetch.py` gets them again.
- `licenses/`: keep these with the game.

## Posing and faces
- Bones: rig `Rig`, standard names such as `Bip01 Head`, `Bip01 R UpperArm`, `Bip01 L Hand`, plus fingers.
- Ready animations: `idle`, `talk`, `talk2`, `listen` (30 fps). Pick any frame as a still pose. The left arm is held still in the last three because it would go through the cloak.
- **Default face:** `Face_Default` is already on (value 1): completely neutral, no smile, no frown, mouth closed. Use this one face everywhere unless told otherwise. The owner wants a truly neutral look, and found strong expressions and moving lips scary.
- Optional one-slider moods, all off, on mesh `Cassius`, 0 to 1: `Mood_Angry`, `Mood_Sad`, `Mood_Scared`, `Mood_Happy`. Set `Face_Default` to 0 when using one, and use one at a time. `Mood_Scared` opens the mouth slightly.
- 52 single face controls (`AK_01_...` to `AK_52_...`, the ARKit set) and 15 speech mouth shapes (`AA_VI_...`).
- The clothes follow the bones but are not live cloth. Standing poses and small gestures look right. Sitting, running or raising an arm high will need the clothes draped again.

## Making still pictures (what the game needs)
Render in Blender with Cycles. `source/view.py` is a working example: it sets lights and camera, picks an animation frame, sets a mood, and saves a PNG.

    python view.py Cassius.blend out 64 h

Optional: put `MOOD=Angry` or `ACT=talk FR=120` in front for another mood or pose.

Views: `h` head and shoulders, `f` full front, `w` waist up, `s` side, `b` back. It uses the folders made by `mats.py`, so do the rebuild steps first.
The mesh color layer `AO` holds soft contact shadows. `view.py` multiplies it over the textures. The hair needs alpha; the cloak and tunic are visible from both sides.

## Rebuild from nothing
Free software only: Python 3.13 with `pip install bpy==5.3.1 numpy scipy numba pillow`. It runs without a screen or a graphics card. Run inside `source/`:

    python fetch.py                    # about 120 MB of free downloads
    python stageA.py                   # joins body and head, adds animations
    python sim.py tunic .0155 95       # drapes the tunic
    python sim.py cloak .019 60        # drapes the cloak
    python build2.py                   # belt, scarf, sandals, bronze pin, skin weights
    python -c "import mats;mats.prep()" # colors for skin and cloth
    python smooth.py                   # soft combed-back hair, made like the beard (uses hair.py)
    python exp.py                      # writes Cassius.glb, Cassius.blend

`opt.mjs` (Node, `npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions sharp meshoptimizer`) makes the small phone version. It is only needed for live 3D.

## Making a different person
Cassius and Livia have been made this way. Livia (`people/livia`, scripts in `source/livia`) is the example to copy for women and for aging a face. Settings for each person now live in a `person.json` file, read by `who.py`, so steps 3 and 5 below are done there.

1. Choose a base person. `source/tree.txt` lists every file in Microsoft Rocketbox: over 100 adults, men and women, of different ages and looks. Each folder has a `..._facial.fbx` with the same skeleton and face controls. Look at the `..._head_color.tga` textures to see the faces. Good starts: `Female_Adult_01` to `17` for women, `Male_Adult_01` to `21` for men.
2. In `fetch.py`, change the two avatar names and the texture codes (each avatar has its own code, such as `m009`).
3. In `stageA.py`, set which avatar gives the body and which gives the head. Using one avatar for both is simplest and leaves no neck seam. If you mix two, use the same sex and similar height, and adjust the join height (`1.53`, in meters).
4. In `mats.py`, `build2.py` and `exp.py`, replace `m009` (head) and `m021` (body) with the new codes. Older look: grayer hair and rougher skin in `mats.prep()`. The hair texture is darkened there.
5. Heights are typed in for his 1.8 m body. For a shorter person, scale them: tunic top `TOP=1.54` and length `LEN=1.03` in `sim.py`, belt height `BZ` in `sim.py` and `zc` in `build2.py` (keep these two equal, or the cloth pinches away from the belt), and scarf height `1.523`/`1.535` in `build2.py`.
6. Clothing by role. Women: lengthen the tunic to the ankles, move the belt under the bust, and drape the cloak as a palla. Poor or enslaved people: undyed or brown wool, no red stripes, no cloak pin. Colors are in `mats.prep()`.
7. Render front, side, back and waist after every change, and look for skin or cloth poking through.

People in modern clothes (Sam, Mum) are easier: many Rocketbox people already wear everyday clothes, so skip the clothing steps and use the avatar as it is.

## Where everything came from, and what it cost
Total cost: 0.

| Part | Source | License | Free or paid app |
|---|---|---|---|
| Body, head, hair, skeleton, face controls, animations | Microsoft Rocketbox, github.com/microsoft/Microsoft-Rocketbox | MIT | Yes, both. Include the license text. |
| Linen, wool and leather textures | Poly Haven, polyhaven.com | CC0 | Yes, both. No credit needed. |
| Tunic, cloak, belt, scarf, pin, sandals | Made by the scripts here | Yours | Yes, both. |

## Felix and Varro
Each person has a folder in `source/` with a `person.json` (body, face, clothes, colors) and a hair script. To rebuild one:
1. Copy the scripts in `source/` and in that person's folder into one empty folder.
2. Put these free Rocketbox files in `rbx/`: `Sports_Male_01_facial.fbx`, the `m021_body` and `m021_head` pictures, and the person's own head. Felix: `Male_Adult_11_facial.fbx`, `m001_head_color.tga`, `m001_head_normal.tga`, plus `m011_head_color.tga` for his hair. Varro: `Male_Adult_13_facial.fbx`, `m010_head_color.tga`, `m010_head_normal.tga`. Paths are in `tree.txt`.
3. Put the four `m_` clips in `an/` and the cloth pictures in `tx/`, both as `fetch.py` saves them.
4. Run `tex_man.py`, `stageA.py`, `sim.py tunic .0155 95`, `build2.py`, `hair_man.py`, `exp.py`.

Same sources and licenses as Cassius.

## Brica, the prefect, Rufus and the trainer
Built the same way. Copy `source/*.py` and the person's folder into an empty folder, then:
- The men use `hair_any.py` in place of `hair_man.py`; their hair, beard and scars are settings in `person.json`. All three need `Sports_Male_01_facial.fbx` with the `m021` pictures, and `m020_head_color.tga` for short hair (Rufus uses his own, and also needs `skull.npy` from `source/`).
- Heads: prefect `Business_Male_07` / `m018`, Rufus `Male_Adult_04` / `m006`, trainer `Medical_Male_03` / `m153`.
- Brica uses `Sports_Female_01_facial.fbx` with the `f021` pictures, head `Female_Adult_09` / `f009`, and the four `f_` clips.
- The prefect wears a cloak: run `sim.py cloak .019 60` after the tunic.
- Rufus is 5% taller than the others. His sword, armour and wrist guards are part of his file.

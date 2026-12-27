---
name: rome-people
description: Makes or changes the 3D people for the Rome, year 80 story game (Cassius, Livia, Felix, Varro, Brica, the prefect, Rufus, the trainer, Sam, Old Sam, Mum, Nadia, Dani) in the approved look. Use for any new person, or any change to their hair, face, clothes or poses.
---
# People for the Rome game

The owner approved this look. Match it for every person. Compare new people side by side with `rome/handoff/new-hair.jpg` (Cassius) and `rome/people/livia/livia.jpg` (Livia).

## The look
- **Hair is soft and smooth, like Cassius's beard and eyebrows.** It is painted from a real hair photo onto a smooth, full shape that lies on the head (`rome/source/smooth.py`).
- **Hairline:** fades softly into bare skin. No hard line, no wig edge.
- **Hair color:** soft and natural, and it goes with the beard and eyebrows. Never flat black.
- **Men's short hair:** combed back on top with a barber's fade **at the sides only**, close at the ears, so the head looks slim and not long or wide. The back keeps full short hair down to a soft neckline.
- **Back of the head:** round, with a natural curve into the neck. Never flat, boxy or bald.
- **Women's pulled-back hair:** smooth, with a neat round bun, like Livia.
- **Face:** one neutral default face. Mouth closed. No smile, frown, stare or talking mouth.
- **Skin:** real skin detail, with wrinkles and spots that fit the age.
- **Pose:** one neutral standing pose per person. No pointing or walking poses; put the effort into faces, hair and clothes.
- **Clothes:** draped by the cloth simulation. No pinched waist, and nothing poking through.
- Everyone must look clearly different from each other.

## Already rejected
- Separate hair strands (`hair.py` `grow()`): "too pointy", "spiky", "scary".
- Black hair that does not match the beard.
- A fade that goes around the back, and a flat, square back of the head.
- A slight smile, moving lips, or a constant frown or squint.

## How to make the hair
All in `rome/source/smooth.py`. Its last block is Cassius; `rome/source/livia/hair_livia.py` is Livia.
1. `bald()` keeps a copy of the person before hair, so hair can be redone alone.
2. `paint(...)` recolors the photo hair and cleans the skin at the edge. `color` sets the hair color, `soft` softens the hairline, `fade` lets skin through at the sides, `back` keeps the hair full behind.
3. `shell(...)` makes the smooth shape. `thick` is the height of the hair in meters: about .008 on top, near 0 at the sides.
4. `slim(...)` narrows the head slightly above the ears. `skull(...)` rounds the back of the head (the free base heads are flat there). `bun(...)` adds a bun.
A combed-back hair photo that works on any head: `f002_head_color.tga`. All Rocketbox heads share one picture layout, so hair and wrinkles can move between people.

## Steps for a person
`rome/source/hair_any.py` makes a man's short hair, beard, stubble and scars from settings (see rufus, trainer, prefect). `crop` is for heads that come with a big modeled hairdo (such as an afro): it gives them a proper skull from `skull.npy`. NEVER squash the hairdo into a rough shape; the user was rightly upset by a boxy, too-low skull on Rufus. Compare head height, width and roundness with the other men, look from both sides, front and back, and give every person the same care whatever their skin color or hair type. `coils` gives very short tight curls. `dome` rounds the top and back of the head into one smooth curve. Strong men are trim and straight: chest, waist and skirt in one line. The user rejected a fat look, a cinched waist, and hips or a seat that stick out. The back of the head must curve in and flow into the neck, with no dark lump of hair hanging over it (`skull` sets the back and side widths by height; `softfade` fades the hair out toward the neck; `evenbeard` makes a short, even beard). Keep stubble light: a dark, dense beard on the trainer looked creepy. Older men must differ clearly (hair color, skin tone, face). Always look at the back of the neck, and at sleeves next to armour.
For men, start from `rome/source/felix` or `rome/source/varro`. Useful `person.json` settings: `bulk` (thinner or heavier), `neck` (closes the back of the neck, needed for open collars), `apron`, `pouch`, `cloak`, `cuirass`, `sword`, `bracers`, `torc`, `braids`, `cloakborder`, `size`, `colors.plaid`, `tunic.stripe` (`clavi`, `hem`, `patch`, `none`), `colors`.
Follow `rome/handoff/INSTRUCTIONS.md` (full build, licenses) and `rome/source/livia/README.md` (example with `person.json`). Use only free sources whose license allows use in a game, and note each one.

Before showing a person, render and look at (`back.py` views `k` back, `p` side, `q` back at an angle): face front, face at an angle, side, back, and full body. Check the hairline, the back of the head, the waist, and that clothes do not cut through the body.

Deliver for each person: `.glb` with pictures inside, `.blend`, and a preview picture. Send 3 or 4 people per zip.

The owner works from a phone: show pictures in the chat and keep messages short and plain.

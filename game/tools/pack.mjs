// Packs the free source models into small files for the web game.
// Usage: node pack.mjs <folder with cloned repos> <output folder>
import { NodeIO, Document } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, resample, mergeDocuments, unpartition, textureCompress } from '@gltf-transform/functions';
import sharp from 'sharp';
import { writeFileSync } from 'fs';
const [src, out] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const save = async (name, d) => writeFileSync(`${out}/${name}.js`, `export default "${Buffer.from(await io.writeBinary(d)).toString('base64')}";\n`);
const KEEP = ['Idle','Running_A','Walking_A','Jump_Start','Jump_Idle','Jump_Land','1H_Melee_Attack_Slice_Horizontal','1H_Melee_Attack_Slice_Diagonal','1H_Melee_Attack_Chop','2H_Melee_Attack_Spin','2H_Melee_Attack_Slice','Spellcast_Shoot','Throw','Hit_A','Death_A','Cheer'];
const K = `${src}/KayKit-Character-Pack-Adventures-1.0/addons/kaykit_character_pack_adventures/Characters/gltf`;
for (const h of ['Knight','Barbarian','Mage','Rogue','Rogue_Hooded']) {
  const d = await io.read(`${K}/${h}.glb`);
  for (const a of d.getRoot().listAnimations()) if (!KEEP.includes(a.getName())) { a.listChannels().forEach(c=>c.dispose()); a.listSamplers().forEach(s=>s.dispose()); a.dispose(); }
  await d.transform(resample(), prune({keepLeaves:true}), dedup(), textureCompress({encoder:sharp,targetFormat:'png',resize:[512,512]}));
  await save(h, d);
}
const PROPS = {
  'Starter-Kit-3D-Platformer':['block-coin','brick','cloud','coin','flag','grass','grass-small','platform','platform-medium','platform-large','platform-falling','platform-grass-large-round'],
  'Starter-Kit-FPS':['enemy-flying','wall-high','wall-low'],
  'Starter-Kit-City-Builder':['building-garage','building-small-a','building-small-b','building-small-c','building-small-d','grass-trees','grass-trees-tall','pavement-fountain','pavement'],
  'Starter-Kit-Racing':['decoration-forest','decoration-tents','vehicle-truck-red','vehicle-truck-yellow','vehicle-motorcycle'],
};
const w = new Document(); const scene = w.createScene('world'); w.getRoot().setDefaultScene(scene);
for (const [kit, names] of Object.entries(PROPS)) for (const n of names) {
  const d = await io.read(`${src}/${kit}/models/${n}.glb`);
  const s0 = d.getRoot().listScenes()[0];
  const map = mergeDocuments(w, d); const s = map.get(s0);
  const holder = w.createNode('prop:' + n);
  for (const c of s.listChildren()) { s.removeChild(c); holder.addChild(c); }
  s.dispose(); scene.addChild(holder);
}
await w.transform(dedup(), prune({keepLeaves:true}), unpartition());
await save('world', w);

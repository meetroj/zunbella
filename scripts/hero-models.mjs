// Makes the lighter car models the hero uses (assets/models/hero/) from the full ones in assets/models/.
// Run again after changing a car. Needs a one-off install, kept out of the website itself:
//   npm install --no-save @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4 meshoptimizer sharp
//   npm run hero-models
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, weld, flatten, join, simplifyPrimitive, textureCompress, resample, prune, meshopt } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';

// flatten + join merge everything that does not move into one mesh per material; doors stay separate.
const ratio = +(process.env.RATIO || .12), error = +(process.env.ERROR || .0012), out = process.env.OUT || 'assets/models/hero';
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
// Glossy panels show every lost vertex in their reflections, so those keep full detail.
const GLOSSY = /^(paint|roof_white|yellow|glass)/;
const SATIN = /^body_black/;                                 // half-shiny: lighten gently
const lighten = doc => {
  for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
    const name = p.getMaterial()?.getName() ?? ''; if (GLOSSY.test(name)) continue;
    simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ...(SATIN.test(name) ? { ratio: .4, error: .0002 } : { ratio, error }) });
  }
};
// Put each pair of wheels on an axle node (Axle_F, Axle_R) that js/hero.js can roll. flatten and join leave animated nodes apart
// from the body, so the axles carry a dummy animation until the merging is done.
const addAxles = doc => {
  const nodes = doc.getRoot().listNodes(), keep = doc.createAnimation('keep'), buffer = doc.getRoot().listBuffers()[0];
  for (const end of ['F', 'R']) {
    const pair = ['L', 'R'].map(side => nodes.find(n => n.getName() === `Wheel_${end}${side}`)), [, y, z] = pair[0].getTranslation(), axle = doc.createNode(`Axle_${end}`).setTranslation([0, y, z]);
    pair[0].getParentNode().addChild(axle);
    for (const wheel of pair) { axle.addChild(wheel); wheel.setTranslation([wheel.getTranslation()[0], 0, 0]); }
    const sampler = doc.createAnimationSampler().setInput(doc.createAccessor().setType('SCALAR').setArray(new Float32Array([0])).setBuffer(buffer)).setOutput(doc.createAccessor().setType('VEC4').setArray(new Float32Array([0, 0, 0, 1])).setBuffer(buffer));
    keep.addSampler(sampler).addChannel(doc.createAnimationChannel().setTargetNode(axle).setTargetPath('rotation').setSampler(sampler));
  }
};
const dropKeep = doc => { const keep = doc.getRoot().listAnimations().find(a => a.getName() === 'keep'); for (const x of [...keep.listChannels(), ...keep.listSamplers()]) x.dispose(); keep.dispose(); };
const triangles = doc => doc.getRoot().listNodes().reduce((n, node) => n + (node.getMesh()?.listPrimitives().reduce((k, p) => k + (p.getIndices()?.getCount() ?? 0) / 3, 0) ?? 0), 0);
fs.mkdirSync(out, { recursive: true });
for (const name of ['luxury-suv', 'offroad-suv', 'sports-car', 'rock-crawler']) {
  const doc = await io.read(`assets/models/${name}.glb`), before = triangles(doc);
  await doc.transform(
    dequantize(), addAxles, flatten({ cleanup: false }), join({ cleanup: false }), dropKeep, weld({ cleanup: false }), lighten, resample(),
    textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [1024, 1024], quality: 88 }),
    prune({ keepLeaves: true, keepAttributes: false }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  await io.write(`${out}/${name}.glb`, doc);
  console.log(name, Math.round(before), '->', Math.round(triangles(doc)), 'triangles,', (fs.statSync(`${out}/${name}.glb`).size / 1e6).toFixed(2), 'MB');
}

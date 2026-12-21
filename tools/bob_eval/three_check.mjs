// Bob evaluation: can three.js (the version pinned in renderers/threejs) load each GLB, and what does it see?
// Experiment only (docs/bob_eval/BOB_FEASIBILITY.md). Run from renderers/threejs, where `npm ci` already installed three:
//
//   cd renderers/threejs
//   node ../../tools/bob_eval/three_check.mjs OUT/bob/townhouse.glb OUT/blender/townhouse.glb ...
//
// Prints, per file: loaded or the loader's error, meshes, triangles, materials (type, metalness, roughness,
// transmission, emissive), the bounding box in three.js units (Y up) and the root's pivot. No browser needed:
// these GLBs carry no image textures, so GLTFLoader.parse works in plain Node.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const require = createRequire(pathToFileURL(process.cwd() + '/'));
const THREE = await import(pathToFileURL(require.resolve('three')).href);
const { GLTFLoader } = await import(pathToFileURL(require.resolve('three/examples/jsm/loaders/GLTFLoader.js')).href);

let failed = 0;
for (const file of process.argv.slice(2)) {
  const buf = readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  try {
    const gltf = await new Promise((ok, bad) => new GLTFLoader().parse(ab, '', ok, bad));
    let meshes = 0, tris = 0;
    const mats = new Map();
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      meshes += 1;
      const g = o.geometry;
      tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
      for (const m of [].concat(o.material)) {
        mats.set(m.name || m.uuid, {
          type: m.type, metalness: m.metalness, roughness: m.roughness,
          transmission: m.transmission ?? 0, emissive: m.emissive ? m.emissive.getHexString() : null,
          emissiveIntensity: m.emissiveIntensity,
        });
      }
    });
    const box = new THREE.Box3().setFromObject(gltf.scene);
    const r = (v) => [v.x, v.y, v.z].map((x) => Math.round(x * 1000) / 1000);
    console.log(JSON.stringify({
      file, ok: true, three: THREE.REVISION, meshes, triangles: tris, materials: Object.fromEntries(mats),
      bbox_min: r(box.min), bbox_max: r(box.max),
      roots: gltf.scene.children.map((c) => ({ name: c.name, position: r(c.position), children: c.children.length })),
      cameras: gltf.cameras.length,
    }));
  } catch (e) {
    failed = 1;
    console.log(JSON.stringify({ file, ok: false, error: String(e && e.message || e) }));
  }
}
process.exit(failed);

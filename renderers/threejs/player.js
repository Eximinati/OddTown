// OddTown three.js player: draws frame N of a scene file written by bounce/core/threejs_scene.py.
//
// No animation or story logic lives here. Every value (node quaternions, positions, visibility, face picture, camera,
// lens shift, hidden walls, prop paths, chalk letters, effect light power and ring size) was decided in Python and is only applied. There is no animation
// loop: a frame is drawn only when renderFrame(n) is called, so nothing can overwrite the frame being captured.
//
// URL: player.html?scene=<path from the repo root>
// The render profile (antialiasing, shadow map size, bloom, grade, depth of field) comes from the scene file's "render"
// block, decided once in Python (bounce/core/threejs_profiles.py). It is frozen before frame 1: nothing here changes
// quality while recording (no adaptive resolution, no frame-time based switching).
// API (window.oddtown): ready (bool), error (string), info (GPU and scene counts), renderFrame(n) -> stats.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const api = (window.oddtown = { ready: false, error: null, info: {} });
const params = new URLSearchParams(location.search);
const ROOT = '../../';                                     // player.html lives in renderers/threejs/
let QUALITY = null;                                        // set once from the scene file, then frozen

function fail(message) {
  api.error = String(message);
  throw new Error(api.error);                              // reaches the capture script as a page error: the render stops
}
window.addEventListener('error', (e) => { api.error = api.error || String(e.message); });
window.addEventListener('unhandledrejection', (e) => { api.error = api.error || String(e.reason); });

const linear = (hex) => new THREE.Color(hex);              // THREE.Color parses sRGB hex into linear working space

async function main() {
  const sceneUrl = params.get('scene');
  if (!sceneUrl || sceneUrl.includes('..')) fail('missing or unsafe ?scene=');
  const data = await (await fetch(ROOT + sceneUrl)).json();
  if (data.schema !== 'oddtown.threejs_scene' || data.version !== 5) fail('unsupported scene file ' + data.schema + ' v' + data.version);
  const R = data.render || fail('the scene file has no render profile');
  QUALITY = Object.freeze({ aa: !!R.msaa, shadow: R.shadow_map, bloom: !!R.bloom, grade: !!(data.grade && data.grade.enabled),
                            dof: !!R.dof, dofTaps: R.dof_taps || 32, name: R.name });
  const W = data.width, H = data.height;
  const POST = QUALITY.bloom || QUALITY.grade || QUALITY.dof;   // "preview" profile: Phase 2's direct drawing, unchanged

  const canvas = document.createElement('canvas');
  document.body.appendChild(canvas);
  canvas.addEventListener('webglcontextlost', () => { api.error = 'WebGL context lost (driver reset)'; });
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: QUALITY.aa && !POST, preserveDrawingBuffer: true,
                                             powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  canvas.style.width = W + 'px';
  canvas.style.height = H + 'px';
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const world = data.set.world || {};
  // Blender 3.6 "Standard" view transform (AgX does not exist there): a clipped linear curve after the exposure.
  renderer.toneMapping = THREE.LinearToneMapping;
  // exposure_scale: a measured brightness match to Blender for this lighting preset (renderers/threejs/calibration), else 1.
  // It scales the lights and the ambient only (lighting model 3): emission (chalk, glows, sparks, the sky the camera sees)
  // is already in Blender's units, so it stays as Blender draws it and blooms the same.
  const CAL = data.set.exposure_scale ?? 1;
  renderer.toneMappingExposure = Math.pow(2, world.exposure || 0);
  renderer.shadowMap.enabled = true;
  // VSM: smooth edges blurred by shadow.radius texels (5-sample PCF left hard, stepped floor shadows on the PC, fix1)
  renderer.shadowMap.type = THREE.VSMShadowMap;
  renderer.shadowMap.autoUpdate = true;
  RectAreaLightUniformsLib.init();

  const gl = renderer.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const glRenderer = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  api.info.gl = { renderer: glRenderer, vendor: dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
                  version: gl.getParameter(gl.VERSION),
                  software: /swiftshader|llvmpipe|software|basic render|softpipe/i.test(glRenderer) };

  const scene = new THREE.Scene();
  const wc = world.color || [0.74, 0.84, 0.96], ws = world.strength ?? 0.65;
  scene.background = new THREE.Color(wc[0] * ws, wc[1] * ws, wc[2] * ws);
  // Blender's world lights everything as a uniform environment of radiance L. As a three.js environment map it gives
  // diffuse = albedo * L (getIBLIrradiance returns pi * L) and lets metals reflect it; an ambient light left fully
  // metallic surfaces (the door's brushed-metal kickplate) almost black (PC run, frame 80).
  // What lights the room is the look's flat ambient (sets.sky's second world background), not the preset's world colour,
  // which only the camera sees (blender_look.world_light). Older scene files carry no ambient: the preset world then.
  const amb = world.ambient || [wc[0] * ws, wc[1] * ws, wc[2] * ws];
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(amb[0] * CAL, amb[1] * CAL, amb[2] * CAL);
  scene.environment = pmrem.fromScene(envScene).texture;
  pmrem.dispose();
  let sun = null;
  for (const L of data.set.lights) { const made = addLight(scene, L, CAL); if (L.type === 'sun') sun = made; }

  const loader = new GLTFLoader();
  const load = (url) => new Promise((res, rej) => loader.load(ROOT + url, res, undefined,
                                                              (e) => rej(new Error('cannot load ' + url + ': ' + e))));
  const texLoader = new THREE.TextureLoader();
  const faceTex = await Promise.all(data.textures.map((ref) => new Promise((res, rej) => texLoader.load(ROOT + ref, (t) => {
    t.colorSpace = THREE.SRGBColorSpace; t.flipY = false;   // glTF UV convention
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.anisotropy = 8;
    res(t);
  }, undefined, () => rej(new Error('missing face picture ' + ref))))));

  // set
  const set = (await load(data.set.glb)).scene;
  shadows(set, true);
  scene.add(set);
  const groups = data.set.groups.map((names) => names.map((n) => set.getObjectByName(n) || fail('set node ' + n + ' missing')));

  // characters
  const actors = {};
  for (const [name, c] of Object.entries(data.characters)) {
    const g = (await load(c.glb)).scene;
    const root = g.getObjectByName('root') || fail(name + ': no root node');
    const joints = {};
    g.traverse((o) => { if (o.name.startsWith('joint_')) joints[o.name] = o; });
    const head = g.getObjectByName('part_Head') || fail(name + ': no part_Head');
    const faceMat = faceMaterial(head, c.skin, name);
    shadows(g, false);
    scene.add(g);
    actors[name] = { root, joints, faceMat };
  }

  // props
  const props = [];
  for (const p of data.props) {
    const holder = new THREE.Group();
    const g = (await load(p.glb)).scene;
    shadows(g, false);
    holder.add(g);
    scene.add(holder);
    props.push({ holder, track: p.track });
  }

  // chalk writing on the board: one texture per letter count, drawn once
  if (data.chalk.length) {
    const font = new FontFace('OddTownChalk', `url(${ROOT}${data.chalk_font || 'assets/fonts/Montserrat-800.ttf'})`);
    document.fonts.add(await font.load());
  }
  const chalk = data.chalk.map((c) => makeChalk(scene, c));

  // effects: light_pulse = a real point light (power per frame from Python), shockwave = a glowing ring on the floor.
  // Both exist from frame 1 (power 0 / hidden) so no shader is compiled mid-render.
  const effects = (data.effects || []).map((e) => {
    if (e.kind === 'light_pulse') {                          // Blender point light watts -> candela: P / (4 pi)
      const l = new THREE.PointLight(new THREE.Color(e.color), 0, 0, 2);
      l.position.fromArray(e.position);
      l.castShadow = false;
      scene.add(l);
      return { show(i) { l.intensity = CAL * e.energy[i] / (4 * Math.PI); } };
    }
    if (e.kind === 'shockwave') {                            // emission strength x colour, unlit, casts no shadow
      const base = new THREE.Color(e.color);
      const mat = new THREE.MeshBasicMaterial({ color: base.clone(), side: THREE.DoubleSide });
      const ring = new THREE.Mesh(new THREE.RingGeometry(e.inner, 1, 48, 1), mat);
      ring.rotation.x = -Math.PI / 2;                        // Blender's ring lies in XY (floor); three.js floor is XZ
      ring.position.fromArray(e.position);
      ring.castShadow = false; ring.receiveShadow = false;
      ring.visible = false;
      scene.add(ring);
      return { show(i) {
        const v = e.ring[i];
        ring.visible = !!v;
        if (v) { ring.scale.setScalar(v[0]); mat.color.copy(base).multiplyScalar(v[1]); }
      } };
    }
    fail('effect kind ' + e.kind + ' has no drawing code');
  });

  const camera = new THREE.PerspectiveCamera(45, W / H, 0.1, 5000);
  scene.add(camera);
  const magic = (data.magic || []).map((m) => makeMagic(scene, m, camera));
  const post = POST ? makePost(renderer, W, H, data, QUALITY) : null;

  function apply(i) {
    const f = data.frames[i];
    for (const [name, st] of Object.entries(f.actors)) {
      const a = actors[name];
      a.root.position.fromArray(st.position);
      a.root.quaternion.fromArray(st.quaternion);
      a.root.scale.setScalar(st.scale);
      a.root.visible = st.visible;
      for (const [jn, q] of Object.entries(st.joints)) (a.joints[jn] || fail(name + ': joint ' + jn + ' missing')).quaternion.fromArray(q);
      const tex = st.face === null || st.face === undefined ? null : faceTex[st.face];
      a.faceMat.userData.face.value = tex;
      a.faceMat.userData.hasFace.value = tex ? 1 : 0;
    }
    for (const list of groups) for (const o of list) o.visible = true;
    for (const gi of f.hide) for (const o of groups[gi]) o.visible = false;
    for (const p of props) {
      const s = p.track[i];
      p.holder.position.fromArray(s.position);
      p.holder.quaternion.fromArray(s.quaternion);
      p.holder.scale.setScalar(s.scale);
      p.holder.visible = s.visible;
    }
    for (const c of chalk) c.show(c.letters[i]);
    for (const e of effects) e.show(i);
    if (sun && f.shadow) {                                   // shadow box decided in Python: fixed per shot, texel-snapped
      const c = new THREE.Vector3().fromArray(f.shadow.center);
      sun.target.position.copy(c);
      sun.position.copy(c).addScaledVector(sun.userData.dir, -40);
      const s = sun.shadow.camera, h = f.shadow.half;
      s.left = -h; s.right = h; s.top = h; s.bottom = -h;
      s.updateProjectionMatrix();
      sun.shadow.radius = f.shadow.radius;
      sun.updateMatrixWorld(); sun.target.updateMatrixWorld();
      api.lastShadow = { half: h, radius: f.shadow.radius };
    }
    const cam = f.camera;
    camera.position.fromArray(cam.position);
    camera.quaternion.fromArray(cam.quaternion);
    camera.fov = cam.fov;
    camera.setViewOffset(W, H, cam.view_offset[0], cam.view_offset[1], W, H);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    for (const m of magic) m.show(i);                        // after the camera: billboards face its new position
    if (post) post.frame(f);
  }

  const probe = document.createElement('canvas');
  probe.width = 54; probe.height = 96;
  const pctx = probe.getContext('2d', { willReadFrequently: true });
  function blank() {                                         // one flat colour = a failed frame (site-check's rule)
    pctx.drawImage(canvas, 0, 0, probe.width, probe.height);
    const px = pctx.getImageData(0, 0, probe.width, probe.height).data;
    let s = 0, s2 = 0, n = 0;
    for (let k = 0; k < px.length; k += 4) { const v = 0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2]; s += v; s2 += v * v; n++; }
    return Math.sqrt(Math.max(0, s2 / n - (s / n) ** 2)) < 1.5;
  }

  api.renderFrame = (n) => {                                 // n is 1-based, like Blender and the PNG names
    if (api.error) throw new Error(api.error);
    if (!(n >= 1 && n <= data.frame_count)) throw new Error('frame ' + n + ' is outside 1-' + data.frame_count);
    const t0 = performance.now();
    apply(n - 1);
    renderer.info.reset();
    if (post) post.render(scene, camera); else renderer.render(scene, camera);
    gl.finish();
    const ms = performance.now() - t0;
    if (api.error) throw new Error(api.error);
    if (blank()) throw new Error('frame ' + n + ' came out blank (one flat colour)');
    const mem = renderer.info.memory;
    return { ms, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, shadow: api.lastShadow || null,
             gpu: { geometries: mem.geometries, textures: mem.textures, programs: (renderer.info.programs || []).length },
             heapMB: performance.memory ? performance.memory.usedJSHeapSize / 1e6 : null };
  };
  api.frameData = (n) => canvas.toDataURL('image/png');

  apply(0);
  renderer.compile(scene, camera);                           // shaders compiled before frame 1, so frame times are fair
  if (post) post.warm(scene, camera);
  renderer.info.autoReset = false;
  api.info.scene = { frames: data.frame_count, width: W, height: H, missing: data.missing,
                     geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures,
                     programs: (renderer.info.programs || []).length, quality: QUALITY.name,
                     render: { msaa: QUALITY.aa, shadow: QUALITY.shadow, bloom: QUALITY.bloom, grade: QUALITY.grade,
                               dof: QUALITY.dof, post: POST, bloom_levels: post ? post.bloomLevels : 0 },
                     magic: magic.length };
  api.ready = true;
}

function addLight(scene, L, cal) {
  const color = new THREE.Color(L.color[0], L.color[1], L.color[2]).multiplyScalar(cal);
  const pos = new THREE.Vector3().fromArray(L.position);
  const dir = new THREE.Vector3().fromArray(L.direction).normalize();
  if (L.type === 'sun') {                                    // Blender sun strength (W/m2) = three.js directional irradiance
    const d = new THREE.DirectionalLight(color, L.energy);
    d.position.copy(dir.clone().multiplyScalar(-40));
    d.target.position.set(0, 0, 0);
    d.castShadow = L.shadow;
    d.shadow.mapSize.set(QUALITY.shadow, QUALITY.shadow);
    const s = d.shadow.camera;
    s.left = -18; s.right = 18; s.top = 18; s.bottom = -18; s.near = 1; s.far = 90;
    d.shadow.bias = -0.0002; d.shadow.normalBias = 0.02;
    d.shadow.radius = 4;                                     // replaced per frame by the scene's radius
    d.shadow.blurSamples = 16;
    d.userData.dir = dir.clone();
    scene.add(d, d.target);
    return d;
  } else if (L.type === 'area') {                            // radiance of a Blender area light: P / (pi * area)
    const w = L.size || 1, h = L.size_y || L.size || 1;
    const r = new THREE.RectAreaLight(color, L.energy / (Math.PI * w * h), w, h);
    r.position.copy(pos);
    r.lookAt(pos.clone().add(dir));
    scene.add(r);
    return r;
  } else if (L.type === 'point' || L.type === 'spot') {      // radiant intensity of a Blender point light: P / (4 pi)
    const p = new THREE.PointLight(color, L.energy / (4 * Math.PI), 0, 2);
    p.position.copy(pos);
    scene.add(p);
    return p;
  } else {
    throw new Error('light type ' + L.type + ' is not supported');
  }
}

function shadows(root, receiveOnly) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.receiveShadow = true;
    o.castShadow = !receiveOnly || o.geometry.boundingSphere?.radius < 4;
  });
}

function faceMaterial(head, skinHex, name) {
  const old = head.material;
  if (!old || old.name !== 'face') throw new Error(name + ': the head has no "face" material');
  const m = old.clone();
  m.color = linear(skinHex || '#C98C66');
  m.map = null;
  m.userData.face = { value: null };
  m.userData.hasFace = { value: 0 };
  m.onBeforeCompile = (shader) => {                          // Blender: Mix(skin, face colour, face alpha); outside UV 0-1 = skin
    shader.uniforms.faceMap = m.userData.face;
    shader.uniforms.hasFace = m.userData.hasFace;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vFaceUv;')
      .replace('#include <uv_vertex>', '#include <uv_vertex>\nvFaceUv = uv;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D faceMap;\nuniform float hasFace;\nvarying vec2 vFaceUv;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        if (hasFace > 0.5 && all(greaterThanEqual(vFaceUv, vec2(0.0))) && all(lessThanEqual(vFaceUv, vec2(1.0)))) {
          vec4 f = texture2D(faceMap, vFaceUv);
          diffuseColor.rgb = mix(diffuseColor.rgb, f.rgb, f.a);
        }`);
  };
  m.customProgramCacheKey = () => 'oddtown-face';
  head.material = m;
  return m;
}

function makeChalk(scene, c) {
  // Blender: text facing +Y (three.js -Z), letters revealed left to right, emission 0.9 in the chalk colour
  const PX = 64, maxW = c.max_width, sizePx = c.size * PX;
  const tex = [];
  const measure = document.createElement('canvas').getContext('2d');
  measure.font = `${sizePx}px OddTownChalk`;
  const lines = c.text.split('\n');
  const fullW = Math.max(...lines.map((l) => measure.measureText(l).width));
  // sets._chalk shrinks the text when its ink (not its advance) is wider than max_width
  const inkW = Math.max(...lines.map((l) => { const m = measure.measureText(l);
                                               return (m.actualBoundingBoxLeft || 0) + (m.actualBoundingBoxRight || m.width); }));
  const scale = inkW / PX > maxW ? maxW * PX / inkW : 1;
  const wPx = Math.ceil(Math.min(fullW, maxW * PX) + 8), hPx = Math.ceil(sizePx * 1.4 * lines.length * scale + 8);
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(wPx / PX, hPx / PX),
                               new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false }));
  plane.position.fromArray(c.position);
  plane.rotation.y = Math.PI;                                // face -Z (Blender +Y), readable from inside the room
  plane.position.z -= 0.01;
  scene.add(plane);
  const col = linear(c.color).multiplyScalar(0.9).getStyle();     // getStyle encodes to sRGB itself (encoding twice paled it)
  function textureFor(n) {
    if (tex[n]) return tex[n];
    const cv = document.createElement('canvas');
    cv.width = wPx; cv.height = hPx;
    const x = cv.getContext('2d');
    x.font = `${sizePx * scale}px OddTownChalk`;
    x.fillStyle = col;
    x.textBaseline = 'top';
    let left = n;
    lines.forEach((l, k) => { const s = l.slice(0, Math.max(0, left)); left -= l.length + 1;
                               x.fillText(s, 4, 4 + k * sizePx * 1.4 * scale); });
    const t = new THREE.CanvasTexture(cv);
    t.colorSpace = THREE.SRGBColorSpace;
    return (tex[n] = t);
  }
  return { letters: c.letters, show(n) {
    plane.visible = n > 0;
    if (n > 0) { plane.material.map = textureFor(n); plane.material.needsUpdate = true; }
  } };
}

// ------------------------------------------------------------------ magic effects (values from bounce/core/threejs_fx.py)

let radialTex = null;
function radialTexture() {                                   // fx._glow_mat: alpha = clamp(1 - 2|uv - 0.5|)^2.2
  if (radialTex) return radialTex;
  const n = 128, cv = document.createElement('canvas');
  cv.width = cv.height = n;
  const x = cv.getContext('2d'), img = x.createImageData(n, n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const u = (i + 0.5) / n - 0.5, v = (j + 0.5) / n - 0.5;
    const a = Math.pow(Math.min(1, Math.max(0, 1 - 2 * Math.hypot(u, v))), 2.2) * 255;
    const k = (j * n + i) * 4; img.data[k] = img.data[k + 1] = img.data[k + 2] = a; img.data[k + 3] = 255;
  }
  x.putImageData(img, 0, 0);
  radialTex = new THREE.CanvasTexture(cv);
  radialTex.colorSpace = THREE.NoColorSpace;
  return radialTex;
}

function starGeometry() {                                    // sets._star_mesh(inner=0.35): four long points in XY
  const v = [0, 0, 0];
  for (let k = 0; k < 8; k++) { const r = k % 2 === 0 ? 1 : 0.35, a = Math.PI / 4 * k; v.push(r * Math.cos(a), r * Math.sin(a), 0); }
  const idx = [];
  for (let k = 0; k < 8; k++) idx.push(0, 1 + k, 1 + (k + 1) % 8);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  g.setIndex(idx);
  return g;
}

function emissive(hex, strength) {                           // Blender emission: colour x strength, unlit
  return new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(strength), side: THREE.DoubleSide });
}

function makeMagic(scene, m, camera) {
  if (m.kind === 'glow') {
    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(m.color).multiplyScalar(m.strength), transparent: true,
                                              alphaMap: radialTexture(), depthWrite: false, side: THREE.DoubleSide });
    const disc = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
    disc.castShadow = disc.receiveShadow = false;
    disc.visible = false;
    if (m.mode === 'matrix') disc.matrixAutoUpdate = false;
    else disc.position.fromArray(m.position);
    scene.add(disc);
    return { show(i) {
      const f = m.frames[i];
      disc.visible = !!f;
      if (!f) return;
      mat.opacity = Math.min(1, f.fade);
      if (m.mode === 'matrix') { disc.matrix.fromArray(f.matrix); disc.matrixWorldNeedsUpdate = true; }
      else { disc.scale.setScalar(f.scale); disc.lookAt(camera.position); }      // Blender TRACK_TO the camera
    } };
  }
  if (m.kind === 'bars') {
    const base = new THREE.Color(m.color);
    const mat = new THREE.MeshBasicMaterial({ color: base.clone() });
    const bars = m.bars.map((b) => {
      const box = new THREE.Mesh(new THREE.BoxGeometry(b.size[0], b.size[1], b.size[2]), mat);
      box.position.fromArray(b.position);
      box.castShadow = box.receiveShadow = false;
      box.visible = false;
      scene.add(box);
      return box;
    });
    return { show(i) {
      const s = m.strength[i];
      for (const b of bars) b.visible = s !== null && s !== undefined;
      if (s !== null && s !== undefined) mat.color.copy(base).multiplyScalar(s);
    } };
  }
  if (m.kind === 'motes') {
    const mesh = new THREE.InstancedMesh(starGeometry(), emissive(m.color, m.strength), m.motes.length);
    mesh.castShadow = mesh.receiveShadow = false;
    mesh.frustumCulled = false;
    scene.add(mesh);
    const o = new THREE.Object3D();
    return { show(i) {
      m.motes.forEach((track, k) => {
        const v = track[i];
        if (v) { o.position.set(v[0], v[1], v[2]); o.scale.setScalar(v[3]); o.lookAt(camera.position); }
        else { o.position.set(0, -1000, 0); o.scale.setScalar(0); }
        o.updateMatrix();
        mesh.setMatrixAt(k, o.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
    } };
  }
  throw new Error('magic part ' + m.kind + ' has no drawing code');
}

// ------------------------------------------------------------------ post effects (Blender 3.6 order: bloom, grade, view)
// Scene-linear render -> depth of field (optional) -> bloom (optional) -> saturation, contrast, lift (the look grade, in
// linear light like Blender 3.6's compositor) -> exposure, clip, sRGB (Blender's "Standard" view). Each stage is a fixed
// part of the profile; nothing is switched while recording.

// EEVEE (Blender 3.6) bloom, effect_bloom_frag.glsl: a soft-knee bright pass that keeps only the light ABOVE the
// threshold (max channel), 4-tap box downsamples, 9-tap tent upsamples that add each level, and the result added to the
// image times the intensity. It runs on Blender-equivalent scene-linear values (the calibration scales the lights, not the
// picture: lighting model 3), so the threshold means what it means in Blender. Phase 3A's first try used UnrealBloomPass, whose bright pass keeps the whole
// colour of anything over the threshold, on uncalibrated values: the whole whiteboard wall bloomed (PC run 2026-12-20).
const BOX4 = `vec3 box4(sampler2D t, vec2 uv, vec2 texel) { vec4 d = texel.xyxy * vec4(-1.0, -1.0, 1.0, 1.0);
  return 0.25 * (texture2D(t, uv + d.xy).rgb + texture2D(t, uv + d.zy).rgb + texture2D(t, uv + d.xw).rgb + texture2D(t, uv + d.zw).rgb); }`;
const TENT9 = `vec3 tent9(sampler2D t, vec2 uv, vec2 texel, float scale) { vec4 d = texel.xyxy * vec4(1.0, 1.0, -1.0, 0.0) * scale;
  vec3 s = texture2D(t, uv - d.xy).rgb + 2.0 * texture2D(t, uv - d.wy).rgb + texture2D(t, uv - d.zy).rgb
         + 2.0 * texture2D(t, uv + d.zw).rgb + 4.0 * texture2D(t, uv).rgb + 2.0 * texture2D(t, uv + d.xw).rgb
         + texture2D(t, uv + d.zy).rgb + 2.0 * texture2D(t, uv + d.wy).rgb + texture2D(t, uv + d.xy).rgb;
  return s / 16.0; }`;
const BLOOM_PRE = `uniform sampler2D tSrc; uniform vec2 texel; uniform vec4 curve; varying vec2 vUv;
${BOX4}
void main() {
  vec3 m = max(box4(tSrc, vUv, texel), 0.0);                       // Blender-equivalent scene-linear light
  float br = max(m.r, max(m.g, m.b));
  float rq = clamp(br - curve.x, 0.0, curve.y); rq = curve.z * rq * rq;
  gl_FragColor = vec4(m * max(rq, br - curve.w) / max(1e-5, br), 1.0);
}`;
const BLOOM_DOWN = `uniform sampler2D tSrc; uniform vec2 texel; varying vec2 vUv;
${BOX4}
void main() { gl_FragColor = vec4(box4(tSrc, vUv, texel), 1.0); }`;
const BLOOM_UP = `uniform sampler2D tSrc; uniform sampler2D tBase; uniform vec2 texel; uniform float scale; varying vec2 vUv;
${TENT9}
void main() { gl_FragColor = vec4(texture2D(tBase, vUv).rgb + tent9(tSrc, vUv, texel, scale), 1.0); }`;

const GRADE_FRAG = `
uniform sampler2D tDiffuse; uniform float exposure, sat, contrast, gradeOn; uniform vec3 lift; varying vec2 vUv;
uniform sampler2D tBloom; uniform vec2 bloomTexel; uniform float bloomScale, bloomGain, bloomOn;
${TENT9}
vec3 rgb2hsv(vec3 c) { vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
  vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g)); vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
  float d = q.x - min(q.w, q.y); float e = 1.0e-10; return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x); }
vec3 hsv2rgb(vec3 c) { vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0); vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
  return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y); }
float srgb(float c) { return c <= 0.0031308 ? 12.92 * c : 1.055 * pow(c, 1.0 / 2.4) - 0.055; }
void main() {
  vec3 c = max(texture2D(tDiffuse, vUv).rgb, 0.0);
  if (bloomOn > 0.5) c += tent9(tBloom, vUv, bloomTexel, bloomScale) * bloomGain;   // EEVEE resolve
  if (gradeOn > 0.5) {
    if (abs(sat - 1.0) > 1e-3) { vec3 h = rgb2hsv(c); h.y = clamp(h.y * sat, 0.0, 1.0); c = hsv2rgb(h); }   // HueSat node
    if (abs(contrast) > 1e-5) {                                                  // BrightContrast node, contrast = 100 x c
      float delta = contrast / 2.0; float m, o;
      if (contrast > 0.0) { m = 1.0 / max(1.0 - delta * 2.0, 1e-6); o = m * (-delta); }
      else { delta = -delta; m = max(1.0 - delta * 2.0, 0.0); o = delta; }
      c = c * m + o;
    }
    c += lift;                                                                   // MixRGB add (lift x 0.5 on 3.6)
  }
  c = clamp(c * exposure, 0.0, 1.0);                                             // Standard view: exposure, clip
  gl_FragColor = vec4(srgb(c.r), srgb(c.g), srgb(c.b), 1.0);
}`;

const DOF_FRAG = `
#include <packing>
uniform sampler2D tColor; uniform sampler2D tDepth; uniform float focus, cocScale, near, far, on; uniform vec2 px;
uniform int taps; varying vec2 vUv;
float viewZ(vec2 uv) { return -perspectiveDepthToViewZ(texture2D(tDepth, uv).x, near, far); }
float coc(float z) { return min(24.0, cocScale * abs(1.0 - focus / max(z, 1e-3))); }          // diameter in pixels
void main() {
  vec4 base = texture2D(tColor, vUv);
  if (on < 0.5) { gl_FragColor = base; return; }
  float r0 = 0.5 * coc(viewZ(vUv));
  vec3 acc = base.rgb; float wsum = 1.0;
  for (int k = 1; k < 64; k++) {
    if (k >= taps) break;
    float t = float(k) / float(taps);
    float a = float(k) * 2.39996323;                                           // golden angle spiral
    vec2 off = vec2(cos(a), sin(a)) * sqrt(t) * 12.0;
    vec2 uv = vUv + off * px;
    float rs = 0.5 * coc(viewZ(uv));
    float d = length(off);
    float w = (d <= max(r0, rs) ? 1.0 : 0.0) * (rs >= d * 0.5 || r0 >= d ? 1.0 : 0.0);
    acc += texture2D(tColor, uv).rgb * w; wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, 1.0);
}`;

const VERT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

function makePost(renderer, W, H, data, Q) {
  const g = data.grade || {};
  // depthTexture only when depth of field needs it: three's setter reads .renderTarget of whatever it is given, so an
  // explicit undefined throws "Cannot read properties of undefined (reading 'renderTarget')" (PC run, 2026-12-20).
  const sceneOpts = { type: THREE.HalfFloatType, samples: Q.aa ? 4 : 0 };
  if (Q.dof) sceneOpts.depthTexture = new THREE.DepthTexture(W, H);
  const rtScene = new THREE.WebGLRenderTarget(W, H, sceneOpts);
  const half = { type: THREE.HalfFloatType, depthBuffer: false };
  const rtA = Q.dof ? new THREE.WebGLRenderTarget(W, H, half) : null;           // only depth of field needs a copy
  const color = rtA ? rtA.texture : rtScene.texture;
  const dofMat = Q.dof ? new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: DOF_FRAG, depthTest: false, depthWrite: false,
    uniforms: { tColor: { value: rtScene.texture }, tDepth: { value: rtScene.depthTexture }, focus: { value: 1 },
                cocScale: { value: 0 }, near: { value: 0.1 }, far: { value: 5000 }, on: { value: 0 },
                px: { value: new THREE.Vector2(1 / W, 1 / H) }, taps: { value: Q.dofTaps } } }) : null;
  const copy = dofMat ? new FullScreenQuad(dofMat) : null;
  const quad = new FullScreenQuad(null);
  // Bloom levels exactly as EEVEE counts them: a half-resolution first level, then (radius - 8) + log2(its SMALLER side)
  // (eevee_bloom.c minDim; checked in Blender 3.6: 540x960 blooms like 540x540, not like 960x960)
  // halvings, and the fraction left over widens the upsample tent (bloom_sample_scale).
  let levels = [], sampleScale = 1, pre = null, down = null, up = null;
  if (Q.bloom && g.bloom) {
    const bw = Math.max(1, Math.floor(W / 2)), bh = Math.max(1, Math.floor(H / 2));
    const maxIter = (g.bloom.radius - 8) + Math.log2(Math.min(bw, bh));
    const n = Math.min(16, Math.max(1, Math.floor(maxIter)));
    sampleScale = 0.5 + maxIter - Math.floor(maxIter);
    let w = bw, h = bh;
    for (let i = 0; i < n; i++) {
      levels.push({ down: new THREE.WebGLRenderTarget(w, h, half), up: new THREE.WebGLRenderTarget(w, h, half), w, h });
      w = Math.max(1, Math.floor(w / 2)); h = Math.max(1, Math.floor(h / 2));
    }
    const t = g.bloom.threshold, knee = t * 0.5 + 1e-5;                         // EEVEE bloom_knee default 0.5
    pre = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: BLOOM_PRE, depthTest: false, depthWrite: false,
      uniforms: { tSrc: { value: color }, texel: { value: new THREE.Vector2(1 / W, 1 / H) },
                  curve: { value: new THREE.Vector4(t - knee, knee * 2, 0.25 / knee, t) } } });
    down = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: BLOOM_DOWN, depthTest: false, depthWrite: false,
      uniforms: { tSrc: { value: null }, texel: { value: new THREE.Vector2() } } });
    up = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: BLOOM_UP, depthTest: false, depthWrite: false,
      uniforms: { tSrc: { value: null }, tBase: { value: null }, texel: { value: new THREE.Vector2() }, scale: { value: sampleScale } } });
  }
  const gradeMat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: GRADE_FRAG, depthTest: false, depthWrite: false,
    uniforms: { tDiffuse: { value: color }, exposure: { value: renderer.toneMappingExposure },
                sat: { value: g.sat ?? 1 }, contrast: { value: g.contrast ?? 0 }, gradeOn: { value: Q.grade ? 1 : 0 },
                lift: { value: new THREE.Vector3().fromArray(g.lift || [0, 0, 0]) },
                tBloom: { value: null }, bloomTexel: { value: new THREE.Vector2(1, 1) }, bloomScale: { value: sampleScale },
                bloomGain: { value: levels.length ? g.bloom.intensity : 0 }, bloomOn: { value: levels.length ? 1 : 0 } } });
  const out = new FullScreenQuad(gradeMat);
  const toneMapping = renderer.toneMapping;
  const pass = (mat, target) => { quad.material = mat; renderer.setRenderTarget(target); quad.render(renderer); };

  function bloom() {
    pass(pre, levels[0].down);
    for (let i = 1; i < levels.length; i++) {
      down.uniforms.tSrc.value = levels[i - 1].down.texture;
      down.uniforms.texel.value.set(1 / levels[i - 1].w, 1 / levels[i - 1].h);
      pass(down, levels[i].down);
    }
    let last = levels[levels.length - 1].down;
    let lastSize = levels[levels.length - 1];
    for (let i = levels.length - 2; i >= 0; i--) {
      up.uniforms.tSrc.value = last.texture; up.uniforms.tBase.value = levels[i].down.texture;
      up.uniforms.texel.value.set(1 / lastSize.w, 1 / lastSize.h);
      pass(up, levels[i].up);
      last = levels[i].up; lastSize = levels[i];
    }
    gradeMat.uniforms.tBloom.value = last.texture;
    gradeMat.uniforms.bloomTexel.value.set(1 / lastSize.w, 1 / lastSize.h);
  }

  return {
    bloomLevels: levels.length,
    frame(f) {
      if (!dofMat) return;
      const d = f.dof;
      dofMat.uniforms.on.value = d ? 1 : 0;
      if (d) { dofMat.uniforms.focus.value = d[0]; dofMat.uniforms.cocScale.value = d[1]; }
    },
    render(scene, camera) {
      renderer.toneMapping = THREE.NoToneMapping;            // tone and exposure happen once, in the last pass
      renderer.setRenderTarget(rtScene); renderer.clear(); renderer.render(scene, camera);
      if (copy) {
        dofMat.uniforms.near.value = camera.near; dofMat.uniforms.far.value = camera.far;
        renderer.setRenderTarget(rtA); copy.render(renderer);
      }
      if (levels.length) bloom();
      renderer.setRenderTarget(null); out.render(renderer);
      renderer.toneMapping = toneMapping;
    },
    warm(scene, camera) { this.render(scene, camera); },
  };
}

main().catch((e) => { api.error = api.error || String(e && e.message || e); console.error('oddtown: ' + api.error); });

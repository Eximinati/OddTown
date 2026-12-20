// OddTown three.js player: draws frame N of a scene file written by bounce/core/threejs_scene.py.
//
// No animation or story logic lives here. Every value (node quaternions, positions, visibility, face picture, camera,
// lens shift, hidden walls, prop paths, chalk letters, effect light power and ring size) was decided in Python and is only applied. There is no animation
// loop: a frame is drawn only when renderFrame(n) is called, so nothing can overwrite the frame being captured.
//
// URL: player.html?scene=<path from the repo root>&quality=preview|fast
// API (window.oddtown): ready (bool), error (string), info (GPU and scene counts), renderFrame(n) -> stats.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';

const api = (window.oddtown = { ready: false, error: null, info: {} });
const params = new URLSearchParams(location.search);
const ROOT = '../../';                                     // player.html lives in renderers/threejs/
const QUALITY = { preview: { aa: true, shadow: 2048 }, fast: { aa: false, shadow: 1024 } }[params.get('quality') || 'preview'];

function fail(message) {
  api.error = String(message);
  throw new Error(api.error);                              // reaches the capture script as a page error: the render stops
}
window.addEventListener('error', (e) => { api.error = api.error || String(e.message); });
window.addEventListener('unhandledrejection', (e) => { api.error = api.error || String(e.reason); });

const linear = (hex) => new THREE.Color(hex);              // THREE.Color parses sRGB hex into linear working space

async function main() {
  if (!QUALITY) fail('unknown quality ' + params.get('quality'));
  const sceneUrl = params.get('scene');
  if (!sceneUrl || sceneUrl.includes('..')) fail('missing or unsafe ?scene=');
  const data = await (await fetch(ROOT + sceneUrl)).json();
  if (data.schema !== 'oddtown.threejs_scene' || data.version !== 4) fail('unsupported scene file ' + data.schema + ' v' + data.version);
  const W = data.width, H = data.height;

  const canvas = document.createElement('canvas');
  document.body.appendChild(canvas);
  canvas.addEventListener('webglcontextlost', () => { api.error = 'WebGL context lost (driver reset)'; });
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: QUALITY.aa, preserveDrawingBuffer: true,
                                             powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  canvas.style.width = W + 'px';
  canvas.style.height = H + 'px';
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const world = data.set.world || {};
  // Blender 3.6 "Standard" view transform (AgX does not exist there): a clipped linear curve after the exposure.
  renderer.toneMapping = THREE.LinearToneMapping;
  // exposure_scale: a measured brightness match to Blender for this lighting preset (renderers/threejs/calibration), else 1
  renderer.toneMappingExposure = Math.pow(2, world.exposure || 0) * (data.set.exposure_scale ?? 1);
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
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(wc[0] * ws, wc[1] * ws, wc[2] * ws);
  scene.environment = pmrem.fromScene(envScene).texture;
  pmrem.dispose();
  let sun = null;
  for (const L of data.set.lights) { const made = addLight(scene, L); if (L.type === 'sun') sun = made; }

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
    const font = new FontFace('OddTownChalk', `url(${ROOT}assets/fonts/Montserrat-800.ttf)`);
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
      return { show(i) { l.intensity = e.energy[i] / (4 * Math.PI); } };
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
    renderer.render(scene, camera);
    gl.finish();
    const ms = performance.now() - t0;
    if (api.error) throw new Error(api.error);
    if (blank()) throw new Error('frame ' + n + ' came out blank (one flat colour)');
    return { ms, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, shadow: api.lastShadow || null,
             heapMB: performance.memory ? performance.memory.usedJSHeapSize / 1e6 : null };
  };
  api.frameData = (n) => canvas.toDataURL('image/png');

  apply(0);
  renderer.compile(scene, camera);                           // shaders compiled before frame 1, so frame times are fair
  renderer.info.autoReset = false;
  api.info.scene = { frames: data.frame_count, width: W, height: H, missing: data.missing,
                     geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures,
                     programs: (renderer.info.programs || []).length, quality: params.get('quality') || 'preview' };
  api.ready = true;
}

function addLight(scene, L) {
  const color = new THREE.Color(L.color[0], L.color[1], L.color[2]);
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
  const scale = fullW / PX > maxW ? maxW * PX / fullW : 1;
  const wPx = Math.ceil(Math.min(fullW, maxW * PX) + 8), hPx = Math.ceil(sizePx * 1.4 * lines.length * scale + 8);
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(wPx / PX, hPx / PX),
                               new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false }));
  plane.position.fromArray(c.position);
  plane.rotation.y = Math.PI;                                // face -Z (Blender +Y), readable from inside the room
  plane.position.z -= 0.01;
  scene.add(plane);
  const col = linear(c.color).multiplyScalar(0.9).convertLinearToSRGB().getStyle();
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

main().catch((e) => { api.error = api.error || String(e && e.message || e); console.error('oddtown: ' + api.error); });

import * as THREE from 'three';
import { GLTFLoader } from './vendor/examples/jsm/loaders/GLTFLoader.js';
import { createDoorPlate, createStorage } from './storage.js';
import { setupStorageTools } from './storage-tools.js';

const view = document.querySelector('#view');
const status = document.querySelector('#status');
const keyboardHelp = document.querySelector('#keyboard-help');
const hotspot = document.querySelector('#hotspot');
const bookAction = document.querySelector('#book-action');
const doorAction = document.querySelector('#door-action');
const storageTools = document.querySelector('#storage-tools');
const marketDialog = document.querySelector('#markets');
const marketButton = document.querySelector('#open-markets');
const leaveButton = document.querySelector('#leave-storage');
const archiveEntry = document.querySelector('.archive-entry');
const route = [...document.querySelectorAll('[data-step]')];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const assetUrl = path => new URL('./assets/' + path, import.meta.url).href;
const scenePoint = (x, depth, height) => new THREE.Vector3(x, height, -depth);

// Keep these clearances aligned with the staircase, balcony and furniture in build-room.py.
const stair = { minX: -3.06, maxX: -1.84, start: -1.90, end: -1.90 + 13 * .272, landing: 1.85 };
const furniture = [
  { minX: 1.79, maxX: 3.67, minDepth: -2.45, maxDepth: -.62 },
  { minX: 2.15, maxX: 3.13, minDepth: -3.30, maxDepth: -2.30 },
];

const stops = [
  {
    eye: scenePoint(.40, -5.92, 1.66),
    look: scenePoint(.66, 2.50, 2.56),
    next: scenePoint(-2.38, -1.83, 1.27),
    label: '走近楼梯',
  },
  {
    eye: scenePoint(-2.40, -2.58, 1.67),
    look: scenePoint(-2.42, 2.55, 3.05),
    next: scenePoint(-2.42, 1.56, 3.29),
    label: '走上楼梯',
  },
  {
    eye: scenePoint(-2.40, 2.29, 3.99),
    look: scenePoint(.48, 3.42, 3.67),
    next: scenePoint(.64, 3.48, 3.68),
    label: '走到书墙',
  },
  {
    eye: scenePoint(.68, 2.24, 3.97),
    look: scenePoint(.66, 3.52, 3.72),
    label: '抽出那本书',
  },
];

const scene = new THREE.Scene();
scene.background = new THREE.Color('#151d23');
const camera = new THREE.PerspectiveCamera(56, 1, .04, 85);
const aim = stops[0].look.clone();
camera.position.copy(stops[0].eye);
camera.lookAt(aim);
const ray = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const heading = new THREE.Vector3();
const uniforms = { rainTime: { value: 0 } };
const controlKeys = new Set(['arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'i', 'j', 'k', 'l']);
const heldKeys = new Set();
let renderer;
let interactiveBook;
let bookHome;
let bookPulled = false;
let stopIndex = 0;
let surface = 'lower';
let roaming = false;
let lastFrame;
let walk;
let pulling;
let drag;
let updateRoomLighting;
let storage;
let resetStorageTools;
let inStorage = false;
let storageDoor;
let entryPlate;
const doorCenter = new THREE.Vector3();
const doorProjection = new THREE.Vector3();

function setSize() {
  const { clientWidth: width, clientHeight: height } = view;
  camera.aspect = width / height;
  camera.fov = width < 650 ? 83 : 56;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}

function addRain() {
  const positions = [];
  const phases = [];
  let seed = 9267;
  function sample() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  // The east wall and the modeled sash occlude a continuous sheet of rain outside.
  for (let i = 0; i < 370; i += 1) {
    const depth = sample() * 12 - 6.7;
    const x = 4.24 + sample() * .9;
    const edge = sample() * .10 + .065;
    const phase = sample();
    positions.push(x, -.35, -depth, x, -.35 - edge, -depth - .009);
    phases.push(phase, phase);
  }
  const rainGeometry = new THREE.BufferGeometry();
  rainGeometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  rainGeometry.setAttribute('phase', new THREE.Float32BufferAttribute(phases, 1));
  const rainMaterial = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    vertexShader: `
      attribute float phase;
      uniform float rainTime;
      varying float visibility;
      void main() {
        float progress = fract(phase + rainTime * (.23 + phase * .17));
        vec3 point = position;
        point.y += (1.0 - progress) * 6.1;
        visibility = smoothstep(0.0, .15, progress) * (1.0 - smoothstep(.82, 1.0, progress));
        gl_Position = projectionMatrix * modelViewMatrix * vec4(point, 1.0);
      }
    `,
    fragmentShader: `
      varying float visibility;
      void main() {
        gl_FragColor = vec4(.56, .72, .87, visibility * .26);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  const rain = new THREE.LineSegments(rainGeometry, rainMaterial);
  rain.frustumCulled = false;
  scene.add(rain);
}

// Distant scenery retains its painted values even when the room lights are on.
const outdoorDay = new Map([
  // The sky mesh carries its night gradient as vertex colors. Lift it into daylight.
  ['Rain sky', new THREE.Color(4.3, 3.6, 2.65)],
  ['Distant ridge', new THREE.Color('#8198a7')],
  ['Town facade', new THREE.Color('#79858b')],
  ['Slate roof', new THREE.Color('#556977')],
  ['Roof trim', new THREE.Color('#485a65')],
  ['Town lamplight', new THREE.Color('#8d999c')],
  ['Town pane', new THREE.Color('#647884')],
]);

function applyMaterials(model) {
  const materials = new Map();
  model.traverse(object => {
    if (!object.isMesh) return;
    const material = object.material;
    if (outdoorDay.has(material.name)) {
      object.material = materials.get(material.name) ?? new THREE.MeshBasicMaterial({
        color: material.color, vertexColors: object.geometry.hasAttribute('color'),
        side: THREE.DoubleSide, toneMapped: false,
      });
    } else {
      object.castShadow = true;
      object.receiveShadow = true;
    }
    materials.set(material.name, object.material);
  });
  return materials;
}

function addRoomLights(materials) {
  const fill = new THREE.HemisphereLight('#f7d9bd', '#96715b', 1.60);
  const sun = new THREE.DirectionalLight('#fff0d8');
  sun.target.position.set(0, 2.20, .65);
  sun.castShadow = true;
  sun.shadow.autoUpdate = false;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 6, bottom: -6, near: .5, far: 30 });
  sun.shadow.bias = -.00028;
  sun.shadow.normalBias = .010;

  const lamplight = new THREE.SpotLight('#ffbf87', 40, 14, .92, .53);
  lamplight.position.copy(scenePoint(2.95, -2.18, 4.78));
  lamplight.target.position.copy(scenePoint(-2.33, .62, 1.36));
  lamplight.castShadow = true;
  lamplight.shadow.autoUpdate = false;
  lamplight.shadow.needsUpdate = true;
  lamplight.shadow.mapSize.set(1024, 1024);
  lamplight.shadow.camera.near = .45;
  lamplight.shadow.bias = -.0002;
  lamplight.shadow.normalBias = .013;
  scene.add(fill, sun, sun.target, lamplight, lamplight.target);
  const fixtures = [
    [-3.93, 3.02, 4, 2.2], [-.01, 3.02, 4, 2.2], [3.94, 3.02, 4, 2.2],
    [-1.28, 3.07, 1.73, 2.2], [1.29, 3.07, 1.73, 2.2], [3.86, 3.07, 1.73, 2.2],
    [3.10, -1.25, 1.13, 2.85],
  ].map(([x, depth, height, power]) => {
    const light = new THREE.PointLight('#ffbc7e', power, 2.55);
    light.position.copy(scenePoint(x, depth, height));
    scene.add(light);
    return { light, power };
  });

  const outdoors = [];
  for (const [name, { color }] of materials) {
    if (outdoorDay.has(name)) outdoors.push({ color, night: color.clone(), day: outdoorDay.get(name) });
  }
  const shade = materials.get('Lampshade');
  const filament = materials.get('Filament');
  const nightSky = new THREE.Color('#183d67');
  const daySky = new THREE.Color('#8fadc4');
  const nightFill = fill.color.clone();
  const dayFill = new THREE.Color('#f0e5d7');
  const lowSun = new THREE.Color('#ffb16d');
  const highSun = sun.color.clone();
  const shadeGlow = shade.emissiveIntensity;
  const filamentGlow = filament.emissiveIntensity;
  let nextUpdate = 0;
  let lastSecond;
  let bookShadowPosition;

  return (now, bookPosition) => {
    if (bookPosition !== bookShadowPosition) {
      bookShadowPosition = bookPosition;
      sun.shadow.needsUpdate = true;
      lamplight.shadow.needsUpdate = true;
    }
    if (now < nextUpdate) return;
    nextUpdate = now + 1000;
    const time = new Date();
    const second = time.getHours() * 3600 + time.getMinutes() * 60 + time.getSeconds();
    if (second === lastSecond) return;
    lastSecond = second;
    const hour = second / 3600;
    const daylight = THREE.MathUtils.smoothstep(hour, 5.8, 8) *
      (1 - THREE.MathUtils.smoothstep(hour, 16.3, 18.5));
    const sunPath = THREE.MathUtils.clamp((hour - 5.8) / 12.7, 0, 1);
    const arc = Math.sin(sunPath * Math.PI);
    const indoor = 1 - daylight;

    sun.visible = daylight > 0;
    sun.intensity = daylight * 2.75;
    sun.color.copy(lowSun).lerp(highSun, arc);
    if (sun.visible) {
      // Keep the light on the window side along the illustrated daylight path.
      sun.position.set(10, 1.7 + 6.3 * arc, THREE.MathUtils.lerp(6.3, -6.3, sunPath))
        .add(sun.target.position);
      sun.shadow.needsUpdate = true;
    }
    fill.color.copy(nightFill).lerp(dayFill, daylight);
    fill.intensity = 1.60 + daylight * .84;
    scene.background.copy(nightSky).lerp(daySky, daylight);
    for (const { color, night, day } of outdoors) color.copy(night).lerp(day, daylight);
    shade.emissiveIntensity = shadeGlow * indoor;
    filament.emissiveIntensity = filamentGlow * indoor;
    lamplight.visible = indoor > 0;
    lamplight.intensity = 40 * indoor;
    for (const { light, power } of fixtures) light.intensity = power * indoor;
  };
}

function setActive(index, destination) {
  route.forEach((button, i) => {
    button.toggleAttribute('data-target', i === destination);
    if (i === index) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
  });
  bookAction.hidden = index !== 3 || destination !== undefined;
}

function frameModel({eye, look}) {
  heldKeys.clear();
  camera.position.copy(eye);
  aim.copy(look);
  camera.lookAt(aim);
}

function switchRoom(enter) {
  if (!storageDoor || enter === inStorage) return;
  heldKeys.clear();
  walk = drag = undefined;
  if (bookPulled) setBookPulled(false);
  if (pulling) updateBook(pulling.start + 450);
  inStorage = enter;
  camera.far = enter ? 320 : 85;
  camera.updateProjectionMatrix();
  doorAction.setAttribute('aria-label', enter ? '返回书房' : '进入杂物间');
  storageTools.hidden = !enter;
  route[0].parentElement.hidden = archiveEntry.hidden = keyboardHelp.hidden = enter;
  hotspot.hidden = doorAction.hidden = bookAction.hidden = true;
  if (enter) {
    if (!storage) {
      storage = createStorage();
      resetStorageTools = setupStorageTools(storage, camera, frameModel);
    }
    resetStorageTools();
    frameModel({ eye: storage.entry, look: storage.look });
    leaveButton.focus({ preventScroll: true });
  } else {
    surface = 'lower';
    roaming = true;
    camera.position.set(doorCenter.x, stops[0].eye.y, doorCenter.z + 1.8);
    aim.copy(doorCenter);
    camera.lookAt(aim);
    camera.updateMatrixWorld();
    updateNearbyStop(true);
    positionDoorAction();
    doorAction.focus({ preventScroll: true });
  }
}

function positionDoorAction() {
  if (walk || drag?.moved || (!inStorage && surface !== 'lower')) {
    doorAction.hidden = true;
    return;
  }
  const plate = inStorage ? storage.exitPlate : entryPlate;
  plate.getWorldPosition(doorProjection).project(camera);
  const x = (doorProjection.x + 1) * view.clientWidth * .5;
  const y = (1 - doorProjection.y) * view.clientHeight * .5;
  doorAction.hidden = doorProjection.z < -1 || doorProjection.z > 1 ||
    x < 45 || x > view.clientWidth - 45 || y < 65 || y > view.clientHeight - 68;
  if (doorAction.hidden) return;
  doorAction.style.left = x + 'px';
  doorAction.style.top = y + 'px';
}

doorAction.addEventListener('click', () => switchRoom(!inStorage));
leaveButton.addEventListener('click', () => switchRoom(false));
function openMarkets() {
  heldKeys.clear();
  marketButton.focus({ preventScroll: true });
  marketDialog.showModal();
}
marketButton.addEventListener('click', openMarkets);
marketDialog.addEventListener('click', event => {
  if (event.target === marketDialog) marketDialog.close();
});

function moveTo(index) {
  if (!interactiveBook || (index === stopIndex && !walk && !roaming)) return;
  heldKeys.clear();
  if (bookPulled) setBookPulled(false);
  // Picking a route stop from a free position recenters the view at that stop.
  if (reduceMotion.matches || roaming) {
    walk = undefined;
    roaming = false;
    stopIndex = index;
    surface = index < 2 ? 'lower' : 'gallery';
    camera.position.copy(stops[index].eye);
    aim.copy(stops[index].look);
    camera.lookAt(aim);
    setActive(index);
    return;
  }
  if (walk) {
    walk.destination = index;
  } else {
    walk = { destination: index };
    beginLeg(performance.now());
  }
  setActive(stopIndex, index);
}

function beginLeg(now) {
  const target = stopIndex + Math.sign(walk.destination - stopIndex);
  walk.target = target;
  walk.start = now;
  walk.from = camera.position.clone();
  walk.fromAim = aim.clone();
  walk.duration = THREE.MathUtils.clamp(walk.from.distanceTo(stops[target].eye) * 405, 630, 1960);
}

function advanceWalk(now) {
  const index = walk.target;
  const stop = stops[index];
  const phase = Math.min(1, (now - walk.start) / walk.duration);
  const progress = phase * phase * (3 - 2 * phase);
  camera.position.lerpVectors(walk.from, stop.eye, progress);
  if ((stopIndex === 1 && index === 2) || (stopIndex === 2 && index === 1)) {
    const depth = -camera.position.z;
    surface = depth < stair.start ? 'lower' : depth >= stair.landing ? 'gallery' : 'stairs';
    camera.position.y = stairEyeHeight(depth);
  }
  const bob = Math.sin(progress * 24) * .02 * Math.sin(phase * Math.PI);
  camera.position.y += bob;
  aim.lerpVectors(walk.fromAim, stop.look, progress);
  camera.lookAt(aim);
  if (phase < 1) return;
  stopIndex = index;
  camera.position.copy(stop.eye);
  if (stopIndex !== walk.destination) {
    beginLeg(now);
  } else {
    walk = undefined;
    setActive(stopIndex);
  }
}

function stairEyeHeight(depth) {
  const ascent = THREE.MathUtils.clamp((depth - stair.start) / (stair.end - stair.start), 0, 1);
  return THREE.MathUtils.lerp(stops[1].eye.y, stops[2].eye.y, ascent);
}

function walkableSurface(x, depth) {
  const withinStair = x >= stair.minX && x <= stair.maxX;
  if (surface === 'lower') {
    if (x < -3.70 || x > 3.73 || depth < -5.96 || depth > 3.21) return;
    if (depth >= stair.start && depth <= stair.end && x < -1.43) {
      if (withinStair && -camera.position.z < stair.start) return 'stairs';
      return;
    }
    if (furniture.some(bounds => x >= bounds.minX && x <= bounds.maxX &&
        depth >= bounds.minDepth && depth <= bounds.maxDepth)) return;
    return 'lower';
  }
  if (surface === 'stairs' && depth < stair.start) return 'lower';
  if (depth >= stair.landing) {
    if (x >= -3.70 && x <= 3.70 && depth <= 3.21) return 'gallery';
    return;
  }
  if (withinStair && (surface === 'stairs' || depth >= stair.end)) return 'stairs';
}

function moveOnSurface(dx, depthChange) {
  const position = camera.position;
  const next = walkableSurface(position.x + dx, -position.z + depthChange);
  if (!next) return false;
  surface = next;
  position.x += dx;
  position.z -= depthChange;
  position.y = next === 'stairs' ? stairEyeHeight(-position.z) : stops[next === 'lower' ? 0 : 2].eye.y;
  return true;
}

function lookInDirection(yaw, pitch) {
  aim.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch))
    .multiplyScalar(4).add(camera.position);
  camera.lookAt(aim);
}

function updateNearbyStop(force = false) {
  const nearby = stops.findIndex(stop => camera.position.distanceToSquared(stop.eye) < 1.1 ** 2);
  if (!force && nearby === stopIndex) return;
  stopIndex = nearby;
  if (nearby !== 3 && bookPulled) setBookPulled(false);
  setActive(nearby);
}

function advanceKeyboard(seconds) {
  const forward = Number(heldKeys.has('arrowup')) - Number(heldKeys.has('arrowdown'));
  const right = Number(heldKeys.has('arrowright')) - Number(heldKeys.has('arrowleft'));
  const turn = Number(heldKeys.has('j')) - Number(heldKeys.has('l'));
  const tilt = Number(heldKeys.has('i')) - Number(heldKeys.has('k'));
  if ((!forward && !right && !turn && !tilt) || seconds <= 0) return;

  if (walk) {
    walk = undefined;
    roaming = true;
    updateNearbyStop(true);
  }
  camera.getWorldDirection(heading);
  const yaw = Math.atan2(-heading.x, -heading.z) + turn * seconds * 1.6;
  const pitch = THREE.MathUtils.clamp(Math.asin(heading.y) + tilt * seconds * 1.3, -.92, .84);
  if (forward || right) {
    const distance = seconds * (inStorage ? 3.8 : 1.85) / Math.hypot(forward, right);
    const dx = (right * Math.cos(yaw) - forward * Math.sin(yaw)) * distance;
    const depthChange = (forward * Math.cos(yaw) + right * Math.sin(yaw)) * distance;
    const position = camera.position;
    if (inStorage) {
      storage.move(position, dx, -depthChange);
      if (depthChange < 0 && Math.abs(position.x - storage.exit.x) < .45 && position.z > storage.exit.z - .55) {
        switchRoom(false);
        return;
      }
    } else {
      const movedSideways = Math.abs(dx) > .000001 && moveOnSurface(dx, 0);
      const movedAlongDepth = Math.abs(depthChange) > .000001 && moveOnSurface(0, depthChange);
      if (surface === 'lower' && depthChange > 0 && Math.abs(position.x - doorCenter.x) < .45 &&
          position.z < doorCenter.z + .68) {
        switchRoom(true);
        return;
      }
      if (movedSideways || movedAlongDepth) {
        roaming = true;
        updateNearbyStop();
      }
    }
  }
  lookInDirection(yaw, pitch);
}

function setBookPulled(pulled) {
  bookPulled = pulled;
  bookAction.setAttribute('aria-pressed', String(pulled));
  const to = bookHome + (pulled ? .30 : 0);
  if (reduceMotion.matches) {
    interactiveBook.position.z = to;
    pulling = undefined;
  } else {
    pulling = { start: performance.now(), from: interactiveBook.position.z, to };
  }
}

function toggleBook() {
  if (!walk && stopIndex === 3) setBookPulled(!bookPulled);
}

function updateBook(now) {
  const phase = Math.min(1, (now - pulling.start) / 450);
  interactiveBook.position.z = THREE.MathUtils.lerp(pulling.from, pulling.to, 1 - (1 - phase) ** 3);
  if (phase === 1) pulling = undefined;
}

function positionHotspot() {
  if (walk || stopIndex < 0 || !interactiveBook || drag?.moved || pulling) {
    hotspot.hidden = true;
    return;
  }
  const stop = stops[stopIndex];
  const bookmark = stopIndex === 3
    ? interactiveBook.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(.15, .32, .035))
    : stop.next;
  const projected = bookmark.clone().project(camera);
  const x = (projected.x + 1) * view.clientWidth * .5;
  const y = (1 - projected.y) * view.clientHeight * .5;
  hotspot.hidden = projected.z < -1 || projected.z > 1 || x < 73 || x > view.clientWidth - 73 ||
    y < Math.min(128, view.clientHeight * .24) || y > view.clientHeight - 112;
  hotspot.style.left = x + 'px';
  hotspot.style.top = y + 'px';
  const label = stopIndex === 3 && bookPulled ? '放回这本书' : stop.label;
  if (hotspot.getAttribute('aria-label') !== label) hotspot.setAttribute('aria-label', label);
}

function render(now) {
  const seconds = Math.min((now - (lastFrame ?? now)) / 1000, .05);
  lastFrame = now;
  if (heldKeys.size) advanceKeyboard(seconds);
  if (inStorage) {
    renderer.render(storage.scene, camera);
    positionDoorAction();
    return;
  }
  if (walk) advanceWalk(now);
  if (pulling) updateBook(now);
  updateRoomLighting(now, interactiveBook.position.z);
  uniforms.rainTime.value = reduceMotion.matches ? 1 : now * .001;
  renderer.render(scene, camera);
  positionHotspot();
  positionDoorAction();
}

hotspot.addEventListener('click', () => {
  if (stopIndex === 3) toggleBook();
  else if (stopIndex >= 0) moveTo(stopIndex + 1);
});
route.forEach((button, index) => button.addEventListener('click', () => moveTo(index)));
bookAction.addEventListener('click', toggleBook);
addEventListener('keydown', event => {
  if (marketDialog.open) return;
  if (event.key === 'Escape' && inStorage && !event.repeat) { switchRoom(false); return; }
  if (event.key === 'Escape' && bookPulled) setBookPulled(false);
  const key = event.key.toLowerCase();
  if (!interactiveBook || !controlKeys.has(key) || event.altKey || event.ctrlKey || event.metaKey ||
      event.defaultPrevented || event.target.closest?.('input, textarea, select') || event.target.isContentEditable) return;
  event.preventDefault();
  if (event.repeat || heldKeys.has(key)) return;
  keyboardHelp.parentElement.setAttribute('data-keyboard', '');
  heldKeys.add(key);
  advanceKeyboard(1 / 60);
});
addEventListener('keyup', event => { heldKeys.delete(event.key.toLowerCase()); });
addEventListener('blur', () => { heldKeys.clear(); });
document.addEventListener('visibilitychange', () => { if (document.hidden) heldKeys.clear(); });
for (const button of storageTools.querySelectorAll('[data-walk]')) {
  button.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    button.setPointerCapture(event.pointerId);
    heldKeys.add(button.dataset.walk);
    advanceKeyboard(1 / 60);
  });
  button.addEventListener('lostpointercapture', () => heldKeys.delete(button.dataset.walk));
}
view.addEventListener('pointerdown', event => {
  if (walk || !interactiveBook || !event.isPrimary || event.button !== 0) return;
  drag = { x: event.clientX, y: event.clientY, moved: false };
  camera.getWorldDirection(heading);
  drag.yaw = Math.atan2(-heading.x, -heading.z);
  drag.pitch = Math.asin(heading.y);
  view.setPointerCapture(event.pointerId);
});
view.addEventListener('pointermove', event => {
  if (!drag) return;
  const dx = event.clientX - drag.x;
  const dy = event.clientY - drag.y;
  if (!drag.moved && Math.hypot(dx, dy) < 4) return;
  drag.moved = true;
  const yaw = drag.yaw + dx * .004;
  const pitch = THREE.MathUtils.clamp(drag.pitch + dy * .004, -.92, .84);
  lookInDirection(yaw, pitch);
});
view.addEventListener('pointerup', event => {
  if (drag && !drag.moved) {
    const rect = view.getBoundingClientRect();
    pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, 1 - (event.clientY - rect.top) / rect.height * 2);
    ray.setFromCamera(pointer, camera);
    if (inStorage) {
      if (ray.intersectObject(storage.marketPrint).length &&
          ray.intersectObjects(storage.scene.children, true)[0]?.object === storage.marketPrint) openMarkets();
    } else if (!doorAction.hidden && ray.intersectObject(storageDoor).length) switchRoom(true);
    else if (stopIndex === 3 && ray.intersectObject(interactiveBook, true).length) toggleBook();
  }
  drag = undefined;
});
view.addEventListener('lostpointercapture', () => { drag = undefined; });

async function start() {
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.55));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  view.append(renderer.domElement);
  setSize();
  addEventListener('resize', setSize);

  const gltf = await new GLTFLoader().loadAsync(assetUrl('room.glb'));
  const materials = applyMaterials(gltf.scene);
  scene.add(gltf.scene);
  storageDoor = gltf.scene.getObjectByName('StorageDoor');
  if (!storageDoor) throw new Error('The storage door is missing from the model');
  storageDoor.getWorldPosition(doorCenter);
  entryPlate = createDoorPlate('杂物间');
  entryPlate.position.set(0, .12, .048);
  storageDoor.add(entryPlate);
  interactiveBook = scene.getObjectByName('PullBook');
  if (!interactiveBook) throw new Error('The movable book is missing from the model');
  bookHome = interactiveBook.position.z;
  updateRoomLighting = addRoomLights(materials);
  addRain();
  renderer.setAnimationLoop(render);
  status.hidden = true;
  keyboardHelp.hidden = false;
}

start().catch(error => {
  console.error(error);
  status.setAttribute('aria-label', '书房未能打开，请使用支持 WebGL 的浏览器重新加载');
  status.setAttribute('data-error', '');
  route.forEach(button => { button.disabled = true; });
});

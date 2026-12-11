import * as THREE from 'three';
import { GLTFLoader } from './vendor/examples/jsm/loaders/GLTFLoader.js';

const view = document.querySelector('#view');
const status = document.querySelector('#status');
const hotspot = document.querySelector('#hotspot');
const bookAction = document.querySelector('#book-action');
const route = [...document.querySelectorAll('[data-step]')];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const assetUrl = path => new URL('./assets/' + path, import.meta.url).href;
const scenePoint = (x, depth, height) => new THREE.Vector3(x, height, -depth);

const stops = [
  {
    eye: scenePoint(-.00, -5.50, 1.66),
    look: scenePoint(-.24, 2.50, 2.63),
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
const camera = new THREE.PerspectiveCamera(55, 1, .04, 28);
const aim = stops[0].look.clone();
camera.position.copy(stops[0].eye);
camera.lookAt(aim);
const ray = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const uniforms = { rainTime: { value: 0 } };
let renderer;
let interactiveBook;
let bookHome;
let bookPulled = false;
let stopIndex = 0;
let walk;
let pulling;
let drag;

function setSize() {
  const { clientWidth: width, clientHeight: height } = view;
  camera.aspect = width / height;
  camera.fov = width < 650 ? 83 : 55;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}

function createRug() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 608;
  const context = canvas.getContext('2d');
  const width = canvas.width;
  const height = canvas.height;
  context.fillStyle = '#58372e';
  context.fillRect(0, 0, width, height);
  for (let i = 0; i < 60000; i += 1) {
    const x = Math.sin(i * 531.3) * (width * .5) + width * .5;
    const y = Math.cos(i * 119.7) * (height * .5) + height * .5;
    context.fillStyle = i % 2 === 0 ? '#c38c5e25' : '#28191a22';
    context.fillRect(x, y, 2, 1);
  }
  context.strokeStyle = '#ae8b60';
  for (const offset of [9, 17, 33, 42, 52]) {
    context.lineWidth = offset === 33 ? 4 : 2;
    context.strokeRect(offset, offset, width - 2 * offset, height - 2 * offset);
  }
  function diamond(x, y, radius, color) {
    context.strokeStyle = color;
    context.beginPath();
    context.moveTo(x, y - radius);
    context.lineTo(x + radius * .72, y);
    context.lineTo(x, y + radius);
    context.lineTo(x - radius * .72, y);
    context.closePath();
    context.stroke();
  }
  context.lineWidth = 2;
  for (let i = 26; i < width - 17; i += 18) {
    diamond(i, 25, 7, '#b08c63');
    diamond(i, height - 25, 7, '#b08c63');
  }
  for (let i = 44; i < height - 36; i += 18) {
    diamond(25, i, 7, '#b08c63');
    diamond(width - 25, i, 7, '#b08c63');
  }
  for (let y = 91; y < height - 57; y += 58) {
    for (let x = 84; x < width - 60; x += 58) {
      diamond(x, y, 22, '#ad88614d');
      diamond(x, y, 9, '#d4ad766e');
    }
  }
  for (const radius of [115, 99, 78, 58, 34, 13]) {
    diamond(width / 2, height / 2, radius, '#c5a170');
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.flipY = false;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.offset.set(.3814, -.2678);
  texture.repeat.set(1 / 3.71, 1 / 4.35);
  texture.anisotropy = 8;
  return texture;
}

function addRain() {
  const positions = [];
  const phases = [];
  let seed = 9267;
  function sample() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  for (const center of [-2.585, .895]) {
    for (let index = 0; index < 84; index += 1) {
      const depth = center + (sample() - .5) * 1.76;
      const edge = sample() * .11 + .05;
      const phase = sample();
      positions.push(4.19, .91, -depth, 4.19, .91 - edge, -depth - .014);
      phases.push(phase, phase);
    }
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
        float progress = fract(phase + rainTime * (.34 + phase * .21));
        vec3 point = position;
        point.y += (1.0 - progress) * 2.65;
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

function applyMaterials(model, lightMap, textures) {
  const rug = createRug();
  const materialTextures = new Map([
    ['Walnut', textures.walnut], ['Wood recess', textures.walnut], ['Wood molding', textures.walnut],
    ['Floorboards', textures.floor], ['Plaster', textures.plaster],
  ]);
  model.traverse(object => {
    if (!object.isMesh) return;
    const material = object.material;
    const texturePair = materialTextures.get(material.name);
    if (texturePair) {
      [material.map, material.normalMap] = texturePair;
      const strength = material.name === 'Plaster' ? .41 : .32;
      material.normalScale.set(strength, strength);
      material.color.lerp(new THREE.Color('#ffffff'), .59);
    }
    if (material.name === 'Rug') material.map = rug;
    if (object.geometry.hasAttribute('uv1')) {
      object.material = material.clone();
      object.material.lightMap = lightMap;
      object.material.lightMapIntensity = 1.28;
    }
    object.material.needsUpdate = true;
  });
}

function setActive(index, destination) {
  route.forEach((button, i) => {
    button.toggleAttribute('data-target', i === destination);
    if (i === index) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
  });
  bookAction.hidden = index !== 3 || destination !== undefined;
}

function moveTo(index) {
  if (!interactiveBook || index === stopIndex && !walk) return;
  if (bookPulled) setBookPulled(false);
  if (reduceMotion.matches) {
    walk = undefined;
    stopIndex = index;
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
  if ((stopIndex === 1 && index === 2 || stopIndex === 2 && index === 1) && Math.abs(camera.position.x + 2.40) < .10) {
    const distance = -camera.position.z + 1.90;
    const ascent = THREE.MathUtils.clamp(distance / (13 * .272), 0, 1);
    camera.position.y = THREE.MathUtils.lerp(stops[1].eye.y, stops[2].eye.y, ascent);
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
  if (walk || !interactiveBook || drag?.moved || pulling) {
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
  if (walk) advanceWalk(now);
  if (pulling) updateBook(now);
  uniforms.rainTime.value = reduceMotion.matches ? 1 : now * .001;
  renderer.render(scene, camera);
  positionHotspot();
}

hotspot.addEventListener('click', () => stopIndex < 3 ? moveTo(stopIndex + 1) : toggleBook());
route.forEach((button, index) => button.addEventListener('click', () => moveTo(index)));
bookAction.addEventListener('click', toggleBook);
addEventListener('keydown', event => {
  if (event.key === 'Escape' && bookPulled) setBookPulled(false);
});
view.addEventListener('pointerdown', event => {
  if (walk || !interactiveBook || !event.isPrimary || event.button !== 0) return;
  drag = { x: event.clientX, y: event.clientY, moved: false };
  const heading = camera.getWorldDirection(new THREE.Vector3());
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
  aim.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch))
    .multiplyScalar(4).add(camera.position);
  camera.lookAt(aim);
});
view.addEventListener('pointerup', event => {
  if (drag && !drag.moved && stopIndex === 3) {
    const rect = view.getBoundingClientRect();
    pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, 1 - (event.clientY - rect.top) / rect.height * 2);
    ray.setFromCamera(pointer, camera);
    if (ray.intersectObject(interactiveBook, true).length) toggleBook();
  }
  drag = undefined;
});
view.addEventListener('lostpointercapture', () => { drag = undefined; });

async function start() {
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.55));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  view.append(renderer.domElement);
  setSize();
  addEventListener('resize', setSize);

  const loader = new THREE.TextureLoader();
  async function loadTexture(path, { color = true, repeat = false } = {}) {
    const texture = await loader.loadAsync(assetUrl(path));
    texture.flipY = false;
    texture.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    if (repeat) texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    return texture;
  }
  const [gltf, lightMap, ...maps] = await Promise.all([
    new GLTFLoader().loadAsync(assetUrl('room.glb')),
    loadTexture('lightmap.png'),
    ...['walnut', 'floor', 'plaster'].flatMap(name => [
      loadTexture(name + '-diffuse.jpg', { repeat: true }),
      loadTexture(name + '-nor_gl.jpg', { color: false, repeat: true }),
    ]),
  ]);
  lightMap.channel = 1;
  applyMaterials(gltf.scene, lightMap, {
    walnut: maps.slice(0, 2), floor: maps.slice(2, 4), plaster: maps.slice(4, 6),
  });
  scene.add(gltf.scene);
  interactiveBook = scene.getObjectByName('PullBook');
  if (!interactiveBook) throw new Error('The movable book is missing from the model');
  bookHome = interactiveBook.position.z;
  const fill = new THREE.HemisphereLight('#e3dbd4', '#523228', .50);
  scene.add(fill);
  const cold = new THREE.DirectionalLight('#b0ccff', .32);
  cold.position.copy(scenePoint(3.8, -.41, 4));
  scene.add(cold);
  const shelfLight = new THREE.PointLight('#ffd3a2', 4.0, 5, 2);
  shelfLight.position.copy(scenePoint(.55, 2.92, 4.2));
  scene.add(shelfLight);
  addRain();
  renderer.setAnimationLoop(render);
  status.hidden = true;
}

start().catch(error => {
  console.error(error);
  status.setAttribute('aria-label', '书房未能打开，请使用支持 WebGL 的浏览器重新加载');
  status.setAttribute('data-error', '');
  route.forEach(button => { button.disabled = true; });
});

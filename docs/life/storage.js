import * as THREE from 'three';
import { applyCelFinish } from './cel-finish.js';
import { GLTFLoader } from './vendor/examples/jsm/loaders/GLTFLoader.js';

const front = 3.55;
const halfWidth = 18;
const bayDepth = 12;
const initialBays = 12;
const firstDisplay = -3.35;
const rowSpacing = 4.65;
const displayX = 2.22;
const doorX = 0;
const columnX = 7.1;
const eave = 6.4;
const ridge = 10.25;
const walkerRadius = .19;

function canvasTexture(width, height, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext('2d'), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export function createDoorPlate(label) {
  const map = canvasTexture(384, 112, (ctx, w, h) => {
    ctx.fillStyle = '#ae9060';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = '#786143';
    ctx.lineWidth = 3;
    ctx.strokeRect(6, 6, w - 12, h - 12);
    ctx.fillStyle = '#463824';
    ctx.font = '600 65px "Songti SC", "Noto Serif CJK SC", serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, w / 2, h / 2);
    for (const x of [21, w - 21]) {
      ctx.beginPath();
      ctx.arc(x, h / 2, 3.5, 0, 2 * Math.PI);
      ctx.fill();
    }
  });
  return new THREE.Mesh(new THREE.PlaneGeometry(.36, .105),
    new THREE.MeshStandardMaterial({ map, roughness: .78, metalness: .12 }));
}

// A painted view through the transom keeps the workshop in the same landscape as the study.
function windowView(ctx, w, h) {
  const sky = ctx.createLinearGradient(0, 0, 0, h);
  sky.addColorStop(0, '#79939e');
  sky.addColorStop(.68, '#dfc9a5');
  sky.addColorStop(1, '#c4ac8a');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, w, h);
  for (const [level, amplitude, phase, color] of [
    [.46,.09,1,'#95a8a7'], [.63,.074,4,'#7e9390'], [.72,.09,2,'#5d7975'], [.92,.06,6,'#49625c'],
  ]) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, h);
    for (let x = 0; x <= w; x += 2) {
      const t = x / w;
      ctx.lineTo(x, (level + amplitude * Math.sin(9*t + phase) + .024 * Math.cos(31*t + phase)) * h);
    }
    ctx.lineTo(w, h);
    ctx.fill();
  }
}

function wovenRug(ctx, w, h) {
  ctx.fillStyle = '#52605b';
  ctx.fillRect(0, 0, w, h);
  for (const [inset, line, color] of [[9,3,'#c1a279'], [15,2,'#8b6855'], [29,2,'#b7a27b']]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = line;
    ctx.strokeRect(inset, inset, w - 2*inset, h - 2*inset);
  }
  for (let x = 25; x < w - 18; x += 14) {
    for (const y of [22, h - 22]) {
      ctx.fillStyle = '#b09870';
      ctx.beginPath();
      ctx.moveTo(x, y - 3); ctx.lineTo(x+5, y); ctx.lineTo(x, y+3); ctx.lineTo(x-5, y); ctx.fill();
    }
  }
  ctx.fillStyle = '#f6dfad12';
  for (let y = 1; y < h; y += 4) ctx.fillRect(0, y, w, 1);
}

// One seamless patch of eight oiled boards, repeated at a fixed scale as the floor grows.
function floorBoards(ctx, w, h) {
  const colors = ['#ae8d68', '#a98865', '#b1916d', '#ab8b69', '#b29370', '#a98b68', '#af906b', '#b29473'];
  const board = w / colors.length;
  colors.forEach((color, i) => {
    const x = i * board;
    ctx.fillStyle = color;
    ctx.fillRect(x, 0, board, h);
    ctx.fillStyle = '#796149';
    ctx.fillRect(x, 0, 2, h);
    ctx.fillStyle = '#d0b08d';
    ctx.fillRect(x + 2, 0, 1, h);
    const joint = 55 + (137 * i) % (h - 100);
    ctx.fillStyle = '#80694f';
    ctx.fillRect(x, joint, board, 2);
    for (let line = 0; line < 10; line++) {
      const offset = (line + .7) * board / 11;
      ctx.strokeStyle = line % 3 ? '#836b501d' : '#f4d5a826';
      ctx.lineWidth = 1 + (line % 2);
      ctx.beginPath();
      for (let y = 0; y <= h; y += h / 32) {
        const grain = Math.sin(y / h * Math.PI * 2 + i + line * .15) * 1.7;
        if (y === 0) ctx.moveTo(x + offset + grain, y);
        else ctx.lineTo(x + offset + grain, y);
      }
      ctx.stroke();
    }
  });
}

// Soft bands of daylight fall from the high shoji windows across the western aisle.
function windowLight(ctx, w, h) {
  const light = ctx.createLinearGradient(0, 0, w, 0);
  light.addColorStop(0, 'rgba(255,226,166,.10)');
  light.addColorStop(.20, 'rgba(255,228,180,.24)');
  light.addColorStop(1, 'rgba(255,231,184,0)');
  ctx.fillStyle = light;
  ctx.filter = 'blur(3px)';
  for (let pane = -2; pane < 12; pane++) {
    const y = pane*h/9;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y+h*.18);
    ctx.lineTo(w, y+h*.264);
    ctx.lineTo(0, y+h*.084);
    ctx.fill();
  }
}

function softShadow(ctx, w, h) {
  const shade = ctx.createRadialGradient(w/2, h/2, 0, w/2, h/2, w/2);
  shade.addColorStop(0, 'rgba(57,40,26,.42)');
  shade.addColorStop(.7, 'rgba(57,40,26,.12)');
  shade.addColorStop(1, 'rgba(57,40,26,0)');
  ctx.fillStyle = shade;
  ctx.fillRect(0, 0, w, h);
}

function marketCover(ctx, w, h) {
  ctx.fillStyle = '#e5d4b0';
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = '#364a40';
  ctx.font = '600 54px "Songti SC", serif';
  ctx.fillText('模型市场', 32, 96);
  ctx.fillRect(32, 118, w - 64, 2);
  // A bentwood chair study on the cover of the wall catalogue.
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#584c39';
  ctx.lineWidth = 7;
  ctx.stroke(new Path2D('M84 286 L70 178 Q68 155 91 165 L182 198 Q199 204 201 221 L207 323 M82 254 L196 295'));
  ctx.fillStyle = '#91a08a';
  const seat = new Path2D('M84 283 Q84 277 94 275 L170 251 Q179 248 189 252 L278 283 Q286 287 279 292 L203 326 Q194 330 185 326 Z');
  ctx.fill(seat);
  ctx.stroke(seat);
  ctx.stroke(new Path2D('M89 289 L77 379 M197 329 L204 419 M275 296 L289 377 M164 262 L158 339'));
}

export function createStorage() {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#b6ab95');
  scene.fog = new THREE.FogExp2('#b6ab95', .006);
  // Polished metal props need a reflected light source as well as direct lighting.
  scene.environment = canvasTexture(256, 128, (ctx, w, h) => {
    const light = ctx.createLinearGradient(0, 0, 0, h);
    light.addColorStop(0, '#ded3bf');
    light.addColorStop(.48, '#bca68b');
    light.addColorStop(.56, '#75604f');
    light.addColorStop(1, '#605043');
    ctx.fillStyle = light;
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#fff4dc';
    ctx.fillRect(w*.25, h*.31, w*.14, h*.19);
  });
  scene.environment.mapping = THREE.EquirectangularReflectionMapping;
  scene.environmentIntensity = .55;
  const entry = new THREE.Vector3(doorX, 1.56, 2.55);
  const look = new THREE.Vector3(0, 2.60, -28);
  const exit = new THREE.Vector3(doorX, 1.12, front);
  const exitPlate = createDoorPlate('书房');
  exitPlate.rotation.y = Math.PI;
  exitPlate.position.set(doorX, 1.02, front - .183);
  scene.add(exitPlate);
  const loader = new GLTFLoader();
  const exhibits = [];
  const obstacles = [];
  const cube = new THREE.BoxGeometry();
  const flat = new THREE.PlaneGeometry();
  const timber = new THREE.MeshStandardMaterial({ roughness: .92 });
  const rug = new THREE.MeshStandardMaterial({ map: canvasTexture(512, 320, wovenRug), roughness: 1 });
  const glass = new THREE.MeshBasicMaterial({ map: canvasTexture(512, 256, windowView), toneMapped: false });
  const contact = new THREE.MeshBasicMaterial({
    map: canvasTexture(128, 128, softShadow), transparent: true, depthWrite: false,
  });
  const daylight = new THREE.DirectionalLight('#fff0d3', 2.15);
  daylight.position.set(-2, 4.5, 2.8);
  scene.add(daylight, new THREE.HemisphereLight('#fff0d9', '#bda48c', 2.05));

  let bays = 0;
  let back = front;

  // The initial twelve bays share one draw call for their timber, plaster and paper.
  function batch(parent, draw) {
    const pieces = [];
    draw((x, y, z, w, h, d, color, roll = 0) => pieces.push([x, y, z, w, h, d, color, roll]));
    const mesh = new THREE.InstancedMesh(cube, timber, pieces.length);
    const transform = new THREE.Matrix4();
    const tint = new THREE.Color();
    const scale = new THREE.Vector3();
    pieces.forEach(([x, y, z, w, h, d, color, roll], i) => {
      transform.makeRotationZ(roll).scale(scale.set(w, h, d)).setPosition(x, y, z);
      mesh.setMatrixAt(i, transform);
      mesh.setColorAt(i, tint.set(color));
    });
    mesh.computeBoundingSphere();
    parent.add(mesh);
  }

  function panel(parent, material, x, y, z, w, h, horizontal = false) {
    const mesh = new THREE.Mesh(flat, material);
    mesh.scale.set(w, h, 1);
    mesh.position.set(x, y, z);
    if (horizontal) mesh.rotation.x = -Math.PI / 2;
    parent.add(mesh);
    return mesh;
  }

  const wood = '#785741';
  const edge = '#4f3d31';
  const green = '#69766a';
  const brass = '#b4915e';
  const plaster = '#c8bba0';
  const paper = '#efdab0';
  const floorMap = canvasTexture(512, 1024, floorBoards);
  floorMap.wrapS = floorMap.wrapT = THREE.RepeatWrapping;
  floorMap.anisotropy = 4;
  const floor = panel(scene, new THREE.MeshStandardMaterial({ map: floorMap, roughness: .86 }), 0, 0, 0, 1, 1, true);

  const spillMap = canvasTexture(256, 256, windowLight);
  spillMap.wrapT = THREE.RepeatWrapping;
  const spill = panel(scene, new THREE.MeshBasicMaterial({
    map: spillMap, transparent: true, depthWrite: false, toneMapped: false,
  }), -9.2, .002, 0, 17, 1, true);

  function obstacle(x, z, w, d) {
    const area = { x, z, halfX: w / 2 + walkerRadius, halfZ: d / 2 + walkerRadius };
    obstacles.push(area);
    return area;
  }

  // A small standing catalogue just inside the entrance is legible from the central aisle.
  const lectern = new THREE.Group();
  lectern.position.set(3.05, 0, -.85);
  lectern.rotation.y = -.58;
  scene.add(lectern);
  const cover = new THREE.MeshStandardMaterial({ map: canvasTexture(352, 480, marketCover), roughness: 1 });
  const marketPrint = panel(lectern, cover, 0, 1.38, .087, .64, .87);
  batch(lectern, box => {
    box(0, 1.38, .015, .73, .97, .13, wood);
    box(0, .52, 0, .078, .97, .10, edge);
    box(0, .047, 0, .62, .094, .42, edge);
    box(0, .90, .077, .76, .065, .11, wood);
  });
  obstacle(lectern.position.x, lectern.position.z, .84, .62);

  batch(scene, box => {
    box(0, ridge/2, front+.11, halfWidth*2, ridge, .22, plaster);
    box(0, .65, front+.01, halfWidth*2, 1.3, .12, green);
    box(0, 1.32, front-.05, halfWidth*2, .09, .13, wood);
    box(doorX, 1.05, front-.07, 1.12, 2.1, .14, edge);
    box(doorX, 1.03, front-.15, .96, 2.02, .055, '#896348');
    for (const y of [.51, 1.5]) {
      box(doorX, y, front-.192, .69, .74, .052, wood);
      box(doorX, y, front-.226, .59, .65, .03, '#9c7754');
    }
    for (const x of [doorX-.55, doorX+.55]) box(x, 1.09, front-.16, .10, 2.18, .15, wood);
    box(doorX, 2.15, front-.17, 1.23, .12, .17, wood);
    box(doorX-.37, 1.03, front-.23, .075, .21, .04, brass);
    box(doorX-.31, 1.05, front-.275, .15, .038, .065, brass);
    for (const x of [-14, -columnX, columnX, 14]) box(x, eave/2, front-.04, .32, eave, .24, wood);
    box(0, 3.1, front-.01, halfWidth*2, .23, .24, wood);
  });

  const endWall = new THREE.Group();
  scene.add(endWall);
  const rack = obstacle(7.6, 0, 4.25, .8);
  batch(endWall, box => {
    box(0, ridge/2, -.11, halfWidth*2, ridge, .20, plaster);
    box(0, .65, .025, halfWidth*2, 1.30, .12, green);
    box(0, 1.34, .08, halfWidth*2, .13, .18, wood);
    for (const x of [-14, -columnX, columnX, 14]) box(x, eave/2, .03, .35, eave, .27, wood);
    for (let x = -5; x <= 5; x++) box(x, 3.45, .19, .072, 3.78, .085, wood);
    for (const y of [1.55, 2.7, 4.05, 5.35]) box(0, y, .20, 10.25, .085, .13, wood);
    box(0, 1.50, .21, 10.4, .12, .40, wood);
    for (const x of [5.53, 7.6, 9.67]) box(x, 1.22, .38, .11, 2.44, .62, wood);
    for (const y of [.14, .85, 1.56, 2.34]) box(7.6, y, .38, 4.25, .09, .70, wood);
    for (let row = 0; row < 3; row++) {
      for (let col = 0; col < 4; col++) {
        if (row === 2 && col === 1) continue;
        const x = 6.04 + col*1.04, y = .18 + row*.71;
        const h = .32 + .09*((col+row)%3);
        box(x, y+h/2, .4, .82, h, .54, col%2 ? '#7b8777' : '#ae9271');
        box(x, y+h, .40, .85, .07, .57, '#917b60');
        box(x, y+h*.58, .676, .18, .065, .012, '#d4c6aa');
      }
    }
  });
  panel(endWall, glass, 0, 3.45, .104, 10.18, 3.76);

  function beam(box, x1, y1, x2, y2, z, thick, depth, color) {
    const dx = x2-x1, dy = y2-y1;
    box((x1+x2)/2, (y1+y2)/2, z, Math.hypot(dx, dy), thick, depth, color, Math.atan2(dy, dx));
  }
  function buildBay(box, near) {
    const far = near - bayDepth, middle = (near+far)/2;
    const truss = far + 1.5;
    for (const side of [-1, 1]) {
      const wall = side*halfWidth, column = side*columnX;
      box(wall, eave/2, middle, .18, eave, bayDepth, plaster);
      box(wall-side*.11, .67, middle, .085, 1.34, bayDepth, green);
      box(wall-side*.13, 1.35, middle, .12, .10, bayDepth, wood);
      box(wall-side*.12, 3.9, middle, .10, 2.65, bayDepth-.52, paper);
      for (let z = far+.35; z < near; z+=1.13) box(wall-side*.19, 3.9, z, .10, 2.70, .075, wood);
      for (const y of [2.54, 3.9, 5.26]) box(wall-side*.18, y, middle, .13, .10, bayDepth, wood);
      box(wall-side*.12, eave/2, truss, .28, eave, .32, edge);
      // Pitched boards span the side aisles and converge on the central ridge.
      beam(box, 0, ridge, wall, eave, middle, .19, bayDepth, '#ac9070');
      beam(box, 0, ridge-.16, wall, eave-.16, truss, .32, .37, wood);
      for (const x of [3.5, 10.6, 14.4]) {
        const y = ridge - (ridge-eave)*x/halfWidth;
        box(side*x, y-.16, middle, .16, .22, bayDepth, '#87674f');
      }
      const postTop = ridge - (ridge-eave)*columnX/halfWidth-.22;
      box(column, postTop/2, truss, .39, postTop, .44, wood);
      box(column, .19, truss, .53, .38, .58, '#847d6d');
      box(column, postTop-.07, middle, .39, .34, bayDepth, edge);
      beam(box, column, 5.15, column-side*2.30, 7.0, truss, .21, .29, wood);
      beam(box, column, 5.15, column+side*2.30, 7.0, truss, .21, .29, wood);
      obstacle(column, truss, .53, .58);
      // The two rows of suspended paper lanterns mark the length of the central hall.
      const lamp = side*4.7, z = middle;
      const lampTop = ridge-(ridge-eave)*Math.abs(lamp)/halfWidth-.08;
      box(lamp, (lampTop+4.78)/2, z, .032, lampTop-4.78, .032, edge);
      box(lamp, 4.48, z, .49, .53, .49, '#ffe1a5');
      for (const y of [4.18, 4.46, 4.77]) box(lamp, y, z, .55, .048, .55, edge);
      for (const x of [-.244, .244]) {
        for (const dz of [-.244, .244]) box(lamp+x, 4.48, z+dz, .031, .57, .031, edge);
      }
    }
    box(0, 6.99, truss, (columnX+2.42)*2, .29, .38, wood);
    box(0, 8.54, truss, .22, 2.85, .25, wood);
    beam(box, -4.7, 7.12, 0, 9.95, truss, .19, .25, wood);
    beam(box, 0, 9.95, 4.7, 7.12, truss, .19, .25, wood);
  }

  function extend(count) {
    batch(scene, box => {
      for (let i = 0; i < count; i++) buildBay(box, back-i*bayDepth);
    });
    bays += count;
    back = front - bays*bayDepth;
    endWall.position.z = back;
    rack.z = back + .4;
    floor.position.z = (front+back)/2;
    floor.scale.set(halfWidth*2, front-back, 1);
    floorMap.repeat.set(halfWidth*2/1.92, (front-back)/3.6);
    spill.position.z = floor.position.z;
    spill.scale.y = front-back;
    spillMap.repeat.y = bays;
  }
  extend(initialBays);

  // Read the soles in model space so their small shadows follow the exhibit's rotation and scale.
  function placeFootShadows(model) {
    const root = model.children.find(child => child.userData.lifeFinish === 'cel');
    const feet = root?.userData.lifeFootprints;
    if (!Array.isArray(feet) || !feet.length || feet.length > 16) return false;
    if (!feet.every(row => Array.isArray(row) && row.length === 4 && row.every(Number.isFinite) &&
        row[2] > 0 && row[3] > 0 && row.every(value => Math.abs(value) < 1))) return false;
    for (const [x, z, width, depth] of feet) {
      panel(root, contact, x, .0006, z, width*2.35, depth*2.35, true);
    }
    return true;
  }

  function install(model, item) {
    if (!model) throw new Error('模型没有场景');
    const group = new THREE.Group();
    group.add(model);
    group.rotation.y = THREE.MathUtils.degToRad(item.rotation ?? 0);
    const box = new THREE.Box3().setFromObject(group);
    const size = box.getSize(new THREE.Vector3());
    if (box.isEmpty() || !Number.isFinite(size.length()) || Math.max(size.x,size.y,size.z) < .00001) {
      throw new Error('模型没有可摆放的几何体');
    }
    const scale = Math.min((item.width ?? 1.6) / Math.max(.001,size.x),
      3.15 / Math.max(.001,size.x), 2.65 / Math.max(.001,size.y), 2.55 / Math.max(.001,size.z));
    group.scale.setScalar(scale);
    const slot = exhibits.length;
    const x = (slot % 2 ? 1 : -1)*displayX;
    const z = firstDisplay - Math.floor(slot/2)*rowSpacing;
    if (z < back+4.0) extend(1);
    const w = size.x*scale, h = size.y*scale, d = size.z*scale;
    let base = .018, standW = w, standD = d;
    if (item.display === 'tabletop') {
      base = .79;
      standW = Math.max(.55, w+.25);
      standD = Math.max(.52, d+.23);
      batch(scene, board => {
        board(x, .039, z, standW-.075, .078, standD-.075, edge);
        board(x, .394, z, standW-.048, .65, standD-.048, '#a48b69');
        board(x, .73, z, standW, .10, standD, wood);
        board(x, .781, z, standW-.035, .018, standD-.035, '#b6aa8e');
      });
    } else {
      if (placeFootShadows(model)) base = .008;
      panel(scene, rug, x, .007, z, Math.max(1.05, w+.55), Math.max(.9, d+.54), true);
    }
    group.name = item.name;
    group.position.set(x-(box.min.x+box.max.x)*scale/2, base-box.min.y*scale, z-(box.min.z+box.max.z)*scale/2);
    scene.add(group);
    const shadowW = item.display === 'tabletop' ? Math.min(standW, w*1.10+.012) : w*1.32+.075;
    const shadowD = item.display === 'tabletop' ? Math.min(standD, d*1.12+.012) : d*1.42+.075;
    panel(scene, contact, x, base+.001, z, shadowW, shadowD, true);
    exhibits.push({ name: item.name, x, z, base, w, h, d, elevation: item.elevation });
    obstacle(x, z, standW, standD);
  }

  async function loadItem(item) {
    if (!item || typeof item.url !== 'string' || !item.url || typeof item.name !== 'string' || !item.name.trim() ||
        (item.width !== undefined && (!Number.isFinite(item.width) || item.width <= 0)) ||
        (item.rotation !== undefined && !Number.isFinite(item.rotation)) ||
        (item.elevation !== undefined && (!Number.isFinite(item.elevation) || item.elevation < 0))) throw new Error('模型条目无效');
    const { scene: model } = await loader.loadAsync(new URL(item.url, import.meta.url).href);
    applyCelFinish(model);
    install(model, item);
  }

  async function loadCatalog() {
    const response = await fetch(new URL('./storage-models.json', import.meta.url));
    if (!response.ok) throw new Error('模型清单读取失败');
    const catalog = await response.json();
    if (!Array.isArray(catalog)) throw new Error('模型清单格式无效');
    const failed = [];
    for (const item of catalog) {
      try {
        await loadItem(item);
      } catch (error) {
        failed.push(item?.name || item?.url || '未命名模型');
        console.warn('无法摆放模型', item?.name, error);
      }
    }
    return { failed, loaded: exhibits.length };
  }

  // Sweep each axis all the way to the nearest solid edge, including on a long frame.
  function slide(from, to, cross, axis, other, extent, crossExtent) {
    for (const solid of obstacles) {
      if (Math.abs(cross-solid[other]) >= solid[crossExtent]) continue;
      const low = solid[axis]-solid[extent], high = solid[axis]+solid[extent];
      if (from <= low && to > low) to = low;
      else if (from >= high && to < high) to = high;
    }
    return to;
  }
  function move(position, dx, dz) {
    // Close-ups can put the lens above a plinth. Step back to its aisle-facing edge to resume walking.
    if (position.y !== entry.y) {
      position.y = entry.y;
      const stand = obstacles.find(b => Math.abs(position.x-b.x) < b.halfX && Math.abs(position.z-b.z) < b.halfZ);
      if (stand) position.x = stand.x - Math.sign(stand.x)*stand.halfX;
    }
    const x = THREE.MathUtils.clamp(position.x+dx, -halfWidth+.28, halfWidth-.28);
    const z = THREE.MathUtils.clamp(position.z+dz, back+.30, front-.34);
    position.x = slide(position.x, x, position.z, 'x', 'z', 'halfX', 'halfZ');
    position.z = slide(position.z, z, position.x, 'z', 'x', 'halfZ', 'halfX');
  }

  const ready = loadCatalog();
  async function addModel(item) {
    // A local preview still works when the published catalog is unavailable.
    try { await ready; } catch { /* The caller reports catalog errors separately. */ }
    await loadItem(item);
  }
  function viewModel(index, aspect = window.innerWidth/window.innerHeight, fov = window.innerWidth < 650 ? 83 : 56) {
    const item = exhibits[index];
    if (!Number.isInteger(index) || !item) return null;
    const look = new THREE.Vector3(item.x, item.base+item.h*.49, item.z);
    // Front three-quarter view from the aisle. Project the eight corners to fit both screen axes.
    const elevation = item.elevation ?? (item.h < Math.min(item.w, item.d)*.35 ? .92 : .40);
    const direction = new THREE.Vector3(-Math.sign(item.x)*.50, elevation, .82).normalize();
    const right = new THREE.Vector3(direction.z, 0, -direction.x).normalize();
    const up = new THREE.Vector3().crossVectors(direction, right);
    const tanY = Math.tan(THREE.MathUtils.degToRad(fov/2)), tanX = tanY*aspect;
    let distance = .19;
    for (const dx of [-item.w/2, item.w/2]) {
      for (const dy of [-item.h*.49, item.h*.51]) {
        for (const dz of [-item.d/2, item.d/2]) {
          const corner = new THREE.Vector3(dx, dy, dz);
          const fit = Math.max(Math.abs(corner.dot(right))/tanX, Math.abs(corner.dot(up))/tanY);
          distance = Math.max(distance, corner.dot(direction) + Math.max(.10, fit*1.38));
        }
      }
    }
    return { name: item.name, eye: look.clone().addScaledVector(direction, distance), look };
  }

  return { scene, entry, look, exit, exitPlate, marketPrint, move, ready, addModel, viewModel, get count() { return exhibits.length; } };
}

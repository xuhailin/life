import * as THREE from 'three';

const height = 1.65;
const radius = .16;
const spots = ['bedroom', 'living', 'bathroom', 'balcony-east', 'balcony-south'];
const alongCircle = Array.from({ length: 16 }, (_, i) => {
  const angle = i * Math.PI / 8;
  return [radius * Math.cos(angle), radius * Math.sin(angle)];
});

function inside(x, d, polygon) {
  let included = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [ax, ad] = polygon[i];
    const [bx, bd] = polygon[j];
    if ((ad > d) !== (bd > d) && x < (bx - ax) * (d - ad) / (bd - ad) + ax) included = !included;
  }
  return included;
}

function cameraView({ eye, look, lookHeight = 1.04 }) {
  return {
    eye: new THREE.Vector3(eye[0], height, eye[1]),
    look: new THREE.Vector3(look[0], lookHeight, look[1]),
  };
}

function obstacles(model) {
  const bounds = model.userData.navObstacles;
  return typeof bounds === 'string' ? JSON.parse(bounds) : bounds;
}

// Find a collision-free guide from an arbitrary walking position to a doorway or room view.
function indoorRoute(start, end, canStand, clearLine) {
  const gridStep = .14;
  const nearest = ([x, d]) => {
    const col = Math.round(x / gridStep), row = Math.round(d / gridStep);
    const candidates = [];
    for (let j = row - 1; j <= row + 1; j++) {
      for (let i = col - 1; i <= col + 1; i++) candidates.push([i, j]);
    }
    const distance = ([i, j]) => Math.hypot(i * gridStep - x, j * gridStep - d);
    return candidates.sort((a, b) => distance(a) - distance(b))
      .find(([i, j]) => clearLine([x, d], [i * gridStep, j * gridStep]));
  };
  const first = nearest(start), last = nearest(end);
  if (!first || !last) return;
  const key = (i, j) => i + ',' + j;
  const queue = [first], parent = new Map([[key(...first), null]]);
  const directions = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  for (let cursor = 0; cursor < queue.length; cursor++) {
    const cell = queue[cursor], [col, row] = cell;
    if (col === last[0] && row === last[1]) {
      const nodes = [end];
      for (let at = cell; at; at = parent.get(key(...at))) nodes.push([at[0] * gridStep, at[1] * gridStep]);
      return nodes.reverse();
    }
    for (const [di, dj] of directions) {
      const i = col + di, j = row + dj, id = key(i, j);
      if (parent.has(id) || !canStand(i * gridStep, j * gridStep)) continue;
      if (!canStand((col + i) * gridStep / 2, (row + j) * gridStep / 2)) continue;
      parent.set(id, cell);
      queue.push([i, j]);
    }
  }
}

function floorPath(plan, models) {
  const roomIds = [plan.selectedBedroom, 'living-dining', 'bathroom', 'balcony-east', 'balcony-south'];
  const connectedRooms = [plan.selectedBedroom, 'corridor', 'living-dining', 'bathroom', 'balcony-east'];
  const outlines = connectedRooms.map(id => plan.rooms[id].polygon);
  const south = plan.rooms['balcony-south'].polygon;
  for (const opening of plan.openings) {
    if (!opening.passage || !opening.rooms.every(id => connectedRooms.includes(id))) continue;
    const [left, top, right, bottom] = opening.passage;
    outlines.push([[left, top], [right, top], [right, bottom], [left, bottom]]);
  }
  const blocks = models.flatMap(obstacles);
  const insideApartment = (x, d) => outlines.some(outline => inside(x, d, outline));
  const insideSouth = (x, d) => inside(x, d, south);
  function canStand(x, d, onFloor) {
    if (!onFloor(x, d) || !alongCircle.every(([dx, dd]) => onFloor(x + dx, d + dd))) return false;
    return !blocks.some(([x0, d0, x1, d1]) => {
      const dx = Math.max(x0 - x, 0, x - x1);
      const dd = Math.max(d0 - d, 0, d - d1);
      return dx * dx + dd * dd < radius * radius;
    });
  }
  function spotAt(position) {
    const index = roomIds.findIndex(id => inside(position.x, position.z, plan.rooms[id].polygon));
    return index < 0 ? 'living' : spots[index];
  }
  function guide(position, to) {
    const from = spotAt(position);
    // The south-facing window separates the bedroom from the balcony.
    if ((from === 'balcony-south') !== (to === 'balcony-south')) return;
    const start = [position.x, position.z], end = plan.navigation[to].eye;
    if (Math.hypot(end[0] - start[0], end[1] - start[1]) < .24) return;
    const onFloor = from === 'balcony-south' ? insideSouth : insideApartment;
    const stand = (x, d) => canStand(x, d, onFloor);
    const clearLine = ([x, d], [ex, ed]) => {
      const count = Math.max(1, Math.ceil(Math.hypot(ex - x, ed - d) / .05));
      for (let i = 1; i <= count; i++) {
        if (!stand(x + (ex - x) * i / count, d + (ed - d) * i / count)) return false;
      }
      return true;
    };
    let nodes;
    if ((from === 'living' && to === 'bedroom') || (from === 'bedroom' && to === 'living')) {
      const route = to === 'bedroom' ? [...plan.navigation.route].reverse() : plan.navigation.route;
      const join = route.findLastIndex(p => clearLine(start, p));
      if (join >= 0 && route.slice(join + 1).every((point, i) => clearLine(route[join + i], point))) nodes = route.slice(join);
    }
    if (!nodes && clearLine(start, end)) nodes = [end];
    if (!nodes) nodes = indoorRoute(start, end, stand, clearLine);
    if (!nodes) return;
    const turns = [];
    let current = start, i = 0;
    while (i < nodes.length) {
      let j = nodes.length - 1;
      while (j >= i && !clearLine(current, nodes[j])) j--;
      if (j < i) return;
      current = nodes[j];
      turns.push(current);
      i = j + 1;
    }
    return turns.map(([x, d], i) => {
      const next = turns[i + 1];
      if (!next) return cameraView(plan.navigation[to]);
      const eye = new THREE.Vector3(x, height, d);
      const direction = new THREE.Vector3(next[0] - x, 0, next[1] - d).normalize();
      const look = eye.clone().addScaledVector(direction, 2.5);
      look.y = 1.43;
      return { eye, look };
    });
  }
  return {
    spotAt, guide,
    move(position, dx, dd) {
      const floor = insideSouth(position.x, position.z) ? insideSouth : insideApartment;
      if (dx && canStand(position.x + dx, position.z, floor)) position.x += dx;
      if (dd && canStand(position.x, position.z + dd, floor)) position.z += dd;
    },
  };
}

function roomLight(scene, color, intensity, distance, x, y, d) {
  const light = new THREE.PointLight(color, intensity, distance);
  light.position.set(x, y, d);
  scene.add(light);
  return light;
}

export async function createHomeView(loader, createBedroomFittings, createMirrorReflection) {
  const asset = name => new URL(name, import.meta.url).href;
  const [plan, bedroomFile, livingFile, serviceFile, wallsFile] = await Promise.all([
    fetch(asset('plan.json'), { cache: 'no-cache' }).then(response => {
      if (!response.ok) throw new Error('户型尺寸未载入');
      return response.json();
    }),
    loader.loadAsync(asset('assets/bedroom.glb')),
    loader.loadAsync(asset('assets/living.glb')),
    loader.loadAsync(asset('assets/wet-spaces.glb')),
    loader.loadAsync(asset('assets/walls.glb')),
  ]);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#bcc9cf');
  scene.add(bedroomFile.scene, livingFile.scene, serviceFile.scene, wallsFile.scene);
  const bedroom = bedroomFile.scene.getObjectByName('Bedroom');
  const living = livingFile.scene.getObjectByName('LivingDining');
  const services = serviceFile.scene.getObjectByName('ServiceSpaces');
  const route = floorPath(plan, [bedroom, living, services]);

  const ambient = new THREE.HemisphereLight('#fff4dc', '#b6a395', 1.48);
  const sun = new THREE.DirectionalLight('#ffedcd', 1.14);
  sun.position.set(-4, 9, 5);
  scene.add(ambient, sun);
  const bedroomBox = new THREE.Box2().setFromPoints(
    plan.rooms[plan.selectedBedroom].polygon.map(([x, d]) => new THREE.Vector2(x, d)));
  const middle = bedroomBox.getCenter(new THREE.Vector2());
  roomLight(scene, '#fff3df', 13, 5.5, middle.x, 2.52, middle.y);
  const blind = bedroom.getObjectByName('BedroomRomanBlind');
  const window = new THREE.Box3().setFromObject(blind).getCenter(new THREE.Vector3());
  const windowFill = roomLight(scene, '#d5e5ed', 3.2, 3.8,
    THREE.MathUtils.lerp(window.x, middle.x, .17), 1.35,
    THREE.MathUtils.lerp(window.z, middle.y, .17));
  const fittings = createBedroomFittings(bedroom, scene, windowFill);
  const mirror = services.getObjectByName('BathroomMirrorGlass');
  const reflectBathroom = mirror && createMirrorReflection(mirror, scene);
  return {
    ...route, scene,
    planNote: plan.selectedBedroom === 'bedroom-main' ? '主卧改儿童房 · 按户型图估算' : '次卧作儿童房 · 按户型图估算',
    views: Object.fromEntries(spots.map(id => [id, cameraView(plan.navigation[id])])),
    update(second, spot) {
      const hour = second / 3600;
      const day = THREE.MathUtils.smoothstep(hour, 5.8, 8) * (1 - THREE.MathUtils.smoothstep(hour, 17, 20));
      sun.intensity = .43 + day * .84;
      ambient.intensity = 1.03 + day * .56;
      fittings(second, spot === 'bedroom');
      if (reflectBathroom && spot === 'bathroom') reflectBathroom(second);
    },
  };
}

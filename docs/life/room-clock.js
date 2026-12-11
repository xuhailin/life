import * as THREE from 'three';

export const clockRadius = .282;

function localSecond() {
  const time = new Date();
  return time.getHours() * 3600 + time.getMinutes() * 60 + time.getSeconds();
}

function timeText(minute) {
  const hours = Math.floor(minute / 60);
  return [hours, minute % 60].map(part => String(part).padStart(2, '0')).join(':');
}

function clockFace() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 512;
  const ctx = canvas.getContext('2d');
  ctx.translate(256, 256);
  ctx.fillStyle = '#e7d3aa';
  ctx.fillRect(-256, -256, 512, 512);
  ctx.strokeStyle = '#9c7b50';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(0, 0, 236, 0, 2 * Math.PI);
  ctx.stroke();
  ctx.fillStyle = '#4b3324';
  ctx.font = 'bold 70px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  for (let hour = 0; hour < 12; hour += 1) {
    const angle = hour * Math.PI / 6;
    if (hour % 3 === 0) {
      ctx.fillText(hour || 12, 159 * Math.sin(angle), -159 * Math.cos(angle) + 4);
    }
    ctx.save();
    ctx.rotate(angle);
    ctx.fillRect(-4, -223, 8, hour % 3 === 0 ? 17 : 25);
    ctx.restore();
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export function createRoomClock(onAdjust) {
  const model = new THREE.Group();
  const wood = new THREE.MeshStandardMaterial({ color: '#513021', roughness: .76 });
  const brass = new THREE.MeshStandardMaterial({ color: '#b68a4f', roughness: .56, metalness: .18 });
  const steel = new THREE.MeshStandardMaterial({ color: '#30261e', roughness: .77 });

  function disc(radius, thickness, depth, material) {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, thickness, 48), material);
    mesh.rotation.x = Math.PI / 2;
    mesh.position.z = depth;
    model.add(mesh);
    return mesh;
  }

  disc(clockRadius, .092, 0, wood).castShadow = true;
  disc(.269, .020, .048, wood);
  disc(.244, .012, .058, brass);
  const face = new THREE.Mesh(new THREE.CircleGeometry(.232, 48),
    new THREE.MeshStandardMaterial({ map: clockFace(), roughness: .9 }));
  face.position.z = .065;
  model.add(face);

  function hand(length, width, depth) {
    const pivot = new THREE.Group();
    const pointer = new THREE.Mesh(new THREE.BoxGeometry(width, length, .006), steel);
    pointer.position.y = length / 2 - .018;
    pivot.position.z = depth;
    pivot.add(pointer);
    model.add(pivot);
    return pivot;
  }

  const hourHand = hand(.142, .025, .073);
  const minuteHand = hand(.203, .014, .081);
  disc(.018, .009, .088, brass);

  const action = document.querySelector('#clock-action');
  const readout = action.querySelector('time');
  const dialog = document.querySelector('#clock-settings');
  const field = dialog.querySelector('#room-time');
  let selectedSecond;
  let lastSecond;
  let lastMinute;
  const currentSecond = () => selectedSecond ?? localSecond();

  function open() {
    field.value = timeText(Math.floor(currentSecond() / 60));
    dialog.showModal();
  }

  function selectTime(second) {
    selectedSecond = second;
    onAdjust(currentSecond(), performance.now());
    dialog.close();
  }

  dialog.querySelector('form').addEventListener('submit', event => {
    event.preventDefault();
    selectTime(field.valueAsNumber / 1000);
  });
  dialog.querySelector('#clock-now').addEventListener('click', () => selectTime(undefined));
  dialog.querySelector('#close-clock').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });

  function update() {
    const second = currentSecond();
    if (second === lastSecond) return second;
    lastSecond = second;
    hourHand.rotation.z = -2 * Math.PI * (second % 43200) / 43200;
    minuteHand.rotation.z = -2 * Math.PI * (second % 3600) / 3600;
    const minute = Math.floor(second / 60);
    if (minute !== lastMinute) {
      lastMinute = minute;
      readout.dateTime = readout.textContent = timeText(minute);
      action.setAttribute('aria-label', `调整书房时间，${readout.textContent}`);
    }
    return second;
  }

  return { model, action, dialog, open, update };
}

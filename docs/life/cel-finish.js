import * as THREE from 'three';

// Three paint values under the same directional light as the surrounding hall.
const paintBands = `
vec3 getGradientIrradiance(vec3 normal, vec3 lightDirection) {
  float facing = dot(normal, lightDirection);
  float feather = max(fwidth(facing), 0.005);
  float mid = smoothstep(-0.13 - feather, -0.13 + feather, facing);
  float sun = smoothstep(0.57 - feather, 0.57 + feather, facing);
  return vec3(0.07, 0.08, 0.12) + mid * vec3(0.52, 0.47, 0.40) + sun * vec3(0.54, 0.49, 0.40);
}`;

// A single hard-edged reflection distinguishes glaze and brass from wood and paper.
const glint = `
#if NUM_DIR_LIGHTS > 0
  vec3 halfway = normalize(directionalLights[0].direction + normalize(vViewPosition));
  float glintShape = dot(normal, halfway);
  float glintEdge = max(fwidth(glintShape), 0.0007);
  float glintMask = smoothstep(0.990 - glintEdge, 0.990 + glintEdge, glintShape);
  outgoingLight += vec3(0.82, 0.64, 0.42) * glintMask * paintedGlint;
#endif
#include <opaque_fragment>`;

function paint(source) {
  const result = new THREE.MeshToonMaterial({
    name: source.name, color: source.color, map: source.map,
    emissive: source.emissive, emissiveIntensity: source.emissiveIntensity,
    vertexColors: source.vertexColors, side: source.side,
  });
  const shine = source.metalness > .3 ? .52 : source.roughness <= .38 ? .32 : 0;
  result.onBeforeCompile = shader => {
    shader.uniforms.paintedGlint = { value: shine };
    shader.fragmentShader = 'uniform float paintedGlint;\n' + shader.fragmentShader
      .replace('#include <gradientmap_pars_fragment>', paintBands)
      .replace('#include <opaque_fragment>', glint);
  };
  return result;
}

function outline(thickness) {
  const ink = new THREE.MeshBasicMaterial({ name: 'Warm ink', color: '#503c39', side: THREE.BackSide });
  ink.onBeforeCompile = shader => {
    shader.uniforms.stroke = { value: thickness };
    shader.vertexShader = 'uniform float stroke;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', 'vec3 transformed = position + normalize(normal) * stroke;');
  };
  return ink;
}

export function applyCelFinish(model) {
  // GLTFLoader preserves Blender's node extras in userData.
  const pieces = [];
  model.traverse(object => {
    if (object.userData.lifeFinish === 'cel') {
      object.traverse(piece => { if (piece.isMesh) pieces.push(piece); });
    }
  });
  if (!pieces.length) return;
  const size = new THREE.Box3().setFromObject(model).getSize(new THREE.Vector3());
  const ink = outline(Math.max(size.x, size.y, size.z) * .0029);
  const palette = new Map();
  for (const piece of pieces) {
    const source = piece.material;
    if (!palette.has(source)) palette.set(source, paint(source));
    piece.material = palette.get(source);
    if (source.userData.lifeLinework === 'paint') continue;
    const rim = new THREE.Mesh(piece.geometry, ink);
    rim.name = 'Ink contour';
    piece.add(rim);
  }
}

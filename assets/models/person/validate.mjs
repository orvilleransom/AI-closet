import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Box3, DoubleSide, Quaternion, Raycaster, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import validator from 'gltf-validator';

const raw = await readFile(process.argv[2]);
const results = await validator.validateBytes(new Uint8Array(raw), {maxIssues: 100});
const issues = results.issues;
assert.equal(issues.numErrors, 0, JSON.stringify(issues.messages));
assert.equal(issues.numWarnings, 0, JSON.stringify(issues.messages));
// Khronos validates the packed PNG bytes above. In Node, provide image dimensions
// so GLTFLoader can construct the skinned scene. Chromium decodes the actual pixels.
globalThis.self ??= globalThis;
globalThis.createImageBitmap ??= async blob => {
  const bytes = await blob.arrayBuffer();
  const header = new DataView(bytes);
  assert.equal(header.getUint32(0), 0x89504e47, 'Expected embedded PNG');
  return {width: header.getUint32(16), height: header.getUint32(20), close() {}};
};
const gltf = await new GLTFLoader().parseAsync(
  raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), '');
const root = gltf.scene;
root.updateMatrixWorld(true);
const meshes = [];
const slots = new Set();
let triangles = 0;
root.traverse(obj => {
  if (obj.userData.wardrobe_slot) slots.add(obj.userData.wardrobe_slot);
  if (!obj.isMesh) return;
  assert.ok(obj.isSkinnedMesh, obj.name);
  meshes.push(obj);
  const geo = obj.geometry;
  triangles += (geo.index?.count ?? geo.attributes.position.count) / 3;
  const weights = geo.attributes.skinWeight;
  assert.ok(weights && geo.attributes.skinIndex);
  for (let i = 0; i < weights.count; i++) {
    assert.ok(Math.abs(weights.getX(i) + weights.getY(i) + weights.getZ(i) +
      weights.getW(i) - 1) < 0.0001, obj.name + ' vertex ' + i);
  }
});
assert.ok(triangles > 0 && triangles < 50000, String(triangles));
for (const slot of ['body', 'head', 'sweater', 'pants', 'shoes', 'bracelet', 'watch']) {
  assert.ok(slots.has(slot), 'Missing slot ' + slot);
}
for (const [slot, hand, direction] of [['bracelet', 'R', -1], ['watch', 'L', 1]]) {
  const item = root.children.find(object => object.userData.wardrobe_slot === slot);
  assert.ok(item, 'Missing accessory ' + slot);
  const centre = new Box3().setFromObject(item, true).getCenter(new Vector3());
  assert.ok(centre.x * direction > .23, slot + ' is on the wrong wrist');
  item.traverse(primitive => {
    if (!primitive.isSkinnedMesh) return;
    const joint = primitive.skeleton.bones.findIndex(bone => bone.name.replace('.', '') === 'hand' + hand);
    assert.notEqual(joint, -1);
    const attributes = primitive.geometry.attributes;
    for (let i = 0; i < attributes.skinIndex.count; i++) {
      assert.equal(attributes.skinIndex.getX(i), joint, slot + ' has the wrong wrist weights');
      assert.ok(Math.abs(attributes.skinWeight.getX(i) - 1) < .0001);
    }
  });
}

const bounds = new Box3().setFromObject(root, true);
assert.ok(Math.abs(bounds.min.y) < .006 && bounds.max.y > 1.70 && bounds.max.y < 1.90,
  JSON.stringify(bounds));
const sleeve = meshes.find(mesh => mesh.name.toLowerCase().includes('sweatshirt'));
assert.ok(sleeve, 'Sweatshirt primitive missing');
const bone = sleeve.skeleton.bones.find(b => b.name === 'forearmL' || b.name === 'forearm.L');
assert.ok(bone, JSON.stringify(sleeve.skeleton.bones.map(b => b.name)));
const points = Array.from({length: sleeve.geometry.attributes.position.count}, (_, index) => sleeve.getVertexPosition(index, new Vector3()));
const sleeveRest = bone.quaternion.clone();
bone.rotateX(.45);
root.updateMatrixWorld(true);
let moved = 0;
for (let i = 0; i < points.length; i++) {
  if (sleeve.getVertexPosition(i, new Vector3()).distanceTo(points[i]) > .005) moved++;
}
assert.ok(moved > 20, 'Sweatshirt barely deformed');
bone.quaternion.copy(sleeveRest);
const findJoint = name => sleeve.skeleton.bones.find(joint => joint.name.replaceAll('.', '') === name);
const fingerPoses = {
  fist: [[-66,-76,-45],[-64,-77,-48],[-60,-74,-48],[-56,-73,-45],[-23,-35,-18]],
  curl: [[-16,-17,-11],[-12,-12,-8],[-10,-11,-8],[-8,-10,-7],[-9,-10,-5]],
  spread: [[9,9,8],[8,8,6],[7,7,6],[6,6,6],[11,9,6]],
  point: [[-58,-73,-49],[-59,-74,-45],[-50,-64,-44],[5,5,5],[-15,-24,-10]],
};
const digits = ['pinky','ring','middle','index','thumb'];
const handPrimitives = {};
const angles = Math.PI/180;
const bindRotation = new Map(sleeve.skeleton.bones.map(joint => [joint,joint.quaternion.clone()]));
for (const side of ['L','R']) {
  let hand;
  root.traverse(node => {
    if (node.userData.hand_side === side) hand = node;
  });
  assert.ok(hand, 'Missing detailed hand ' + side);
  assert.ok(hand.userData.hand_length_m > .185 && hand.userData.hand_length_m < .193);
  assert.ok(hand.userData.palm_width_m >= .09 && hand.userData.palm_width_m <= .10);
  assert.ok(Math.abs(hand.userData.middle_length_m/hand.userData.hand_length_m-.43) < .025);
  const surfaces = [];
  hand.traverse(mesh => { if (mesh.isSkinnedMesh) surfaces.push(mesh); });
  handPrimitives[side] = surfaces;
  const skin = surfaces.find(mesh => mesh.material.normalMap);
  assert.ok(skin, 'Hand is missing its crease normal map');
  const joints = skin.skeleton.bones;
  const attrs = skin.geometry.attributes;
  const contributors = new Set();
  const handTris = surfaces.reduce((n,m) => n + (m.geometry.index?.count ?? m.geometry.attributes.position.count)/3, 0);
  assert.ok(handTris <= 6000, side + ' hand is over budget');
  for (let i=0; i<attrs.skinIndex.count; i++) {
    for (const axis of ['X','Y','Z','W']) {
      if (attrs.skinWeight['get'+axis](i) > .005) contributors.add(joints[attrs.skinIndex['get'+axis](i)]);
    }
  }
  assert.ok(contributors.has(findJoint('thumbmeta'+side)), 'Thumb opposition has no weighted vertices');
  for (const digit of digits) {
    for (let i=1; i<=3; i++) {
      const joint = findJoint(digit+'0'+i+side);
      assert.ok(joint && contributors.has(joint), digit+' segment must deform its surface');
      if (i>1) assert.equal(joint.parent,findJoint(digit+'0'+(i-1)+side));
    }
  }
  root.updateMatrixWorld(true);
  const before = Array.from({length: attrs.position.count}, (_,i) => skin.getVertexPosition(i,new Vector3()));
  // Check surface edges across the blended wrist during a moderate pronation.
  const wrist = findJoint('hand'+side);
  const forearm = findJoint('forearm'+side);
  const forearmIndex = joints.indexOf(forearm);
  const wristIndex = joints.indexOf(wrist);
  const mix = i => {
    let w = 0;
    let f = 0;
    for (const axis of ['X','Y','Z','W']) {
      const joint = attrs.skinIndex['get'+axis](i);
      const weight = attrs.skinWeight['get'+axis](i);
      if (joint===forearmIndex) f += weight;
      if (joint===wristIndex) w += weight;
    }
    return f>.08 && w>.08;
  };
  // Measure the wrist radius at blended vertices. This checks circumferential
  // collapse directly, without treating tessellation changes as a narrow wrist.
  const centre = wrist.getWorldPosition(new Vector3());
  const axis = new Vector3(0,1,0).applyQuaternion(wrist.getWorldQuaternion(new Quaternion()));
  const radialDistance = value => {
    const radial = value.applyMatrix4(skin.matrixWorld).sub(centre);
    return radial.addScaledVector(axis,-radial.dot(axis)).length();
  };
  const crossSection = before.map((point,i) => ({i,radius:radialDistance(point.clone())}))
    .filter(({i,radius}) => mix(i) && radius>.009);
  assert.ok(crossSection.length > 10, 'Wrist blend has insufficient cross-section samples');
  wrist.rotateY(.45);
  root.updateMatrixWorld(true);
  for (const {i,radius} of crossSection) {
    const posedRadius = radialDistance(skin.getVertexPosition(i,new Vector3()));
    assert.ok(posedRadius/radius > .86, 'Wrist cross-section collapsed in moderate pronation');
  }
  wrist.quaternion.copy(bindRotation.get(wrist));
  root.updateMatrixWorld(true);
  for (const [name, pose] of Object.entries(fingerPoses)) {
    for (let d=0; d<digits.length; d++) {
      for (let i=1; i<=3; i++) {
        const joint = findJoint(digits[d]+'0'+i+side);
        const spread = name==='spread' && i===1 ? (d-2)*.09 : 0;
        joint.quaternion.copy(bindRotation.get(joint));
        joint.rotateX(pose[d][i-1]*angles);
        joint.rotateZ(spread);
      }
    }
    root.updateMatrixWorld(true);
    let moving = 0;
    for (let i=0; i<before.length; i++) {
      if (skin.getVertexPosition(i,new Vector3()).distanceTo(before[i]) > .002) moving++;
    }
    assert.ok(moving >= 15, name+' did not pose the '+side+' hand');
    for (const digit of digits) for (let i=1; i<=3; i++) {
      const joint = findJoint(digit+'0'+i+side);
      joint.quaternion.copy(bindRotation.get(joint));
    }
  }
}

// Match the published bent left forearm and raised right thigh. Count ray
// crossings against the closed trouser shell for each sampled hand vertex.
findJoint('forearmL').rotateZ(.35);
findJoint('thighR').rotateX(.30);
root.updateMatrixWorld(true);
const trousers = meshes.filter(mesh => mesh.name.startsWith('Trousers_') || mesh.name === 'Trousers')
  .filter(mesh => !mesh.name.toLowerCase().includes('welt'));
assert.ok(trousers.length, 'Trouser collision surfaces are missing');
for (const mesh of trousers) {
  mesh.material.side = DoubleSide;
  mesh.computeBoundingBox();
  mesh.computeBoundingSphere();
}
const ray = new Raycaster();
const direction = new Vector3(.31,.17,.935).normalize();
let inside = 0;
for (const mesh of Object.values(handPrimitives).flat()) {
  for (let i=0; i<mesh.geometry.attributes.position.count; i+=2) {
    const point = mesh.getVertexPosition(i,new Vector3()).applyMatrix4(mesh.matrixWorld);
    ray.set(point,direction);
    ray.near = .0004;
    const intersections = ray.intersectObjects(trousers,false);
    const distances = intersections.map(hit => hit.distance)
      .filter((value,index,array) => index===0 || value-array[index-1] > .0001);
    if (distances.length % 2) inside++;
  }
}
assert.equal(inside,0,'Sampled hand vertices entered the posed trousers');
console.log(JSON.stringify({triangles, minY: bounds.min.y, maxY: bounds.max.y,
  slots: [...slots], skinnedPrimitives: meshes.length, joints: sleeve.skeleton.bones.length,
  sleeveVerticesMoved: moved, handPoses: Object.keys(fingerPoses), posedHandIntersections: inside, errors: issues.numErrors, warnings: issues.numWarnings, messages: issues.messages}, null, 2));

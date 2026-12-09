import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Box3, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import validator from 'gltf-validator';

const raw = await readFile(process.argv[2]);
const results = await validator.validateBytes(new Uint8Array(raw), {maxIssues: 100});
const issues = results.issues;
assert.equal(issues.numErrors, 0, JSON.stringify(issues.messages));
assert.equal(issues.numWarnings, 0, JSON.stringify(issues.messages));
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
const bounds = new Box3().setFromObject(root, true);
assert.ok(Math.abs(bounds.min.y) < .006 && bounds.max.y > 1.70 && bounds.max.y < 1.90,
  JSON.stringify(bounds));
const sleeve = meshes.find(mesh => mesh.name.toLowerCase().includes('sweatshirt'));
assert.ok(sleeve, 'Sweatshirt primitive missing');
const bone = sleeve.skeleton.bones.find(b => b.name === 'forearmL' || b.name === 'forearm.L');
assert.ok(bone, JSON.stringify(sleeve.skeleton.bones.map(b => b.name)));
const points = Array.from({length: sleeve.geometry.attributes.position.count}, (_, index) => sleeve.getVertexPosition(index, new Vector3()));
bone.rotateX(.45);
root.updateMatrixWorld(true);
let moved = 0;
for (let i = 0; i < points.length; i++) {
  if (sleeve.getVertexPosition(i, new Vector3()).distanceTo(points[i]) > .005) moved++;
}
assert.ok(moved > 20, 'Sweatshirt barely deformed');
console.log(JSON.stringify({triangles, minY: bounds.min.y, maxY: bounds.max.y,
  slots: [...slots], skinnedPrimitives: meshes.length, joints: sleeve.skeleton.bones.length,
  sleeveVerticesMoved: moved, errors: issues.numErrors, warnings: issues.numWarnings, messages: issues.messages}, null, 2));

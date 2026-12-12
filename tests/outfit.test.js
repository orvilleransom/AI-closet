import test from 'node:test';
import assert from 'node:assert/strict';
import {catalog,groups} from '../src/catalog.js';
import {defaultOutfit,equip,toggle,restore,randomize} from '../src/outfit.js';

test('catalog IDs are unique and cover every category', () => {
  assert.equal(new Set(catalog.map(item => item.id)).size,catalog.length);
  assert.deepEqual(new Set(catalog.map(item => item.group)),new Set(Object.keys(groups)));
});

test('equip replaces the same slot, toggle removes, and independent accessories coexist', () => {
  const changed = equip(defaultOutfit,'hoodie-sage');
  assert.ok(!changed.includes('tee-petal'));
  assert.ok(defaultOutfit.includes('tee-petal'));
  assert.deepEqual(toggle(changed,'hoodie-sage'),['jeans-indigo','sneakers-cream']);
  assert.equal(equip(equip(changed,'cap-indigo'),'glasses-onyx').length,5);
});

test('a dress fills both slots and is removed when either slot is replaced', () => {
  const dress = equip(defaultOutfit,'dress-lilac');
  assert.deepEqual(dress,['sneakers-cream','dress-lilac']);
  assert.deepEqual(equip(dress,'chinos-sage'),['sneakers-cream','chinos-sage']);
  assert.deepEqual(equip(dress,'tee-ink'),['sneakers-cream','tee-ink']);
});

test('restore rejects unknown items and repairs conflicts, while randomize builds a legal outfit', () => {
  assert.deepEqual(restore(null),defaultOutfit);
  assert.deepEqual(restore(['unknown','jeans-indigo','dress-lilac','tee-ink']),['tee-ink']);
  for (const value of [0,.49,.5,.999]) {
    const outfit = randomize(() => value);
    assert.deepEqual(restore(outfit),outfit);
    assert.ok(outfit.some(id => catalog.find(item => item.id===id).slots.includes('bottom')));
  }
});

test('onesies occupy both clothing slots and preserve accessories', () => {
  for (const {id} of catalog.filter(item => item.group === 'onesie')) {
    const outfit = equip([...defaultOutfit,'cap-indigo'],id);
    assert.deepEqual(outfit,['sneakers-cream','cap-indigo',id]);
    assert.deepEqual(restore(outfit),outfit);
    for (const next of ['tee-ink','jeans-indigo','dress-lilac'])
      assert.ok(!equip(outfit,next).includes(id));
  }
});

test('all catalog shapes have rigged wardrobe builders and empty slots have underlayers', async () => {
  const {shapes,outfitLayers}=await import('../src/wardrobe.js');
  for (const item of catalog) assert.ok(shapes.has(item.shape),item.id);
  assert.deepEqual(outfitLayers([]).map(item=>item.id),['base-top','base-bottom','base-shoes']);
  const dress=catalog.find(item=>item.id==='dress-lilac');
  assert.deepEqual(outfitLayers([dress]).map(item=>item.id),['dress-lilac','base-shoes']);
});

test('every generated garment has finite vertices and normalized bind weights', async () => {
  const {Bone,Skeleton}=await import('three');
  const {makeGarment,outfitLayers}=await import('../src/wardrobe.js');
  const names=['pelvis','spine','chest','head',
    ...['L','R'].flatMap(side=>['clavicle','upper_arm','forearm','hand','thigh','shin','foot'].map(name=>name+side))];
  const skeleton=new Skeleton(names.map(name=>Object.assign(new Bone(),{name})));
  for(const item of [...catalog,...outfitLayers([])]) {
    const group=makeGarment(item,skeleton);
    assert.ok(group.children.length,item.id);
    for(const mesh of group.children) {
      const {position,skinWeight}=mesh.geometry.attributes;
      assert.ok(mesh.isSkinnedMesh && mesh.skeleton===skeleton,item.id);
      assert.ok(position.array.every(Number.isFinite),item.id);
      for(let i=0;i<skinWeight.count;i++) {
        assert.ok(Math.abs(skinWeight.getX(i)+skinWeight.getY(i)+skinWeight.getZ(i)+skinWeight.getW(i)-1)<1e-5,item.id);
      }
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
  }
});

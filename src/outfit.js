import {catalog} from './catalog.js';

const items = new Map(catalog.map(item => [item.id, item]));
export const defaultOutfit = ['tee-petal', 'jeans-indigo', 'sneakers-cream'];

export function equip(outfit, id) {
  const item = items.get(id);
  if (!item) return [...outfit];
  return [...outfit.filter(other => !items.get(other)?.slots.some(slot => item.slots.includes(slot))), id];
}

export function toggle(outfit, id) {
  return outfit.includes(id) ? outfit.filter(other => other !== id) : equip(outfit, id);
}

export function restore(value) {
  if (!Array.isArray(value)) return [...defaultOutfit];
  return value.reduce((outfit, id) => equip(outfit, id), []);
}

export function randomize(random = Math.random) {
  const outfit = [];
  for (const slot of ['top','bottom','shoes','hat','eyewear','bag']) {
    if (outfit.some(id => items.get(id).slots.includes(slot))) continue;
    if (['hat','eyewear','bag'].includes(slot) && random() < .5) continue;
    const choices = catalog.filter(item => item.slots[0] === slot);
    outfit.push(choices[Math.floor(random() * choices.length)].id);
  }
  return outfit;
}

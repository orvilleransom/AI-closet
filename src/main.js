import * as T from 'three';
import './style.css';
import {catalog,groups} from './catalog.js';
import {defaultOutfit,randomize,restore,toggle} from './outfit.js';
import {box,createFigure,cylinder} from './figure.js';
import {makeTown} from './town.js';

const byId = id => document.getElementById(id);
const storageKey = 'ai-closet-outfit-v1';
let outfit = [...defaultOutfit];
try { outfit = restore(JSON.parse(localStorage.getItem(storageKey))); } catch {}
let group = 'top';
let changeClothes = () => {};
let enterCity = () => {};
let leaveCity = () => {};
const tabs = byId('tabs');
const items = byId('items');

function button(text) {
  const node = document.createElement('button');
  node.type = 'button';
  node.textContent = text;
  return node;
}
function renderItems() {
  items.replaceChildren();
  items.setAttribute('aria-labelledby','tab-'+group);
  items.scrollTop = 0;
  for (const item of catalog.filter(entry => entry.group === group)) {
    const tile = button('');
    tile.className = 'tile';
    tile.dataset.item = item.id;
    tile.setAttribute('aria-pressed',outfit.includes(item.id));
    const swatch = document.createElement('span');
    swatch.className = 'swatch';
    swatch.setAttribute('aria-hidden','true');
    swatch.style.setProperty('--swatch',item.color);
    const name = document.createElement('span');
    name.textContent = item.name;
    const color = document.createElement('small');
    color.textContent = item.colorName;
    tile.append(swatch,name,color);
    tile.onclick = () => update(toggle(outfit,item.id));
    items.append(tile);
  }
}
function selectGroup(key, focus = false) {
  group = key;
  for (const tab of tabs.children) {
    const active = tab.id === 'tab-'+key;
    tab.setAttribute('aria-selected',active);
    tab.tabIndex = active ? 0 : -1;
    if (active && focus) tab.focus();
  }
  renderItems();
}
for (const [key,label] of Object.entries(groups)) {
  const tab = button(label);
  tab.id = 'tab-'+key;
  tab.setAttribute('role','tab');
  tab.setAttribute('aria-controls','items');
  tab.onclick = () => selectGroup(key);
  tabs.append(tab);
}
tabs.addEventListener('keydown', event => {
  const keys = Object.keys(groups);
  const index = keys.indexOf(group);
  const target = {ArrowLeft: (index+keys.length-1)%keys.length, ArrowRight: (index+1)%keys.length,
    Home: 0, End: keys.length-1}[event.key];
  if (target === undefined) return;
  event.preventDefault();
  selectGroup(keys[target],true);
});
function update(next) {
  outfit = next;
  try { localStorage.setItem(storageKey,JSON.stringify(outfit)); } catch {}
  for (const tile of items.children) tile.setAttribute('aria-pressed',outfit.includes(tile.dataset.item));
  changeClothes(outfit);
}
selectGroup(group);
byId('random').onclick = () => update(randomize());
byId('reset').onclick = () => update([...defaultOutfit]);
byId('outside').onclick = () => enterCity();
byId('back').onclick = () => leaveCity();

function drag(element, move) {
  let pointer = null;
  let x = 0, y = 0;
  element.addEventListener('pointerdown', event => {
    if (pointer !== null || event.button !== 0) return;
    pointer = event.pointerId;
    x = event.clientX;
    y = event.clientY;
    element.setPointerCapture(pointer);
  });
  element.addEventListener('pointermove', event => {
    if (event.pointerId !== pointer) return;
    move(event.clientX-x,event.clientY-y);
    x=event.clientX;
    y=event.clientY;
  });
  element.addEventListener('lostpointercapture', event => {
    if (event.pointerId === pointer) pointer = null;
  });
  return () => pointer !== null;
}

function start() {
  const renderer = new T.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.35;
  const closetView = byId('closet-view'), cityView = byId('city-view');
  closetView.append(renderer.domElement);
  const camera = new T.PerspectiveCamera(37,1,.1,95);
  const closet = new T.Scene(), city = new T.Scene();
  closet.background = new T.Color('#e1d2ed');
  city.background = new T.Color('#cbdaeb');
  city.fog = new T.Fog('#cbdaeb',16,43);
  for (const scene of [closet,city]) {
    scene.add(new T.HemisphereLight('#fff1e2','#b0a0d2',2.05));
    const key = new T.DirectionalLight('#fff1dc',2.25);
    key.position.set(-4,9,6);
    key.castShadow = scene === closet;
    key.shadow.mapSize.set(1024,1024);
    const extent = scene===city ? 25 : 5;
    Object.assign(key.shadow.camera,{left:-extent,right:extent,top:extent,bottom:-extent,far:65});
    key.shadow.normalBias = .025;
    scene.add(key);
  }
  box(closet,'#d7c2e7',0,-.35,0,200,.1,200,0);
  cylinder(closet,'#aa8abf',0,-.15,0,1.14,.28);
  cylinder(closet,'#e8d1ef',0,.005,0,1.12,.08);
  const allowed = makeTown(city);
  const contact = cylinder(city,'#817b89',0,.085,7.5,.39,.012);
  contact.scale.z = .78;
  contact.castShadow = false;
  const figure = createFigure(state => {
    closetView.dataset.figure = state;
    byId('figure-loading').hidden = true;
  });
  if (new URLSearchParams(location.search).has('inspect')) window.closetFigure = figure.inspect;
  changeClothes = figure.wear;
  figure.wear(outfit);
  closet.add(figure.root);
  let outside = false, spin = .0, yaw = .34, pitch = .36, phase = 0, strength = 0;
  const position = new T.Vector2(0,7.5);
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const isDragging = drag(closetView, dx => { spin += dx*.012; });
  drag(cityView,(dx,dy) => {
    yaw -= dx*.009;
    pitch = T.MathUtils.clamp(pitch+dy*.007,.19,.88);
  });
  const movement = {w:[0,1],ArrowUp:[0,1],s:[0,-1],ArrowDown:[0,-1],
    a:[-1,0],ArrowLeft:[-1,0],d:[1,0],ArrowRight:[1,0]};
  const pressed = new Set();
  addEventListener('keydown',event => {
    const key = event.key.length===1 ? event.key.toLowerCase() : event.key;
    if (outside && Object.hasOwn(movement,key) && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault();
      pressed.add(key);
    }
  });
  addEventListener('keyup',event => pressed.delete(event.key.length===1 ? event.key.toLowerCase() : event.key));
  const joystick = byId('joystick');
  const stick = new T.Vector2();
  let stickPointer = null;
  function moveStick(event) {
    const bounds = joystick.getBoundingClientRect();
    stick.set((event.clientX-bounds.left-bounds.width/2)/39,(bounds.top+bounds.height/2-event.clientY)/39);
    stick.clampLength(0,1);
    joystick.firstElementChild.style.transform = 'translate('+stick.x*39+'px,'+-stick.y*39+'px)';
  }
  function stopInput() {
    pressed.clear();
    stick.set(0,0);
    stickPointer = null;
    joystick.firstElementChild.style.transform = '';
  }
  joystick.addEventListener('pointerdown',event => {
    if (stickPointer !== null) return;
    stickPointer = event.pointerId;
    joystick.setPointerCapture(stickPointer);
    moveStick(event);
  });
  joystick.addEventListener('pointermove',event => { if(event.pointerId===stickPointer) moveStick(event); });
  joystick.addEventListener('lostpointercapture',event => {
    if (event.pointerId !== stickPointer) return;
    stickPointer = null;
    stick.set(0,0);
    joystick.firstElementChild.style.transform = '';
  });
  addEventListener('blur',stopInput);

  enterCity = () => switchView(true);
  leaveCity = () => switchView(false);
  function switchView(walk) {
    outside = walk;
    byId('city').hidden = !walk;
    byId('closet').hidden = walk;
    document.querySelector('header').hidden = walk;
    (walk ? cityView : closetView).append(renderer.domElement);
    (walk ? city : closet).add(figure.root);
    (walk ? byId('back') : byId('outside')).focus();
    figure.root.rotation.y = walk ? Math.PI : spin;
    phase = strength = 0;
    stopInput();
    resize();
  }
  function resize() {
    const view = outside ? cityView : closetView;
    const {clientWidth:w,clientHeight:h} = view;
    if (!w || !h) return;
    camera.aspect = w/h;
    camera.updateProjectionMatrix();
    renderer.setSize(w,h,false);
  }
  const observer = new ResizeObserver(resize);
  observer.observe(closetView);
  observer.observe(cityView);
  resize();

  const direction = new T.Vector2(), intent = new T.Vector2();
  let previous = performance.now();
  renderer.setAnimationLoop(now => {
    const dt = Math.min(.05,Math.max(0,(now-previous)/1000));
    previous = now;
    if (outside) {
      intent.copy(stick);
      for (const key of pressed) {
        intent.x += movement[key][0];
        intent.y += movement[key][1];
      }
      intent.clampLength(0,1);
      direction.set(Math.cos(yaw)*intent.x-Math.sin(yaw)*intent.y,
        -Math.sin(yaw)*intent.x-Math.cos(yaw)*intent.y);
      const dx = direction.x*dt*3.4, dz = direction.y*dt*3.4;
      const x = position.x, z = position.y;
      if (allowed(x+dx,z)) position.x += dx;
      if (allowed(position.x,z+dz)) position.y += dz;
      const distance = Math.hypot(position.x-x,position.y-z);
      if (direction.lengthSq()>.0001) {
        const target = Math.atan2(direction.x,direction.y);
        const angle = target-figure.root.rotation.y;
        figure.root.rotation.y += Math.atan2(Math.sin(angle),Math.cos(angle))*Math.min(1,dt*12);
      }
      strength += ((distance>0 ? Math.min(1,intent.length()) : 0)-strength)*Math.min(1,dt*12);
      phase += distance*4.1;
      figure.pose(phase,strength);
      figure.root.position.x = position.x;
      figure.root.position.z = position.y;
      figure.root.position.y = .018;
      contact.position.x = position.x;
      contact.position.z = position.y;
      const offsetX = Math.sin(yaw)*Math.cos(pitch);
      const offsetZ = Math.cos(yaw)*Math.cos(pitch);
      let radius = .7;
      while (radius < 5.7 && allowed(position.x+offsetX*(radius+.25), position.y+offsetZ*(radius+.25))) {
        radius += .25;
      }
      camera.position.set(position.x+offsetX*radius,1.56+radius*Math.sin(pitch),position.y+offsetZ*radius);
      camera.lookAt(position.x,1.38,position.y);
      renderer.render(city,camera);
    } else {
      if (!isDragging() && !motion.matches) spin += dt*.32;
      figure.pose(0,0);
      figure.root.position.set(0,.05,0);
      figure.root.rotation.y = spin;
      camera.position.set(0,1.67,Math.max(4.80,2.10/camera.aspect));
      camera.lookAt(0,1.34,0);
      renderer.render(closet,camera);
    }
  });
}

try { start(); } catch (error) {
  console.error(error);
  byId('graphics-error').hidden = false;
  byId('outside').disabled = true;
}

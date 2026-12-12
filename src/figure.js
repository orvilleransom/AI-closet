import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {catalog} from './catalog.js';

const geometry = new Map();
export function box(parent, color, x,y,z,w,h,d,r=.05) {
  const key = [w,h,d,r].join(',');
  if (!geometry.has(key)) geometry.set(key, r ? new RoundedBoxGeometry(w,h,d,2,r) : new T.BoxGeometry(w,h,d));
  return mesh(parent, geometry.get(key), color,x,y,z);
}
const materials = new Map();
function mesh(parent, geo, color, x,y,z) {
  if (!materials.has(color)) materials.set(color,new T.MeshStandardMaterial({color,roughness:.82}));
  const result = new T.Mesh(geo,materials.get(color));
  result.position.set(x,y,z);
  result.castShadow = true;
  result.receiveShadow = true;
  parent.add(result);
  return result;
}
const ball = new T.SphereGeometry(1,24,16);
function oval(parent,color,x,y,z,w,h,d) {
  const result = mesh(parent,ball,color,x,y,z);
  result.scale.set(w,h,d);
  return result;
}
export function cylinder(parent,color,x,y,z,radius,height,top=radius) {
  const key = ['cylinder',radius,height,top].join(',');
  if (!geometry.has(key)) geometry.set(key,new T.CylinderGeometry(top,radius,height,24));
  return mesh(parent,geometry.get(key),color,x,y,z);
}
function pivot(parent,x,y,z) {
  const group = new T.Group();
  group.position.set(x,y,z);
  parent.add(group);
  return group;
}

export function createFigure() {
  const root = new T.Group();
  const skin = '#bf825f', hair = '#302539', base = '#ded2df';
  box(root,base,0,1.44,0,.65,.68,.37,.16);
  cylinder(root,skin,0,1.86,0,.125,.24);
  oval(root,skin,0,2.17,0,.34,.39,.3);
  oval(root,hair,0,2.34,-.065,.347,.265,.29);
  oval(root,hair,-.19,2.38,.13,.17,.17,.17).rotation.z = -.38;
  oval(root,hair,.02,2.63,-.04,.152,.137,.14);
  for (const side of [-1,1]) {
    oval(root,skin,side*.325,2.16,0,.064,.082,.07);
    oval(root,'#302539',side*.118,2.18,.282,.026,.037,.017);
    oval(root,'#e4a088',side*.187,2.105,.251,.041,.021,.02);
  }
  oval(root,'#a56351',0,2.12,.296,.05,.035,.035);
  oval(root,'#733f43',0,2.043,.274,.06,.014,.015);
  const arms = [-1,1].map(side => {
    const arm = pivot(root,side*.382,1.68,0);
    arm.rotation.z = side * .13;
    box(arm,skin,0,-.315,0,.18,.68,.185,.083);
    return arm;
  });
  const legs = [-1,1].map(side => {
    const leg = pivot(root,side*.167,1.15,0);
    box(leg,base,0,-.53,0,.235,1.05,.25,.09);
    box(leg,skin,0,-1.07,.068,.24,.15,.38,.067);
    return leg;
  });
  const holders = [root,...arms,...legs].map(parent => pivot(parent,0,0,0));
  const [body,leftArm,rightArm,leftLeg,rightLeg] = holders;
  const loader = new GLTFLoader();
  let revision = 0;
  function wear(ids) {
    const render = ++revision;
    holders.forEach(holder => holder.clear());
    for (const id of ids) {
      const item = catalog.find(entry => entry.id === id);
      if (!item) continue;
      const {shape, color, group, model} = item;
      if (model) {
        const garment = pivot(body,0,0,0);
        loader.load(model, ({scene}) => { if (render === revision) garment.add(scene); }, undefined,
          () => { if (render === revision) procedural(); });
      } else procedural();

      function procedural() {
        if (group === 'onesie') {
          const trim = shape === 'dino' ? '#ffdc86' : '#fff0db';
          box(body,color,0,1.42,0,.735,.82,.46,.145);
          oval(body,trim,0,1.41,.212,.22,.31,.047);
          for (const y of [1.3,1.44,1.58]) oval(body,color,0,y,.257,.024,.024,.013);
          oval(body,color,0,1.8,-.19,.32,.215,.19);
          for (const arm of [leftArm,rightArm]) {
            box(arm,color,0,-.28,0,.255,.64,.265,.08);
            cylinder(arm,trim,0,-.58,0,.136,.075);
          }
          for (const leg of [leftLeg,rightLeg]) {
            box(leg,color,0,-.46,0,.33,1.045,.35,.085);
            cylinder(leg,trim,0,-.93,0,.179,.085);
          }
          if (shape === 'dino') {
            for (let i=0;i<5;i++) {
              cylinder(body,trim,0,1.88-i*.18,i<2?-.36:-.26,.095,.2,0).rotation.x=-1.15;
            }
            cylinder(body,color,0,1.03,-.37,.145,.5,.026).rotation.x=-1.9;
          } else {
            const bunny = shape === 'bunny';
            oval(body,trim,0,1.12,-.24,.135,.135,.135);
            for (const side of [-1,1]) {
              const ear = pivot(body,side*.288,1.9,-.19);
              ear.rotation.z = -side*(bunny ? .35 : .65);
              const h = bunny ? .21 : .106;
              oval(ear,color,0,h*.55,0,.098,h,.067);
              oval(ear,trim,0,h*.55,.045,.061,h*.72,.026);
            }
          }
        }
        if (group === 'top') {
          const roomy = ['hoodie','jacket','sweater'].includes(shape);
          box(body,color,0,1.46,0,roomy?.76:.69,.71,roomy?.46:.405,.14);
          const length = shape === 'tank' ? .095 : shape === 'tee' || shape === 'dress' ? .24 : .59;
          for (const arm of [leftArm,rightArm]) box(arm,color,0,-length/2,0,.232,length,.24,.065);
          if (shape === 'hoodie') {
            oval(body,color,0,1.81,-.18,.28,.19,.16);
            box(body,'#eee3dd',-.065,1.58,.246,.015,.23,.014);
            box(body,'#eee3dd',.065,1.58,.246,.015,.23,.014);
            box(body,color,0,1.275,.239,.33,.15,.043);
          }
          if (shape === 'jacket') {
            box(body,'#ede7dc',0,1.48,.23,.115,.63,.018);
            for (const side of [-1,1]) box(body,'#4b3d49',side*.22,1.35,.233,.16,.023,.02);
          }
          if (shape === 'dress') cylinder(body,color,0,1.05,0,.49,.48,.315);
          if (shape === 'tee') box(body,'#fff1dc',.16,1.56,.207,.101,.075,.016);
        }
        if (group === 'bottom') {
          if (shape === 'skirt') cylinder(body,color,0,1.02,0,.48,.49,.33);
          else {
            const length = shape === 'shorts' ? .5 : .99;
            box(body,color,0,1.135,0,.655,.21,.37,.085);
            for (const leg of [leftLeg,rightLeg]) box(leg,color,0,-length/2,0,.305,length,.315,.08);
          }
        }
        if (group === 'shoes') for (const leg of [leftLeg,rightLeg]) {
          const height = {boots:.35,hightops:.285,sneakers:.196,sandals:.107}[shape];
          box(leg,'#f5e8d6',0,-1.105,.087,.295,.081,.44,.035);
          box(leg,color,0,-1.05+(height-.196)/2,.073,.28,height,.414,.065);
          if (shape === 'sandals') box(leg,color,0,-1.013,.15,.288,.093,.09,.025);
          if (['sneakers','hightops'].includes(shape)) for (const z of [.105,.15,.195]) {
            box(leg,'#fff6e8',0,-.989,z,.143,.02,.022,.009);
          }
        }
        if (shape === 'cap') {
          oval(body,color,0,2.45,-.015,.366,.211,.313);
          box(body,color,0,2.375,.275,.54,.055,.42,.027);
        }
        if (shape === 'beanie') {
          oval(body,color,0,2.47,-.024,.357,.24,.316);
          cylinder(body,color,0,2.393,-.019,.346,.114,.352).scale.z = .9;
          oval(body,color,0,2.745,-.03,.084,.081,.085);
        }
        if (shape === 'glasses') {
          for (const side of [-1,1]) box(body,color,side*.134,2.168,.295,.222,.135,.092,.04);
          box(body,color,0,2.175,.329,.115,.026,.025,.011);
        }
        if (shape === 'backpack') {
          box(body,color,0,1.474,-.317,.49,.59,.32,.105);
          box(body,'#e8ae92',0,1.361,-.483,.328,.205,.053,.024);
          for (const side of [-1,1]) box(body,color,side*.234,1.49,.219,.046,.58,.046,.019);
        }
      }
    }
  }
  function pose(phase, strength) {
    const swing = Math.sin(phase)*strength*.63;
    legs[0].rotation.x = swing;
    legs[1].rotation.x = -swing;
    arms[0].rotation.x = -swing*.72;
    arms[1].rotation.x = swing*.72;
    root.position.y = Math.abs(Math.sin(phase))*strength*.05;
  }
  return {root, wear, pose};
}

import {box,cylinder} from './figure.js';

export function makeTown(scene) {
  const obstacles = [];
  box(scene,'#6b6980',0,-.13,0,54,.22,54,0);
  const blocks = [-15,0,15];
  const palettes = [['#d5a393','#aa7a78'],['#b6a4cb','#7c719c'],['#edc394','#ac7d67'],['#a4b9a9','#698f87']];
  for (const x of blocks) for (const z of blocks) {
    box(scene,'#ded3d2',x,-.045,z,11,.2,11,.07);
    if (x === 0 && z === 0) {
      box(scene,'#a0b292',x,.061,z,8.7,.042,8.7,.16);
      box(scene,'#ead1b5',x,.09,z,2.1,.025,8.7,.06);
      box(scene,'#ead1b5',x,.09,z,8.7,.025,1.4,.06);
      const basin = cylinder(scene,'#dedbe9',0,.18,0,1.04,.3);
      basin.receiveShadow = true;
      cylinder(scene,'#83bec3',0,.34,0,.82,.035);
      cylinder(scene,'#ece5ee',0,.51,0,.17,.52,.105);
      obstacles.push({x:0,z:0,w:2.1,d:2.1});
      for (const dx of [-3,3]) for (const dz of [-3,3]) tree(x+dx,z+dz);
    } else {
      for (const offset of [-2.4,2.4]) {
        const bx=x+offset, h=3.6+((x+z+offset+35)%6)*.48;
        const [wall,trim] = palettes[(blocks.indexOf(x)+blocks.indexOf(z)+(offset>0?1:0))%palettes.length];
        box(scene,wall,bx,h/2,z,4.35,h,6.25,.11);
        box(scene,trim,bx,h,z,4.5,.24,6.43,.07);
        for(let y=1.14;y<h-.4;y+=.92) for(const dx of [-1.31,0,1.31]) {
          box(scene,'#f5e2cf',bx+dx,y,z+3.131,.78,.65,.069,.036);
          box(scene,'#718198',bx+dx,y+.025,z+3.174,.62,.51,.027,.024);
        }
        box(scene,'#675976',bx,.49,z+3.15,1.0,.92,.115,.052);
        if (x===0 && z===-15 && offset>0) {
          box(scene,'#687681',bx,.8,z+3.24,2.55,1.28,.16,.065);
          box(scene,'#e2aeb7',bx,1.62,z+3.45,3.15,.21,.7,.065);
        }
        obstacles.push({x:bx,z,w:4.51,d:6.44});
      }
      tree(x-3.9,z+4.42);
      tree(x+3.9,z+4.42);
    }
  }
  for(const axis of [-7.5,7.5]) {
    for(let p=-20;p<=20;p+=2) {
      box(scene,'#d8bd9f',axis,-.014,p,.08,.012,.78,0);
      box(scene,'#d8bd9f',p,-.014,axis,.78,.012,.08,0);
    }
    for(const center of [-15,0,15]) for(let i=-1.5;i<=1.5;i+=.6) {
      box(scene,'#ede3e0',axis+i,-.009,center+4.5,.28,.013,1.15,0);
      box(scene,'#ede3e0',center+4.5,-.009,axis+i,1.15,.013,.28,0);
    }
  }
  function tree(x,z) {
    cylinder(scene,'#826450',x,.61,z,.13,1.16,.09);
    cylinder(scene,'#789378',x,1.47,z,.67,1.13,.24);
    cylinder(scene,'#9ab090',x,1.94,z,.55,.97,.035);
    obstacles.push({x,z,w:.37,d:.37});
  }
  return (x,z) => Math.abs(x)<24 && Math.abs(z)<24 &&
    !obstacles.some(rect => Math.abs(x-rect.x)<rect.w/2+.31 && Math.abs(z-rect.z)<rect.d/2+.31);
}

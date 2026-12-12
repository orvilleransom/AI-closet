import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

export const underlayers = {
  top: {shape:'tank',color:'#eee5dc'},
  bottom: {shape:'shorts',color:'#49464e'},
  shoes: {shape:'socks',color:'#e8e3dc'},
};
export const shapes = new Set('tee sleeve hoodie jacket tank sweater jeans trousers chinos shorts joggers skirt sneakers boots sandals hightops socks cap beanie glasses backpack bear bunny dino dress'.split(' '));
export const baseSlots = {sweater:'top',pants:'bottom',shoes:'shoes'};

export function outfitLayers(items) {
  const occupied = new Set(items.flatMap(item => item.slots));
  return [...items, ...Object.entries(underlayers)
    .filter(([slot]) => !occupied.has(slot)).map(([slot,item]) => ({...item,id:'base-'+slot,slots:[slot]}))];
}

const smooth = (a,b,x) => T.MathUtils.smoothstep(x,a,b);
const pair = (a,b,w) => [[a,1-w],[b,w]];
const upper = ({y}) => y < 1.14 ? pair('pelvis','spine',smooth(.98,1.17,y)) : pair('spine','chest',smooth(1.15,1.41,y));
function arm(p, s) {
  if (p.y < 1.09) return pair('forearm'+s,'hand'+s,1-smooth(.932,.995,p.y));
  if (p.y < 1.28) return pair('forearm'+s,'upper_arm'+s,smooth(1.134,1.267,p.y));
  return pair('upper_arm'+s,'clavicle'+s,smooth(1.35,1.485,p.y)*.36);
}
function leg(p,s) {
  if (p.y > .69) return pair('thigh'+s,'pelvis',smooth(.77,.98,p.y));
  if (p.y > .25) return pair('shin'+s,'thigh'+s,smooth(.43,.575,p.y));
  return pair('foot'+s,'shin'+s,smooth(.063,.139,p.y));
}
const rigid = name => () => [[name,1]];

// Rings are cut in the avatar's rest coordinates (metres, front = +Z).
function shell(rows,{sides=28,gap=0,fold=0,cut=0,neck=0}={}) {
  const xyz=[], idx=[];
  rows.forEach(([y,x,z,w,d], row) => {
    for(let i=0;i<=sides;i++) {
      const a=gap+(2*Math.PI-2*gap)*i/sides;
      const ripple=fold*Math.sin(row*1.9+a*5)*Math.sin(Math.PI*row/(rows.length-1));
      const armhole=cut*Math.pow(Math.abs(Math.sin(a)),4)*smooth(1.28,1.49,y);
      const scoop=neck*Math.max(0,Math.cos(a))*smooth(1.425,1.495,y);
      xyz.push(x+(w+ripple)*Math.sin(a), y-armhole-scoop, z+(d+ripple)*Math.cos(a));
      if (row && i) {
        const j=row*(sides+1)+i;
        idx.push(j-sides-2,j-sides-1,j,j-sides-2,j,j-1);
      }
    }
  });
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  if (!gap) {
    const n=geo.attributes.normal;
    for(let r=0;r<rows.length;r++) {
      const a=r*(sides+1), b=a+sides;
      const v=new T.Vector3().fromBufferAttribute(n,a).add(new T.Vector3().fromBufferAttribute(n,b)).normalize();
      n.setXYZ(a,v.x,v.y,v.z);
      n.setXYZ(b,v.x,v.y,v.z);
    }
  }
  return geo;
}

const torso = [[.965,0,-.013,.179,.120],[1.00,0,-.012,.186,.124],[1.07,0,-.011,.181,.122],
  [1.17,0,-.011,.185,.122],[1.29,0,-.010,.197,.130],[1.37,0,-.010,.203,.124],
  [1.426,0,-.010,.194,.107],[1.461,0,-.008,.163,.091],[1.49,0,-.007,.091,.070],[1.499,0,-.006,.069,.061]];
const sleeve = [[.968,.310,.043,.039,.037],[.993,.307,.037,.046,.043],[1.026,.300,.026,.052,.048],
  [1.081,.290,.016,.050,.047],[1.143,.277,.006,.050,.047],[1.198,.270,.005,.054,.050],
  [1.245,.256,.002,.054,.051],[1.295,.238,.000,.059,.059],[1.340,.220,-.006,.064,.063],
  [1.390,.201,-.007,.065,.066],[1.426,.179,-.007,.058,.060],[1.452,.158,-.007,.048,.048]];
const waist = [[.831,0,-.018,.160,.093],[.886,0,-.018,.179,.108],[.926,0,-.015,.176,.108],[.975,0,-.010,.162,.101],[1.008,0,-.010,.159,.096]];
const legs = [[.083,.126,-.009,.047,.049],[.120,.126,-.010,.049,.052],[.16,.123,-.015,.050,.052],
  [.25,.122,-.019,.052,.056],[.36,.118,-.020,.060,.059],[.47,.115,.003,.064,.062],
  [.52,.114,.006,.065,.065],[.59,.111,-.009,.073,.075],[.68,.107,-.016,.081,.087],
  [.77,.101,-.018,.091,.093],[.85,.095,-.020,.094,.094],[.929,.088,-.017,.089,.087]];
const sizeRows=(rows,spread,side=1) => rows.map(([y,x,z,w,d])=>[y,x*side,z,w*spread,d*spread]);

function builder(skeleton) {
  const batches=new Map(), group=new T.Group();
  const index=new Map(skeleton.bones.map((bone,i)=>[bone.name.replace(/\./g,''),i]));
  function add(geo,color,weights,roughness=.84) {
    const coord=geo.attributes.position, ids=[], mixes=[], p=new T.Vector3();
    for(let i=0;i<coord.count;i++) {
      const influences=weights(p.fromBufferAttribute(coord,i));
      for(let j=0;j<4;j++) {
        const [joint,weight]=influences[j]??['pelvis',0];
        const n=index.get(joint);
        if(n===undefined) throw Error('Missing avatar joint '+joint);
        ids.push(n);
        mixes.push(weight);
      }
    }
    geo.setAttribute('skinIndex',new T.Uint16BufferAttribute(ids,4));
    geo.setAttribute('skinWeight',new T.Float32BufferAttribute(mixes,4));
    geo.deleteAttribute('uv');
    const key=color+'|'+roughness;
    if(!batches.has(key)) batches.set(key,[]);
    batches.get(key).push(geo);
  }
  function oval(color,x,y,z,w,h,d,weights,angle=0,roughness=.84) {
    const geo=new T.SphereGeometry(1,14,9).scale(w,h,d).rotateZ(angle).translate(x,y,z);
    add(geo,color,weights,roughness);
  }
  function strip(color,points,width,weights) {
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
    add(new T.TubeGeometry(curve,Math.max(6,points.length*3),width,5),color,weights);
  }
  function finish() {
    for (const [key,parts] of batches) {
      const [color,roughness]=key.split('|');
      const geo=mergeGeometries(parts);
      parts.forEach(part=>part.dispose());
      const mesh=new T.SkinnedMesh(geo,new T.MeshStandardMaterial({color,roughness:Number(roughness),side:T.DoubleSide}));
      mesh.bind(skeleton,new T.Matrix4());
      mesh.frustumCulled=false;
      mesh.castShadow=true;
      mesh.receiveShadow=true;
      group.add(mesh);
    }
    return group;
  }
  return {add,oval,strip,finish};
}

function top(b,shape,color,trim,spread=1) {
  const ribbed=['hoodie','sweater','jacket'].includes(shape);
  const mult=spread*(ribbed?1.08:1);
  const body=sizeRows(torso,mult);
  if(shape==='tank') {
    // A deep side scoop leaves the clavicle straps and the full arm visible.
    b.add(shell(body,{cut:.16,neck:.065}),color,upper);
  } else {
    b.add(shell(body,{gap:shape==='jacket'?.36:0,fold:ribbed?.004:.002,neck:shape==='hoodie'?0:.028}),color,upper);
    for(const side of [-1,1]) {
      const s=side>0?'L':'R';
      const fit=sizeRows(shape==='tee'?sleeve.slice(6):sleeve,mult,side);
      const weight=p=>arm(p,s);
      b.add(shell(fit,{sides:20,fold:.003}),color,weight);
      b.add(shell([fit[0],[fit[0][0]+.017,...fit[0].slice(1)]],{sides:20}),trim,weight);
    }
  }
  if(ribbed && shape!=='jacket') {
    b.add(shell([body[0],[.998,...body[0].slice(1)]],{fold:.001}),trim,upper);
    b.add(shell([[1.480,0,-.007,.085,.069],[1.502,0,-.007,.068,.061]]),trim,upper);
  }
  if(shape==='hoodie') {
    b.add(shell([[1.345,0,-.146,.053,.036],[1.388,0,-.144,.107,.070],
      [1.458,0,-.128,.118,.076],[1.532,0,-.094,.103,.059]],{gap:.8}),color,upper);
    b.strip(trim,[[-.085,1.522,-.065],[0,1.528,-.155],[.085,1.522,-.065]],.005,upper);
    const patch=new T.BufferGeometry();
    patch.setAttribute('position',new T.Float32BufferAttribute([
      -.075,1.130,.129,.075,1.130,.129,.112,1.070,.113,.101,1.042,.116,
      0,1.041,.138,-.101,1.042,.116,-.112,1.070,.113,0,1.088,.145,
    ],3));
    patch.setIndex(Array.from({length:7},(_,i)=>[7,i,(i+1)%7]).flat());
    patch.computeVertexNormals();
    b.add(patch,trim,upper);
    for(const s of [-1,1]) b.strip(trim,[[s*.039,1.472,.050],[s*.049,1.383,.106],[s*.052,1.350,.117]],.0024,upper);
  }
  if(shape==='jacket') {
    for(const s of [-1,1]) {
      b.strip(trim,[[s*.030,1.495,.057],[s*.070,1.441,.116],[s*.070,1.315,.142],[s*.074,1.007,.128]],.007,upper);
      b.oval(trim,s*.067,1.454,.080,.037,.051,.017,upper,s*.47);
    }
  }
  if(shape==='sweater') {
    for(let i=-6;i<=6;i++) {
      const x=i*.022;
      b.strip(trim,[[x,1.01,.121*Math.sqrt(1-(x/.198)**2)],[x,1.21,.120*Math.sqrt(1-(x/.198)**2)],[x,1.38,.118*Math.sqrt(1-(x/.198)**2)]],.0014,upper);
    }
  }
}

function bottoms(b,shape,color,trim,detailsOnly=false) {
  const short=shape==='shorts', jogging=shape==='joggers', denim=shape==='jeans';
  const wide=jogging?1.10:denim?1.025:1.075;
  if(!detailsOnly) b.add(shell(sizeRows(waist,wide),{fold:.002}),color,rigid('pelvis'));
  if(!detailsOnly) b.add(shell(sizeRows([[.978,...waist.at(-1).slice(1)],[1.010,...waist.at(-1).slice(1)]],wide*1.015)),trim,rigid('pelvis'));
  for(const sign of [-1,1]) {
    const s=sign>0?'L':'R';
    const rows=sizeRows(short?legs.slice(8):legs,wide,sign);
    if(jogging) {
      rows[0][3]*=.83;
      rows[0][4]*=.85;
    }
    const weight=p=>leg(p,s);
    if(!detailsOnly) b.add(shell(rows,{sides:24,fold:jogging?.005:.0025}),color,weight);
    if(!detailsOnly || jogging) {
      if(detailsOnly) {
        rows[0][3]=.043;
        rows[0][4]=.049;
      }
      b.add(shell([rows[0],[rows[0][0]+.019,...rows[0].slice(1)]],{sides:24}),trim,weight);
    }
    if(denim && !detailsOnly) {
      b.strip(trim,rows.map(([y,x,z,w])=>[x+sign*w,y,z]),.0018,weight);
    }
  }
  if(jogging) b.strip(trim,[[-.032,.990,.113],[0,.981,.120],[.019,.953,.120]],.003,rigid('pelvis'));
}

function skirt(b,color,dress) {
  const rows=dress?[[.584,0,-.008,.255,.166],[.72,0,-.007,.212,.153],
    [.88,0,-.011,.187,.129],[1.015,0,-.010,.176,.122]]:
    [[.642,0,-.008,.244,.155],[.76,0,-.008,.217,.147],[.906,0,-.012,.192,.126],[1.005,0,-.009,.166,.104]];
  b.add(shell(rows,{fold:.007}),color,p=>pair('pelvis',p.x>=0?'thighL':'thighR',(1-smooth(.58,.98,p.y))*.43*smooth(0,.13,Math.abs(p.x))));
}

function footwear(b,shape,color,trim) {
  for(const sign of [-1,1]) {
    const s=sign>0?'L':'R', weight=rigid('foot'+s), x=sign*.135;
    if(shape==='socks') {
      b.oval(color,x,.043,.066,.048,.039,.119,weight);
      b.add(shell([[.045,x,-.010,.047,.048],[.134,sign*.125,-.010,.052,.052]],{sides:20}),color,p=>leg(p,s));
      continue;
    }
    b.oval('#d6c9bb',x,.017,.065,.061,.017,.144,weight);
    if(shape==='sandals') {
      for(const z of [.021,.084,.123]) b.strip(color,[[x-.052,.030,z],[x-.029,.064,z],[x+.024,.065,z],[x+.052,.030,z]],.009,weight);
      continue;
    }
    b.oval(color,x,.051,.064,.057,.043,.140,weight);
    if(shape==='boots'||shape==='hightops') {
      const end=shape==='boots'?.213:.145;
      const width=shape==='boots'?.078:.067;
      b.add(shell([[.039,x,-.016,.054,.066],[.090,x,-.013,width,.065],[end,sign*.126,-.014,width,.070]],{sides:22}),color,p=>leg(p,s));
      b.add(shell([[end-.017,sign*.126,-.014,width+.002,.072],[end,sign*.126,-.014,width+.001,.071]],{sides:22}),trim,p=>leg(p,s));
    }
    for(let i=0;i<4;i++) {
      const z=.025+i*.020;
      b.strip(shape==='boots'?trim:'#f3ece1',[[x-.025,.094,z],[x,.099,z+.003],[x+.025,.091,z+.008]],.0028,weight);
    }
  }
}

export function makeGarment(item,skeleton,{detailsOnly=false}={}) {
  const {shape,color}=item;
  if(!shapes.has(shape)) throw Error('Unknown wardrobe shape '+shape);
  const b=builder(skeleton), trim='#'+new T.Color(color).multiplyScalar(.72).getHexString(), head=rigid('head');
  if(['tee','sleeve','hoodie','jacket','tank','sweater'].includes(shape)) {
    if(shape==='jacket') top(b,'tee','#e7ddd2','#cdc1b5');
    top(b,shape,color,trim);
  } else if(['jeans','trousers','chinos','shorts','joggers'].includes(shape)) bottoms(b,shape,color,trim,detailsOnly);
  else if(shape==='skirt'||shape==='dress') {
    if(shape==='dress') top(b,'tank',color,trim);
    skirt(b,color,shape==='dress');
  } else if(['sneakers','boots','sandals','hightops','socks'].includes(shape)) footwear(b,shape,color,trim);
  else if(shape==='cap'||shape==='beanie') {
    b.oval(color,0,1.764,-.014,.133,.087,.127,head);
    if(shape==='cap') b.oval(trim,0,1.724,.121,.114,.011,.102,head);
    else b.add(shell([[1.708,0,-.011,.125,.122],[1.740,0,-.011,.130,.127]]),trim,head);
  } else if(shape==='glasses') {
    for(const s of [-1,1]) {
      b.oval(color,s*.042,1.629,.094,.041,.023,.009,head,0,.32);
      b.strip(color,[[s*.075,1.636,.093],[s*.097,1.632,.028]],.0034,head);
    }
    b.strip(color,[[-.018,1.637,.100],[0,1.641,.105],[.018,1.637,.100]],.0038,head);
  } else if(shape==='backpack') {
    b.oval(color,0,1.215,-.176,.130,.175,.082,upper);
    b.oval(trim,0,1.157,-.238,.095,.071,.028,upper);
    for(const s of [-1,1]) b.strip(trim,[[s*.084,1.096,.090],[s*.116,1.259,.115],[s*.108,1.435,.032],[s*.105,1.397,-.149]],.012,upper);
  } else {
    top(b,'sleeve',color,trim,1.16);
    bottoms(b,'joggers',color,trim);
    b.add(shell([[1.505,0,-.004,.115,.120],[1.58,0,-.012,.138,.126],
      [1.70,0,-.016,.139,.128],[1.78,0,-.017,.127,.119],[1.834,0,-.019,.051,.058]],{gap:.81}),color,head);
    b.oval(color,0,1.790,-.024,.129,.065,.125,head);
    if(shape==='bear'||shape==='bunny') for(const s of [-1,1]) {
      const bunny=shape==='bunny';
      b.oval(color,s*.091,bunny?1.915:1.845,-.020,bunny?.034:.048,bunny?.109:.051,.026,head,-s*.16);
      if(bunny) b.oval(trim,s*.094,1.923,.002,.015,.077,.007,head,-s*.16);
    }
    if(shape==='dino') {
      for(let i=0;i<5;i++) b.oval(trim,0,1.37+i*.103,-.179+i*.007,.021,.036,.049,i>1?head:upper);
      b.oval(color,0,.865,-.242,.048,.046,.162,rigid('pelvis'));
    }
  }
  const group=b.finish();
  group.name=item.id;
  return group;
}

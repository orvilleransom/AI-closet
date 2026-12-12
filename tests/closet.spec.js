import {test,expect} from '@playwright/test';
import {mkdir} from 'node:fs/promises';

test('renders and rotates, equips and persists an item, then walks around town', async ({page,context}, info) => {
  const errors = [];
  page.on('pageerror',error => errors.push(error.message));
  await page.goto('./?inspect');
  await expect(page.getByRole('heading',{name:'Dress up'})).toBeVisible();
  const stage = page.locator('#closet-view canvas');
  await expect(stage).toBeVisible();
  await expect(page.locator('#closet-view')).toHaveAttribute('data-figure','avatar');
  const inspect=()=>page.evaluate(()=>window.closetFigure());
  const beforeClothes=await inspect();
  expect(beforeClothes.visible).toEqual(expect.arrayContaining(['tee-petal','jeans-indigo','sneakers-cream']));
  expect(beforeClothes.triangles).toBeLessThan(80000);
  expect(beforeClothes.models.every(mesh=>mesh.skinned)).toBeTruthy();
  await expect(page.getByRole('alert')).toBeHidden();
  await expect.poll(async ()=>(await inspect()).rotation).not.toEqual(beforeClothes.rotation);

  const tile = page.getByRole('button',{name:'Hoodie Sage'});
  await tile.click();
  await expect(tile).toHaveAttribute('aria-pressed','true');
  expect((await inspect()).visible).toContain('hoodie-sage');
  expect((await inspect()).visible).not.toContain('tee-petal');
  for(const [tab,name,id,old] of [
    ['Bottoms','Joggers Moss','joggers-moss','jeans-indigo'],
    ['Shoes','Boots Ink','boots-ink','sneakers-cream'],
    ['Hats / Extras','Cap Indigo','cap-indigo',null],
  ]) {
    await page.getByRole('tab',{name:tab}).click();
    await page.getByRole('button',{name}).click();
    const dressed=await inspect();
    expect(dressed.visible).toContain(id);
    expect(dressed.models.some(mesh=>mesh.id===id && mesh.skinned)).toBeTruthy();
    if(old) expect(dressed.visible).not.toContain(old);
  }
  await page.reload();
  await expect(page.locator('#closet-view')).toHaveAttribute('data-figure','avatar');
  expect((await inspect()).visible).toEqual(expect.arrayContaining(['hoodie-sage','joggers-moss','boots-ink','cap-indigo']));
  await expect(tile).toHaveAttribute('aria-pressed','true');
  const shots = process.env.AI_CLOSET_SHOTS;
  if (shots) {
    await mkdir(shots,{recursive:true});
    await page.screenshot({scale:'css',path:shots+'/'+info.project.name+'-closet.png'});
  }

  await page.getByRole('button',{name:'Go outside'}).click();
  const street = page.locator('#city-view canvas');
  await expect(street).toBeVisible();
  await page.waitForTimeout(250);
  const idle=await inspect();
  if (info.project.name === 'phone') {
    const stick = await page.locator('#joystick').boundingBox();
    expect(stick).toBeTruthy();
    const cdp = await context.newCDPSession(page);
    const point = {x:stick.x+stick.width/2,y:stick.y+22};
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[point]});
    await expect.poll(async ()=>(await inspect()).gait).not.toEqual(idle.gait);
    await expect.poll(async ()=>(await inspect()).position).not.toEqual(idle.position);
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  } else {
    await page.keyboard.down('w');
    await expect.poll(async ()=>(await inspect()).gait).not.toEqual(idle.gait);
    await expect.poll(async ()=>(await inspect()).position).not.toEqual(idle.position);
    await page.keyboard.up('w');
  }
  await expect.poll(async ()=> {
    const now=(await inspect()).gait;
    return now.every((value,i)=>Math.abs(value-idle.gait[i])<.003);
  }).toBeTruthy();
  if (shots) await page.screenshot({scale:'css',path:shots+'/'+info.project.name+'-city.png'});
  await page.getByRole('button',{name:'Back to closet'}).click();
  await expect(tile).toHaveAttribute('aria-pressed','true');
  expect(errors).toEqual([]);
});

test('an unavailable avatar keeps the closet usable', async ({page}) => {
  await page.route('**/person*.glb*', route=>route.request().resourceType()==='fetch' ? route.abort() : route.continue());
  await page.goto('./?inspect');
  await expect(page.locator('#closet-view')).toHaveAttribute('data-figure','fallback');
  await expect(page.getByRole('status')).toBeHidden();
  const tile=page.getByRole('button',{name:'Hoodie Sage'});
  await tile.click();
  await expect(tile).toHaveAttribute('aria-pressed','true');
  await expect(page.getByRole('alert')).toBeHidden();
});

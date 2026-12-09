import {test,expect} from '@playwright/test';
import {mkdir} from 'node:fs/promises';

test('renders and rotates, equips and persists an item, then walks around town', async ({page,context}, info) => {
  const errors = [];
  page.on('pageerror',error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading',{name:'Dress up'})).toBeVisible();
  const stage = page.locator('#closet-view canvas');
  await expect(stage).toBeVisible();
  await expect(page.getByRole('alert')).toBeHidden();
  const first = await stage.screenshot();
  await page.waitForTimeout(450);
  expect(await stage.screenshot()).not.toEqual(first);

  const tile = page.getByRole('button',{name:'Hoodie Sage'});
  await tile.click();
  await expect(tile).toHaveAttribute('aria-pressed','true');
  await page.reload();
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
  const before = await street.screenshot();
  if (info.project.name === 'phone') {
    const stick = await page.locator('#joystick').boundingBox();
    expect(stick).toBeTruthy();
    const cdp = await context.newCDPSession(page);
    const point = {x:stick.x+stick.width/2,y:stick.y+22};
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[point]});
    await page.waitForTimeout(750);
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  } else {
    await page.keyboard.down('w');
    await page.waitForTimeout(750);
    await page.keyboard.up('w');
  }
  expect(await street.screenshot()).not.toEqual(before);
  if (shots) await page.screenshot({scale:'css',path:shots+'/'+info.project.name+'-city.png'});
  await page.getByRole('button',{name:'Back to closet'}).click();
  await expect(tile).toHaveAttribute('aria-pressed','true');
  expect(errors).toEqual([]);
});

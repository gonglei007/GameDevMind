const {test, expect, screenshot} = require('../helpers.cjs');
const url = '/code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/index.html';

test.beforeEach(async ({page}) => {
  await page.goto(url);
  await expect(page.getByRole('heading', {name:'暗礁航段'})).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.locator('#tower').evaluate(img => img.decode());
});

test('modal keeps keyboard focus, cancel restores the trigger', async ({page}, info) => {
  await page.keyboard.press('Tab');
  await expect(page.locator('#sail')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.locator('#light')).toBeFocused();
  await screenshot(page, info, 'reef', page.locator('main'));
  await page.keyboard.press('Enter');
  await expect(page.locator('#cancel')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.locator('#accept')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.locator('dialog')).not.toBeVisible();
  await expect(page.locator('#light')).toBeFocused();
  await expect(page.locator('#count')).toHaveText('本次提交 0');
  await page.keyboard.press('Space');
  await page.locator('#cancel').click();
  await expect(page.locator('#light')).toBeFocused();
  await expect(page.locator('#fuel')).toHaveText('3 格');
});

test('insufficient fuel still allows sailing and replay', async ({page}) => {
  await page.selectOption('#start', '2');
  await expect(page.locator('#light')).toBeDisabled();
  await expect(page.locator('#hint')).toContainText('还差 1 格');
  await page.locator('#sail').click();
  await expect(page.locator('#status')).toContainText('已直航');
  await expect(page.locator('#fuel')).toHaveText('1 格');
  await page.locator('#again').click();
  await expect(page.locator('#sail')).toBeFocused();
  await expect(page.locator('#fuel')).toHaveText('2 格');
});

test('unknown result keeps the original fuel and resolves once', async ({page}) => {
  await page.check('#delay');
  await page.click('#light');
  await page.click('#accept');
  await expect(page.locator('#sail')).toBeDisabled();
  await expect(page.locator('#start')).toBeDisabled();
  await expect(page.locator('#lookup')).toBeFocused();
  await expect(page.locator('#status')).toContainText('结果未知');
  await expect(page.locator('#fuel')).toHaveText('3 格');
  await page.keyboard.press('Enter');
  await expect(page.locator('#status')).toContainText('搁浅。本局结算 0 分');
  await expect(page.locator('#fuel')).toHaveText('0 格');
  await expect(page.locator('#tower')).toHaveAttribute('src', /\/lit.png$/);
  await page.locator('#tower').evaluate(img => img.decode());
  await expect(page.locator('#count')).toHaveText('本次提交 1');
  await expect(page.locator('#lookup')).toBeHidden();
  await page.click('#again');
  await expect(page.locator('#tower')).toHaveAttribute('src', /\/unlit.png$/);
});

test('double activation with reduced motion commits one light', async ({page}) => {
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.selectOption('#start', '4');
  await page.locator('#light').dblclick();
  await expect(page.locator('#light')).toBeDisabled();
  await expect(page.locator('#status')).toHaveCSS('animation-name','none');
  await expect(page.locator('#status')).toContainText('本段暂存 4 分');
  await expect(page.locator('#fuel')).toHaveText('1 格');
  await expect(page.locator('#count')).toHaveText('本次提交 1');
});

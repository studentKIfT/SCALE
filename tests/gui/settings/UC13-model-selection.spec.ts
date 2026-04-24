import { test, expect } from '@playwright/test';

test('UC13 — user can select each available LLM model', async ({ page }) => {
  await page.goto('/');

  const modelSelect = page.locator('select').first();
  await expect(modelSelect).toBeVisible();

  const options = modelSelect.locator('option');
  const optionCount = await options.count();

  expect(optionCount).toBeGreaterThan(0);

  for (let i = 0; i < optionCount; i++) {
    const value = await options.nth(i).getAttribute('value');
    const label = (await options.nth(i).textContent())?.trim() || '';

    if (!value) continue;

    await modelSelect.selectOption(value);

    await expect(modelSelect).toHaveValue(value);

    if (label) {
      await expect(options.nth(i)).toHaveText(label);
    }
  }
});
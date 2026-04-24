import { test, expect } from '@playwright/test';

test('UC03 — new chat can be created after one request', async ({ page }) => {

  await page.goto('/');

  await page
    .getByPlaceholder('Describe the circuit you want to create...')
    .fill('Generate a low-pass filter circuit');

  await page.getByRole('button', { name: 'Send' }).click();

  await expect(page.getByText('SPICE Code')).toBeVisible({ timeout: 30000 });

  const newChatButton = page.getByRole('button', { name: 'New chat' });
  const generatorTitle = page.getByText('SPICE Circuit Generator');

  await expect(newChatButton).toBeVisible();

  await newChatButton.click();

  await expect(generatorTitle).toBeVisible();
});
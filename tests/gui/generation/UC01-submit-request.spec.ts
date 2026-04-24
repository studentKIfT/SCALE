import { test, expect } from '@playwright/test';

test('UC01 — user can submit a natural-language design request', async ({ page }) => {
  await page.goto('/');

  await page
    .getByPlaceholder('Describe the circuit you want to create...')
    .fill('Generate a low-pass filter circuit');

  await page.getByRole('button', { name: 'Send' }).click();

  await expect(page.getByText(/Generating/i)).toBeVisible();
});
import { test, expect } from '@playwright/test';

test('UC04 — user can refine generated response', async ({ page }) => {
  await page.goto('/');

  const input = page.getByPlaceholder('Describe the circuit you want to create...');
  const sendButton = page.getByRole('button', { name: 'Send' });
  const spiceCode = page.getByText('SPICE Code', { exact: true });

  await input.fill('Generate circuit with 3 resistors');
  await sendButton.click();

  await expect(spiceCode).toBeVisible({ timeout: 30000 });

  const refineButton = page.getByRole('button', { name: 'Refine' });
  await expect(refineButton).toBeVisible();
  await refineButton.click();
  const input2 = page.getByPlaceholder('Add another circuit request...');
  await input2.fill('add one more resistor');
  await sendButton.click();

  await expect(spiceCode).toBeVisible({ timeout: 30000 });
});
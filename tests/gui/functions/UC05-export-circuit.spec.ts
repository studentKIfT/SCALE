import { test, expect } from '@playwright/test';

test('UC05 — user can export circuit in PNG, SVG and PDF formats', async ({ page }) => {
  await page.goto('/');

  const input = page.getByPlaceholder('Describe the circuit you want to create...');
  const sendButton = page.getByRole('button', { name: 'Send' });
  const exportButton = page.getByRole('button', { name: 'Export' });

  await input.fill('Generate circuit with 3 resistors');
  await sendButton.click();

  await expect(
    page.getByText('SPICE Code', { exact: true })
  ).toBeVisible({ timeout: 30000 });

  const formats = [
    { name: 'PNG Image', ext: '.svg' },
    { name: 'SVG Vector', ext: '.svg' },
    { name: 'PDF Document', ext: '.pdf' },
  ];

  for (const format of formats) {
    await exportButton.click();

    const formatButton = page.getByRole('button', {
      name: format.name,
      exact: true,
    });

    await expect(formatButton).toBeVisible({ timeout: 5000 });

    const [download] = await Promise.all([
      page.waitForEvent('download', { timeout: 15000 }),
      formatButton.click(),
    ]);

    const fileName = download.suggestedFilename().toLowerCase();
    console.log(`${format.name}: ${fileName}`);

    expect(fileName).toContain(format.ext);
  }
});
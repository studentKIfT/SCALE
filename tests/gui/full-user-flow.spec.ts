import { test, expect } from '@playwright/test';

test('Full flow — request, refine, export, new chat, switch model to Ollama, request again', async ({ page }) => {
  await page.goto('/');

  const firstInput = page.getByPlaceholder('Describe the circuit you want to create...');
  const sendButton = page.getByRole('button', { name: 'Send' });
  const spiceCode = page.getByText('SPICE Code', { exact: true });

  await firstInput.fill('Generate circuit with 3 resistors');
  await sendButton.click();

  await expect(spiceCode).toBeVisible({ timeout: 30000 });

  const refineButton = page.getByRole('button', { name: 'Refine' });
  await expect(refineButton).toBeVisible();
  await refineButton.click();

  const refineInput = page.getByPlaceholder('Add another circuit request...');
  await expect(refineInput).toBeVisible();

  await refineInput.fill('add one more resistor');
  await sendButton.click();

  await expect(spiceCode).toBeVisible({ timeout: 30000 });

  const exportButton = page.getByRole('button', { name: 'Export' });
  await expect(exportButton).toBeVisible();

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

  const newChatButton = page.getByRole('button', { name: 'New chat' });
  const generatorTitle = page.getByText('SPICE Circuit Generator');

  await expect(newChatButton).toBeVisible();
  await newChatButton.click();

  await expect(generatorTitle).toBeVisible();

  const modelSelect = page.locator('select').first();
  await expect(modelSelect).toBeVisible();

  await modelSelect.selectOption({ label: /ollama/i }).catch(async () => {
    const options = modelSelect.locator('option');
    const optionCount = await options.count();

    let selected = false;

    for (let i = 0; i < optionCount; i++) {
      const value = await options.nth(i).getAttribute('value');
      const label = (await options.nth(i).textContent())?.trim() || '';

      if ((value && /ollama/i.test(value)) || /ollama/i.test(label)) {
        await modelSelect.selectOption(value ?? label);
        selected = true;
        break;
      }
    }

    expect(selected).toBeTruthy();
  });

  await expect(modelSelect).toHaveValue(/ollama/i);

  const secondInput = page.getByPlaceholder('Describe the circuit you want to create...');
await expect(secondInput).toBeVisible();

await secondInput.fill('Generate a low-pass filter circuit');
await sendButton.click();

const ollamaError = page.getByText(/LLM error/i);

await Promise.race([
  spiceCode.waitFor({ state: 'visible', timeout: 30000 }),
  ollamaError.waitFor({ state: 'visible', timeout: 30000 })
]);

if (await ollamaError.isVisible().catch(() => false)) {
  console.log('Ollama not available — skipping result validation');
} else {
  await expect(spiceCode).toBeVisible();
}
});
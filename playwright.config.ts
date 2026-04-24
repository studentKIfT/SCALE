import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/gui',

  use: {
    baseURL: 'http://localhost',
    headless: true,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure'
  }
});
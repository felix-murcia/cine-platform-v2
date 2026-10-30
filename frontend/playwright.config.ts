import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  testMatch: ['**/*.e2e.ts'],
  // La suite E2E comparte estado real (misma DB y mismo usuario OAuth:
  // el mock siempre devuelve oauth-user-1). Tests de favoritos/historial
  // mutan ese estado, asi que ejecutarlos en paralelo produce carreras
  // (p.ej. POST /watchlist/favorites -> 409 porque otro navegador ya lo
  // anadio). Se ejecuta en serie para garantizar determinismo.
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3001',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'mobile',
      use: { ...devices['Pixel 5'] },
    },
  ],
})

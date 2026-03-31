import { defineConfig, devices } from '@playwright/test';

/**
 * TCGen v2.0 - Playwright 설정
 *
 * 환경변수:
 *   WZ_BASE_URL       : WZ 메인 앱 URL          (기본: http://localhost:3000)
 *   WZ_ADMIN_BASE_URL : WZ-Admin 관리자 앱 URL   (기본: http://localhost:3001)
 *   WF_BASE_URL       : WIPSFee 연동 서비스 URL  (기본: http://localhost:3002)
 *
 * 실 DEV 서버 URL 확인 후 .env 파일에 설정하거나 환경변수로 전달.
 * 예: WZ_BASE_URL=https://dev.ipazon.co.kr npx playwright test
 */

export default defineConfig({
  testDir: './specs',
  timeout: 30_000,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : 2,

  reporter: [
    ['html', { outputFolder: '../test-results/playwright-report', open: 'never' }],
    ['list'],
  ],

  use: {
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },

  projects: [
    // ── WZ (메인 IZ 업무 화면) ──────────────────────────────────────
    {
      name: 'WZ',
      use: {
        ...devices['Desktop Chrome'],
        baseURL: process.env.WZ_BASE_URL ?? 'http://localhost:3000',
        storageState: 'fixtures/.auth/wz-state.json',
      },
      testMatch: '**/phase*/**/*.spec.ts',
    },

    // ── WZ-Admin (관리자 설정 화면) ────────────────────────────────
    {
      name: 'WZ-Admin',
      use: {
        ...devices['Desktop Chrome'],
        baseURL: process.env.WZ_ADMIN_BASE_URL ?? 'http://localhost:3001',
        storageState: 'fixtures/.auth/wz-admin-state.json',
      },
      testMatch: '**/admin/**/*.spec.ts',
    },

    // ── WF (WIPSFee 연동 확인 — Mock 없이 실 API 사용 시) ─────────
    {
      name: 'WF',
      use: {
        ...devices['Desktop Chrome'],
        baseURL: process.env.WF_BASE_URL ?? 'http://localhost:3002',
        storageState: 'fixtures/.auth/wz-state.json',
      },
      testMatch: '**/wf/**/*.spec.ts',
    },
  ],
});

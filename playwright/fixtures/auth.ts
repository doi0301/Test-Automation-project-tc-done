import { test as base, type Page } from '@playwright/test';
import { TEST_ACCOUNTS, type AccountKey } from './test-data';

/**
 * TCGen v2.0 — 역할 기반 로그인 fixture
 *
 * 사용법:
 *   import { test } from '../fixtures/auth';
 *
 *   test('TC 제목', async ({ loginAs }) => {
 *     const page = await loginAs('출원일반');
 *     await page.goto('/iz/annuity');
 *   });
 *
 * 로그인 URL/셀렉터는 실제 개발 서버 확인 후 아래 LOGIN_URL, SELECTORS 수정 필요.
 */

// ── 개발 서버 확인 후 수정 ──────────────────────────────────────────────
const LOGIN_URL = '/login';
const SELECTORS = {
  userId: 'input[name="userId"]',
  password: 'input[name="password"]',
  submitBtn: 'button[type="submit"]',
  /** 로그인 성공 후 나타나는 요소 (홈 메뉴 또는 사용자명) */
  successIndicator: '[data-testid="user-menu"], .header-username, nav.main-menu',
};
// ────────────────────────────────────────────────────────────────────────

export type AuthFixtures = {
  /** 지정 역할로 로그인한 Page 반환. 같은 테스트에서 여러 번 호출 시 매번 새 컨텍스트. */
  loginAs: (role: AccountKey) => Promise<Page>;
};

export const test = base.extend<AuthFixtures>({
  loginAs: async ({ browser }, use) => {
    const pages: Page[] = [];

    const loginAs = async (role: AccountKey): Promise<Page> => {
      const account = TEST_ACCOUNTS[role];
      const context = await browser.newContext();
      const page = await context.newPage();

      await page.goto(LOGIN_URL);
      await page.fill(SELECTORS.userId, account.id);
      await page.fill(SELECTORS.password, account.password);
      await page.click(SELECTORS.submitBtn);
      await page.waitForSelector(SELECTORS.successIndicator, { timeout: 10_000 });

      pages.push(page);
      return page;
    };

    await use(loginAs);

    // teardown
    for (const page of pages) {
      await page.context().close();
    }
  },
});

export { expect } from '@playwright/test';

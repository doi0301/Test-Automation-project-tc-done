/**
 * FZ003 — WIPS연차료서비스 연동 ON/OFF TC
 * 출처: tc/FZ003-TC.md (FZ003-TC-001)
 * Tier: T1 / Phase: Phase 1
 *
 * 실행 전 확인 사항:
 *   - WZ-Admin 계정(admin)으로 연동 상태 OFF → ON 전환 테스트
 *   - WZ_ADMIN_BASE_URL 환경변수 설정 필요
 */

import { test, expect } from '../../fixtures/auth';

const INTEGRATION_SETTINGS_URL = '/admin/settings/integration';

test.describe('FZ003 WIPS연차료서비스 연동 설정', () => {
  /**
   * FZ003-TC-001: 연동 OFF 상태에서 ON 전환 → 연동 활성화 확인
   */
  test('TC-001: 연동 OFF → ON 전환 + 활성화 확인', async ({ loginAs }) => {
    const page = await loginAs('관리자');

    await page.goto(INTEGRATION_SETTINGS_URL);

    // 연동 상태 토글 — 셀렉터 확인 필요
    const toggle = page.locator('[data-testid="wips-integration-toggle"], input[name="wipsIntegration"]');
    const currentState = await toggle.isChecked().catch(() => false);

    if (currentState) {
      // 이미 ON 상태면 OFF로 전환 후 재테스트
      await toggle.click();
      await page.waitForTimeout(500);
    }

    // OFF → ON 전환
    await toggle.click();

    // 기대결과: "저장되었습니다." alert 또는 상태 변경 확인
    let alertMessage = '';
    page.on('dialog', async (dialog) => {
      alertMessage = dialog.message();
      await dialog.accept();
    });

    // 저장 버튼이 있는 경우
    const saveBtn = page.locator('button:has-text("저장"), button:has-text("확인")');
    if (await saveBtn.isVisible()) {
      await saveBtn.click();
      await page.waitForTimeout(1_000);
      expect(alertMessage).toBe('저장되었습니다.');
    }

    // 연동 ON 상태 유지 확인
    await expect(toggle).toBeChecked();
  });

  /**
   * FZ003-TC-002: 연동 ON 상태에서 OFF 전환 → 비활성화 확인
   */
  test('TC-002: 연동 ON → OFF 전환 + 비활성화 확인', async ({ loginAs }) => {
    const page = await loginAs('관리자');

    await page.goto(INTEGRATION_SETTINGS_URL);

    const toggle = page.locator('[data-testid="wips-integration-toggle"], input[name="wipsIntegration"]');

    // ON 상태 보장
    if (!(await toggle.isChecked().catch(() => false))) {
      await toggle.click();
      await page.waitForTimeout(500);
    }

    // ON → OFF 전환
    await toggle.click();

    let alertMessage = '';
    page.on('dialog', async (dialog) => {
      alertMessage = dialog.message();
      await dialog.accept();
    });

    const saveBtn = page.locator('button:has-text("저장"), button:has-text("확인")');
    if (await saveBtn.isVisible()) {
      await saveBtn.click();
      await page.waitForTimeout(1_000);
    }

    // 연동 OFF 상태 확인
    await expect(toggle).not.toBeChecked();
  });
});

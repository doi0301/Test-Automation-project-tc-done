/**
 * FZ016 — 이관연차 입력 회귀 TC
 * 출처: tc/FZ016-REG-TC.md (MantisBT #4684)
 * Tier: T2 / Phase: Phase 1 (API 실패 처리)
 *
 * 실행 전 확인 사항:
 *   - DEV 환경에 WIPS연차료서비스 연동 ON 상태인지 확인
 *   - 연차정보 입력 팝업(FZ015/FZ016) 진입 가능한 미접수 TASK 1건 이상 존재해야 함
 *   - WZ_BASE_URL 환경변수 설정 필요
 */

import { test, expect } from '../../fixtures/auth';

// ── 화면 이동 헬퍼 ───────────────────────────────────────────────────────
// 실제 URL 경로는 개발팀 확인 후 수정
const ANNUITY_LIST_URL = '/iz/annuity/list';

async function openAnnuityPopup(page: import('@playwright/test').Page) {
  await page.goto(ANNUITY_LIST_URL);
  // 접수·현황 탭 클릭
  await page.click('text=접수·현황');
  // 미접수 상태 TASK 첫 번째 행 선택 — 실제 셀렉터 확인 필요
  await page.click('tr.status-미접수:first-child, [data-status="미접수"]:first-child');
  // FZ015 팝업 대기
  await page.waitForSelector('.annuity-popup, [data-modal="FZ015"]', { timeout: 5_000 });
}

// ── TC ──────────────────────────────────────────────────────────────────

test.describe('FZ016 이관연차 입력 회귀 (MantisBT #4684)', () => {
  /**
   * FZ016-TC-REG-1: 소수점 '3.5' 입력 → 저장 성공 확인
   */
  test('REG-1: 이관연차 소수점 3.5 입력 → 저장 성공', async ({ loginAs }) => {
    const page = await loginAs('출원일반');
    await openAnnuityPopup(page);

    // 이관연차 입력 필드 — 셀렉터 확인 필요
    const field = page.locator('input[name="transferAnnuity"], input[data-field="이관연차"]');
    await field.fill('3.5');
    await page.click('button:has-text("저장")');

    // 기대결과: "저장되었습니다." alert
    page.on('dialog', async (dialog) => {
      expect(dialog.message()).toBe('저장되었습니다.');
      await dialog.accept();
    });

    // 저장 후 필드값 유지 확인
    await expect(field).toHaveValue('3.5');
  });

  /**
   * FZ016-TC-REG-2: '4444' 범위 초과 입력 → API 오류 처리 확인
   * [확인필요] 이관연차 허용 최대값 기획서 미정의. 개발팀 확인 후 기대결과 보완 필요.
   */
  test('REG-2: 이관연차 4444 범위 초과 → 오류 처리 확인', async ({ loginAs }) => {
    const page = await loginAs('출원일반');
    await openAnnuityPopup(page);

    const field = page.locator('input[name="transferAnnuity"], input[data-field="이관연차"]');
    await field.fill('4444');

    let alertMessage = '';
    page.on('dialog', async (dialog) => {
      alertMessage = dialog.message();
      await dialog.accept();
    });

    await page.click('button:has-text("저장")');

    // 기대결과: 오류 메시지 출력 (저장 성공 차단)
    // TODO: 정확한 오류 메시지는 개발팀 확인 후 아래 값 업데이트
    await page.waitForTimeout(1_000);
    expect(alertMessage).not.toBe('저장되었습니다.');
    expect(alertMessage.length).toBeGreaterThan(0);
  });

  /**
   * FZ016-TC-REG-3: 음수 입력 → 저장 차단 확인
   */
  test('REG-3: 이관연차 음수 -1 입력 → 저장 차단', async ({ loginAs }) => {
    const page = await loginAs('출원일반');
    await openAnnuityPopup(page);

    const field = page.locator('input[name="transferAnnuity"], input[data-field="이관연차"]');
    await field.fill('-1');

    let alertMessage = '';
    page.on('dialog', async (dialog) => {
      alertMessage = dialog.message();
      await dialog.accept();
    });

    await page.click('button:has-text("저장")');
    await page.waitForTimeout(1_000);

    // 기대결과: 유효성 오류 메시지 출력 (저장 차단)
    expect(alertMessage).toMatch(/필수항목|입력.*오류|유효하지 않은/);
  });

  /**
   * FZ016-TC-REG-4: 이관연차 필수 미입력 → 저장 차단 + alert 출력 확인
   */
  test('REG-4: 이관연차 필수 미입력 → 저장 차단 + alert 확인', async ({ loginAs }) => {
    const page = await loginAs('출원일반');
    await openAnnuityPopup(page);

    const field = page.locator('input[name="transferAnnuity"], input[data-field="이관연차"]');
    await field.fill('');  // 빈 값 유지

    let alertMessage = '';
    page.on('dialog', async (dialog) => {
      alertMessage = dialog.message();
      await dialog.accept();
    });

    await page.click('button:has-text("저장")');
    await page.waitForTimeout(1_000);

    // 기대결과: A-01 alert 출력
    expect(alertMessage).toBe('입력되지 않은 필수항목이 있습니다.');

    // 팝업 유지 확인
    await expect(page.locator('.annuity-popup, [data-modal="FZ015"]')).toBeVisible();
  });
});

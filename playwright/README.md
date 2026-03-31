# TCGen v2.0 — Playwright 자동화

## 설정

```bash
# 1. 환경변수 설정 (.env 또는 직접 export)
export WZ_BASE_URL=https://dev-wz.ipazon.co.kr      # WZ 메인 앱
export WZ_ADMIN_BASE_URL=https://dev-admin.ipazon.co.kr  # WZ-Admin
export WF_BASE_URL=https://dev-wf.ipazon.co.kr      # WIPSFee 연동
export TEST_PASSWORD=실제비밀번호

# 2. Phase 1 전체 실행
npx playwright test specs/phase1/ --project=WZ

# 3. 특정 TC만 실행
npx playwright test specs/phase1/FZ016-annuity-validation.spec.ts

# 4. HTML 리포트 확인
npx playwright show-report ../test-results/playwright-report
```

## 폴더 구조

```
playwright/
├── playwright.config.ts     # 3 projects: WZ / WZ-Admin / WF
├── fixtures/
│   ├── test-data.ts         # 역할별 계정 딕셔너리 (test_01~test_18, admin)
│   └── auth.ts              # loginAs(role) fixture
└── specs/
    ├── phase1/              # T1 + T2(API 실패) TC
    │   ├── FZ016-annuity-validation.spec.ts  (REG-1~4)
    │   └── FZ003-integration-on.spec.ts
    ├── phase2/              # T2 일반 TC
    └── phase3/              # T3/T4 TC
```

## T-143 블로커

실제 DEV 서버 URL 확인 후:
1. `playwright.config.ts`의 `baseURL` 기본값 또는 환경변수 업데이트
2. `fixtures/auth.ts`의 `LOGIN_URL`, `SELECTORS` 업데이트
3. 각 spec의 URL 경로 및 CSS 셀렉터 업데이트
4. `npx playwright test` 실행 후 통과 확인

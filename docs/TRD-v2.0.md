# TCGen v2.0 — Technical Requirements Document (TRD)

**버전:** v2.0
**작성일:** 2026-03-30
**기반 문서:** TCGen PRD v2.0, TRD v1.0

---

## 1. 아키텍처 변경 개요

### v1.0 → v2.0 변경 요약

| 영역 | v1.0 | v2.0 |
|------|------|------|
| 6 Layer | L1~L6 기본 구조 | L1에 `system` 필드 추가, L6에 Alert/Confirm 코퍼스 추가 |
| TC 메타데이터 | TC ID, 우선순위 | + Tier(T1~T4), Phase(1~3), Mock여부, System(WZ/WF/WZ-Admin) |
| 커맨드 | 3개 (/tc:go, /tc:batch, /tc:fast) | + 5개 (/tc:phase1, /tc:phase2, /tc:mock, /tc:deferred, /tc:plan) |
| 품질 게이트 | 6개 체크 | + 4개 (체크 7~10), 모두 Claude 프롬프트 기반 |
| Excel 출력 | 단일 시트, 11 컬럼 | 7개 시트, 14 컬럼 |
| 피드백 루프 | 없음 | feedback/ 데이터셋 → 프롬프트 주입 |
| 자동화 | 없음 | Playwright Phase 1 (7건 수동 작성) |

---

## 2. 파일 구조 (v2.0 전체)

```
tc-gen/
├── RULES.md                          ← [수정] 규칙 9~11, 커맨드 5개 추가
├── SCREEN-INVENTORY.csv
│
├── specs/                            ← [수정] 62개 파일에 system 필드 추가
│   └── FZ001.md ~ FZ048.md
│
├── conditions/                       ← [수정] 신규 TC 반영, tc_generated 업데이트
│   └── FZ***-표1.csv
│
├── domain/
│   ├── iz-state-transitions.csv      ← [수정] 접수취소 4번 경로 추가
│   └── ipazon-workflow-rules.md      ← [수정] Alert/Confirm 섹션 추가
│
├── permissions/
│   └── iz-annuity-permissions.md     ← [수정] Case A~D 구조 추가
│
├── data/
│   └── FZ***-fields.json
│
├── rules/
│   ├── tc-conventions.md
│   ├── quality-standards.md
│   ├── tier-classification.md        ← [신규] Tier T1~T4 분류 규칙 (범용)
│   └── phase-policy.md               ← [신규] Phase 1~3 분류 정책 (범용)
│
├── feedback/                         ← [신규 폴더]
│   ├── tc-corrections.csv            ← [신규] raw TC vs 수정 TC 대조표
│   ├── common-fix-patterns.md        ← [신규] 5개 반복 수정 패턴 (프롬프트 주입)
│   └── alert-confirm-corpus.md       ← [신규] Alert/Confirm 29개 문구
│
├── tc/                               ← [재생성] v2.0 규칙 반영 TC
│
├── playwright/                       ← [신규 폴더]
│   ├── playwright.config.ts
│   ├── fixtures/
│   │   ├── auth.ts
│   │   └── test-data.ts
│   ├── specs/
│   │   ├── phase1/
│   │   │   ├── FZ002-key-generation.spec.ts
│   │   │   ├── FZ003-integration-on.spec.ts
│   │   │   ├── FZ007-reception-status.spec.ts
│   │   │   ├── FZ016-annuity-validation.spec.ts
│   │   │   └── alert-text-verification.spec.ts
│   │   └── e2e/
│   │       └── full-flow.spec.ts     ← [P2]
│   └── helpers/
│       └── wf-admin-mock.ts          ← [P2]
│
├── scripts/
│   ├── extract-feedback.py           ← [신규] TC정리.xlsx → feedback/ 추출
│   ├── extract-alerts.py             ← [신규] 통합레퍼런스 08시트 → alert-confirm-corpus.md
│   ├── tag-system-field.py           ← [신규] specs/*.md system 필드 일괄 추가
│   └── compare-tc-versions.py        ← [신규, P2] v1.0 vs v2.0 비교 리포트
│
├── gen_tc_excel.py                   ← [수정] 컬럼 추가, 다중 시트 출력
└── tc-output/
    └── 기획테스트_TC_실행시트.xlsx   ← [재생성] v2.0 포맷
```

---

## 3. L1 specs YAML frontmatter v2.0

```yaml
# v1.0
screen_code: FZ007
screen_name: 연차료 접수·현황
path: 연차료 > 접수·현황
screen_type: list
related: [FZ008, FZ009]
conditions_table: conditions/FZ007-표1.csv

# v2.0 추가 필드
system: WZ          # WZ | WF | WZ-Admin
```

**system 필드 매핑 소스:** `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 06시트 "시스템" 컬럼

**시스템 분류:**

| 시스템 | 접속 URL (환경변수) | 해당 화면 범위 |
|--------|------------------|--------------|
| WZ | `$WZ_BASE_URL` (dev.ipazon.com 추정 — [확인필요]) | 대부분 FZ 화면 |
| WZ-Admin | `$WZ_ADMIN_URL` (admin.ipazon.com 추정 — [확인필요]) | FZ001~005 설정 화면 |
| WF | `$WF_BASE_URL` (wf-admin.wipsmin.com 추정 — [확인필요]) | Mock TC 관련 |

---

## 4. TC YAML frontmatter v2.0

TC Markdown 파일의 개별 TC 블록에 다음 메타데이터를 추가한다.

```yaml
# v1.0
tc_id: FZ007-TC-010
title: 접수 완료 후 상태 '접수중' 전환 확인
priority: P1
test_perspective: N

# v2.0 추가 필드
tier: T1              # T1 | T2 | T3 | T4
phase: Phase1         # Phase1 | Phase2 | Phase3
mock: false           # true | false
system: WZ            # WZ | WF | WZ-Admin
```

---

## 5. 커맨드 체계 v2.0

### 기존 커맨드 (동작 확장)

| 커맨드 | v1.0 동작 | v2.0 추가 동작 |
|--------|---------|--------------|
| `/tc:go {화면코드}` | 6 Layer 로딩 → TC 생성 | + Tier/Phase/Mock/System 자동 태깅 |
| `/tc:batch {그룹}` | 그룹 단위 배치 생성 | + Tier/Phase/Mock/System 자동 태깅 |
| `/tc:fast` | 단순 화면 빠른 생성 | 변경 없음 |

### 신규 커맨드

| 커맨드 | 동작 | 출력 |
|--------|------|------|
| `/tc:phase1` | Phase 1(Early) TC 목록 추출 | T1 전체 + T2 중 API 실패 처리 |
| `/tc:phase2` | Phase 2(Late) TC 목록 추출 | T2 나머지 |
| `/tc:mock` | Mock 필요 TC 전체 목록 | mock:true TC + 사전 협의 사항 |
| `/tc:deferred` | Phase 3 TC 목록 + 제외 사유 | T3 + T4 + 제외 사유 |
| `/tc:plan {days} {people}` | 실행 플랜 자동 생성 | 일수×인원 기반 Tier/Phase 배분표 |

### 커맨드 구현 방식

모든 커맨드는 **RULES.md에 프롬프트 지시로 정의**하며, Claude가 파일을 읽고 필터링하는 방식으로 동작한다. 별도 실행 엔진 불필요.

---

## 6. 스크립트 구현 명세

### 6.1 `scripts/extract-feedback.py`

**목적:** TC정리.xlsx의 v1.0 raw TC → 실무 수정 TC 페어 추출

**입력:** `기획데이터/25IZ18_연차료연동_TC정리.xlsx` (Day1, Day2 시트)

**출력:** `feedback/tc-corrections.csv`

**구현 요점:**
- `openpyxl` 또는 `pandas` 사용
- Day1·Day2 시트에서 "TC ID", "수정 전", "수정 후" 컬럼 탐지
- `fix_category` 자동 분류: 컬럼명 또는 내용 패턴으로 판별

```python
# fix_category 자동 분류 로직
if '사전조건' in field and ('ID' in after or '계정' in after):
    fix_category = 'account_detail'
elif 'path' in after or '>' in after:
    fix_category = 'path_correction'
elif 'IPAZON' in after or 'alert' in after.lower():
    fix_category = 'alert_text'
elif 'WZ' in after or 'WF' in after:
    fix_category = 'system_tag'
elif 'Mock' in after or 'WF Admin' in after:
    fix_category = 'mock_tag'
```

---

### 6.2 `scripts/extract-alerts.py`

**목적:** 통합레퍼런스 08시트에서 Alert/Confirm 문구 추출

**입력:** `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` (08_Alert_Confirm 시트)

**출력:** `feedback/alert-confirm-corpus.md`

**구현 요점:**
- 08시트 컬럼: 유형, 트리거, 화면코드, 문구, 버튼
- Markdown 테이블로 변환 후 "TC 생성 규칙" 섹션 자동 추가

---

### 6.3 `scripts/tag-system-field.py`

**목적:** 62개 specs/*.md에 `system:` 필드 일괄 추가

**입력:** `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` (06시트), `specs/*.md`

**출력:** `specs/*.md` YAML frontmatter 수정

**구현 요점:**
- 06시트에서 화면코드 → 시스템 매핑 딕셔너리 구성
- 각 specs 파일 YAML frontmatter 파싱 후 `system:` 필드 삽입 (이미 있으면 skip)

---

### 6.4 `gen_tc_excel.py` 수정 명세

**컬럼 변경:**

```python
# v1.0
COLUMNS = ["순번", "TC ID", "섹션", "기능그룹", "화면코드", "테스트관점",
           "우선순위", "TC 제목", "사전조건", "테스트절차", "기대결과"]

# v2.0
COLUMNS = ["순번", "Phase", "Tier(★/▲)", "TC ID", "시스템(WZ/WF)",
           "화면코드", "TC 제목", "사전조건", "실행절차", "기대결과",
           "Mock여부", "결과(P/F)", "이슈ID", "비고"]
```

**데이터 소스:** TC markdown YAML frontmatter의 `tier`, `phase`, `mock`, `system` 필드에서 읽음

**시트 구조:**

| 시트명 | 내용 | 데이터 소스 |
|--------|------|-----------|
| 실행 요약 | Tier/Phase/Mock 건수 통계, 일정 배분 | TC 전체 집계 |
| Phase 1 실행시트 | phase:Phase1 TC 전체 | TC YAML 필터 |
| Phase 2 실행시트 | phase:Phase2 TC 전체 | TC YAML 필터 |
| Phase 3 (후순위) | phase:Phase3 TC + 제외 사유 | TC YAML 필터 |
| Mock 목록 | mock:true TC + 사전 협의 사항 | TC YAML 필터 |
| 사전세팅 Flow | 계정 정보 + 환경 세팅 절차 | permissions/ + domain/ 자동 추출 |
| 이슈 전달 템플릿 | 빈 이슈 기록 양식 | 하드코딩 템플릿 |

---

## 7. Playwright 기술 스펙

### 7.1 환경 설정

```typescript
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  projects: [
    { name: 'WZ',       use: { baseURL: process.env.WZ_BASE_URL } },
    { name: 'WZ-Admin', use: { baseURL: process.env.WZ_ADMIN_URL } },
    { name: 'WF',       use: { baseURL: process.env.WF_BASE_URL } },
  ],
  use: {
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
});
```

**환경변수 파일 (`.env`, git 제외):**
```
WZ_BASE_URL=http://dev.ipazon.com        # [확인필요]
WZ_ADMIN_URL=http://admin.ipazon.com     # [확인필요]
WF_BASE_URL=http://wf-admin.wipsmin.com  # [확인필요]
```

### 7.2 로그인 Fixture

```typescript
// fixtures/auth.ts
// permissions/iz-annuity-permissions.md의 계정 정보를 참조
export const test = base.extend<{ loginAs: (role: string) => Promise<void> }>({
  loginAs: async ({ page }, use) => {
    await use(async (role: string) => {
      const account = TEST_ACCOUNTS[role]; // test-data.ts에서 로드
      await page.goto('/login');
      await page.fill('#username', account.id);
      await page.fill('#password', account.password);
      await page.click('[type=submit]');
    });
  },
});
```

### 7.3 TC → spec 변환 매핑

| TC 필드 | Playwright 구현 |
|---------|----------------|
| 사전조건 | `test.beforeEach()` — `loginAs(role)`, `page.goto(path)` |
| 실행절차 각 단계 | `test.step()` 내부 — `page.fill()`, `page.click()`, `page.selectOption()` |
| 기대결과 | `expect()` — `toHaveText()`, `toBeVisible()`, `toHaveValue()` |
| Alert 문구 | `page.on('dialog', d => expect(d.message()).toBe('문구'))` |
| mock: true | `helpers/wf-admin-mock.ts` 헬퍼 호출 (별도 브라우저 컨텍스트) |

### 7.4 Phase 1 spec 목록 (P1 — 수동 작성)

| 파일 | TC ID | 검증 포인트 |
|------|-------|-----------|
| `FZ002-key-generation.spec.ts` | FZ002-TC-002 | ON 저장 → 고객KEY 생성 확인 |
| `FZ003-integration-on.spec.ts` | FZ003-TC-001 | 연동 ON → 연동성공 문구 출력 |
| `FZ007-reception-status.spec.ts` | FZ007-TC-010 | 접수 완료 → 상태 '접수중' 전환 |
| `FZ016-annuity-validation.spec.ts` | FZ016-TC-REG-1, REG-4 | 이관연차 소수점·대용량 입력 유효성 |
| `alert-text-verification.spec.ts` | Alert-TC 선별 | Alert 문구 정확도 확인 |

### 7.5 실행 방법 및 리포트 도출 (P1)

#### 7.5.1 .env.example

```dotenv
# playwright/.env.example → 복사 후 .env 로 저장 (git 제외)
WZ_BASE_URL=http://localhost:3000          # 실 DEV 서버 URL로 교체
WZ_ADMIN_BASE_URL=http://localhost:3001
WF_BASE_URL=http://localhost:3002
TEST_PASSWORD=CHANGE_ME
MOCK_MODE=true                             # false로 변경 시 실 서버 사용
```

#### 7.5.2 package.json scripts

```json
{
  "scripts": {
    "test":       "playwright test --project=mock",
    "test:mock":  "MOCK_MODE=true playwright test --project=mock",
    "test:real":  "playwright test --project=WZ",
    "test:all":   "playwright test",
    "report":     "playwright show-report ../test-results/playwright-report",
    "report:md":  "python ../scripts/gen-playwright-report.py"
  }
}
```

#### 7.5.3 playwright.config.ts — mock project 추가

```typescript
projects: [
  // Mock 모드: page.setContent() 기반, 서버 불필요
  {
    name: 'mock',
    use: { ...devices['Desktop Chrome'], baseURL: 'http://localhost' },
    testMatch: '**/phase*/**/*.spec.ts',
  },
  // Real 모드: 실 DEV 서버 사용 (URL 환경변수 필요)
  { name: 'WZ',       use: { baseURL: process.env.WZ_BASE_URL } },
  { name: 'WZ-Admin', use: { baseURL: process.env.WZ_ADMIN_BASE_URL } },
  { name: 'WF',       use: { baseURL: process.env.WF_BASE_URL } },
]
```

#### 7.5.4 리포트 출력 경로

| 산출물 | 경로 | 생성 조건 |
|--------|------|---------|
| HTML 리포트 | `test-results/playwright-report/index.html` | `npm test` 실행 후 |
| JSON 결과 | `test-results/results.json` | `npm test` 실행 후 |
| Markdown 요약 | `test-results/playwright-summary.md` | `npm run report:md` 실행 후 |
| 실패 스크린샷 | `test-results/screenshots/` | 실패 케이스 자동 캡처 |

#### 7.5.5 Mock 모드 spec 패턴

실 서버 없이 실행 가능한 spec은 `page.setContent(MOCK_HTML)` 패턴을 사용한다.  
MOCK_HTML은 TC 기대결과를 JavaScript로 구현하여 dialog/state 동작을 시뮬레이션한다.

```typescript
// Mock HTML 내 dialog 구현 예시 (FZ016)
const MOCK_HTML = `
<input name="transferAnnuity" />
<button id="saveBtn">저장</button>
<script>
  saveBtn.onclick = () => {
    const v = document.querySelector('[name=transferAnnuity]').value;
    if (!v) { alert('입력되지 않은 필수항목이 있습니다.'); return; }
    if (parseFloat(v) < 0) { alert('유효하지 않은 입력값입니다.'); return; }
    if (parseFloat(v) > 999) { alert('입력값이 허용 범위를 초과하였습니다.'); return; }
    alert('저장되었습니다.');
  };
</script>`;

// spec 내 사용
await page.setContent(MOCK_HTML);
const msgs: string[] = [];
page.on('dialog', async d => { msgs.push(d.message()); await d.accept(); });
await page.fill('[name=transferAnnuity]', '');
await page.click('#saveBtn');
expect(msgs[0]).toBe('입력되지 않은 필수항목이 있습니다.');
```

---

## 8. rules/ 파일 명세

### 8.1 `rules/tier-classification.md` (범용)

Tier 분류 규칙을 프로젝트와 분리하여 정의. 다른 프로젝트에서도 동일하게 사용.

**구조:**
```markdown
# Tier 분류 기준

## T1 핵심 흐름
- 조건: E2E 정상 시나리오 OR 상태 전이 핵심 경로 OR API 정상 처리
- 우선순위: 1번

## T2 기능 검증
- 조건: API 실패 처리 OR 유효성 검증 OR Alert/Confirm 문구 확인
- 우선순위: 2번

## T3 권한 분기
- 조건: 권한/역할별 메뉴·버튼 노출 차이
- 우선순위: 3번

## T4 UI 디테일
- 키워드: 정렬, 줄바꿈, 포맷, 페이징, 스크롤, 위치, 색상
- 우선순위: 4번

## 복수 조건 충족 시
T1 > T2 > T3 > T4 (높은 Tier 우선 적용)
```

### 8.2 `rules/phase-policy.md` (범용)

```markdown
# Phase 분류 정책

## Phase 1 (Early) — 즉시 실행
포함: T1 전체 + T2 중 API 실패 처리
실행 조건: 없음 (배포 직후 항상 실행)

## Phase 2 (Late) — Phase 1 PASS 후
포함: T2 나머지
실행 조건: Phase 1 PASS율 100%

## Phase 3 (Deferred) — 별도 일정
포함: T3 + T4
실행 조건: 해당 기능 개발 완료 확인 후

## Mock 태깅 (Phase와 별개)
조건:
- 사전조건 또는 실행절차에 "WF에서 ~ 이벤트 발생" 패턴 포함
- OR iz-state-transitions.csv에서 전환 담당이 WF 또는 WIPSFee인 전이에 해당
- OR TC ID가 ST-TC-* 패턴
처리: mock:true 태깅 + Excel "Mock여부" Y + "개발자 참석 필요" 비고 자동 추가
```

---

## 9. 의존성 및 전제 조건

| 항목 | 내용 |
|------|------|
| Python 패키지 | `openpyxl`, `pandas`, `pyyaml` |
| Node.js | 18+ (Playwright 요구사항) |
| Playwright | `npm install -D @playwright/test` + `npx playwright install chromium` |
| 소스 파일 | `기획데이터/25IZ18_연차료연동_TC정리.xlsx`, `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 존재 필수 |
| 개발 서버 URL | WZ/WZ-Admin/WF 실제 URL 확인 후 `.env` 파일 작성 (Day 0 확인 필요) |

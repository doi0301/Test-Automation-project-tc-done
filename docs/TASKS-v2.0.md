# TCGen v2.0 — 개발 Task 목록

**기준 문서:** PRD v2.0 / TRD v2.0 / SRD v2.0
**작성일:** 2026-03-30
**발표일:** 2026-04-01

> **진행 방법:** Task를 Claude Code에게 하나씩 또는 그룹으로 지시하면 됩니다.
> 각 Task 앞의 `[ ]`를 `[x]`로 바꿔 완료 표시하세요.

---

## 진행 현황 (2026-03-30 작업 중단 시점)

### 완료된 Task (Claude가 직접 실행)

| Task | 내용 | 생성/수정 파일 |
|------|------|-------------|
| T-030 | Tier 분류 기준 작성 | `rules/tier-classification.md` |
| T-031 | Phase 분류 정책 작성 | `rules/phase-policy.md` |
| T-014 | 피드백 패턴 5개 작성 | `feedback/common-fix-patterns.md` |
| T-040 | 상태전이 4번 경로 추가 | `iz-state-transitions.csv` |
| T-050 | RULES.md 규칙 9~11 추가 | `RULES.md` |
| T-051 | RULES.md 커맨드 5개 추가 | `RULES.md` |
| T-052 | RULES.md 품질 게이트 7~10 추가 | `RULES.md` |
| T-010 | extract-feedback.py 작성 | `scripts/extract-feedback.py` |
| T-012 | extract-alerts.py 작성 | `scripts/extract-alerts.py` |
| T-020 | tag-system-field.py 작성 | `scripts/tag-system-field.py` |
| T-042 | permissions Case A~D + WF 계정 추가 | `permissions/iz-annuity-permissions.md` |

### 다음 재개 시 먼저 할 것 (블로커 해소 순서)

1. **파일 복사 (사용자 액션):**
   - `기획데이터/25IZ18_연차료연동_TC정리.xlsx` 복사
   - `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 복사
   - → 완료 후 `"T-011, T-013, T-021 실행해줘"` 요청

2. **개발 서버 URL 확인 (사용자 액션):**
   - WZ / WZ-Admin / WF 실제 URL 확인
   - → 완료 후 `"playwright 세팅해줘"` 요청

3. **스크립트 실행 후 남은 P0 작업 (Claude 실행):**
   - T-011, T-013: 스크립트 실행 → feedback/ 파일 생성
   - T-021: specs/*.md system 필드 일괄 추가
   - T-041: domain/ipazon-workflow-rules.md Alert 섹션 추가
   - T-100~T-103: AG Agent Teams로 TC 재생성
   - T-110~T-112: gen_tc_excel.py 수정 + Excel 재출력
   - T-120~T-121: 품질 게이트 10개 체크 실행

---

## Day 0 (오늘, 3/30) — 기반 데이터 & 규칙 구축

### [선행 필수] 환경 확인

- [ ] **T-000** 소스 파일 위치 확인
  - `기획데이터/25IZ18_연차료연동_TC정리.xlsx` 존재 여부 확인
  - `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 존재 여부 확인
  - 없으면 해당 경로에 복사 후 진행

- [ ] **T-001** 개발 서버 URL 확인 `[P1 blocking]`
  - WZ (IPAZON Front) 실제 URL 확인
  - WZ-Admin URL 확인
  - WF (WIPSFee Admin) URL 확인
  - 확인 후 `playwright/.env` 파일에 기록

---

### [P0] 피드백 데이터셋 구축

- [x] **T-010** `scripts/extract-feedback.py` 작성 ✅ 2026-03-30
  - 입력: `기획데이터/25IZ18_연차료연동_TC정리.xlsx` Day1·Day2 시트
  - 출력: `feedback/tc-corrections.csv`
  - 컬럼: `tc_id, field, before, after, fix_category`
  - fix_category 자동 분류 로직 포함 (account_detail / path_correction / alert_text / system_tag / mock_tag)

- [ ] **T-011** `scripts/extract-feedback.py` 실행 → `feedback/tc-corrections.csv` 생성
  - ⚠️ 블로커: `기획데이터/25IZ18_연차료연동_TC정리.xlsx` 파일 복사 필요

- [x] **T-012** `scripts/extract-alerts.py` 작성 ✅ 2026-03-30
  - 입력: `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 08_Alert_Confirm 시트
  - 출력: `feedback/alert-confirm-corpus.md`
  - 유형·트리거·화면코드·문구·버튼 컬럼 → Markdown 테이블 변환
  - "TC 생성 규칙" 섹션 자동 추가

- [ ] **T-013** `scripts/extract-alerts.py` 실행 → `feedback/alert-confirm-corpus.md` 생성
  - ⚠️ 블로커: `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 파일 복사 필요

- [x] **T-014** `feedback/common-fix-patterns.md` 수동 작성 ✅ 2026-03-30

---

### [P0] L1 specs 업데이트

- [x] **T-020** `scripts/tag-system-field.py` 작성 ✅ 2026-03-30

- [ ] **T-021** `scripts/tag-system-field.py` 실행 → 62개 specs/*.md에 system 필드 추가
  - ⚠️ 블로커: `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 파일 복사 필요
  - 파일 없을 경우 스크립트 내부 기본 매핑(FZ001~005=WZ-Admin, 나머지=WZ)으로 부분 실행 가능

---

### [P0] rules/ 파일 작성

- [x] **T-030** `rules/tier-classification.md` 작성 ✅ 2026-03-30

- [x] **T-031** `rules/phase-policy.md` 작성 ✅ 2026-03-30

---

### [P0] domain / permissions 업데이트

- [x] **T-040** `iz-state-transitions.csv` 수정 ✅ 2026-03-30
  - 타사이관 4번 경로 추가: `검토중,타사이관,리마인더회신_모든연차미이용,WIPSFee,true,예외,true,false`

- [ ] **T-041** `domain/ipazon-workflow-rules.md` 수정
  - Alert/Confirm 섹션 추가 (`feedback/alert-confirm-corpus.md` 내용 참조)
  - ⚠️ 블로커: T-013(alert-confirm-corpus.md 생성) 완료 후 진행

- [x] **T-042** `permissions/iz-annuity-permissions.md` 수정 ✅ 2026-03-30
  - §7 Case A~D 분류 구조 추가 (Case B 8건, Case C 8건, Case D 5건 TC 목록 포함)
  - §8 25IZ18 전용 테스트 계정 추가 (WZ test_01~18, WF imdohee11/2025043)

---

### [P0] RULES.md 업데이트

- [x] **T-050** `RULES.md` 수정 — 규칙 9~11 추가 ✅ 2026-03-30

- [x] **T-051** `RULES.md` 수정 — 커맨드 5개 추가 ✅ 2026-03-30
  - `/tc:phase1`, `/tc:phase2`, `/tc:mock`, `/tc:deferred`, `/tc:plan {days} {people}`

- [x] **T-052** `RULES.md` 수정 — 품질 게이트 체크 7~10 추가 ✅ 2026-03-30

---

## Day 1 (3/31) — TC 재생성 & Excel 고도화

### [P0] TC 재생성

- [ ] **T-100** Agent Teams 재실행 (v2.0 규칙 반영)
  - Agent A: FZ001~013
  - Agent B: FZ014~025
  - Agent C: FZ026~042
  - Agent D: FZ043~048
  - 각 TC에 `tier`, `phase`, `mock`, `system` YAML 필드 포함

- [ ] **T-101** 신규 TC 생성 (통합레퍼런스 기반)
  - E2E-IZ-TC-006: 타사이관 전환 (T1, Phase1, mock:true)
  - FZ044-TC-NEW-1~3: 비용처리 WORK 자동생성 (T1~T2)
  - FZ016-TC-REG-1~4: MantisBT #4684 회귀 TC (T1~T2)
  - Alert-TC-001~029: Alert/Confirm 문구 정확도 (T2, Phase2)

- [ ] **T-102** 권한 TC 생성 (Phase 3 배치)
  - Case B 신규 8건 (협력일반 — 본인 TASK만)
  - Case C 신규 8건 (열람전용 — 비용일반·출원리더)
  - Case D 신규 5건 (접근불가 — 발명·평가)

- [ ] **T-103** `conditions/` CSV 업데이트
  - 신규 TC 반영하여 해당 행 `tc_generated: true` 업데이트

---

### [P0] gen_tc_excel.py 수정

- [ ] **T-110** `gen_tc_excel.py` 컬럼 변경
  - 기존 11개 → v2.0 14개 컬럼으로 변경
  - TC markdown YAML에서 `tier`, `phase`, `mock`, `system` 읽어오는 파싱 로직 추가
  - Tier 표기 변환: T1→★필수, T2→▲중요

- [ ] **T-111** `gen_tc_excel.py` 다중 시트 출력 구현
  - Phase 1 실행시트 (phase:Phase1 필터)
  - Phase 2 실행시트 (phase:Phase2 필터)
  - Phase 3 후순위 (phase:Phase3 필터)
  - Mock 목록 (mock:true 필터)
  - 실행 요약 (전체 집계 자동 계산)
  - 사전세팅 Flow (permissions/ + domain/ 자동 추출)
  - 이슈 전달 템플릿 (빈 양식)

- [ ] **T-112** `gen_tc_excel.py` 실행 → `tc-output/기획테스트_TC_실행시트.xlsx` 재생성

---

### [P0] 품질 게이트 재실행

- [ ] **T-120** 품질 게이트 전체 실행 (체크 1~10)
  - 체크 1~6: 기존 항목 재검증
  - 체크 7: Alert/Confirm 문구 커버리지 95%+ 확인
  - 체크 8: 사전조건 계정 ID 포함 100% 확인
  - 체크 9: Tier/Phase 태깅 완전성 확인
  - 체크 10: ST-TC-* Mock 자동 수정

- [ ] **T-121** 품질 게이트 실패 항목 보완 후 재실행 → 전체 통과 확인

---

### [P1] Playwright 환경 구성

- [ ] **T-130** Playwright 초기 세팅
  - `npm init -y`, `npm install -D @playwright/test`, `npx playwright install chromium`
  - `playwright/` 폴더 구조 생성

- [ ] **T-131** `playwright/playwright.config.ts` 작성
  - WZ / WZ-Admin / WF 3개 project 설정
  - baseURL은 환경변수(`$WZ_BASE_URL` 등)로 주입

- [ ] **T-132** `playwright/fixtures/test-data.ts` 작성
  - `permissions/iz-annuity-permissions.md`의 계정 정보를 코드로 변환
  - 역할별 계정 딕셔너리 구성

- [ ] **T-133** `playwright/fixtures/auth.ts` 작성
  - `loginAs(role)` fixture 구현
  - test-data.ts에서 계정 로드

---

### [P1] Phase 1 Playwright spec 작성 (2건 이상 시연 가능하면 OK)

- [ ] **T-140** `playwright/specs/phase1/FZ016-annuity-validation.spec.ts`
  - FZ016-TC-REG-1: 이관연차 '3.5' 소수점 입력 성공
  - FZ016-TC-REG-4: 이관연차 '4444' API 오류 회귀 확인

- [ ] **T-141** `playwright/specs/phase1/FZ003-integration-on.spec.ts`
  - FZ003-TC-001: 연동 ON → 연동성공 문구 출력

- [ ] **T-142** (여유 있을 때) `playwright/specs/phase1/FZ007-reception-status.spec.ts`
  - FZ007-TC-010: 접수 완료 후 상태 '접수중' 전환

- [ ] **T-143** Playwright spec 실제 실행 + 통과 확인
  - `BASE_URL=http://dev.ipazon.com npx playwright test`

---

### [P1] v1.0 vs v2.0 비교 리포트 (수동 작성)

- [ ] **T-150** `docs/TC-비교리포트-v1-vs-v2.md` 수동 작성
  - 총 TC 수 비교
  - 사전조건 계정 구체성 비율 (체크 8 결과 활용)
  - Alert/Confirm 문구 반영율 (체크 7 결과 활용)
  - Tier 자동 분류 정확도
  - [확인필요] 태그 건수
  > NFR-016: D-2 일정상 자동화 스크립트(P2) 대신 수동 비교표로 대체

---

## Day 2 (4/1) — 발표 준비

- [ ] **T-200** 발표 리허설
  - TC 생성 시연 (v2.0 규칙 적용, Tier/Phase 자동 분류 확인)
  - Excel 출력 확인 (7개 시트 정상 출력)
  - Playwright spec 2건 라이브 실행
  - v1.0 vs v2.0 비교 리포트 확인

---

## 발표 후 (다음 스프린트) — P2

- [ ] **T-300** Phase 1 spec 나머지 완성 (7건 전체)
  - FZ002-key-generation.spec.ts
  - alert-text-verification.spec.ts 등

- [ ] **T-301** `gen_tc_playwright.py` 변환기 구현
  - TC markdown YAML → .spec.ts 자동 변환
  - 프로젝트 하드코딩 없는 범용 구조

- [ ] **T-302** `playwright/specs/e2e/full-flow.spec.ts` 작성
  - 미접수 → 접수중 → ... → 납부완료 전체 흐름

- [ ] **T-303** `playwright/helpers/wf-admin-mock.ts` 작성
  - WF Admin Mock 제어 헬퍼 (별도 브라우저 컨텍스트)

- [ ] **T-304** `scripts/compare-tc-versions.py` 작성
  - v1.0 vs v2.0 TC 폴더 비교 → 리포트 Markdown 자동 생성

- [ ] **T-305** CI/CD 파이프라인 연결 (GitHub Actions)

---

## Task 요약

| 구분 | Task 수 | 마감 |
|------|---------|------|
| P0 (Day 0) | T-000~052 (18개) | 오늘 |
| P0 (Day 1 TC) | T-100~121 (7개) | 내일 오전 |
| P0 (Day 1 Excel) | T-110~112 (3개) | 내일 오후 |
| P1 (Day 1 Playwright) | T-130~150 (10개) | 내일 |
| P2 (발표 후) | T-300~305 (6개) | 다음 스프린트 |
| **합계** | **44개** | |

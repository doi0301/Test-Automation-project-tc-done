# TCGen v2.0 — System Requirements Document (SRD)

**버전:** v2.0
**작성일:** 2026-03-30
**기반 문서:** TCGen PRD v2.0, TRD v2.0, SRD v1.0

---

## 1. TC 생성 시스템 동작 요구사항

### 1.1 피드백 패턴 적용 (신규)

TC 생성 시 `feedback/common-fix-patterns.md`의 5개 패턴을 **반드시** 적용한다.

| 패턴 | 적용 필드 | 판정 기준 |
|------|---------|---------|
| 패턴 1: 사전조건 계정 구체화 | 사전조건 | 계정 ID + 권한명 + 환경(DEV) + 연동 상태 포함 여부 |
| 패턴 2: 실행절차 경로 정확화 | 실행절차 | `specs/{FZ}.md`의 `path` 값과 일치 여부 |
| 패턴 3: Alert/Confirm 문구 정확 인용 | 기대결과 | `alert-confirm-corpus.md` 문구와 완전 일치 여부 |
| 패턴 4: 시스템 태그 부여 | TC 메타데이터 | `system` 필드 WZ/WF/WZ-Admin 명시 여부 |
| 패턴 5: 불명확 사항 [확인필요] 표기 | 비고 | 기획서 미정의 동작에 [확인필요] + 질문 형태 기록 |

### 1.2 Tier 자동 분류 로직

분류 우선순위 순서로 적용. 복수 조건 충족 시 높은 Tier 우선.

```
Step 1. conditions CSV 분석:
  - trigger가 iz-state-transitions.csv allowed:true 전이에 해당 → T1
  - trigger가 MUST NOT 음성 검증 → T1
  - trigger가 API 실패 / 유효성 검증 → T2

Step 2. TC 테스트 관점(test_perspective) 분석:
  - N(정상) + E2E 연결 TC → T1
  - N(정상) + 단일 기능 → T2
  - E(예외) + API 실패·빈 상태 → T2
  - A(접근) + 권한 관련 → T3
  - R(표시) + 출력 항목 → T2
  - R(표시) + 포맷·정렬 → T4
  - D(데이터) + 정합성 → T2

Step 3. permissions 참조:
  - 특정 권한 그룹에서만 실행 가능한 TC → T3

Step 4. UI 키워드 탐지:
  - 정렬, 줄바꿈, 포맷, 페이징, 스크롤, 위치, 색상 → T4
```

### 1.3 Phase 자동 분류 로직

Tier 결정 후 Phase를 결정한다.

```
T1 → Phase 1
T2 + API 실패 처리 → Phase 1
T2 (나머지) → Phase 2
T3 → Phase 3
T4 → Phase 3
```

### 1.4 Mock TC 자동 식별 로직

Phase 분류와 별개로, 다음 조건 중 하나라도 충족 시 `mock: true`:

```
조건 A: 사전조건 또는 실행절차에 "WF에서 ~ 이벤트 발생" 패턴 포함
조건 B: iz-state-transitions.csv의 해당 전이에서 전환 담당이 "WF" 또는 "WIPSFee"
조건 C: TC ID가 ST-TC-* 패턴 (통합테스트)
```

Mock TC 처리:
- `mock: true` 태깅
- Excel 출력 시 "Mock여부" 컬럼 Y 표시
- "비고" 컬럼에 "개발자 참석 필요" 자동 기재
- `/tc:plan` 출력 시 마지막 시간대에 배치

---

## 2. 품질 게이트 v2.0 (10개 체크)

품질 게이트는 **Claude 프롬프트 기반**으로 실행된다. `RULES.md` 품질 게이트 섹션에 정의된 체크리스트를 Claude가 순서대로 수행한다.

### 기존 체크 (v1.0 — 유지)

| 체크 | 내용 | 실패 시 동작 |
|------|------|------------|
| 체크 1 | conditions/ CSV `tc_generated:false` 잔여 행 | 경고 + 보완 TC 자동 추가 |
| 체크 2 | iz-state-transitions.csv `allowed:true` + `tc_generated:false` | 경고 + 보완 TC 자동 추가 |
| 체크 3 | MUST NOT 해당 TC 존재 | 해당 TC 삭제 |
| 체크 4 | 역할별 TC 커버리지 (출원일반/협력일반/연차일반/비용일반/발명일반 각 1개 이상) | 경고 |
| 체크 5 | 연차료 도메인 규칙 TC (접수취소 3경로 + 4번경로, TASK불러오기 권한별, 역방향 전이 금지) | 경고 |
| 체크 6 | E2E 연결 TC (미접수→접수중→...→미납부 흐름) | 경고 |

### 신규 체크 (v2.0)

| 체크 | 내용 | 실패 시 동작 |
|------|------|------------|
| **체크 7** | Alert/Confirm 문구 커버리지: `alert-confirm-corpus.md` 29개 트리거 중 TC 기대결과에 정확한 문구가 포함된 비율 95% 이상 | 경고 + 누락 문구 리스트 출력 |
| **체크 8** | 사전조건 계정 구체성: TC 사전조건에 계정 ID가 미포함된 TC 건수 0 | 경고 + 해당 TC 리스트 출력 |
| **체크 9** | Phase/Tier 태깅 완전성: `tier` 또는 `phase` 미지정 TC 건수 0 | 경고 + 해당 TC 리스트 |
| **체크 10** | Mock 식별 완전성: ST-TC-* 패턴이면서 `mock:false`인 TC | 자동 수정 (`mock:true`로 변경) |

---

## 3. 상태 전이 제약 (v2.0 업데이트)

v1.0 대비 접수취소 4번 경로 추가.

```
미접수 → 접수중 → 접수완료 → 검토중 → 검토완료 → 미납부 → 입금대기 → 입금완료 → 납부완료
         ↓           ↓(반려3경로)  ↓            ↓(지시여부N)
       접수취소     접수취소      납부포기      납부포기
         ↓           ↓
        OUT        [신규] 검토중 → 타사이관 (리마인더회신_모든연차미이용)
```

**iz-state-transitions.csv 추가 행:**

```csv
from,to,trigger,allowed,tc_generated,mock_required
검토중,타사이관,리마인더회신_모든연차미이용,true,false,true
```

---

## 4. MUST NOT 패턴 (v1.0 유지)

- WIPS연차료서비스 연동 OFF 상태에서 API 호출 TC
- 유지료담당자(wipsfee*) 계정 수동 로그인 TC
- 접수조건 N인 TASK 접수 성공 TC
- 역방향 상태 전이 TC (`iz-state-transitions.csv allowed:false`)
- 미접수→검토중·납부완료 직접 전이 TC
- 지시여부 Y 없이 검토완료→입금대기 직접 전이 TC

---

## 5. Excel 출력 시스템 동작 요구사항

### 5.1 데이터 추출 규칙

- TC markdown의 각 TC 블록에서 YAML frontmatter를 파싱
- `tier`, `phase`, `mock`, `system` 필드 누락 시: 경고 출력 후 해당 행에 "분류필요" 표기
- Phase별 필터링: `phase:Phase1` → Phase 1 실행시트, `phase:Phase2` → Phase 2 실행시트, `phase:Phase3` → Phase 3 후순위

### 5.2 Tier 표기 변환

| tier 값 | Excel 표기 |
|---------|-----------|
| T1 | ★ 필수 |
| T2 | ▲ 중요 |
| T3 | T3 |
| T4 | T4 |

### 5.3 실행 요약 시트 자동 계산

```
전체 TC 수 = Phase 1 + Phase 2 + Phase 3
실행 대상 = Phase 1 + Phase 2
후순위 = Phase 3 (T3건수 + T4건수 분리 표기)
Mock = mock:true 건수
```

### 5.4 사전세팅 Flow 시트 자동 생성 규칙

- 계정 정보: `permissions/iz-annuity-permissions.md`의 테스트 계정 표에서 자동 추출
- 세팅 절차: `domain/ipazon-workflow-rules.md`의 초기 설정 섹션에서 추출
- Phase 0 세팅(WF Admin, WZ Admin 설정): 통합레퍼런스 03시트 Phase 0 참조

---

## 6. 신규 TC 요구사항 (v2.0)

v2.0에서 추가되는 TC 목록.

| TC ID | 소스 | Tier | Phase | Mock |
|-------|------|------|-------|------|
| E2E-IZ-TC-006 | 04_상태값_전이 | T1 | Phase1 | true |
| FZ044-TC-NEW-1 | 09_비용처리 | T1 | Phase1 | false |
| FZ044-TC-NEW-2 | 09_비용처리 | T2 | Phase2 | false |
| FZ044-TC-NEW-3 | 09_비용처리 | T1 | Phase1 | false |
| FZ016-TC-REG-1 | MantisBT #4684 | T2 | Phase2 | false |
| FZ016-TC-REG-2 | MantisBT #4684 | T2 | Phase2 | false |
| FZ016-TC-REG-3 | MantisBT #4684 | T2 | Phase2 | false |
| FZ016-TC-REG-4 | MantisBT #4684 | T1 | Phase1 | false |
| Alert-TC-001~029 | 08_Alert_Confirm | T2 | Phase2 | false |
| Case B 신규 TC (8건) | 05_권한_매트릭스 | T3 | Phase3 | false |
| Case C 신규 TC (8건) | 05_권한_매트릭스 | T3 | Phase3 | false |
| Case D 신규 TC (5건) | 05_권한_매트릭스 | T3 | Phase3 | false |

---

## 7. 범용성 요구사항

TCGen v2.0의 모든 규칙 파일은 프로젝트 특정 데이터 하드코딩 없이 동작해야 한다.

| 파일 | 범용성 적용 방식 |
|------|--------------|
| `rules/tier-classification.md` | 프로젝트 무관 분류 기준만 정의. WZ/연차료 언급 없음 |
| `rules/phase-policy.md` | 프로젝트 무관 Phase 정책만 정의 |
| `feedback/common-fix-patterns.md` | BAD/GOOD 예시는 WZ 기반이나, 규칙 자체는 범용 적용 |
| `playwright/fixtures/auth.ts` | 계정 정보를 `test-data.ts`에서만 로드. 하드코딩 없음 |
| `gen_tc_playwright.py` (P2) | TC markdown의 YAML frontmatter + 본문 구조만 의존 |

---

## 8. 성공 지표 (v2.0)

| 지표 | v1.0 | v2.0 목표 | 측정 방법 |
|------|------|---------|---------|
| TC 즉시 실행 가능 비율 | 추정 40~50% | 80%+ | TC정리.xlsx 수정 전/후 diff 건수 역산 |
| Phase/Tier 자동 분류 정확도 | 0% | 90%+ | TC정리.xlsx 실제 분류 vs 자동 분류 일치율 |
| Alert/Confirm 문구 반영율 | 추정 30% | 95%+ | 29개 문구 vs TC 기대결과 매칭 |
| Mock TC 자동 식별율 | 0% | 100% | 9건 mock:true 자동 태깅 여부 |
| 사전조건 계정 구체성 | 추정 40% | 100% | 계정 ID 포함 TC 비율 |
| 품질 게이트 체크 항목 수 | 6개 | 10개 | 체크 7~10 추가 통과 여부 |
| Playwright Phase 1 spec | 0건 | 2건 이상 실행 성공 | 발표 시연 가능 여부 |

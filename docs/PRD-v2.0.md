# TCGen v2.0 — Product Requirements Document (PRD)

# TC 생성 품질 고도화 & 자동화 확장

**버전:** v2.0
**작성일:** 2026-03-30
**발표 예정:** 2026-04-01 기획세미나
**작성자:** 임도희 (웹기획자, IT그룹)
**기반 문서:** TCGen PRD v1.0, TRD v1.0, SRD v1.0
**피드백 소스:** 25IZ18_연차료연동_TC정리.xlsx, 25IZ18_연차료연동_통합레퍼런스.xlsx, TC_3차_개선_기획안.md

---

## 변경 이력

| 버전 | 날짜 | 내용 |
|------|------|------|
| v1.0 | 2026-03-30 | TCGen 초기 구현 (278 TC 생성, 품질 게이트 통과) |
| **v2.0** | **2026-03-30** | **피드백 기반 TC 품질 고도화, Phase 분류 체계화, Playwright 자동화 기획** |

---

## 0. 이 문서의 목적과 범위

### 목적
TCGen v1.0으로 생성한 278개 TC를 실제 기획테스트에 투입한 결과, **"AI가 생성한 raw TC"와 "실제 테스트 가능한 TC" 사이의 갭**이 발견되었다. 이 갭을 구조적으로 줄여 "생성 즉시 실행 가능한" TC 품질을 달성하는 것이 v2.0의 핵심 목표이다.

### 범위
이번 스프린트는 **TCGen 프로젝트에 집중**하며, TC Pilot 웹앱 고도화는 별도 스프린트에서 진행한다.

### 핵심 제약
- **발표까지 2일** — 구현 가능한 범위를 P0/P1/P2로 엄격히 분리
- **범용성 유지** — WZ연차료연동에만 적용되는 하드코딩이 아닌, 다른 프로젝트에도 재사용 가능한 구조로 설계

---

## 1. 현황 진단 — v1.0 TC와 실제 테스트 결과의 갭 분석

### 1-1. 정량 현황

| 항목 | v1.0 생성값 | 실제 기획테스트 적용값 | 갭 |
|------|-----------|------------------|-----|
| 총 TC 수 | 278건 | 218건 실행 + 56건 후순위 + 4건 삭제 | 60건(22%) 제외 필요 |
| 후순위 제외 사유 | — | T3 권한 미구현 24건 + T4 UI 디테일 32건 | 개발 상태 반영 부재 |
| Mock 필요 TC | 식별 안됨 | 9건 (ST-TC-009~017) | Mock 분류 부재 |
| TC 내용 수정 | — | 사전조건·실행절차·기대결과 전면 재작성 다수 | 실제 환경 반영 부족 |
| 이슈 발견 | — | MantisBT 33건 (5유형) | TC가 놓친 실제 오류 존재 |

### 1-2. 갭 유형 분류 (TC정리.xlsx 분석 결과)

**갭 1: TC 내용이 실제 시스템과 불일치 (정확도 문제)**

TC정리.xlsx에서 실무자가 TC를 재작성한 패턴을 분석하면 다음이 발견된다:

| 수정 유형 | 예시 | 원인 | 빈도 |
|-----------|------|------|------|
| 사전조건 구체화 | "DEV 환경" "특정 계정 로그인" → 계정 ID·비밀번호·권한명까지 명시 | L4 권한 데이터가 TC에 충분히 반영 안됨 | 높음 |
| 실행절차 경로 수정 | "연차료 메뉴 클릭" → "IZ > 연차료 현황리스트 > 접수·현황 탭 진입" | L1 화면 경로가 부정확 | 중간 |
| 기대결과에 실제 문구 추가 | "오류 메시지 출력" → `"IPAZON 시스템과 연동이 원활하지 않아..."` 정확한 문구 | L6에 Alert/Confirm 문구가 미포함 | 높음 |
| 시스템 구분 추가 | TC에 WZ/WF 구분 없음 → "WZ", "WF" 명시 | L1에 시스템 구분 필드 없음 | 높음 |
| 비고란 현장 메모 | "(기획서) OFF일 때도 청구분류 저장은 가능한가?", "(팀원) 테스트 고객 계정 만들어도 되나?" | TC만으로 실행 시 발생하는 현장 질문 — TC가 커버하지 못한 모호성 | 중간 |

**갭 2: Phase/Tier 분류 부재 (실행 전략 문제)**

v1.0은 278건을 "전부 실행"으로 출력했지만, 실무에서는 다음과 같이 4단계로 재분류했다:

| Tier | 정의 | 건수 | 기준 |
|------|------|------|------|
| T1 필수 | 핵심 E2E 흐름, 상태 전이, API 정상 처리 | 156건 | 이 TC가 FAIL이면 서비스 자체 불가 |
| T2 중요 | API 실패 처리, 유효성 검증, Alert 문구 확인 | 62건 | 기능 완성도 검증 |
| T3 권한 | 권한별 메뉴·버튼 노출 분기 | 24건 | **개발 미적용 상태** → 후순위 |
| T4 UI | 정렬·줄바꿈·금액 포맷·페이징 | 32건 | 핵심 flow 검증 후 진행 |

또한 218건 실행 대상을 **Day1(106건) / Day2(112건)**으로 분리하되, Day2 오후에 **Mock 9건**을 별도 배치했다.

**갭 3: Mock TC 미분리 (실행 환경 문제)**

WF→WZ 이벤트(Ack, 반려, 리마인더, 청구, 입금, 납부완료)는 WF Admin 화면에서 직접 처리해야 하는 Mock TC인데, v1.0에서는 이를 일반 TC와 구분하지 않았다.

**갭 4: 통합레퍼런스 대비 누락 항목**

통합레퍼런스.xlsx 10개 시트를 TC정리.xlsx와 대조하면, 다음이 추가 반영되어야 한다:

| 통합레퍼런스 시트 | 발견된 누락 | TC 영향 |
|----------------|-----------|--------|
| 04_상태값_전이 | 접수취소 4번 경로(리마인더 회신 > 모든연차 미이용 → 타사이관) 누락 | E2E TC 1건 추가 |
| 05_권한_매트릭스 | Group C(열람 전용: 비용일반·출원리더) TC 누락 | 권한 TC 추가 |
| 08_Alert_Confirm | Alert/Confirm 29개 문구 중 기대결과에 정확한 문구가 미반영된 TC 다수 | 기대결과 문구 보완 |
| 09_비용처리 | 비용 WORK 자동생성 규칙 (WORK명 패턴, 비용 3행) TC 미생성 | 신규 TC 3건 |

---

## 2. v2.0 개선 목표

### 한 줄 목표
> **"TCGen이 생성한 TC를 실무자가 수정 없이 바로 실행할 수 있는 비율을 극대화한다."**

### 성공 지표

| 지표 | v1.0 | v2.0 목표 | 측정 방법 |
|------|------|---------|---------|
| TC 즉시 실행 가능 비율 | 추정 40~50% (60건 제외 + 다수 재작성) | 80%+ | TC정리.xlsx 수정 전/후 diff 건수로 역산 |
| Phase/Tier 자동 태깅 정확도 | 0% (수동 분류) | 90%+ | TC정리.xlsx의 실제 Tier 분류와 자동 분류 일치율 |
| Alert/Confirm 문구 반영율 | 추정 30% | 95%+ | 통합레퍼런스 08시트 29문구 vs TC 기대결과 매칭 |
| Mock TC 자동 식별율 | 0% | 100% | 9건 Mock TC 자동 태깅 여부 |

---

## 3. 기능 요구사항

### 우선순위 정의

| 우선순위 | 정의 | 이번 스프린트 마감 |
|---------|------|----------------|
| **P0** | 발표 시연 필수 — 이것 없으면 발표 불가 | 2026-04-01 오전 |
| **P1** | 발표에서 결과를 보여줄 수 있으면 좋은 항목 | 2026-04-01 오전 |
| **P2** | 발표에서 로드맵으로 언급, 이후 구현 | 다음 스프린트 |

---

### 3.1 [P0] F-010: TC 생성 프롬프트 고도화 — "피드백 루프 주입"

**목적:** TC정리.xlsx에서 실무자가 수정한 패턴을 학습 데이터로 활용하여, TC 생성 시점에 동일한 품질을 달성한다.

#### 3.1.1 피드백 데이터셋 구축 (feedback/)

TC정리.xlsx의 Day1·Day2 실행시트에서 **v1.0 raw TC → 실무 수정 TC** 페어를 추출하여 피드백 데이터셋을 구축한다.

```
feedback/
├── tc-corrections.csv          # raw TC vs 수정 TC 대조표
├── common-fix-patterns.md      # 반복 수정 패턴 요약 (프롬프트 주입용)
└── alert-confirm-corpus.md     # 통합레퍼런스 08시트 전체 문구 (L6 확장)
```

**tc-corrections.csv 스키마:**

| 컬럼 | 설명 |
|------|------|
| tc_id | TC ID (예: FZ002-TC-001) |
| field | 수정된 필드 (preconditions / steps / expected_result / title) |
| before | v1.0 원본 텍스트 |
| after | TC정리.xlsx 수정 텍스트 |
| fix_category | 수정 유형 (account_detail / path_correction / alert_text / system_tag / mock_tag) |

**common-fix-patterns.md 구조 (프롬프트에 직접 주입):**

```markdown
# TC 생성 시 반드시 반영할 수정 패턴

## 패턴 1: 사전조건에 계정 정보 구체화
- BAD: "출원담당자 계정으로 로그인"
- GOOD: "출원담당자 계정 (test_01, 출원일반) 로그인 상태\n- DEV 환경\n- WIPS연차료서비스 연동 ON 상태"
- 규칙: permissions 파일의 계정 ID, 권한명을 반드시 포함. DEV/STAGE 환경 명시.

## 패턴 2: 실행절차에 정확한 화면 경로
- BAD: "연차료 메뉴에서 접수 버튼 클릭"
- GOOD: "1. IZ > 연차료 현황리스트 > 접수·현황 탭 진입\n2. 미접수 상태 TASK를 1건 선택\n3. [접수] 버튼 클릭"
- 규칙: specs 파일의 path 필드를 그대로 사용. 단계별 번호 매기기.

## 패턴 3: 기대결과에 Alert/Confirm 정확한 문구
- BAD: "오류 메시지가 출력된다"
- GOOD: "alert 메시지 출력: \"IPAZON 시스템과 연동이 원활하지 않아 요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.\""
- 규칙: alert-confirm-corpus.md에 정의된 문구를 그대로 사용. 백틱으로 감싸기.

## 패턴 4: 시스템 구분 태그
- BAD: TC에 시스템 구분 없음
- GOOD: TC ID 또는 메타데이터에 시스템(WZ/WF/WZ-Admin) 명시
- 규칙: specs 파일의 system 필드 또는 화면코드 범위로 자동 판별.

## 패턴 5: 비고란 활용 — 불명확 사항 [확인필요] 표기
- TC정리에서 "(기획서) OFF일 때도 저장 가능한가?", "(팀원) 테스트 계정을 따로 만들어야 하나?" 등 현장 질문이 빈번
- 규칙: 기획서에서 명확하지 않은 동작은 비고란에 [확인필요] 태그와 함께 질문 형태로 기록
```

#### 3.1.2 L6 도메인 규칙 확장 — Alert/Confirm 문구 코퍼스

통합레퍼런스 `08_Alert_Confirm` 시트의 29개 문구를 L6에 추가한다.

**alert-confirm-corpus.md 구조:**

```markdown
# Alert / Confirm / Toast 문구 정의

## 공통
| 유형 | 트리거 | 화면코드 | 문구 | 버튼 |
|------|--------|---------|------|------|
| Alert | 모든 API 전송 실패 | 전체 | "IPAZON 시스템과 연동이 원활하지 않아..." | 확인 |
| Alert | 접수/청구분류/리마인더회신 API 실패 | FZ006 | "API 오류가 발생했습니다." | 확인 |
...

## TC 생성 규칙
- 위 문구가 트리거되는 조건의 TC를 생성할 때, 기대결과에 해당 문구를 **정확히** 포함할 것
- 문구는 백틱(``)으로 감싸서 표기
```

#### 3.1.3 L1 specs 확장 — system 필드 추가

현재 L1 specs의 YAML frontmatter에 `system` 필드가 없다. 추가한다.

```yaml
# 기존
screen_code: FZ007
screen_name: 연차료 접수·현황

# 추가
system: WZ          # WZ | WF | WZ-Admin 중 택 1
```

통합레퍼런스 `06_화면별_기능정의` 시트의 "시스템" 컬럼을 참조하여 62개 화면 전체에 태깅한다.

#### 3.1.4 프롬프트 개선 사항 반영 (RULES.md 또는 lib/prompts 수정)

TC 생성 프롬프트에 다음을 추가한다:

```
[신규 추가 규칙]

9. 피드백 패턴 적용
   - feedback/common-fix-patterns.md의 5개 패턴을 TC 생성 시 반드시 적용
   - 사전조건: 계정 ID + 권한명 + 환경(DEV) + 연동 상태 필수 포함
   - 실행절차: specs/{FZ}.md의 path 그대로 사용, 단계별 번호
   - 기대결과: alert-confirm-corpus.md 문구 정확 인용

10. 시스템 태그 자동 부여
   - specs/{FZ}.md의 system 필드를 TC 메타데이터에 반영
   - TC ID 또는 별도 컬럼으로 WZ/WF/WZ-Admin 표기

11. 불명확 사항 표기
   - 기획서에서 동작이 명확하지 않은 경우 비고란에 [확인필요] + 질문 형태로 기록
   - 예: "[확인필요] OFF 상태에서 청구분류 저장이 가능한지 기획서에서 미정의"
```

**소스 파일 위치 (스크립트 실행 전 필수 확인):**

> 아래 두 파일이 `기획데이터/` 폴더에 있어야 스크립트가 동작합니다.
> 없을 경우 Day 0 작업 전에 해당 경로에 복사하세요.

| 파일 | 기대 경로 | 비고 |
|------|---------|------|
| `25IZ18_연차료연동_TC정리.xlsx` | `기획데이터/25IZ18_연차료연동_TC정리.xlsx` | Day1·Day2 시트 포함 |
| `25IZ18_연차료연동_통합레퍼런스.xlsx` | `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` | 03~09시트 포함 |

**Handoff 포인트 (Claude Code에게):**
- `feedback/tc-corrections.csv`: `기획데이터/25IZ18_연차료연동_TC정리.xlsx` Day1·Day2 시트에서 자동 추출하는 Python 스크립트 작성 필요
- `feedback/common-fix-patterns.md`: 위 내용을 파일로 생성
- `feedback/alert-confirm-corpus.md`: `기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx` 08시트에서 자동 추출
- `specs/*.md`: 62개 파일에 `system:` 필드 일괄 추가 (`통합레퍼런스.xlsx` 06시트 참조)
- `RULES.md` 또는 TC 생성 프롬프트: 규칙 9~11 추가

---

### 3.2 [P0] F-011: Phase/Tier 자동 분류 체계

**목적:** TC 생성 시 Phase/Tier를 자동 태깅하여, 실무자가 수동으로 218건을 재분류하는 작업을 제거한다.

#### 3.2.1 Tier 분류 기준 (범용 프레임워크)

WZ연차료연동의 실제 분류 결과를 일반화하여, **프로젝트에 관계없이 적용 가능한** Tier 기준을 정의한다.

| Tier | 명칭 | 분류 기준 (범용) | WZ연차료연동 적용 예 |
|------|------|---------------|-----------------|
| **T1** | 핵심 흐름 | E2E 정상 시나리오, 상태 전이 핵심 경로, API 정상 처리, 필수 데이터 생성 | 접수→접수중→접수완료 흐름, 고객KEY 생성 |
| **T2** | 기능 검증 | API 실패 처리, 유효성 검증(필수값 미입력), Alert/Confirm 문구 확인, 출력 항목 정합성 | Alert 문구 확인, 필수값 미입력 시 저장 차단 |
| **T3** | 권한 분기 | 권한/역할별 메뉴·버튼 노출 차이, 접근 제한 | Group A~D 권한별 접근 차이 |
| **T4** | UI 디테일 | 정렬 순서, 줄바꿈, 금액 포맷, 페이징, 스크롤 위치, Date Picker | 리스트 정렬, 금액 천단위 구분 |

**자동 분류 로직:**

```
분류 규칙 (우선순위 순):

1. conditions CSV의 tc_generated 행에서:
   - trigger가 상태 전이(iz-state-transitions.csv allowed:true)에 해당 → T1
   - trigger가 MUST NOT 음성 검증 → T1
   - trigger가 API 실패 / 유효성 검증 → T2
   
2. TC 테스트 관점(test_perspective)에서:
   - N(정상): E2E 연결 TC면 T1, 단일 기능이면 T2
   - E(예외): API 실패·빈 상태 → T2
   - A(접근): 권한 관련 → T3
   - R(표시): 출력 항목 → T2, 포맷·정렬 → T4
   - D(데이터): 정합성 → T2

3. permissions 참조:
   - 특정 권한 그룹에서만 실행 가능한 TC → T3
   
4. UI 키워드 탐지:
   - 정렬, 줄바꿈, 포맷, 페이징, 스크롤, 위치, 색상 → T4
```

#### 3.2.2 Phase 분류 기준 (실행 순서)

Tier와 별개로, **실행 시점**을 결정하는 Phase를 정의한다.

| Phase | 실행 시점 | 포함 Tier | 실행 조건 |
|-------|---------|----------|---------|
| **Phase 1 (Early)** | 개발 배포 직후, 즉시 실행 | T1 전체 + T2 중 API 실패 처리 | 없음 (항상 실행) |
| **Phase 2 (Late)** | Phase 1 전체 PASS 후 실행 | T2 나머지 | Phase 1 PASS율 100% |
| **Phase 3 (Deferred)** | 개발 완성 후 별도 일정 | T3 + T4 | 해당 기능 개발 완료 확인 |

**Mock TC 자동 식별:**

Mock TC는 Phase와 별개로 태깅한다.

```
Mock 판별 규칙:
- 사전조건 또는 실행절차에 "WF에서 ~ 이벤트 발생" 패턴이 포함
- 또는 iz-state-transitions.csv에서 전환 담당이 "WF" 또는 "WIPSFee"인 전이에 해당하는 TC
- 또는 TC ID가 ST-TC-* 패턴 (통합테스트)
→ mock: true 태깅
→ Excel 출력 시 "Mock여부" 컬럼에 표시
→ 실행 플랜에서 "개발자 참석 필요" 메모 자동 추가
```

#### 3.2.3 커맨드 추가

```
/tc:go {화면코드}     → (기존) + Tier/Phase/Mock 자동 태깅 추가
/tc:phase1            → Phase 1 (Early) TC만 추출 출력
/tc:phase2            → Phase 2 (Late) TC만 추출 출력
/tc:mock              → Mock 필요 TC 전체 목록 출력
/tc:deferred          → Phase 3 (Deferred) TC + 제외 사유 목록
/tc:plan {days} {people}  → 실행 플랜 자동 생성 (일수×인원 기반 배분)
```

#### 3.2.4 `/tc:plan` — 실행 플랜 자동 생성 (범용)

TC정리.xlsx의 "실행 요약" 시트를 자동으로 생성하는 커맨드이다.

**입력:**
```
/tc:plan 2 1    # 2일, 1명
```

**출력 (자동 생성):**
```markdown
## 실행 플랜 — 2일 × 1명

### 요약
- 전체 TC: 278건
- 실행 대상: 218건 (Phase 1: 156건, Phase 2: 62건)
- 후순위: 56건 (T3: 24건, T4: 32건)
- Mock: 9건 (Day2 오후 배치, 개발자 필수 참석)

### Day1 (106건)
| 시간대 | 범위 | T1 | T2 | 건수 |
|--------|------|----|----|------|
| 오전 | FZ001~FZ008 | 33 | 20 | 53 |
| 오후 | FZ009~FZ0191 | 42 | 11 | 53 |

### Day2 (112건)
| 시간대 | 범위 | T1 | T2 | 건수 | Mock |
|--------|------|----|----|------|------|
| 오전+오후 전반 | FZ020~FZ0341 | 40 | 20 | 60 | 0 |
| 오후 후반 | FZ035~FZ048 + ST + E2E | 41 | 11 | 52 | 9 |

### Mock 사전 협의 필요 (Day1에 요청)
- ST-TC-009~017: Ack, 반려(긴급/중복), 공동고객확인취소, 리마인더, 청구, 입금, 납부완료
- 담당: WF Admin (2025043)
```

**Handoff 포인트 (Claude Code에게):**
- TC 생성 파이프라인에 Tier/Phase/Mock 자동 태깅 로직 추가
- `RULES.md`에 `/tc:phase1`, `/tc:phase2`, `/tc:mock`, `/tc:deferred`, `/tc:plan` 커맨드 추가
- `gen_tc_excel.py`에 Phase/Tier/Mock 컬럼 추가 (3.4절 참조)
- Tier 분류 규칙은 `rules/tier-classification.md`로 분리하여 프로젝트별 커스터마이징 가능하게

---

### 3.3 [P0] F-012: 통합레퍼런스 기반 TC 보완

**목적:** 통합레퍼런스.xlsx에서 발견된 누락 항목을 TC로 추가하고, 이를 TC 생성 파이프라인에 반영한다.

#### 3.3.1 추가 TC 목록

| TC ID (신규) | 소스 | 내용 | Tier |
|-------------|------|------|------|
| E2E-IZ-TC-006 | 04_상태값_전이 | 리마인더 회신 > 모든연차 미이용 → 타사이관 전환 확인 | T1 |
| FZ044-TC-NEW-1 | 09_비용처리 | 청구 수신 후 비용 WORK '연차료-3회차' 자동생성 확인 | T1 |
| FZ044-TC-NEW-2 | 09_비용처리 | 디자인번호 있는 경우 WORK명 '{디자인번호} 연차료-3회차' 확인 | T2 |
| FZ044-TC-NEW-3 | 09_비용처리 | 비용 3행 (관납료/해외수수료/윕스수수료) 자동생성 확인 | T1 |
| FZ016-TC-REG-1 | MantisBT #4684 | 이관연차 소수점 '3.5' 입력 → 저장 성공 (미국 건 대응) | T2 |
| FZ016-TC-REG-2 | MantisBT #4684 | 이관연차 '20' 이상 입력 → 허용 여부 확인 | T2 |
| FZ016-TC-REG-3 | MantisBT #4684 | 등록건 이관연차 '1' 입력 → 4 이상 경고 확인 | T2 |
| FZ016-TC-REG-4 | MantisBT #4684 | 이관연차 '4444' 입력 → API 오류 재현 수정 확인 (회귀) | T1 |
| Alert-TC-001~029 | 08_Alert_Confirm | 29개 Alert/Confirm 문구 정확도 확인 (기존 TC 기대결과에 문구 미반영 건) | T2 |

#### 3.3.2 L3 상태 전이 업데이트

현재 `iz-state-transitions.csv`에 접수취소 경로가 3개만 정의되어 있다. 4번 경로를 추가한다.

```csv
# 추가 행
from,to,trigger,allowed,tc_generated,mock_required
검토중,타사이관,리마인더회신_모든연차미이용,true,false,true
```

#### 3.3.3 사용자 권한 TC 보완 (T3 — Phase 3)

통합레퍼런스 05시트 + TC정리.xlsx `사용자권한별_Case_TC계획` 시트를 기반으로, 4개 Case의 권한 TC를 구조화한다.

| Case | 권한 그룹 | 대표 계정 | TC 수 |
|------|---------|---------|-------|
| Case A | 출원일반 (전체 접근) | test_01 | 기존 TC에 포함 (T1/T2) |
| Case B | 협력일반 (본인 TASK만) | test_05 | 8건 신규 |
| Case C | 열람 전용 (비용일반·출원리더) | test_02, test_07 | 8건 신규 |
| Case D | 접근 불가 (발명·평가) | test_03, test_13 | 5건 신규 |

이 TC는 전부 T3으로 태깅되며, Phase 3(Deferred)에 배치된다. `permissions/iz-annuity-permissions.md`에 Case A~D 구조를 추가한다.

**Handoff 포인트 (Claude Code에게):**
- 위 신규 TC를 `tc/` 폴더에 Markdown으로 생성
- `iz-state-transitions.csv`에 4번 경로 추가
- `conditions/` 관련 CSV에 신규 TC 행 추가 및 `tc_generated: true` 업데이트
- `permissions/iz-annuity-permissions.md`에 Case A~D 구조 추가
- 품질 게이트 재실행하여 통과 확인

---

### 3.4 [P0] F-013: Excel 실행시트 고도화

**목적:** `gen_tc_excel.py`가 출력하는 Excel 실행시트를 TC정리.xlsx 수준으로 고도화한다.

#### 3.4.1 컬럼 추가

```python
# 기존 컬럼
["순번", "TC ID", "섹션", "기능그룹", "화면코드", "테스트관점", "우선순위",
 "TC 제목", "사전조건", "테스트절차", "기대결과"]

# v2.0 추가 컬럼
["순번", "Phase", "Tier(★/▲)", "TC ID", "시스템(WZ/WF)", "화면코드",
 "TC 제목", "사전조건", "실행절차", "기대결과",
 "Mock여부", "결과(P/F)", "이슈ID", "비고"]
```

변경 사항:
- **Phase** 컬럼: Phase 1 / Phase 2 / Phase 3
- **Tier** 컬럼: ★필수(T1) / ▲중요(T2) / T3 / T4
- **시스템** 컬럼: WZ / WF / WZ-Admin
- **Mock여부** 컬럼: Y/N (Mock TC 자동 태깅 결과)
- **결과** 컬럼: 빈칸 (테스트 실행 시 기입)
- **이슈ID** 컬럼: MantisBT 이슈 번호 기입용
- **비고** 컬럼: [확인필요] 메모 등

#### 3.4.2 시트 구조

TC정리.xlsx의 구조를 참고하여 다중 시트로 출력한다.

| 시트명 | 내용 |
|--------|------|
| 실행 요약 | 전체 TC 수, Tier별 건수, Phase별 건수, Mock 건수, 일정 배분 |
| Phase 1 실행시트 | T1 + T2(API실패) — 즉시 실행 대상 |
| Phase 2 실행시트 | T2 나머지 — Phase 1 PASS 후 실행 |
| Phase 3 (후순위) | T3 + T4 — 제외 사유 명시 |
| Mock 목록 | Mock TC 목록 + 사전 협의 사항 |
| 사전세팅 Flow | 테스트 전 환경 세팅 절차 (계정 정보 포함) |
| 이슈 전달 템플릿 | 이슈 발견 시 기록 양식 (No, 발견일, TC ID, 이슈 요약, 재현 절차, 기대vs실제, 심각도, 스크린샷) |

#### 3.4.3 사전세팅 Flow 시트 자동 생성

TC정리.xlsx `WZ연차료연동관련 WF 사전세팅 Flow정리` 시트를 참고하여, 테스트 시작 전 필요한 환경 세팅을 자동 출력한다.

```markdown
# 사전세팅 Flow (자동 생성)

## 계정 정보
| 시스템 | 구분 | 아이디 | 비밀번호 | 역할 |
|--------|------|--------|---------|------|
| WZ | 관리자 | mnm003 | uiop7890* | 연동 설정 |
| WZ | 출원담당자 | test_01 | uiop7890* | 접수/리마인더 |
| WF | Front | imdohee11@wips.co.kr | (이메일 인증) | 신건확인/Ack |
| WF | Admin | 2025043 | (그룹웨어) | Ack/반려/리마인더 Mock |

## 세팅 절차
1. WF Admin > 고객관리 > IPAZON 사용여부 ON → 고객KEY 생성
2. WZ Admin > 메뉴설정 > WIPS연차료서비스 연동 ON → 매핑 확인
3. WZ Admin > 사용자 관리 > 비용 메뉴 권한 체크
4. ...
```

이 데이터는 `permissions/iz-annuity-permissions.md`와 통합레퍼런스 03시트(전체프로세스) Phase 0에서 자동 추출한다.

**Handoff 포인트 (Claude Code에게):**
- `gen_tc_excel.py` 수정: 위 컬럼·시트 구조 반영
- Phase/Tier/Mock/System 데이터는 TC markdown의 YAML frontmatter에서 읽어오는 방식
- 사전세팅 Flow는 `permissions/` + `domain/` 파일에서 자동 추출
- 이슈 전달 템플릿은 빈 양식으로 자동 생성

---

### 3.5 [P1] F-014: 품질 게이트 확장 (v2.0)

**목적:** v1.0의 6개 체크에 피드백 기반 체크 항목을 추가한다.

| 체크 | 내용 | 신규 여부 | 실패 시 동작 |
|------|------|---------|------------|
| 체크 1~6 | (기존 유지) | 기존 | 기존 동작 |
| **체크 7** | Alert/Confirm 문구 커버리지: `alert-confirm-corpus.md`의 29개 트리거 중 TC 기대결과에 해당 문구가 포함된 비율 | **신규** | 경고 + 누락 문구 리스트 출력 |
| **체크 8** | 사전조건 계정 구체성: TC 사전조건에 계정 ID가 포함되지 않은 TC 건수 | **신규** | 경고 + 해당 TC 리스트 |
| **체크 9** | Phase/Tier 태깅 완전성: Tier가 미지정된 TC 건수 | **신규** | 경고 |
| **체크 10** | Mock 식별 완전성: ST-TC-* 패턴이면서 mock:false인 TC | **신규** | 자동 수정 |

**Handoff 포인트 (Claude Code에게):**
- TCGen 품질 게이트는 Python 스크립트가 아닌 **Claude 프롬프트 기반**으로 동작함. 체크 7~10은 `RULES.md` 품질 게이트 섹션에 프롬프트 규칙으로 추가
- `alert-confirm-corpus.md`를 참조하는 문구 매칭은 Claude가 TC 기대결과와 코퍼스를 비교하는 방식으로 구현 (별도 Python 스크립트 불필요)

---

### 3.6 [P1] F-015: Playwright 자동화 기획 & Phase 1 구현

**목적:** Phase 1(Early) TC 중 자동화에 적합한 TC를 선별하고, 실제 실행 가능한 Playwright spec을 생성한다.

#### 3.6.1 자동화 적합성 분류 (범용 기준)

| 분류 | 기준 | 자동화 방법 | 예시 |
|------|------|-----------|------|
| **최적** | 입력 → 출력이 결정적, UI 셀렉터로 검증 가능 | 단순 셀렉터 + 텍스트 어설션 | 로그인, 화면 진입, 버튼 상태, 국가명 출력 |
| **적합** | 상태 전이를 포함하지만 경로가 명확 | Multi-page + WF Admin Mock 제어 | 접수→접수중 전환, Ack→접수완료 전환 |
| **수동 병행** | 시각적 판단 필요, 비용 대비 효과 낮음 | 스크린샷 비교(참고용) | 페이지 레이아웃, 색상, 스크롤 위치 |
| **자동화 불가** | 보안·인증 특수성, 물리 환경 의존 | 수동 유지 | 유지료담당자 계정 수동 로그인 |

#### 3.6.2 Phase 1 자동화 대상 TC 선정

접근 가능한 3개 시스템 URL을 기반으로 선정한다.

**접근 가능 시스템:**
- IPAZON Front (WZ): `http://dev.ipazon.com` (추정, 실제 URL 확인 필요)
- IPAZON Admin (WZ-Admin): `http://admin.ipazon.com` (추정)
- WIPSFee Admin (WF): `http://wf-admin.wipsmin.com` (추정)

**[확인필요] 실제 개발 서버 URL은 발표 전까지 확인 필요**

| 우선순위 | TC ID | 제목 | 시스템 | 자동화 유형 |
|---------|-------|------|--------|-----------|
| 1 | FZ002-TC-002 | ON 저장 시 고객KEY 생성 확인 | WF | 입력→저장→결과 확인 |
| 2 | FZ003-TC-001 | 연동 ON → 연동성공 문구 출력 | WZ-Admin | 토글→저장→텍스트 확인 |
| 3 | FZ007-TC-010 | 접수 완료 후 상태 '접수중' 전환 | WZ | 상태 전이 확인 |
| 4 | FZ016-TC-REG-1 | 이관연차 '3.5' 소수점 입력 성공 | WZ | 입력 유효성 |
| 5 | FZ016-TC-REG-4 | 이관연차 '4444' 오류 확인 (회귀) | WZ | 입력 유효성 |
| 6 | FZ007-TC-004 | 연차정보 입력 팝업 출력 | WZ | 버튼 클릭→팝업 확인 |
| 7 | Alert 문구 TC | 국가명·상태값 출력 확인 | WZ | 텍스트 어설션 |

#### 3.6.3 Playwright 프로젝트 구조

```
playwright/
├── playwright.config.ts          # baseURL, 프로젝트별 설정
├── fixtures/
│   ├── auth.ts                   # 로그인 공통 fixture (계정별)
│   └── test-data.ts              # 테스트 데이터 (계정 정보 등)
├── specs/
│   ├── phase1/
│   │   ├── FZ002-key-generation.spec.ts
│   │   ├── FZ003-integration-on.spec.ts
│   │   ├── FZ007-reception-status.spec.ts
│   │   ├── FZ016-annuity-validation.spec.ts
│   │   └── alert-text-verification.spec.ts
│   └── e2e/
│       └── full-flow.spec.ts     # E2E: 접수→Ack(Mock)→납부완료
└── helpers/
    └── wf-admin-mock.ts          # WF Admin Mock 제어 헬퍼
```

#### 3.6.4 TC → Playwright spec 자동 변환 규칙

TC markdown → `.spec.ts` 변환 시 다음 매핑을 적용한다.

| TC 필드 | Playwright 매핑 |
|---------|----------------|
| 사전조건 | `test.beforeEach()` — 로그인, 화면 진입 |
| 실행절차 (각 단계) | `test()` 내부 step — `page.goto()`, `page.fill()`, `page.click()` |
| 기대결과 | `expect()` 어설션 — `toHaveText()`, `toBeVisible()`, `toHaveValue()` |
| Alert 문구 | `page.on('dialog')` 핸들러 → `dialog.message()` 비교 |
| Mock 필요 | `wf-admin-mock.ts` 헬퍼 호출 (별도 브라우저 컨텍스트) |

**범용화 포인트:** `gen_tc_playwright.py` (또는 `.ts`) 스크립트를 만들어, TC markdown을 입력으로 spec.ts를 출력하는 변환기를 구현한다. 이 변환기는 WZ연차료연동에 종속되지 않고, TC markdown의 YAML frontmatter + 본문 구조만으로 동작해야 한다.

**Handoff 포인트 (Claude Code에게):**
- `playwright/` 디렉터리 구조 생성
- `playwright.config.ts` 작성 (baseURL은 환경변수로, 현재 dev URL 확인필요)
- `fixtures/auth.ts` — `permissions/iz-annuity-permissions.md`의 계정 정보를 참조
- Phase 1 대상 TC 7건의 `.spec.ts` 파일 작성
- `gen_tc_playwright.py` 변환기는 P2로 분류 (이번 스프린트에서는 수동 작성)

#### 3.6.5 [P1] Playwright 실행 및 리포트 도출

**목적:** 작성한 spec을 실제로 실행하여 통과/실패 결과를 HTML + JSON + Markdown으로 산출한다.

**실행 전략 — Mock 모드 (DEV 서버 URL 미확정 기간):**

실 DEV 서버 URL이 확정되기 전에는 각 spec 파일 내부에 `page.setContent()` + 인라인 mock HTML을 사용한다.  
mock HTML은 TC 기대결과를 JavaScript로 구현하여 실제 validator/dialog 동작을 시뮬레이션한다.  
URL이 확정되면 `page.setContent()` 블록을 `page.goto()` + 실제 셀렉터로 교체한다.

| 모드 | 실행 명령 | 비고 |
|------|----------|------|
| Mock 실행 (로컬) | `npm run test:mock` | DEV 서버 불필요, 즉시 실행 가능 |
| 실 서버 실행 | `npm run test:real` | `.env` 파일에 URL 필요 |
| 리포트 열기 | `npm run report` | `test-results/playwright-report/index.html` |

**리포트 산출물:**

| 파일 | 형식 | 도구 |
|------|------|------|
| `test-results/playwright-report/index.html` | HTML (interactive) | Playwright built-in |
| `test-results/results.json` | JSON | Playwright JSON reporter |
| `test-results/playwright-summary.md` | Markdown | `scripts/gen-playwright-report.py` |

**NFR-018:** Phase 1 spec 5건 전체가 mock 모드에서 실행되어 `playwright-report/index.html`이 발표 자료로 활용 가능해야 한다.

---

### 3.7 [P2] F-016: TC 생성 결과 자동 비교 리포트

**목적:** v1.0 TC와 v2.0 TC를 자동 비교하여, 품질 개선을 정량적으로 증명한다.

발표 시 사용할 비교 리포트를 자동 생성한다.

| 비교 항목 | v1.0 | v2.0 | 개선율 |
|-----------|------|------|--------|
| 총 TC 수 | 278 | {자동 집계} | — |
| 사전조건에 계정ID 포함 비율 | {자동 측정} | {자동 측정} | +N% |
| Alert 문구 정확 반영 비율 | {자동 측정} | {자동 측정} | +N% |
| Tier 자동 분류 정확도 | 0% | {TC정리 대비 일치율} | +N% |
| [확인필요] 태그 건수 | 0 | {자동 집계} | 모호성 가시화 |

**Handoff 포인트 (Claude Code에게):**
- `scripts/compare-tc-versions.py` 작성
- v1.0 TC 폴더와 v2.0 TC 폴더를 입력받아 비교 리포트 Markdown 생성

---

## 4. 비기능 요구사항

### 4.1 범용성 (모든 F-0XX 항목 공통)

| ID | 요구사항 |
|----|----------|
| NFR-010 | Tier 분류 규칙은 `rules/tier-classification.md`로 분리하여 프로젝트별 커스터마이징 가능 |
| NFR-011 | Phase 분류 기준은 `rules/phase-policy.md`로 분리하여 프로젝트별 조정 가능 |
| NFR-012 | Alert/Confirm 문구 코퍼스는 프로젝트별 `domain/{project}-alerts.md`로 분리 |
| NFR-013 | 피드백 패턴은 `feedback/common-fix-patterns.md`로 분리하여 프로젝트가 바뀌어도 공통 패턴 유지 |
| NFR-014 | Playwright 변환기 `gen_tc_playwright.py`는 TC YAML frontmatter만 의존, 프로젝트 하드코딩 없음 |

### 4.2 발표 시연 가능성

| ID | 요구사항 |
|----|----------|
| NFR-015 | v2.0 TC를 생성하고 Excel로 출력하는 전체 과정이 5분 이내 시연 가능 |
| NFR-016 | v1.0 vs v2.0 비교 리포트가 발표에 활용 가능 — **D-2 일정상 수동 비교표(Markdown)로 대체 허용**. `compare-tc-versions.py` 자동화는 F-016(P2)으로 분리 |
| NFR-017 | Playwright Phase 1 spec 2건 이상이 실제 실행되어 발표에 시연 가능 |
| NFR-018 | Phase 1 spec 5건 전체 mock 모드 실행 → `playwright-report/index.html` 발표 활용 가능 |

---

## 5. 파일 구조 변경 요약 (Handoff 총정리)

### 5.1 신규 생성 파일

```
feedback/
├── tc-corrections.csv              # [P0] TC정리.xlsx에서 추출한 수정 페어
├── common-fix-patterns.md          # [P0] 5개 반복 수정 패턴 (프롬프트 주입)
└── alert-confirm-corpus.md         # [P0] 통합레퍼런스 08시트 29개 문구

rules/
├── tier-classification.md          # [P0] Tier T1~T4 분류 규칙 (범용)
└── phase-policy.md                 # [P0] Phase 1~3 분류 정책 (범용)

playwright/
├── playwright.config.ts            # [P1] Playwright 프로젝트 설정
├── fixtures/auth.ts                # [P1] 로그인 공통 fixture
├── fixtures/test-data.ts           # [P1] 테스트 데이터
├── specs/phase1/*.spec.ts          # [P1] Phase 1 TC 7건 spec
├── specs/e2e/full-flow.spec.ts     # [P2] E2E 전체 흐름 spec
└── helpers/wf-admin-mock.ts        # [P2] WF Admin Mock 헬퍼

scripts/
├── extract-feedback.py             # [P0] TC정리.xlsx → feedback/ 추출 스크립트
├── extract-alerts.py               # [P0] 통합레퍼런스 08시트 → alert-confirm-corpus.md
├── tag-system-field.py             # [P0] specs/*.md에 system 필드 일괄 추가
└── compare-tc-versions.py          # [P2] v1.0 vs v2.0 비교 리포트 생성
```

### 5.2 수정 파일

| 파일 | 수정 내용 | 우선순위 |
|------|---------|---------|
| `RULES.md` | 규칙 9~11 추가, 커맨드 5개 추가 (/tc:phase1, /tc:phase2, /tc:mock, /tc:deferred, /tc:plan) | P0 |
| `specs/*.md` (62개) | `system:` 필드 추가 (WZ/WF/WZ-Admin) | P0 |
| `domain/ipazon-workflow-rules.md` | Alert/Confirm 섹션 추가 (alert-confirm-corpus.md 참조) | P0 |
| `domain/iz-state-transitions.csv` | 접수취소 4번 경로 추가 | P0 |
| `permissions/iz-annuity-permissions.md` | Case A~D 권한 그룹 구조 추가, 테스트 계정 전체 정보 추가 | P0 |
| `gen_tc_excel.py` | 컬럼 추가, 다중 시트 출력, 사전세팅 Flow 자동 생성 | P0 |
| TC 생성 프롬프트 (RULES.md 또는 prompts) | 피드백 패턴 5개 + 시스템 태그 + [확인필요] 규칙 | P0 |
| 품질 게이트 스크립트 | 체크 7~10 추가 | P1 |

### 5.3 재생성 파일

| 파일 | 내용 | 우선순위 |
|------|------|---------|
| `tc/*.md` (28개+) | v2.0 규칙 반영하여 TC 재생성 | P0 |
| `tc-output/기획테스트_TC_실행시트.xlsx` | v2.0 포맷으로 재출력 | P0 |
| `conditions/*.csv` | 신규 TC 반영하여 tc_generated 업데이트 | P0 |

---

## 6. 실행 로드맵

### 이번 스프린트 (D-2 → 발표일)

```
Day 0 (오늘, 3/30)
  ├── [P0] 소스 파일 위치 확인 — TC정리.xlsx, 통합레퍼런스.xlsx → 기획데이터/ 배치
  ├── [P0] feedback/ 데이터 추출 스크립트 작성 + 실행
  ├── [P0] alert-confirm-corpus.md 생성
  ├── [P0] specs/*.md system 필드 일괄 추가
  ├── [P0] rules/tier-classification.md, rules/phase-policy.md 작성
  ├── [P0] RULES.md 프롬프트 규칙 9~11 추가, 커맨드 추가
  ├── [P0] permissions/ Case A~D 구조 추가
  └── [P1] 개발 서버 URL 확인 (WZ/WZ-Admin/WF) — Day 1 Playwright 시연의 blocking dependency

Day 1 (3/31)
  ├── [P0] TC 재생성 (v2.0 규칙 적용, 278건+α)
  ├── [P0] gen_tc_excel.py 수정 + Excel 재출력
  ├── [P0] 품질 게이트 재실행 (기존 6 + 신규 4)
  ├── [P1] Playwright 환경 구성 + Phase 1 spec 2~3건 작성
  └── [P1] v1.0 vs v2.0 비교 리포트 생성

Day 2 (4/1 — 발표일 오전)
  ├── 발표 리허설: TC 생성 시연 + Excel 비교 + Playwright 실행
  └── 발표
```

### 발표 후 (다음 스프린트)

```
Week 2
  ├── [P1] Playwright Phase 1 나머지 spec 작성 (7건 전체)
  ├── [P1] gen_tc_playwright.py 변환기 구현
  ├── [P2] E2E 전체 흐름 spec + WF Admin Mock 헬퍼
  └── [P2] CI/CD 파이프라인 연결 (GitHub Actions)

Week 3
  ├── [P2] TC 비교 리포트 자동화
  ├── [P2] 다른 프로젝트(HIPAS 등)에 범용 규칙 적용 테스트
  └── [P2] TC Pilot 웹앱과 TCGen 연동 검토
```

---

## 7. 발표 구성안 (40분 기준)

```
[5분] 1. 프로젝트 배경 & v1.0 결과 요약
  - 6 Layer → 278 TC → 품질 게이트 통과
  - "AI가 만든 TC, 실제로 써보니 어땠는가?"

[10분] 2. 갭 분석 — TC정리.xlsx 피드백 결과
  - 278건 중 60건 제외, 다수 재작성이 필요했던 이유
  - 5가지 수정 패턴 소개 (사전조건 구체화, 경로 수정, Alert 문구, 시스템 구분, 모호성 표기)
  - "이 수정을 매번 사람이 해야 하는가?"

[10분] 3. v2.0 개선 — 피드백 루프를 구조에 녹이다
  ① 피드백 데이터셋 → 프롬프트 주입 (common-fix-patterns.md)
  ② Tier/Phase 자동 분류 → 수동 재분류 제거
  ③ Alert/Confirm 코퍼스 → 기대결과 문구 정확도 향상
  ④ Excel 실행시트 고도화 → TC정리.xlsx 수준 자동 생성

[10분] 4. 시연
  - v2.0 TC 생성 → Excel 출력 (Phase/Tier/Mock 자동 분류 확인)
  - v1.0 vs v2.0 비교 리포트 (사전조건 구체성, Alert 반영율)
  - Playwright spec 2건 실행 (이관연차 유효성 + Alert 문구)

[5분] 5. 로드맵 & Q&A
  - Playwright 확장, CI/CD, 다른 프로젝트 적용
```

---

## 부록 A: 테스트 계정 전체 정보 (TC정리.xlsx + 테스트계정정리.xlsx 통합)

### WZ (IPAZON) 계정

| No | ID | 비밀번호 | 역할(권한) | 이름 | 그룹 | 소속 | Case |
|----|-----|---------|----------|------|------|------|------|
| 1 | mnm003 | uiop7890* | 관리자(전체권한) | 김관리 | 지식재산권팀 | WIPS | — |
| 2 | test_01 | uiop7890* | 출원일반 | 이출원 | 출원파트 | WIPS | A |
| 3 | test_07 | uiop7890* | 출원리더 | 송출리 | 출원파트 | WIPS | C |
| 4 | test_05 | uiop7890* | 협력일반 | 정협력 | 협력파트 | WIPS | B |
| 5 | test_02 | uiop7890* | 비용일반 | 박비용 | 경영지원팀 | WIPS | C |
| 6 | test_03 | uiop7890* | 발명일반 | 최발명 | 선행기술연구소 | WIPS | D |
| 7 | test_13 | uiop7890* | 평가일반 | 배평가 | 경영지원팀 | WIPS | D |
| 8 | test_04 | uiop7890* | 협력사(외부) | (주)특허법률사무소 | — | 외부 | B |
| 9 | test_14 | uiop7890* | 협력일반A | 오협일A | 협력파트 | WIPS | B(페어) |
| 10 | test_15 | uiop7890* | 협력일반B | 류협일B | 협력파트 | WIPS | B(페어) |
| 11 | test_17 | uiop7890* | 연차일반A | 문연일A | 경영지원팀 | WIPS | B(연차) |
| 12 | test_18 | uiop7890* | 연차일반B | 신연일B | 경영지원팀 | WIPS | B(연차) |

### WF (WIPSFee) 계정

| No | 접속유형 | ID | 비밀번호/인증 | 용도 |
|----|---------|-----|------------|------|
| 1 | Front (사용자) | imdohee11@wips.co.kr | 이메일 인증 | 연차료서비스 프론트 |
| 2 | Admin (관리자) | 2025043 | 그룹웨어 비밀번호 | Mock 처리 (Ack/반려/리마인더) |

---

## 부록 B: 통합레퍼런스 → TCGen 레이어 매핑

| 통합레퍼런스 시트 | TCGen 레이어 | 활용 |
|----------------|------------|------|
| 01_개요_용어사전 | (참조용) | 프롬프트 컨텍스트 |
| 02_시스템구조_KEY설계 | L1 specs system 필드 | WZ/WF 구분 |
| 03_전체프로세스 | L3 상태전이 + 사전세팅 Flow | Phase 0~5 매핑 |
| 04_상태값_전이 | L3 iz-state-transitions.csv | 접수취소 4번 경로 추가 |
| 05_권한_매트릭스 | L4 permissions | Case A~D 구조화 |
| 06_화면별_기능정의 | L1 specs + L2 conditions | system 필드, 트리거 보완 |
| 07_연동데이터_전체 | L5 data fields | 방향(WF→WZ / WZ→WF) 구분 |
| 08_Alert_Confirm | L6 alert-confirm-corpus.md **(신규)** | TC 기대결과 문구 |
| 09_비용처리 | L6 domain rules + tc/ 신규 TC | 비용 WORK 자동생성 TC |

---

## 부록 C: 이번 PRD 기반 TRD/SRD 작성 가이드 (Claude Code Handoff)

### TRD (Technical Requirements Document) 작성 시 포함할 항목

1. **피드백 데이터 추출 스크립트 기술 명세** — `extract-feedback.py`, `extract-alerts.py`, `tag-system-field.py`의 입출력·의존성·실행 방법
2. **Tier/Phase 자동 분류 알고리즘 상세** — 분류 로직의 의사코드, 우선순위 충돌 처리, 엣지케이스
3. **gen_tc_excel.py 수정 명세** — openpyxl 시트 구조, 컬럼 매핑, 스타일링 규칙
4. **품질 게이트 체크 7~10 구현 명세** — 각 체크의 입력 파일, 비교 로직, 출력 포맷
5. **Playwright 프로젝트 구성 명세** — config, fixtures, helpers 기술 상세
6. **TC YAML frontmatter 스키마 업데이트** — tier, phase, mock, system 필드 추가

### SRD (System Requirements Document) 작성 시 포함할 항목

1. **TC 생성 규칙 업데이트** — 규칙 9~11 상세 동작 명세
2. **커맨드 동작 명세** — `/tc:phase1`, `/tc:plan` 등 각 커맨드의 입력·처리·출력
3. **품질 게이트 v2.0 체크리스트** — 10개 체크 전체 동작 테이블
4. **Tier 분류 규칙 상세** — 각 Tier의 판별 조건, 우선순위 규칙
5. **Phase 정책 상세** — Phase 전환 조건, Mock 배치 규칙
6. **Playwright 자동화 요구사항** — 대상 TC, 실행 환경, 실패 처리

---

*끝.*

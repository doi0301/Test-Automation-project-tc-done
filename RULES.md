# TCGen — 연차료연동(25IZ18) 화면기획

## 프로젝트 개요
IPAZON 연차료연동 서비스(25IZ18) 화면기획서(V1.33, FZ001~FZ048, 62개 화면)를
6 Layer로 구조화하여 TC를 자동 생성한다.

---

## 6 Layer 구조

| 레이어 | 경로 | 내용 |
|--------|------|------|
| L1 화면 스펙 | `specs/` | FZ 화면 단위 Markdown + YAML frontmatter |
| L2 조건 테이블 | `conditions/` | 1행=1조건 CSV, tc_generated 추적 |
| L3 상태 전이 | `domain/iz-state-transitions.csv` | allowed 기반 TC 생성 여부 결정 |
| L4 권한 매트릭스 | `permissions/iz-annuity-permissions.md` | 역할별 TC + 테스트 계정 |
| L5 데이터 필드 | `data/` | 항목별 입력방식·필수여부·DB 필드 |
| L6 도메인 규칙 | `domain/ipazon-workflow-rules.md` | MUST/MUST NOT/WHEN-THEN |

---

## /tc:go {화면코드} — 레이어 로딩 순서

1. `specs/{화면코드}.md` 로딩 → 대상 화면 파악
2. YAML frontmatter `related` → 관련 FZ 화면 specs 추가 로딩
3. YAML frontmatter `conditions_table` → `conditions/` CSV 로딩
4. `domain/iz-state-transitions.csv` → allowed:true 전이만 TC 대상
5. `permissions/iz-annuity-permissions.md` → 역할별 TC 계정 + 처리 조건
6. `data/` JSON → direction:both 필드 = 데이터 정합성 TC 자동 생성
7. `domain/ipazon-workflow-rules.md` → MUST NOT 금지 패턴, WHEN-THEN TC 소스
8. `rules/` 전체 → TC 생성 규칙 적용
9. TC 생성 완료 후 → `conditions/` CSV tc_generated 업데이트

---

## TC 생성 추가 규칙 (v2.0)

### 규칙 9: 피드백 패턴 적용
`feedback/common-fix-patterns.md`의 5개 패턴을 모든 TC 생성 시 반드시 적용한다.

- **패턴 1** 사전조건: 계정 ID + 권한코드 + 환경(DEV) + 연동 상태 필수 포함
- **패턴 2** 실행절차: `specs/{FZ}.md`의 `path` 값 그대로 사용, 단계별 번호 매기기
- **패턴 3** 기대결과: `feedback/alert-confirm-corpus.md` 문구 정확 인용, 백틱으로 감싸기
- **패턴 4** 시스템 태그: `specs/{FZ}.md`의 `system` 필드를 TC YAML `system`에 반영
- **패턴 5** 불명확 사항: 기획서 미정의 동작은 비고란에 `[확인필요] {질문}` 형태로 기록

### 규칙 10: Tier/Phase/Mock 자동 태깅
TC 생성 시 모든 TC에 아래 YAML 필드를 추가한다.

```yaml
tier: T1        # rules/tier-classification.md 기준 (T1|T2|T3|T4)
phase: Phase1   # rules/phase-policy.md 기준 (Phase1|Phase2|Phase3)
mock: false     # rules/phase-policy.md Mock 판별 기준 (true|false)
system: WZ      # specs/{FZ}.md의 system 필드 (WZ|WF|WZ-Admin)
```

### 규칙 11: 불명확 사항 표기
- 기획서에서 동작이 명확하지 않은 경우 임의 추정 금지
- 비고란에 `[확인필요] {무엇이 불명확한지} {누구에게 확인할지}` 형태로 기록
- [확인필요] 항목은 품질 게이트 체크 시 집계됨

---

## 품질 게이트

```
[기존 — v1.0]
체크 1: conditions/ CSV tc_generated:false 잔여 행 → 경고 + 보완 TC 자동 추가
체크 2: iz-state-transitions.csv allowed:true + tc_generated:false → 경고 + 보완 TC 자동 추가
체크 3: MUST NOT 해당 TC 존재 → 삭제
체크 4: 권한 역할별 TC 커버리지
        (출원일반/협력일반/연차일반/비용일반/발명일반 각 1개 이상) → 경고
체크 5: 연차료 도메인 규칙 TC 존재
        - 접수취소 4경로 각각 TC (직접/반려긴급/반려중복/리마인더회신_모든연차미이용)
        - TASK불러오기 권한별 범위 차이 TC
        - 역방향 상태 전이 금지 확인
        → 경고
체크 6: E2E 연결 TC 존재 (미접수→접수중→접수완료→검토중→검토완료→미납부 흐름) → 경고

[신규 — v2.0]
체크 7: Alert/Confirm 문구 커버리지
        feedback/alert-confirm-corpus.md의 29개 트리거 중
        TC 기대결과에 정확한 문구가 포함된 비율 95% 이상
        → 경고 + 누락 문구 리스트 출력
체크 8: 사전조건 계정 구체성
        TC 사전조건에 계정 ID가 포함되지 않은 TC 건수 0
        → 경고 + 해당 TC 리스트 출력
체크 9: Phase/Tier 태깅 완전성
        tier 또는 phase 미지정 TC 건수 0
        → 경고 + 해당 TC 리스트 출력
체크 10: Mock 식별 완전성
         ST-TC-* 패턴이면서 mock:false인 TC
         → 자동 수정 (mock:true로 변경)
```

---

## 커맨드

### 기존 커맨드

| 커맨드 | 사용 시점 |
|--------|---------|
| `/tc:go {화면코드}` | 복잡한 화면 (FZ007, FZ011, FZ017, FZ021) |
| `/tc:batch {그룹}` | 그룹 단위 배치 생성 |
| `/tc:fast` | 단순 반복 화면 |

### 그룹 배치 정의
```
/tc:batch A  → FZ001~FZ005 (설정·연동)
/tc:batch B  → FZ006~FZ013 (접수·현황)
/tc:batch C  → FZ014~FZ021 (입력·팝업)
/tc:batch D  → FZ022~FZ025 (접수프로세스)
/tc:batch E  → FZ026~FZ042 (리마인더·납부)
/tc:batch F  → FZ043~FZ048 (워크스페이스)
```

### 신규 커맨드 (v2.0)

| 커맨드 | 동작 | 출력 |
|--------|------|------|
| `/tc:phase1` | Phase 1(Early) TC 목록 추출 | tier:T1 전체 + tier:T2 중 API 실패 처리 목록 |
| `/tc:phase2` | Phase 2(Late) TC 목록 추출 | tier:T2 나머지 목록 |
| `/tc:mock` | Mock 필요 TC 전체 목록 | mock:true TC + 사전 협의 필요 항목 |
| `/tc:deferred` | Phase 3 TC 목록 + 제외 사유 | tier:T3+T4 목록, 제외 사유 명시 |
| `/tc:plan {days} {people}` | 실행 플랜 자동 생성 | 일수×인원 기반 Tier/Phase 배분표 + Mock 별도 배치 |

---

## Agent Teams 구조

```
팀 리드 (Opus)      agents/agent-lead.md
├── Agent A (Sonnet) FZ001~FZ013 (설정·연동 + 접수·현황)
├── Agent B (Sonnet) FZ014~FZ025 (입력·팝업 + 접수프로세스)
├── Agent C (Sonnet) FZ026~FZ042 (리마인더·납부)
└── Agent D (Sonnet) FZ043~FZ048 (워크스페이스)
```

---

## 주요 파일 참조

| 참조 목적 | 파일 |
|---------|------|
| 화면 전체 목록 | `SCREEN-INVENTORY.csv` |
| 권한 + 테스트 계정 | `permissions/iz-annuity-permissions.md` |
| 상태 전이 | `domain/iz-state-transitions.csv` |
| 도메인 규칙 | `domain/ipazon-workflow-rules.md` |
| TC 금지 패턴 | `rules/forbidden-patterns.md` |
| TC 형식 기준 | `rules/tc-conventions.md` |
| 온보딩 가이드 | `ONBOARDING-NEW-PROJECT.md` |

# Phase 분류 정책 (범용)

> 이 파일은 프로젝트에 무관하게 적용되는 범용 Phase 분류 정책을 정의합니다.
> Tier 분류(`rules/tier-classification.md`) 완료 후 Phase를 결정합니다.

---

## Phase 정의

| Phase | 명칭 | 실행 시점 | 포함 Tier |
|-------|------|---------|----------|
| Phase 1 | Early | 개발 배포 직후, 즉시 실행 | T1 전체 + T2 중 API 실패 처리 |
| Phase 2 | Late | Phase 1 전체 PASS 후 실행 | T2 나머지 |
| Phase 3 | Deferred | 개발 완성 후 별도 일정 | T3 + T4 |

---

## Phase 1 (Early) — 즉시 실행 대상

**포함 기준:**
- Tier = T1 전체
- Tier = T2 이면서 "API 실패 처리" 케이스

**실행 조건:** 없음 (배포 직후 항상 실행)

**목적:** "서비스가 기본적으로 동작하는가"를 빠르게 검증

---

## Phase 2 (Late) — Phase 1 PASS 후 실행

**포함 기준:**
- Tier = T2 (API 실패 처리 제외 나머지)
  - 유효성 검증, Alert/Confirm 문구, 출력 정합성, 데이터 정합성, 회귀 TC

**실행 조건:** Phase 1 PASS율 100%

**목적:** "기능이 완성도 있게 동작하는가"를 검증

---

## Phase 3 (Deferred) — 별도 일정 실행

**포함 기준:**
- Tier = T3 (권한 분기)
- Tier = T4 (UI 디테일)

**실행 조건:** 해당 기능 개발 완료 확인 후 별도 일정 수립

**목적:** 개발 우선순위가 낮은 항목을 후순위로 분리하여 핵심 검증 집중

---

## Mock TC 태깅 (Phase와 별개)

Phase 분류와 독립적으로 `mock: true/false`를 태깅한다.

**mock: true 판별 조건 (하나라도 충족 시):**

```
조건 A: 사전조건 또는 실행절차에 "WF에서 ~ 이벤트 발생" 패턴 포함
조건 B: iz-state-transitions.csv에서 해당 전이의 actor가 "WIPSFee" 또는 "WF"
조건 C: TC ID가 ST-TC-* 패턴 (통합테스트 시나리오)
```

**Mock TC 처리 방식:**
- `mock: true` YAML 필드 태깅
- Excel 출력 시 "Mock여부" 컬럼 → Y 표시
- "비고" 컬럼 → "개발자 참석 필요" 자동 기재
- `/tc:plan` 실행 플랜 생성 시 마지막 시간대에 배치
- Mock 사전 협의 필요 항목 별도 섹션으로 출력

---

## Tier → Phase 매핑 요약

```
T1                        → Phase 1
T2 (API 실패 처리)        → Phase 1
T2 (나머지)               → Phase 2
T3                        → Phase 3
T4                        → Phase 3
```

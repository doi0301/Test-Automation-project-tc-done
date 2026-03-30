# TCGen — System Requirements Document (SRD)

> **버전**: v1.0
> **작성일**: 2026-03-30
> **대상 시스템**: TCGen (AG + Claude Code 기반 TC 자동 생성 워크플로우)

---

## 1. 시스템 동작 요구사항

### ✅ 구현완료 (v1)

#### 1.1 TC 생성 규칙

- TC ID 형식: `TC-IZ-{화면코드}-{번호}` (예: TC-IZ-FZ007-001)
- 1 TC = 1 조건 분기 (conditions CSV 1행 = TC 1개 이상)
- `tc_generated: false` 행이 남아있으면 TC 생성 미완료로 판정
- MUST NOT 패턴에 해당하는 TC는 생성 즉시 삭제

#### 1.2 품질 게이트 — 6개 체크 (자동 실행)

| 체크 | 내용 | 실패 시 동작 |
|------|------|------------|
| 체크 1 | conditions/ CSV `tc_generated:false` 잔여 행 | 경고 + 보완 TC 자동 추가 |
| 체크 2 | iz-state-transitions.csv `allowed:true` + `tc_generated:false` | 경고 + 보완 TC 자동 추가 |
| 체크 3 | MUST NOT 해당 TC 존재 | 해당 TC 삭제 |
| 체크 4 | 역할별 TC 커버리지 (출원일반/협력일반/연차일반/비용일반/발명일반 각 1개 이상) | 경고 |
| 체크 5 | 연차료 도메인 규칙 TC (접수취소 3경로, TASK불러오기 권한별 차이, 역방향 전이 금지) | 경고 |
| 체크 6 | E2E 연결 TC (미접수→접수중→접수완료→검토중→검토완료→미납부 흐름) | 경고 |

**v1 결과**: 품질 게이트 전체 통과 (278개 TC)

#### 1.3 상태 전이 제약

- `iz-state-transitions.csv` `allowed:false` 전이에 대한 TC 생성 금지
- 유효 상태 전이 경로:
  ```
  미접수 → 접수중 → 접수완료 → 검토중 → 검토완료 → 미납부 → 입금대기 → 입금완료 → 납부완료
           ↓           ↓(반려3경로)  ↓            ↓(지시여부N)
         접수취소     접수취소      납부포기      납부포기
           ↓
          OUT(제외)
  ```

#### 1.4 MUST NOT 패턴 (TC 생성 금지)

- WIPS연차료서비스 연동 OFF 상태에서 API 호출 TC
- 유지료담당자(wipsfee*) 계정 수동 로그인 TC
- 접수조건 N인 TASK 접수 성공 TC
- 역방향 상태 전이 TC (`iz-state-transitions.csv allowed:false` 참조)
- 미접수→검토중·납부완료 직접 전이 TC
- 지시여부 Y 없이 검토완료→입금대기 직접 전이 TC

#### 1.5 WHEN-THEN 핵심 규칙 (TC 소스)

| WHEN | THEN |
|------|------|
| 접수 클릭 | 신건 발수값 TASK uid 전송 + 연차건 KEY 생성 |
| 공동출원인 Y | 공동고객 확인요청 메일 발송 |
| Ack 발송 | 이관연차·이관연차마감일·존속기간만료일 업데이트 |
| 리마인더 최신알 경과 | 리마인더 자동 재발송 |
| 오청구 발생 | 청구 재발송 (미납부 상태 유지) |
| 지시여부 N | 납부포기 전이 |

#### 1.6 L5 데이터 정합성 규칙

- `direction: both` 필드 → 데이터 정합성 TC 필수 생성
- 불확실 필드 → `tc_note: "[확인필요]"` 표기
- 현재 생성된 L5 파일: FZ009, FZ016, FZ032, FZ041 (4개)

---

### 🔜 Next Sprint

#### 1.7 Playwright 자동화 요구사항

- TC 파일에서 P1(정상케이스) TC 자동 추출 → `.spec.ts` 생성
- 테스트 계정: `permissions/iz-annuity-permissions.md` yeon000~yeon028 계정 활용
- 실행 환경: `BASE_URL=http://dev.ipazon.com`
- 실패 시: 스크린샷 자동 저장
- 저장 경로: `output/playwright/{화면코드}-normal.spec.ts`

#### 1.8 L5 전체 화면 자동 생성 요구사항

- 입출력 필드가 있는 화면 전체로 확장 (현재 4개 → 전체 대상 화면)
- `IPAZON_DB명세서_*.xlsx` + `specs/{FZ}.md` 자동 참조
- `direction: both` 필드 자동 탐지 → 데이터 정합성 TC 자동 연계

#### 1.9 TC 품질 비교 리포트 요구사항

- 팀원별 output/ 결과 비교
  - 총 TC 수 비교
  - 조건 커버리지(`tc_generated:true` 비율) 비교
  - MUST NOT 위반 건수 비교
  - 도메인 규칙 TC 반영 여부 비교
- 결과: 비교 리포트 Markdown + Excel 자동 생성

---

## 2. 제약사항

| 구분 | 내용 |
|------|------|
| 파싱 단위 | AG 1회 파싱 시 슬라이드 8~10장 이내 (초과 시 파싱 품질 저하) |
| 파일 충돌 | 에이전트별 담당 FZ 범위 비중복 유지 필수 |
| 공통 파일 | RULES.md, rules/, permissions/, domain/ — 읽기 전용, 임의 수정 금지 |
| 테스트 계정 | 유지료담당자(wipsfee*) 계정 수동 로그인 TC 생성 금지 |

---

## 3. 품질 기준

| 항목 | v1 기준값 | Next Sprint 목표 |
|------|----------|----------------|
| TC 총 수 | 278개 | Playwright P1 커버 30%+ |
| 품질 게이트 | 6개 체크 전체 통과 | CI/CD 자동 실행 |
| conditions 커버리지 | tc_generated:true 100% 달성 | 유지 |
| L5 생성 화면 수 | 4개 | 전체 입출력 화면 |
| Playwright spec | 0개 | P1 TC 전체 |
| MUST NOT 위반 | 0건 | 0건 유지 |

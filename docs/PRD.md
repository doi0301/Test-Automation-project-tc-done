# TCGen — Product Requirements Document (PRD)

> **버전**: v1.0
> **작성일**: 2026-03-30
> **대상 시스템**: TCGen (AG + Claude Code 기반 TC 자동 생성 워크플로우)
> **프로젝트**: 25IZ18 연차료연동 화면기획 (FZ001~FZ048, 62개 화면)

---

## 1. 제품 목적 & 배경

### 목적
화면기획서(PPT)를 입력으로 받아, 구조화된 6 Layer 분석을 거쳐 QA 실행 가능한 Test Case를 자동 생성하는 워크플로우 시스템.

### 배경
- 기존 방식: 기획서 → 수동 TC 작성 (시간 과다, 커버리지 불균일)
- 개선 방향: AG(멀티모달 파싱) + Claude Code(파일 생성·품질 게이트)를 조합한 반자동화 파이프라인 구축
- 이번 프로젝트에서 워크플로우를 체화하고 결과 품질을 검증

---

## 2. 사용자 & 사용 맥락

| 사용자 | 역할 | 주요 사용 시점 |
|--------|------|--------------|
| QA 엔지니어 | TC 생성·검증 담당 | Step 1(데이터 처리), Step 5(품질 게이트) |
| 기획 담당자 | 화면 기획서 제공, [확인필요] 항목 답변 | Step 3 파싱 품질 리뷰 |
| 팀 리드 | 전체 워크플로우 관리, 에이전트 배분 | Step 4 Agent Teams 조율 |

---

## 3. 기능 요구사항

### ✅ 구현완료 (v1 — 2026-03-30 기준)

#### 3.1 6 Layer 구조화
- **L1 화면 스펙** (`specs/`): FZ001~FZ048 총 62개 화면 Markdown 스펙 파일 생성
- **L2 조건 테이블** (`conditions/`): 61개 화면 CSV (1행=1조건, `tc_generated` 추적 컬럼 포함)
- **L3 상태 전이** (`domain/iz-state-transitions.csv`): allowed 기반 TC 생성 여부 결정
- **L4 권한 매트릭스** (`permissions/iz-annuity-permissions.md`): 역할별 TC 계정 + 처리 조건 정의
- **L5 데이터 필드** (`data/`): FZ009, FZ016, FZ032, FZ041 — 4개 화면 fields.json 생성
- **L6 도메인 규칙** (`domain/ipazon-workflow-rules.md`): MUST / MUST NOT / WHEN-THEN 규칙 정의

#### 3.2 TC 생성 파이프라인
- AG + Claude Code "샌드위치" 패턴으로 역할 분리
  - Claude Code: 세팅·품질 게이트
  - AG: 멀티모달 파싱·병렬 TC 생성
- Agent Teams 병렬 실행: A(FZ001~013) / B(FZ014~025) / C(FZ026~042) / D(FZ043~048) 4개 에이전트 동시 실행
- TC 총 278개 생성 완료

#### 3.3 커맨드 체계
- `/tc:go {화면코드}` — 복잡한 화면 단일 생성 (6 Layer 순서대로 로딩)
- `/tc:batch {그룹}` — 그룹 단위 배치 생성
- `/tc:fast` — 단순 반복 화면 빠른 생성

#### 3.4 품질 게이트 자동 실행
- 6개 체크 항목 자동 실행 (conditions 커버리지, 상태전이 커버리지, MUST NOT 위반, 권한 역할별 커버리지, 도메인 규칙 TC, E2E 연결 TC)
- 품질 게이트 통과 완료

#### 3.5 결과물 출력
- TC 파일: `tc/` 폴더 Markdown 형식 (28개 파일)
- Excel 출력: `tc-output/기획테스트_TC_실행시트.xlsx`

---

### 🔜 Next Sprint

#### 3.6 Playwright 자동화 (Step 6)
- TC → Playwright spec 파일(`.spec.ts`) 자동 생성
- AG에서 브라우저 직접 실행 및 1차 검증
- Claude Code에서 반복 수정 및 안정화
- 대상: 정상 케이스 우선 (P1 TC부터)

#### 3.7 L5 데이터 필드 전체 확장
- 현재 4개 화면만 생성 → 입출력 필드가 있는 전체 화면으로 확장
- `data/{화면코드}-fields.json` On-demand 생성 자동화

#### 3.8 팀간 TC 품질 비교 리포트
- 팀원별 TC 결과물 교차 비교 (조건 커버리지, 누락 조건, MUST NOT 위반)
- 비교 결과 자동 리포트 생성

#### 3.9 CI/CD 파이프라인 연결
- Playwright 테스트 자동 실행 파이프라인
- 품질 게이트 → Playwright 연속 실행 자동화

---

## 4. 성공 지표

| 지표 | v1 달성값 | Next Sprint 목표 |
|------|----------|----------------|
| TC 생성 수 | 278개 | Playwright 커버리지 30%+ |
| 조건 커버리지 | tc_generated:true 비율 측정 완료 | 95%+ |
| 품질 게이트 | 통과 | 자동화 파이프라인 통과 |
| L5 화면 수 | 4개 | 전체 입출력 화면 |
| Playwright spec | 0개 | P1 TC 전체 |

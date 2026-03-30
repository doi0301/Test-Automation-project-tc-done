# TCGen — Technical Requirements Document (TRD)

> **버전**: v1.0
> **작성일**: 2026-03-30
> **대상 시스템**: TCGen (AG + Claude Code 기반 TC 자동 생성 워크플로우)

---

## 1. 시스템 아키텍처

### 1.1 AG + Claude Code 샌드위치 패턴

```
[Claude Code]          [AG]                      [Claude Code]
Step 1                 Step 2~4                  Step 5~6
세팅 & 데이터 변환  →  파싱 & TC 병렬 생성    →  품질 게이트 & Git
- Excel → L4/L6 변환  - PPT 멀티모달 파싱       - conditions CSV 업데이트
- 환경 세팅            - L1/L2 생성              - 커버리지 체크
                       - Agent Teams 병렬 실행    - 보완 TC 자동 추가
```

### 1.2 6 Layer 구조

```
Input: 화면기획서 PPT (FZ001~FZ048, 62개 화면)
        ↓
L1  specs/{FZ}.md          화면 스펙 (YAML frontmatter + 본문)
L2  conditions/{FZ}-표1.csv 조건 테이블 (1행=1조건)
L3  domain/iz-state-transitions.csv   상태 전이 (allowed 기반)
L4  permissions/iz-annuity-permissions.md  권한 매트릭스
L5  data/{FZ}-fields.json  데이터 필드 (입출력 항목)
L6  domain/ipazon-workflow-rules.md   도메인 규칙
        ↓
Output: tc/{TC파일}.md  →  tc-output/기획테스트_TC_실행시트.xlsx
```

### 1.3 Agent Teams 병렬 구조

```
AG Manager
├── Agent A (Sonnet) — FZ001~013  그룹 A(설정·연동) + B(접수·현황)
├── Agent B (Sonnet) — FZ014~025  그룹 C(입력·팝업) + D(접수프로세스)
├── Agent C (Sonnet) — FZ026~042  그룹 E(리마인더·납부)
└── Agent D (Sonnet) — FZ043~048  그룹 F(워크스페이스)
```

- 에이전트간 파일 충돌 없음: 담당 FZ 범위 비중복
- 공통 파일(RULES.md, rules/, permissions/, domain/)은 읽기 전용

---

## 2. 기술 스택

| 구성 요소 | 기술 | 역할 |
|----------|------|------|
| AG (Antigravity) | 멀티모달 LLM | PPT 이미지 파싱, 병렬 에이전트 실행, 브라우저 직접 실행 |
| Claude Code CLI | Claude Sonnet/Opus | 파일 생성·수정, 품질 게이트, Git 정리 |
| Python | markitdown, pdftoppm | PPT → 텍스트/이미지 추출 |
| Node.js | Playwright | E2E 자동화 테스트 (Next Sprint) |

---

## 3. 파일 구조 및 인터페이스

### 3.1 입력 파일

| 파일 | 레이어 | 용도 |
|------|--------|------|
| `25IZ18_연차료연동_화면기획_*.pptx` | — | PPT 원본, 슬라이드 이미지 추출 소스 |
| `IPAZON_권한및이벤트조건.xlsx` | L4 | 권한 매트릭스, 테스트 계정 소스 |
| `IPAZON_워크항목.xlsx` | L6 | 도메인 규칙 소스 |
| `IPAZON_DB명세서_*.xlsx` | L5 | DB 매핑 (화면별 On-demand) |
| `PF0101_P프로젝트_항목_*.xlsx` | L5 | 데이터 필드 소스 |

### 3.2 L1 specs 파일 스펙 (YAML frontmatter)

```yaml
screen_code: FZ007
screen_name: 연차료 접수·현황
path: 연차료 > 접수·현황
screen_type: list
related: [FZ008, FZ009]
conditions_table: conditions/FZ007-표1.csv
```

### 3.3 L2 conditions CSV 스펙

```
컬럼: id, trigger, case, action, message, tc_generated
- tc_generated: false → TC 미생성, true → TC 생성 완료
- 불확실 항목: message에 [확인필요] 표기
```

---

## 4. 커맨드 체계

### ✅ 구현완료 (v1)

| 커맨드 | 동작 | 사용 시점 |
|--------|------|---------|
| `/tc:go {화면코드}` | 6 Layer 순서대로 로딩 → TC 생성 → conditions 업데이트 | 복잡한 화면 (FZ007, FZ011, FZ017, FZ021 등) |
| `/tc:batch {그룹}` | 그룹 단위 배치 생성 (A/B/C/D/E/F) | 그룹 일괄 처리 |
| `/tc:fast` | 6 Layer 간략 로딩 → 빠른 TC 생성 | 단순 반복 화면 |

### `/tc:go` 내부 로딩 순서

```
1. specs/{화면코드}.md 로딩
2. YAML related → 관련 FZ specs 추가 로딩
3. YAML conditions_table → conditions/ CSV 로딩
4. domain/iz-state-transitions.csv → allowed:true 전이만 TC 대상
5. permissions/iz-annuity-permissions.md → 역할별 TC 계정
6. data/ JSON → direction:both 필드 = 데이터 정합성 TC 자동 생성
7. domain/ipazon-workflow-rules.md → MUST NOT 필터, WHEN-THEN TC
8. rules/ 전체 → TC 생성 규칙 적용
9. TC 생성 완료 → conditions/ CSV tc_generated 업데이트
```

---

## 5. 외부 연동

### ✅ 구현완료 (v1)

- **Excel 입력**: IPAZON_*.xlsx → Python/AG로 파싱 → L4/L5/L6 Markdown/JSON 변환
- **Excel 출력**: tc/ Markdown → `gen_tc_excel.py` → `tc-output/기획테스트_TC_실행시트.xlsx`
- **Git**: Claude Code에서 TC 산출물 커밋 및 관리

### 🔜 Next Sprint

- **Playwright MCP**: AG에서 `@playwright/mcp` 연동 → 브라우저 직접 실행
- **CI/CD**: Playwright spec 자동 실행 파이프라인
- **GitHub Actions**: 품질 게이트 → Playwright 연속 실행 자동화

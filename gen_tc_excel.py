"""
TC 파일 → Excel 변환 스크립트 (v3 — Phase/Tier/Mock 다중 시트)
결과: tc-output/기획테스트_TC_실행시트.xlsx

변경 이력:
  v2 - WF/WZ 시각 구분, Mock 컬럼, MUST NOT 기획 확인 방법,
       진행률 자동수식, 용어집+Mock 가이드, TC 그룹 실행 계획
  v3 - Phase/Tier/Mock 자동 파싱(14컬럼), Phase별 시트 분리,
       실행 요약, 사전세팅 Flow, 이슈 전달 템플릿 추가
"""
import re
import os
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE    = Path(__file__).parent
TC_DIR  = BASE / "tc"
SPECS_DIR = BASE / "specs"
OUT_DIR = BASE / "tc-output"
OUT_DIR.mkdir(exist_ok=True)
OUT_FILE = OUT_DIR / "기획테스트_TC_실행시트.xlsx"

# ── 색상 팔레트 ───────────────────────────────────────────────────────────────
CLR = {
    "header_bg":   "1F3864",
    "header_font": "FFFFFF",
    "t1_bg":       "FFE0E0",   # 연빨강
    "t2_bg":       "FFF3CD",   # 연노랑
    "t3_bg":       "E8F4FD",   # 연파랑
    "t4_bg":       "EDE7F6",   # 연보라
    "wf_row":      "FFFDE7",   # WF→WZ 행 배경 (연황)
    "wf_badge_bg": "FFE082",   # WF 배지 배경
    "wf_badge_fg": "E65100",   # WF 배지 글자
    "wz_badge_bg": "E3F2FD",   # WZ 배지 배경
    "wz_badge_fg": "1565C0",   # WZ 배지 글자
    "wza_badge_bg": "F3E5F5",  # WZ-Admin 배지 배경
    "wza_badge_fg": "6A1B9A",  # WZ-Admin 배지 글자
    "mock_y_bg":   "FFE082",   # Mock Y 배경
    "mock_y_fg":   "E65100",   # Mock Y 글자
    "pass_bg":     "D4EDDA",
    "fail_bg":     "F8D7DA",
    "blocked_bg":  "FFF3CD",
    "na_bg":       "E2E3E5",
    "row_alt":     "F8F9FA",
    "border":      "CCCCCC",
    "mustnt_hdr":  "C00000",
    "grp1_bg":     "E3F2FD",   # WZ 설정
    "grp2_bg":     "E8F5E9",   # WZ 접수
    "grp3_bg":     "FFFDE7",   # WF Mock
    "grp4_bg":     "FCE4EC",   # 납부
    "grp5_bg":     "F3E5F5",   # 권한
    "grp6_bg":     "E0F2F1",   # E2E
    "phase1_hdr":  "C62828",   # Phase1 헤더 (진빨강)
    "phase2_hdr":  "E65100",   # Phase2 헤더 (진주황)
    "phase3_hdr":  "1565C0",   # Phase3 헤더 (진파랑)
    "mock_hdr":    "6A1B9A",   # Mock 목록 헤더 (진보라)
    "summary_hdr": "2E7D32",   # 실행 요약 헤더 (진초록)
    "setup_hdr":   "00695C",   # 사전세팅 헤더 (진청록)
    "issue_hdr":   "4E342E",   # 이슈 템플릿 헤더 (진갈색)
}

TIER_LABELS = {
    "T1": "★필수", "T2": "▲중요", "T3": "△보통", "T4": "◇참고"
}

# Phase1 으로 올라오는 T2 키워드
API_FAIL_PATTERNS = [
    "API 실패", "실패 처리", "저장 중단", "오류 출력", "저장 불가",
    "실패", "오류", "에러", "차단", "실패→", "실패 →",
]


def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def thin_border(color=None):
    c = color or CLR["border"]
    s = Side(style="thin", color=c)
    return Border(left=s, right=s, top=s, bottom=s)


def bold(size=10, color="000000"):
    return Font(bold=True, size=size, color=color)


def wrap_align(h="left", v="top"):
    return Alignment(horizontal=h, vertical=v, wrap_text=True)


# ── 용어 주석 ────────────────────────────────────────────────────────────────
TERM_PATCHES = [
    (
        "WIPSFee Ack 수신 이벤트 발생",
        "WIPSFee Ack 수신 이벤트 발생\n  ※ Ack = WIPSFee가 접수 완료를 IPAZON에 보내는 확인 신호",
    ),
    (
        "WIPSFee Ack",
        "WIPSFee Ack(※접수완료 확인신호)",
    ),
    (
        "(Mock) WIPSFee",
        "(Mock: 개발자가 WIPSFee 이벤트를 대신 발생시킴) WIPSFee",
    ),
    (
        "연차건 KEY 생성",
        "연차건 KEY 생성(※WIPSFee가 발급하는 연차료 처리 고유번호)",
    ),
]


def annotate_steps(text: str) -> str:
    for term, replacement in TERM_PATCHES:
        if term in text:
            text = text.replace(term, replacement, 1)
    return text


# ── specs system 매핑 로드 ─────────────────────────────────────────────────
def load_specs_system() -> dict:
    """specs/*.md YAML frontmatter의 system 필드 → {FZ코드: system} 매핑"""
    system_map = {}
    if not SPECS_DIR.exists():
        return system_map
    for f in SPECS_DIR.glob("*.md"):
        text = f.read_text(encoding="utf-8")
        m = re.match(r"^---\n([\s\S]+?)\n---", text)
        if not m:
            continue
        yaml_text = m.group(1)
        code_m = re.search(r"screen_code:\s*(.+)", yaml_text)
        sys_m  = re.search(r"system:\s*(.+)", yaml_text)
        if code_m and sys_m:
            code = code_m.group(1).strip().upper()
            system_map[code] = sys_m.group(1).strip()
    return system_map

SPECS_SYSTEM = load_specs_system()


def derive_phase(tier: str, title: str) -> str:
    """Tier + 제목 키워드 기반 Phase 자동 결정"""
    if tier == "T1":
        return "Phase1"
    elif tier == "T2":
        for kw in API_FAIL_PATTERNS:
            if kw in title:
                return "Phase1"
        return "Phase2"
    elif tier in ("T3", "T4"):
        return "Phase3"
    return "Phase2"


# ── TC 파서 ──────────────────────────────────────────────────────────────────
def parse_tc_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    tcs  = []
    blocks = re.split(r"\n(?=### )", text)

    for block in blocks:
        header_m = re.match(r"### (.+?):\s*(.+)", block)
        if not header_m:
            continue

        tc_id = header_m.group(1).strip()
        title = re.sub(r"^\[.+?\]\s*", "", header_m.group(2).strip())

        def get_table_val(key):
            m = re.search(rf"\|\s*{key}\s*\|\s*(.+?)\s*\|", block)
            return m.group(1).strip() if m else ""

        tier      = get_table_val("Tier")
        priority  = get_table_val("우선순위")
        screen    = get_table_val("담당 화면")
        mock_desc = get_table_val("Mock")

        # Phase 자동 결정
        phase = derive_phase(tier, title)

        # System: specs 매핑 + WF 이벤트 오버라이드
        screen_code = tc_id.split("-TC-")[0].upper() if "-TC-" in tc_id else tc_id.upper()
        spec_sys = SPECS_SYSTEM.get(screen_code, "WZ")
        is_wf_event = bool(mock_desc) or tc_id.startswith("ST-TC-")
        system  = "WF→WZ" if is_wf_event else spec_sys

        mock_yn = "Y" if (mock_desc or tc_id.startswith("ST-TC-")) else "N"

        def get_section(label):
            m = re.search(rf"\*\*{label}\*\*\n([\s\S]+?)(?=\n\*\*|\Z)", block)
            if not m:
                return ""
            lines = [l.rstrip() for l in m.group(1).strip().splitlines() if l.strip()]
            return "\n".join(lines)

        pre      = get_section("사전조건")
        steps    = annotate_steps(get_section("실행 절차"))
        expected = get_section("기대결과")

        if not tc_id:
            continue

        tcs.append({
            "tc_id":    tc_id,
            "screen":   screen or screen_code,
            "title":    title,
            "tier":     tier,
            "tier_label": TIER_LABELS.get(tier, tier),
            "phase":    phase,
            "priority": priority,
            "system":   system,
            "mock_yn":  mock_yn,
            "pre":      pre,
            "steps":    steps,
            "expected": expected,
        })

    return tcs


# ── TC 로드 ───────────────────────────────────────────────────────────────────
def load_all_tcs():
    def sort_key(p):
        n = p.stem
        m = re.search(r"FZ(\d+)", n)
        if m:
            return (0, int(m.group(1)), n)
        if "state-transition" in n:
            return (1, 0, n)
        if "E2E" in n:
            return (2, 0, n)
        if "권한별" in n:
            return (3, 0, n)
        return (4, 0, n)

    all_tcs = []
    for f in sorted(TC_DIR.glob("*.md"), key=sort_key):
        all_tcs.extend(parse_tc_file(f))
    return all_tcs


# ── MUST NOT 규칙 ─────────────────────────────────────────────────────────────
MUST_NOT_RULES = [
    {
        "no": 1, "cat": "연동 설정",
        "rule":   "WIPS연차료서비스 연동 OFF 상태에서 FZ 화면 기능 테스트",
        "reason": "연동 OFF면 FZ 전체 비활성 — API 호출 자체 불가",
        "how":    "WZ Admin > WIPS연차료서비스 연동 ON 여부 먼저 확인.\n"
                  "OFF 상태면 FZ 화면 자체가 비활성 또는 버튼 없음이 정상 결과",
    },
    {
        "no": 2, "cat": "계정",
        "rule":   "wipsfee* 계정으로 수동 로그인 성공 케이스",
        "reason": "유지료담당자(wipsfee*)는 시스템 자동 처리 전용 — 수동 로그인 불가",
        "how":    "로그인 화면에서 wipsfee 계정 입력 →\n로그인 실패/차단 메시지가 출력되어야 Pass",
    },
    {
        "no": 3, "cat": "접수 조건",
        "rule":   "접수조건 N인 TASK를 접수 성공 케이스로 작성",
        "reason": "접수조건 N이면 [TASK 불러오기] 목록 자체 미노출",
        "how":    "FZ017 TASK 불러오기 화면 진입 →\n접수조건 N인 TASK가 목록에 보이는지 확인.\n목록에 있으면 버그(Fail)",
    },
    {
        "no": 4, "cat": "상태 전이",
        "rule":   "허용되지 않는 역방향 전이(예: 접수완료→접수중) 성공 케이스",
        "reason": "역방향 전이는 시스템에서 원천 차단",
        "how":    "해당 상태 화면에서 역방향 이동 버튼이 없어야 함.\n버튼 노출 또는 API 직접 호출로 전이 성공하면 버그",
    },
    {
        "no": 5, "cat": "상태 전이",
        "rule":   "미접수에서 검토중·납부완료로 직접 전이 성공 케이스",
        "reason": "접수중→접수완료→검토중 단계를 반드시 거쳐야 함",
        "how":    "미접수 상태 TASK 화면에서\n[검토중], [납부완료] 버튼이 없어야 Pass",
    },
    {
        "no": 6, "cat": "상태 전이",
        "rule":   "지시여부 Y 없이 검토완료 → 입금대기 직접 전이",
        "reason": "검토완료 후 반드시 미납부 경유 필수",
        "how":    "검토완료 상태 화면에서 [입금대기] 직접 이동 버튼이 없어야 Pass",
    },
    {
        "no": 7, "cat": "상태 전이",
        "rule":   "납부포기 상태에서 납부완료·미납부로 전이 성공 케이스",
        "reason": "납부포기는 최종 상태 — 이후 전이 불가",
        "how":    "납부포기 상태 TASK 화면에서 추가 처리 버튼이 전혀 없어야 Pass",
    },
    {
        "no": 8, "cat": "권한",
        "rule":   "처리 권한 없는 역할이 WORK 처리 성공",
        "reason": "권한 없는 역할은 버튼 자체 미출력",
        "how":    "해당 역할 계정 로그인 → 처리 버튼 노출 여부 확인.\n버튼이 보이면 버그",
    },
    {
        "no": 9, "cat": "권한",
        "rule":   "협력담당자가 출원담당자 전용 WORK 처리 성공",
        "reason": "협력담당자는 본인/그룹원이 협력담당자인 TASK만 처리 가능",
        "how":    "협력일반 계정으로 출원담당자 전용 WORK 진입 →\n[저장/처리] 버튼 비활성 또는 미출력 확인",
    },
    {
        "no": 10, "cat": "권한",
        "rule":   "발명담당자·평가자 계정으로 FZ 화면 접근 성공",
        "reason": "발명일반·평가일반은 연차료 메뉴 전체 접근 불가",
        "how":    "해당 계정 로그인 → 연차료 메뉴 미노출 또는 접근 차단 메시지 확인",
    },
    {
        "no": 11, "cat": "권한",
        "rule":   "협력담당자·유지료담당자가 납부지시 전송 성공",
        "reason": "리마인더 납부지시 전송은 출원일반만 가능",
        "how":    "협력일반/연차일반 계정으로 리마인더 화면 접근 →\n[납부지시 전송] 버튼 미출력 확인",
    },
    {
        "no": 12, "cat": "WORK 처리",
        "rule":   "결재 부결 이후 WORK 완료 처리 성공",
        "reason": "부결 시 이전 WORK로 자동 롤백",
        "how":    "결재 부결 처리 후 TASK가 이전 단계로 돌아가는지 확인.\n완료 버튼 활성 상태면 버그",
    },
    {
        "no": 13, "cat": "WORK 처리",
        "rule":   "상표 권리종류에서 발명담당자검토 WORK 출현",
        "reason": "상표는 발명담당자검토 옵션 미노출",
        "how":    "권리종류=상표 TASK > 권리유지 대상확인 WORK >\n처리 셀렉트에 '발명담당자검토' 항목 없어야 Pass",
    },
    {
        "no": 14, "cat": "WORK 처리",
        "rule":   "권리유지검토서 작성 > 재검토 선택 후 결재 WORK 생성",
        "reason": "재검토 선택 시 결재 WORK 미생성, 이전 단계 반환",
        "how":    "권리유지검토서 작성 > 재검토 저장 →\n결재 WORK 미생성 + 이전 단계로 반환되어야 Pass",
    },
    {
        "no": 15, "cat": "WORK 처리",
        "rule":   "유지료담당자 미지정 상태로 권리유지검토서 작성 완료",
        "reason": "검토처리=권리유지 선택 시 유지료담당자 지정 필수",
        "how":    "권리유지검토서 > 처리=권리유지 선택 후 유지료담당자 미입력 상태로 저장 →\n저장 불가 메시지 확인",
    },
]

MUSTNT_CAT_COLORS = {
    "연동 설정": "E3F2FD",
    "계정":      "F3E5F5",
    "접수 조건": "E8F5E9",
    "상태 전이": "FFFDE7",
    "권한":      "FCE4EC",
    "WORK 처리": "F5F5F5",
}


# ── 그룹 정의 ─────────────────────────────────────────────────────────────────
GRP_PREFIXES = {
    1: ["FZ001", "FZ002", "FZ003", "FZ004", "FZ005"],
    2: [f"FZ{str(n).zfill(3)}" for n in range(6, 26)]
       + [f"FZ0{n}" for n in ["151", "161", "162", "163", "171", "181", "191",
                               "210", "211", "212", "213"]]
       + [f"FZ{str(n).zfill(3)}" for n in range(43, 49)],
    4: [f"FZ{str(n).zfill(3)}" for n in range(26, 43)]
       + ["FZ0341"],
}

GROUPS = [
    {
        "order": 1,
        "name":    "그룹 1 — WZ 연동 설정 확인",
        "system":  "WZ-Admin (IPAZON Admin)",
        "screens": "FZ001 ~ FZ005",
        "prep":    "관리자 계정(mnm003) 또는 출원담당자(test_01) 로그인\nWIPS연차료서비스 연동 ON 확인",
        "focus":   "Admin 설정, 고객 연동, 연동 ON/OFF 동작 확인",
        "mock":    "불필요",
        "bg":      "grp1_bg",
        "match":   lambda tc: any(tc["tc_id"].startswith(p) for p in GRP_PREFIXES[1]),
    },
    {
        "order": 2,
        "name":    "그룹 2 — WZ 접수·현황 흐름",
        "system":  "WZ (IPAZON)",
        "screens": "FZ006 ~ FZ025, FZ043~048, ST-TC-001~008",
        "prep":    "접수 대상 TASK 1건 이상 준비\n미접수 상태 데이터 확인",
        "focus":   "접수·현황, 접수취소, 제외, 검토 흐름 전반",
        "mock":    "불필요",
        "bg":      "grp2_bg",
        "match":   lambda tc: (
            any(tc["tc_id"].startswith(p) for p in GRP_PREFIXES[2])
            or (tc["tc_id"].startswith("ST-TC-") and tc["mock_yn"] == "N")
        ),
    },
    {
        "order": 3,
        "name":    "그룹 3 — WF Mock 응답 검증",
        "system":  "WF→WZ (WIPSFee → IPAZON)",
        "screens": "ST-TC-009 ~ ST-TC-017",
        "prep":    "개발자에게 Mock 이벤트 발생 사전 협의 필수\n"
                   "접수중·접수완료·미납부 등 단계별 TASK 준비",
        "focus":   "Ack 수신, 반려 처리, 리마인더, 청구·입금·납부완료 응답 처리",
        "mock":    "필요 (개발자 협의)",
        "bg":      "grp3_bg",
        "match":   lambda tc: tc["tc_id"].startswith("ST-TC-") and tc["mock_yn"] == "Y",
    },
    {
        "order": 4,
        "name":    "그룹 4 — 리마인더·납부 흐름",
        "system":  "WZ + WF→WZ",
        "screens": "FZ026 ~ FZ042",
        "prep":    "검토완료 상태 TASK 존재 확인\n출원담당자 계정으로 납부지시 전송 가능 상태",
        "focus":   "리마인더 발송, 납부현황 조회, 납부완료 처리",
        "mock":    "일부 필요 (납부 이벤트)",
        "bg":      "grp4_bg",
        "match":   lambda tc: any(tc["tc_id"].startswith(p) for p in GRP_PREFIXES[4]),
    },
    {
        "order": 5,
        "name":    "그룹 5 — 권한별 검증",
        "system":  "WZ (IPAZON)",
        "screens": "권한별-TC (PERM), FZ 전체 화면",
        "prep":    "역할별 계정 5종 전부 준비\n"
                   "출원일반(test_01) / 협력일반(test_05) / 비용일반(test_02) / 발명일반(test_03) / 평가일반(test_13)",
        "focus":   "역할별 버튼 출력·미출력, FZ 접근 차단 확인",
        "mock":    "불필요",
        "bg":      "grp5_bg",
        "match":   lambda tc: tc["tc_id"].startswith("PERM-TC-"),
    },
    {
        "order": 6,
        "name":    "그룹 6 — E2E 전체 흐름",
        "system":  "WZ + WF→WZ",
        "screens": "E2E-TC",
        "prep":    "그룹 1~5 완료 후 진행 권장\nMock 설정 완료 상태\n전체 역할 계정 준비",
        "focus":   "미접수→접수중→접수완료→검토중→검토완료→미납부→납부완료 전체 연결",
        "mock":    "필요",
        "bg":      "grp6_bg",
        "match":   lambda tc: tc["tc_id"].startswith("E2E-TC-"),
    },
]


# ── TC 시트 공통 빌더 ─────────────────────────────────────────────────────────
# 14개 컬럼 정의
TC_COLS = [
    ("No",          5),
    ("TC ID",      18),
    ("시스템",      13),
    ("화면",        20),
    ("테스트 제목", 40),
    ("Tier",         9),   # ★필수 / ▲중요 / △보통 / ◇참고
    ("Phase",        9),   # Phase1 / Phase2 / Phase3
    ("Mock",         7),
    ("우선순위",     9),
    ("사전조건",    36),
    ("실행 절차",   52),
    ("기대결과",    36),
    ("결과",         9),
    ("비고",        22),
]


def _apply_header(ws, cols, header_bg="1F3864"):
    for ci, (name, width) in enumerate(cols, 1):
        cell = ws.cell(row=1, column=ci, value=name)
        cell.fill      = fill(header_bg)
        cell.font      = bold(11, "FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = thin_border()
        ws.column_dimensions[get_column_letter(ci)].width = width
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"


def build_tc_body(ws, tcs, start_row=2, header_bg="1F3864"):
    """TC 목록을 ws에 채운다. TC_COLS 기준 14열."""
    _apply_header(ws, TC_COLS, header_bg)

    tier_bg = {
        "T1": CLR["t1_bg"], "T2": CLR["t2_bg"],
        "T3": CLR["t3_bg"], "T4": CLR["t4_bg"],
    }

    dv = DataValidation(type="list", formula1='"Pass,Fail,Blocked,N/A"',
                        allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv)

    for i, tc in enumerate(tcs, 1):
        row    = start_row + i - 1
        is_wf  = tc["system"] == "WF→WZ"
        row_bg = CLR["wf_row"] if is_wf else tier_bg.get(tc["tier"], "FFFFFF")

        tier_display = tc.get("tier_label") or tc["tier"]
        values = [
            i,
            tc["tc_id"],
            tc["system"],
            tc["screen"],
            tc["title"],
            tier_display,
            tc["phase"],
            tc["mock_yn"],
            tc.get("priority", ""),
            tc["pre"],
            tc["steps"],
            tc["expected"],
            "",   # 결과
            "",   # 비고
        ]

        for ci, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.border    = thin_border()
            cell.alignment = wrap_align(
                "center" if ci in (1, 3, 6, 7, 8, 9, 13) else "left"
            )

            if ci == 3:   # 시스템 배지
                if is_wf:
                    cell.fill = fill(CLR["wf_badge_bg"])
                    cell.font = Font(bold=True, color=CLR["wf_badge_fg"], size=10)
                elif "Admin" in tc["system"]:
                    cell.fill = fill(CLR["wza_badge_bg"])
                    cell.font = Font(bold=True, color=CLR["wza_badge_fg"], size=10)
                else:
                    cell.fill = fill(CLR["wz_badge_bg"])
                    cell.font = Font(bold=True, color=CLR["wz_badge_fg"], size=10)
            elif ci == 6:  # Tier
                cell.fill = fill(tier_bg.get(tc["tier"], "F5F5F5"))
                cell.font = Font(bold=True, size=10)
            elif ci == 7:  # Phase
                phase_colors = {
                    "Phase1": ("FFEBEE", "C62828"),
                    "Phase2": ("FFF3E0", "E65100"),
                    "Phase3": ("E3F2FD", "1565C0"),
                }
                ph_bg, ph_fg = phase_colors.get(tc["phase"], ("F5F5F5", "000000"))
                cell.fill = fill(ph_bg)
                cell.font = Font(bold=True, color=ph_fg, size=10)
            elif ci == 8:  # Mock 배지
                if tc["mock_yn"] == "Y":
                    cell.fill = fill(CLR["mock_y_bg"])
                    cell.font = Font(bold=True, color=CLR["mock_y_fg"], size=10)
                else:
                    cell.fill = fill("F5F5F5")
            elif ci in range(1, 14):
                cell.fill = fill(row_bg)

        dv.add(ws.cell(row=row, column=13))

        max_lines = max(
            len(tc["pre"].splitlines()),
            len(tc["steps"].splitlines()),
            len(tc["expected"].splitlines()),
            1,
        )
        ws.row_dimensions[row].height = max(18, min(max_lines * 14, 200))

    ws.auto_filter.ref = f"A1:{get_column_letter(len(TC_COLS))}1"
    return len(tcs)


# ── Excel 빌드 ────────────────────────────────────────────────────────────────
def build_excel(tcs: list[dict]):
    wb = Workbook()

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 1 — 실행 요약
    # ═══════════════════════════════════════════════════════════════════════════
    ws_summary = wb.active
    ws_summary.title = "실행 요약"
    ws_summary.column_dimensions["A"].width = 22
    ws_summary.column_dimensions["B"].width = 16
    ws_summary.column_dimensions["C"].width = 16
    ws_summary.column_dimensions["D"].width = 16
    ws_summary.column_dimensions["E"].width = 16

    summary_hdr = CLR["summary_hdr"]
    row = 1

    def s_cell(r, c, val, bg="FFFFFF", fg="000000", is_bold=False, align="left", size=10):
        cell = ws_summary.cell(row=r, column=c, value=val)
        cell.fill      = fill(bg)
        cell.font      = Font(bold=is_bold, size=size, color=fg)
        cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
        cell.border    = thin_border()
        return cell

    # 제목
    ws_summary.merge_cells("A1:E1")
    h = ws_summary.cell(row=1, column=1, value="25IZ18 연차료연동 — 기획테스트 실행 요약")
    h.fill = fill(summary_hdr)
    h.font = Font(bold=True, size=14, color="FFFFFF")
    h.alignment = Alignment(horizontal="center", vertical="center")
    ws_summary.row_dimensions[1].height = 32

    row = 3
    # Phase 분포
    ws_summary.merge_cells(f"A{row}:E{row}")
    s_cell(row, 1, "▶ Phase별 TC 분포", summary_hdr, "FFFFFF", True, "left", 11)
    ws_summary.row_dimensions[row].height = 22
    row += 1

    phases = ["Phase1", "Phase2", "Phase3"]
    phase_labels = {"Phase1": "★ Phase 1 (즉시 실행)", "Phase2": "▲ Phase 2 (Phase1 PASS 후)", "Phase3": "△ Phase 3 (후순위)"}
    phase_colors = {"Phase1": "FFEBEE", "Phase2": "FFF3E0", "Phase3": "E3F2FD"}
    for h_lbl, w in [("Phase", 22), ("TC 수", 16), ("T1", 16), ("T2", 16), ("비고", 16)]:
        pass
    for ci, (lbl, col) in enumerate([
        ("Phase", "A"), ("TC 수", "B"), ("T1", "C"), ("T2", "D"), ("비고", "E")
    ], 1):
        s_cell(row, ci, lbl, summary_hdr, "FFFFFF", True, "center")
    ws_summary.row_dimensions[row].height = 20
    row += 1

    mock_total = sum(1 for tc in tcs if tc["mock_yn"] == "Y")
    for ph in phases:
        ph_tcs = [tc for tc in tcs if tc["phase"] == ph]
        t1 = sum(1 for tc in ph_tcs if tc["tier"] == "T1")
        t2 = sum(1 for tc in ph_tcs if tc["tier"] == "T2")
        bg = phase_colors[ph]
        s_cell(row, 1, phase_labels[ph], bg, "000000", True)
        s_cell(row, 2, len(ph_tcs), bg, "000000", True, "center")
        s_cell(row, 3, t1, bg, "000000", False, "center")
        s_cell(row, 4, t2, bg, "000000", False, "center")
        notes = {"Phase1": "배포 직후 즉시", "Phase2": "Phase1 100% PASS 후", "Phase3": "개발 완성 후"}
        s_cell(row, 5, notes[ph], bg, "555555", False, "left", 9)
        ws_summary.row_dimensions[row].height = 22
        row += 1

    row += 1
    # Tier 분포
    ws_summary.merge_cells(f"A{row}:E{row}")
    s_cell(row, 1, "▶ Tier별 TC 분포", summary_hdr, "FFFFFF", True, "left", 11)
    ws_summary.row_dimensions[row].height = 22
    row += 1

    tier_info = [
        ("T1", "★필수", CLR["t1_bg"], "핵심 흐름 — FAIL 시 서비스 불가"),
        ("T2", "▲중요", CLR["t2_bg"], "기능 검증 (오류 처리, 유효성, 문구)"),
        ("T3", "△보통", CLR["t3_bg"], "권한 분기"),
        ("T4", "◇참고", CLR["t4_bg"], "UI 디테일"),
    ]
    for ci, lbl in enumerate(["Tier", "표기", "TC 수", "Mock 포함", "설명"], 1):
        s_cell(row, ci, lbl, summary_hdr, "FFFFFF", True, "center")
    ws_summary.row_dimensions[row].height = 20
    row += 1

    for tier_code, tier_lbl, bg, desc in tier_info:
        count = sum(1 for tc in tcs if tc["tier"] == tier_code)
        mock_c = sum(1 for tc in tcs if tc["tier"] == tier_code and tc["mock_yn"] == "Y")
        s_cell(row, 1, tier_code, bg, "000000", True, "center")
        s_cell(row, 2, tier_lbl, bg, "000000", False, "center")
        s_cell(row, 3, count, bg, "000000", False, "center")
        s_cell(row, 4, mock_c, bg, "000000", False, "center")
        s_cell(row, 5, desc, bg, "000000", False, "left", 9)
        ws_summary.row_dimensions[row].height = 20
        row += 1

    row += 1
    # 시스템별 분포
    ws_summary.merge_cells(f"A{row}:E{row}")
    s_cell(row, 1, "▶ 시스템별 TC 분포", summary_hdr, "FFFFFF", True, "left", 11)
    ws_summary.row_dimensions[row].height = 22
    row += 1

    sys_order = ["WZ-Admin", "WZ", "WF→WZ"]
    sys_colors = {
        "WZ-Admin": (CLR["wza_badge_bg"], CLR["wza_badge_fg"]),
        "WZ":       (CLR["wz_badge_bg"], CLR["wz_badge_fg"]),
        "WF→WZ":    (CLR["wf_badge_bg"], CLR["wf_badge_fg"]),
    }
    for ci, lbl in enumerate(["시스템", "TC 수", "Mock 포함", "", "비고"], 1):
        s_cell(row, ci, lbl, summary_hdr, "FFFFFF", True, "center")
    ws_summary.row_dimensions[row].height = 20
    row += 1

    from collections import Counter
    sys_counts = Counter(tc["system"] for tc in tcs)
    for sys_name in sys_order:
        count = sys_counts.get(sys_name, 0)
        mock_c = sum(1 for tc in tcs if tc["system"] == sys_name and tc["mock_yn"] == "Y")
        bg, fg = sys_colors.get(sys_name, ("F5F5F5", "000000"))
        note = {"WZ-Admin": "FZ001~005 설정 화면", "WZ": "FZ006~048 업무 화면", "WF→WZ": "개발자 Mock 필요"}.get(sys_name, "")
        s_cell(row, 1, sys_name, bg, fg, True, "center")
        s_cell(row, 2, count, bg, "000000", False, "center")
        s_cell(row, 3, mock_c, bg, "000000", False, "center")
        s_cell(row, 4, "", bg)
        s_cell(row, 5, note, bg, "555555", False, "left", 9)
        ws_summary.row_dimensions[row].height = 20
        row += 1

    row += 1
    # Mock 요약
    ws_summary.merge_cells(f"A{row}:E{row}")
    s_cell(row, 1, f"▶ Mock TC 총 {mock_total}건 — 개발자 참석 필요", CLR["mock_y_bg"], CLR["mock_y_fg"], True, "left", 11)
    ws_summary.row_dimensions[row].height = 22
    row += 1

    ws_summary.merge_cells(f"A{row}:E{row}")
    s_cell(row, 1, f"총 TC 수: {len(tcs)}건", summary_hdr, "FFFFFF", True, "center", 13)
    ws_summary.row_dimensions[row].height = 28

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 2 — Phase 1 실행시트
    # ═══════════════════════════════════════════════════════════════════════════
    ws_p1 = wb.create_sheet("Phase 1 실행시트")
    p1_tcs = [tc for tc in tcs if tc["phase"] == "Phase1"]
    build_tc_body(ws_p1, p1_tcs, header_bg=CLR["phase1_hdr"])

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 3 — Phase 2 실행시트
    # ═══════════════════════════════════════════════════════════════════════════
    ws_p2 = wb.create_sheet("Phase 2 실행시트")
    p2_tcs = [tc for tc in tcs if tc["phase"] == "Phase2"]
    build_tc_body(ws_p2, p2_tcs, header_bg=CLR["phase2_hdr"])

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 4 — Phase 3 후순위
    # ═══════════════════════════════════════════════════════════════════════════
    ws_p3 = wb.create_sheet("Phase 3 후순위")
    p3_tcs = [tc for tc in tcs if tc["phase"] == "Phase3"]
    build_tc_body(ws_p3, p3_tcs, header_bg=CLR["phase3_hdr"])

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 5 — Mock 목록
    # ═══════════════════════════════════════════════════════════════════════════
    ws_mock = wb.create_sheet("Mock 목록")
    mock_tcs = [tc for tc in tcs if tc["mock_yn"] == "Y"]
    build_tc_body(ws_mock, mock_tcs, header_bg=CLR["mock_hdr"])

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 6 — TC 실행시트 (전체)
    # ═══════════════════════════════════════════════════════════════════════════
    ws_all = wb.create_sheet("TC 실행시트 (전체)")
    build_tc_body(ws_all, tcs, header_bg=CLR["header_bg"])

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 7 — 사전세팅 Flow
    # ═══════════════════════════════════════════════════════════════════════════
    ws_setup = wb.create_sheet("사전세팅 Flow")
    ws_setup.column_dimensions["A"].width = 22
    ws_setup.column_dimensions["B"].width = 20
    ws_setup.column_dimensions["C"].width = 16
    ws_setup.column_dimensions["D"].width = 18
    ws_setup.column_dimensions["E"].width = 32

    def setup_hdr_row(r, text, ncols=5):
        ws_setup.merge_cells(f"A{r}:{get_column_letter(ncols)}{r}")
        c = ws_setup.cell(row=r, column=1, value=text)
        c.fill = fill(CLR["setup_hdr"])
        c.font = Font(bold=True, size=11, color="FFFFFF")
        c.alignment = Alignment(horizontal="left", vertical="center")
        ws_setup.row_dimensions[r].height = 24

    def setup_cell(r, ci, val, bg="FFFFFF", fg="000000", is_bold=False):
        c = ws_setup.cell(row=r, column=ci, value=val)
        c.fill = fill(bg)
        c.font = Font(bold=is_bold, size=10, color=fg)
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c.border = thin_border()
        return c

    r = 1
    ws_setup.merge_cells("A1:E1")
    h_c = ws_setup.cell(row=1, column=1, value="25IZ18 연차료연동 — 기획테스트 사전세팅 Flow")
    h_c.fill = fill(CLR["setup_hdr"]); h_c.font = Font(bold=True, size=14, color="FFFFFF")
    h_c.alignment = Alignment(horizontal="center", vertical="center")
    ws_setup.row_dimensions[1].height = 32

    r = 3
    setup_hdr_row(r, "【Step 1】 테스트 환경 확인")
    r += 1
    for step, note in [
        ("DEV 서버 접속 확인", "WZ(IPAZON), WZ-Admin, WF(WIPSFee) 각각 접속 가능 여부"),
        ("WIPS연차료서비스 연동 ON 확인", "WZ-Admin 로그인 → 설정 메뉴 → 연동 ON 상태 확인"),
        ("테스트 데이터 확인", "미접수 상태 TASK 1건 이상 존재 여부 확인"),
    ]:
        setup_cell(r, 1, step, "E8F5E9", "000000", True)
        ws_setup.merge_cells(f"B{r}:E{r}")
        setup_cell(r, 2, note, "F5F5F5")
        ws_setup.row_dimensions[r].height = 22
        r += 1

    r += 1
    setup_hdr_row(r, "【Step 2】 WZ(IPAZON) 테스트 계정 — 비밀번호 공통: uiop7890*")
    r += 1
    for ci, lbl in enumerate(["ID", "역할(권한코드)", "이름", "Case", "TC 주요 활용"], 1):
        setup_cell(r, ci, lbl, CLR["setup_hdr"], "FFFFFF", True)
    ws_setup.row_dimensions[r].height = 20
    r += 1

    wz_accounts = [
        ("mnm003",  "관리자(전체)",    "김관리", "—", "연동 설정, 관리자 기능"),
        ("test_01", "출원일반",        "이출원", "A", "FZ 전체 처리 핵심 TC (T1/T2)"),
        ("test_07", "출원리더",        "송출리", "C", "뷰전용 — 버튼 미출력 확인"),
        ("test_05", "협력일반",        "정협력", "B", "본인 TASK 조건부 처리"),
        ("test_02", "비용일반",        "박비용", "C", "뷰전용 — 버튼 미출력 확인"),
        ("test_03", "발명일반",        "최발명", "D", "접근 불가 검증"),
        ("test_13", "평가일반",        "배평가", "D", "접근 불가 검증"),
        ("test_14", "협력일반A",       "오협일A","B", "협력 페어 시나리오"),
        ("test_17", "연차일반A",       "문연일A","B", "유지료담당자 범위 TC"),
    ]
    case_bg = {"A": "E8F5E9", "B": "E3F2FD", "C": "FFF9C4", "D": "FCE4EC", "—": "F5F5F5"}
    for (id_, role, name, case, usage) in wz_accounts:
        bg = case_bg.get(case, "FFFFFF")
        setup_cell(r, 1, id_, bg, "000000", True)
        setup_cell(r, 2, role, bg)
        setup_cell(r, 3, name, bg)
        setup_cell(r, 4, f"Case {case}", bg, "000000", case != "—")
        setup_cell(r, 5, usage, bg)
        ws_setup.row_dimensions[r].height = 20
        r += 1

    r += 1
    setup_hdr_row(r, "【Step 3】 WF(WIPSFee) 계정 — Mock TC 실행 시 개발자 참석 필수")
    r += 1
    for ci, lbl in enumerate(["접속 유형", "ID", "인증 방법", "용도", "비고"], 1):
        setup_cell(r, ci, lbl, CLR["setup_hdr"], "FFFFFF", True)
    ws_setup.row_dimensions[r].height = 20
    r += 1

    wf_accounts = [
        ("Front", "imdohee11@wips.co.kr", "이메일 인증", "연차료서비스 프론트 화면", ""),
        ("Admin", "2025043", "그룹웨어 계정", "Ack·반려·리마인더·청구·입금·납부완료 Mock TC", "★ 개발자 참석 필요"),
    ]
    for (atype, id_, auth, usage, note) in wf_accounts:
        bg = CLR["wf_badge_bg"] if atype == "Admin" else "F5F5F5"
        setup_cell(r, 1, atype, bg, CLR["wf_badge_fg"] if atype == "Admin" else "000000", True)
        setup_cell(r, 2, id_, bg)
        setup_cell(r, 3, auth, bg)
        setup_cell(r, 4, usage, bg)
        fg = CLR["wf_badge_fg"] if note else "000000"
        setup_cell(r, 5, note, bg, fg, bool(note))
        ws_setup.row_dimensions[r].height = 20
        r += 1

    r += 1
    setup_hdr_row(r, "【Step 4】 Mock TC 진행 순서 (WF→WZ 이벤트 필요 TC)")
    r += 1
    mock_steps = [
        ("Step 4-1", "개발자에게 Mock TC 목록 전달 — 'Mock 목록' 시트 인쇄 또는 공유"),
        ("Step 4-2", "테스트 일정 및 Mock 이벤트 종류 사전 협의"),
        ("Step 4-3", "DEV Mock 서버 또는 테스트 API 준비 완료 확인"),
        ("Step 4-4", "대상 TASK 상태 확인 (예: ST-TC-009면 '접수중' 상태 TASK 필요)"),
        ("Step 4-5", "개발자에게 이벤트 발생 요청 → 화면 새로고침 → 상태 변경 확인"),
    ]
    for step, desc in mock_steps:
        setup_cell(r, 1, step, "FFF8E1", CLR["wf_badge_fg"], True)
        ws_setup.merge_cells(f"B{r}:E{r}")
        setup_cell(r, 2, desc, "FFFDE7")
        ws_setup.row_dimensions[r].height = 22
        r += 1

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 8 — 이슈 전달 템플릿
    # ═══════════════════════════════════════════════════════════════════════════
    ws_issue = wb.create_sheet("이슈 전달 템플릿")
    ws_issue.column_dimensions["A"].width = 18
    ws_issue.column_dimensions["B"].width = 60

    issue_hdr = CLR["issue_hdr"]
    ws_issue.merge_cells("A1:B1")
    ti = ws_issue.cell(row=1, column=1, value="기획테스트 이슈 전달 템플릿 — Fail/Blocked 발생 시 작성")
    ti.fill = fill(issue_hdr); ti.font = Font(bold=True, size=13, color="FFFFFF")
    ti.alignment = Alignment(horizontal="center", vertical="center")
    ws_issue.row_dimensions[1].height = 30

    issue_fields = [
        ("TC ID",       "예: FZ002-TC-001"),
        ("현상 요약",    "한 문장으로 요약 (예: ON 저장 시 Alert 미출력)"),
        ("재현 단계",    "1. ...\n2. ...\n3. ..."),
        ("기대결과",     "TC 기대결과 그대로 입력"),
        ("실제결과",     "실제로 일어난 현상 상세히"),
        ("발생 환경",    "DEV / 브라우저 / 계정 ID"),
        ("발생 빈도",    "항상 / 간헐적 (재현 횟수: )"),
        ("첨부 파일",    "스크린샷, 동영상 파일명 기재"),
        ("담당 개발자",  ""),
        ("보고 일시",    ""),
        ("비고",         "추가 메모 또는 MantisBT 이슈 번호"),
    ]
    for ri, (label, placeholder) in enumerate(issue_fields, 2):
        cl = ws_issue.cell(row=ri, column=1, value=label)
        cl.fill = fill(CLR["row_alt"])
        cl.font = Font(bold=True, size=10)
        cl.alignment = Alignment(horizontal="left", vertical="center")
        cl.border = thin_border()
        cv = ws_issue.cell(row=ri, column=2, value=placeholder)
        cv.fill = fill("FFFFFF")
        cv.font = Font(size=10, color="AAAAAA")
        cv.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        cv.border = thin_border()
        ws_issue.row_dimensions[ri].height = 36 if "단계" in label else 22

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 9 — MUST NOT 체크리스트
    # ═══════════════════════════════════════════════════════════════════════════
    ws_mn = wb.create_sheet("MUST NOT 체크리스트")
    mn_cols = [
        ("No",              5),
        ("카테고리",        14),
        ("금지 패턴",       42),
        ("이유",            34),
        ("기획 확인 방법",  56),
        ("확인 여부",       12),
        ("비고",            22),
    ]
    for ci, (h, w) in enumerate(mn_cols, 1):
        c = ws_mn.cell(row=1, column=ci, value=h)
        c.fill      = fill(CLR["mustnt_hdr"])
        c.font      = bold(10, "FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = thin_border()
        ws_mn.column_dimensions[get_column_letter(ci)].width = w
    ws_mn.row_dimensions[1].height = 22
    ws_mn.freeze_panes = "A2"

    dv_mn = DataValidation(type="list", formula1='"확인,위반,해당없음"',
                           allow_blank=True, showErrorMessage=False)
    ws_mn.add_data_validation(dv_mn)

    for ri, rule in enumerate(MUST_NOT_RULES, 2):
        bg = MUSTNT_CAT_COLORS.get(rule["cat"], "FFFFFF")
        row_vals = [rule["no"], rule["cat"], rule["rule"],
                    rule["reason"], rule["how"], "", ""]
        for ci, v in enumerate(row_vals, 1):
            c = ws_mn.cell(row=ri, column=ci, value=v)
            c.border    = thin_border()
            c.alignment = wrap_align("center" if ci in (1, 6) else "left")
            c.fill      = fill(bg)
            if ci in (3, 4, 5):
                c.font = Font(size=9)
        dv_mn.add(ws_mn.cell(row=ri, column=6))
        ws_mn.row_dimensions[ri].height = 48

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 10 — 용어집 & Mock 가이드
    # ═══════════════════════════════════════════════════════════════════════════
    ws_guide = wb.create_sheet("용어집 & Mock 가이드")
    ws_guide.column_dimensions["A"].width = 22
    ws_guide.column_dimensions["B"].width = 64

    guide = [
        ("【시스템 구분】", "", "1F3864", "FFFFFF", "1F3864", True),
        ("WZ", "우리 시스템 = IPAZON. 기획자가 직접 화면에서 조작하는 곳",
         CLR["wz_badge_bg"], CLR["wz_badge_fg"], "F5F5F5", False),
        ("WZ-Admin", "IPAZON 관리자 화면. 고객 연동 설정 등 Admin 전용 기능(FZ001~005)",
         CLR["wza_badge_bg"], CLR["wza_badge_fg"], "F5F5F5", False),
        ("WF", "외부 연차료 서비스 = WIPSFee. WZ와 데이터를 주고받는 파트너 시스템",
         CLR["wf_badge_bg"], CLR["wf_badge_fg"], "F5F5F5", False),
        ("WF→WZ", "WIPSFee가 IPAZON으로 이벤트(신호)를 보내는 흐름. TC에서 Mock 필요",
         CLR["wf_badge_bg"], CLR["wf_badge_fg"], "F5F5F5", True),
        ("", "", "FFFFFF", "000000", "FFFFFF", False),
        ("【Tier / Phase】", "", "1F3864", "FFFFFF", "1F3864", True),
        ("★필수 (T1)", "핵심 흐름 — 이 TC가 FAIL이면 서비스 동작 불가. 최우선 실행",
         CLR["t1_bg"], "000000", "F5F5F5", False),
        ("▲중요 (T2)", "기능 검증 — 오류 처리, 유효성, Alert/Confirm 문구, 데이터 정합성",
         CLR["t2_bg"], "000000", "F5F5F5", False),
        ("△보통 (T3)", "권한 분기 — 역할별 버튼 출력·미출력, 접근 차단 확인",
         CLR["t3_bg"], "000000", "F5F5F5", False),
        ("◇참고 (T4)", "UI 디테일 — 포맷, 정렬, 레이아웃 확인",
         CLR["t4_bg"], "000000", "F5F5F5", False),
        ("Phase 1", "T1 전체 + T2 중 API 실패 처리. 배포 직후 즉시 실행",
         "FFEBEE", "C62828", "F5F5F5", False),
        ("Phase 2", "T2 나머지 (유효성, 문구, 데이터 정합성). Phase 1 100% PASS 후",
         "FFF3E0", "E65100", "F5F5F5", False),
        ("Phase 3", "T3 + T4. 개발 완성 후 별도 일정",
         "E3F2FD", "1565C0", "F5F5F5", False),
        ("", "", "FFFFFF", "000000", "FFFFFF", False),
        ("【용어 설명】", "", "1F3864", "FFFFFF", "1F3864", True),
        ("Ack",
         "WIPSFee가 접수 완료를 IPAZON에 보내는 확인 신호.\n이 신호를 받아야 TASK 상태가 '접수중 → 접수완료'로 바뀜",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),
        ("이벤트",
         "외부 시스템(WIPSFee)이 IPAZON에 상태 변경을 알리는 신호.\n버튼 클릭이 아닌 시스템 자동 발생 → 테스트 시 Mock으로 대체",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),
        ("Mock",
         "실제 WIPSFee 대신 개발자가 테스트용 가짜 이벤트를 발생시키는 것.\n'Mock 설정 완료' = 개발자가 테스트 이벤트를 발생시킬 준비가 된 상태",
         CLR["wf_badge_bg"], "000000", "F5F5F5", False),
        ("연차건 KEY",
         "WIPSFee가 접수 완료 후 발급하는 연차료 처리 고유번호.\nAck 수신 시 IPAZON DB에 저장됨",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),
        ("TASK 불러오기",
         "연차료 대상 특허를 WZ에서 불러오는 기능(FZ017).\n접수조건 Y인 TASK만 목록에 표시됨",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),
        ("", "", "FFFFFF", "000000", "FFFFFF", False),
        ("【결과 입력 기준】", "", "1F3864", "FFFFFF", "1F3864", True),
        ("Pass",    "기대결과와 실제 결과 일치", CLR["pass_bg"], "000000", "F5F5F5", False),
        ("Fail",    "기대결과와 다른 결과 발생 — 비고 열에 버그 내용 반드시 기록", CLR["fail_bg"], "000000", "F5F5F5", False),
        ("Blocked", "환경·데이터 문제로 테스트 불가 — 비고 열에 블로커 내용 기록", CLR["blocked_bg"], "000000", "F5F5F5", False),
        ("N/A",     "해당 케이스 현재 환경 적용 불가 — 비고에 이유 기록", CLR["na_bg"], "000000", "F5F5F5", False),
    ]

    for ri, (a_text, b_text, a_bg, a_fg, b_bg, is_hdr) in enumerate(guide, 1):
        ca = ws_guide.cell(row=ri, column=1, value=a_text)
        cb = ws_guide.cell(row=ri, column=2, value=b_text)
        ca.fill      = fill(a_bg)
        ca.font      = Font(bold=is_hdr, size=11 if is_hdr else 10, color=a_fg)
        ca.alignment = Alignment(vertical="center", horizontal="left",
                                 indent=0 if is_hdr else 1, wrap_text=True)
        cb.fill      = fill(b_bg)
        cb.font      = Font(size=10)
        cb.alignment = Alignment(vertical="center", horizontal="left",
                                 indent=1, wrap_text=True)
        ws_guide.row_dimensions[ri].height = 24 if is_hdr else 36

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 11 — 그룹별 실행 계획
    # ═══════════════════════════════════════════════════════════════════════════
    ws_grp = wb.create_sheet("그룹별 실행 계획")
    grp_cols = [
        ("순서",              6),
        ("그룹",             30),
        ("시스템",            16),
        ("대상 화면·TC",      28),
        ("준비 사항",         38),
        ("테스트 집중 포인트", 46),
        ("Mock",              14),
        ("TC 수",              8),
    ]
    for ci, (h, w) in enumerate(grp_cols, 1):
        c = ws_grp.cell(row=1, column=ci, value=h)
        c.fill      = fill(CLR["header_bg"])
        c.font      = bold(10, "FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = thin_border()
        ws_grp.column_dimensions[get_column_letter(ci)].width = w
    ws_grp.row_dimensions[1].height = 22
    ws_grp.freeze_panes = "A2"

    for ri, grp in enumerate(GROUPS, 2):
        tc_count = sum(1 for tc in tcs if grp["match"](tc))
        bg = CLR[grp["bg"]]
        mock_required = "필요" in grp["mock"]
        row_vals = [
            grp["order"], grp["name"], grp["system"], grp["screens"],
            grp["prep"], grp["focus"], grp["mock"], tc_count,
        ]
        for ci, v in enumerate(row_vals, 1):
            c = ws_grp.cell(row=ri, column=ci, value=v)
            c.border    = thin_border()
            c.fill      = fill(bg)
            c.alignment = wrap_align("center" if ci in (1, 8) else "left")
            if ci == 2:
                c.font = Font(bold=True, size=10)
            elif ci == 7:
                c.font = Font(
                    bold=mock_required,
                    color=CLR["wf_badge_fg"] if mock_required else "000000",
                    size=10,
                )
        ws_grp.row_dimensions[ri].height = 58

    # ─── 저장 ────────────────────────────────────────────────────────────────
    wb.save(OUT_FILE)
    print(f"[완료] {OUT_FILE}")

    p1_count = len([tc for tc in tcs if tc["phase"] == "Phase1"])
    p2_count = len([tc for tc in tcs if tc["phase"] == "Phase2"])
    p3_count = len([tc for tc in tcs if tc["phase"] == "Phase3"])
    mock_count = len([tc for tc in tcs if tc["mock_yn"] == "Y"])

    print(f"   총 TC: {len(tcs)}개")
    print(f"   Phase1: {p1_count}개 / Phase2: {p2_count}개 / Phase3: {p3_count}개 / Mock: {mock_count}개")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tcs = load_all_tcs()
    build_excel(tcs)
    print("\n시트 구성 (11개):")
    print("  1. 실행 요약          — Phase/Tier/시스템별 집계 통계")
    print("  2. Phase 1 실행시트   — T1 전체 + T2 API 실패 처리 (즉시 실행)")
    print("  3. Phase 2 실행시트   — T2 나머지 (Phase1 PASS 후)")
    print("  4. Phase 3 후순위     — T3 권한분기 + T4 UI 디테일")
    print("  5. Mock 목록          — WF→WZ 이벤트 필요 TC (개발자 협의)")
    print("  6. TC 실행시트 (전체) — 14컬럼 전체 TC (필터 활용)")
    print("  7. 사전세팅 Flow      — 계정 정보 + Mock 진행 방법")
    print("  8. 이슈 전달 템플릿   — Fail/Blocked 발생 시 작성 양식")
    print("  9. MUST NOT 체크리스트 — 기획 확인 방법 포함")
    print(" 10. 용어집 & Mock 가이드 — 기획자 눈높이 설명")
    print(" 11. 그룹별 실행 계획   — 효율적 테스트 순서")

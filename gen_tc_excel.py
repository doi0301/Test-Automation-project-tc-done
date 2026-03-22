"""
TC 파일 → Excel 변환 스크립트 (v2 — 기획자 테스트 최적화)
결과: tc-output/기획테스트_TC_실행시트.xlsx

변경 이력:
  v2 - WF/WZ 시각 구분, Mock 컬럼, MUST NOT 기획 확인 방법,
       진행률 자동수식, 용어집+Mock 가이드, TC 그룹 실행 계획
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
}


def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def thin_border():
    s = Side(style="thin", color=CLR["border"])
    return Border(left=s, right=s, top=s, bottom=s)


def bold(size=10, color="000000"):
    return Font(bold=True, size=size, color=color)


def wrap_align(h="left", v="top"):
    return Alignment(horizontal=h, vertical=v, wrap_text=True)


# ── 용어 주석 ────────────────────────────────────────────────────────────────
# 실행 절차 텍스트에서 어려운 용어 뒤에 괄호 설명 삽입
# (term, replacement) — 첫 번째 출현 1회만 치환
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

        # WF→WZ: TC 표에 Mock 행이 있으면 WIPSFee 이벤트 기반 전이
        mock_yn = "Y" if mock_desc else "N"
        system  = "WF→WZ" if mock_desc else "WZ"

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

        screen_code = tc_id.split("-TC-")[0] if "-TC-" in tc_id else tc_id
        tcs.append({
            "tc_id":    tc_id,
            "screen":   screen or screen_code,
            "title":    title,
            "tier":     tier,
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


# ── MUST NOT 규칙 (기획 확인 방법 포함) ──────────────────────────────────────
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


# ── 그룹 정의 (FZ 화면 코드 prefix 기반 매핑) ────────────────────────────────
# 그룹 별 대상 TC ID prefix 목록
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
        "system":  "WZ (IPAZON)",
        "screens": "FZ001 ~ FZ005",
        "prep":    "출원담당자 계정(yeon023) 로그인\nWIPS연차료서비스 연동 ON 확인",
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
                   "출원일반 / 협력일반 / 연차일반 / 비용일반 / 발명일반",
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


# ── Excel 빌드 ────────────────────────────────────────────────────────────────
def build_excel(tcs: list[dict]):
    wb = Workbook()

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 1 — TC 실행시트
    # ═══════════════════════════════════════════════════════════════════════════
    ws = wb.active
    ws.title = "TC 실행시트"

    COLS = [
        ("No",        5),
        ("TC ID",    18),
        ("시스템",    13),   # WZ / WF→WZ
        ("화면",      20),
        ("테스트 제목", 40),
        ("Tier",       6),
        ("Mock",       8),
        ("사전조건",  36),
        ("실행 절차", 52),
        ("기대결과",  36),
        ("결과",       9),   # 드롭다운 — Pass/Fail/Blocked/N/A
        ("비고",      22),
    ]

    for ci, (name, width) in enumerate(COLS, 1):
        cell = ws.cell(row=1, column=ci, value=name)
        cell.fill      = fill(CLR["header_bg"])
        cell.font      = bold(11, CLR["header_font"])
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = thin_border()
        ws.column_dimensions[get_column_letter(ci)].width = width

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    dv = DataValidation(type="list", formula1='"Pass,Fail,Blocked,N/A"',
                        allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv)

    tier_bg = {
        "T1": CLR["t1_bg"], "T2": CLR["t2_bg"],
        "T3": CLR["t3_bg"], "T4": CLR["t4_bg"],
    }

    for i, tc in enumerate(tcs, 1):
        row     = i + 1
        is_wf   = tc["system"] == "WF→WZ"
        row_bg  = CLR["wf_row"] if is_wf else tier_bg.get(tc["tier"], "FFFFFF")

        values = [
            i,
            tc["tc_id"],
            tc["system"],
            tc["screen"],
            tc["title"],
            tc["tier"],
            tc["mock_yn"],
            tc["pre"],
            tc["steps"],
            tc["expected"],
            "",   # 결과 (테스터 입력)
            "",   # 비고
        ]

        for ci, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.border    = thin_border()
            cell.alignment = wrap_align(
                "center" if ci in (1, 3, 6, 7, 11) else "left"
            )

            if ci == 3:   # 시스템 배지
                if is_wf:
                    cell.fill = fill(CLR["wf_badge_bg"])
                    cell.font = Font(bold=True, color=CLR["wf_badge_fg"], size=10)
                else:
                    cell.fill = fill(CLR["wz_badge_bg"])
                    cell.font = Font(bold=True, color=CLR["wz_badge_fg"], size=10)
            elif ci == 7:  # Mock 배지
                if tc["mock_yn"] == "Y":
                    cell.fill = fill(CLR["mock_y_bg"])
                    cell.font = Font(bold=True, color=CLR["mock_y_fg"], size=10)
                else:
                    cell.fill = fill("F5F5F5")
            elif ci in range(1, 11):
                cell.fill = fill(row_bg)

        dv.add(ws.cell(row=row, column=11))

        max_lines = max(
            len(tc["pre"].splitlines()),
            len(tc["steps"].splitlines()),
            len(tc["expected"].splitlines()),
            1,
        )
        ws.row_dimensions[row].height = max(18, min(max_lines * 14, 200))

    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}1"

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 2 — 화면별 현황
    # ═══════════════════════════════════════════════════════════════════════════
    ws2 = wb.create_sheet("화면별 현황")

    sum_header = ["화면", "T1", "T2", "T3", "T4", "합계",
                  "Pass", "Fail", "Blocked", "N/A", "진행률"]
    col_widths2 = [24, 6, 6, 6, 6, 7, 7, 7, 9, 7, 10]

    for ci, (h, w) in enumerate(zip(sum_header, col_widths2), 1):
        c = ws2.cell(row=1, column=ci, value=h)
        c.fill      = fill(CLR["header_bg"])
        c.font      = bold(10, CLR["header_font"])
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = thin_border()
        ws2.column_dimensions[get_column_letter(ci)].width = w

    ws2.row_dimensions[1].height = 22
    ws2.freeze_panes = "A2"

    from collections import defaultdict
    screen_stats = defaultdict(lambda: {"T1": 0, "T2": 0, "T3": 0, "T4": 0})
    for tc in tcs:
        sc = tc["screen"].split(" ")[0]
        t  = tc["tier"] if tc["tier"] in ("T1", "T2", "T3", "T4") else "T2"
        screen_stats[sc][t] += 1

    for ri, (sc, stat) in enumerate(sorted(screen_stats.items()), 2):
        t1, t2, t3, t4 = stat["T1"], stat["T2"], stat["T3"], stat["T4"]
        total = t1 + t2 + t3 + t4
        bg = CLR["row_alt"] if ri % 2 == 0 else "FFFFFF"

        # 정적 값 (화면코드 ~ 합계)
        for ci, v in enumerate([sc, t1, t2, t3, t4, total], 1):
            c = ws2.cell(row=ri, column=ci, value=v)
            c.border    = thin_border()
            c.alignment = Alignment(
                horizontal="center" if ci > 1 else "left", vertical="center"
            )
            c.fill = fill(bg)

        # 수식: Pass(G)·Fail(H)·Blocked(I)·N/A(J)·진행률(K)
        # Sheet1 결과 열 = K (11번째)
        ref = f"'TC 실행시트'!$B$2:$B$9999,\"*\"&$A{ri}&\"*\",'TC 실행시트'!$K$2:$K$9999"
        formulas = [
            f'=COUNTIFS({ref},"Pass")',
            f'=COUNTIFS({ref},"Fail")',
            f'=COUNTIFS({ref},"Blocked")',
            f'=COUNTIFS({ref},"N/A")',
            f'=IF(F{ri}=0,"",TEXT(G{ri}/F{ri},"0%"))',
        ]
        for ci, formula in enumerate(formulas, 7):
            c = ws2.cell(row=ri, column=ci, value=formula)
            c.border    = thin_border()
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.fill      = fill(bg)

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 3 — MUST NOT 체크리스트
    # ═══════════════════════════════════════════════════════════════════════════
    ws3 = wb.create_sheet("MUST NOT 체크리스트")

    mn_cols = [
        ("No",          5),
        ("카테고리",    14),
        ("금지 패턴",   42),
        ("이유",        34),
        ("기획 확인 방법",  56),
        ("확인 여부",   12),
        ("비고",        22),
    ]

    for ci, (h, w) in enumerate(mn_cols, 1):
        c = ws3.cell(row=1, column=ci, value=h)
        c.fill      = fill(CLR["mustnt_hdr"])
        c.font      = bold(10, "FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = thin_border()
        ws3.column_dimensions[get_column_letter(ci)].width = w

    ws3.row_dimensions[1].height = 22
    ws3.freeze_panes = "A2"

    dv3 = DataValidation(type="list", formula1='"확인,위반,해당없음"',
                         allow_blank=True, showErrorMessage=False)
    ws3.add_data_validation(dv3)

    for ri, rule in enumerate(MUST_NOT_RULES, 2):
        bg = MUSTNT_CAT_COLORS.get(rule["cat"], "FFFFFF")
        row_vals = [rule["no"], rule["cat"], rule["rule"],
                    rule["reason"], rule["how"], "", ""]
        for ci, v in enumerate(row_vals, 1):
            c = ws3.cell(row=ri, column=ci, value=v)
            c.border    = thin_border()
            c.alignment = wrap_align("center" if ci in (1, 6) else "left")
            c.fill      = fill(bg)
            if ci in (3, 4, 5):
                c.font = Font(size=9)
        dv3.add(ws3.cell(row=ri, column=6))
        ws3.row_dimensions[ri].height = 48

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 4 — 용어집 & Mock 가이드
    # ═══════════════════════════════════════════════════════════════════════════
    ws4 = wb.create_sheet("용어집 & Mock 가이드")
    ws4.column_dimensions["A"].width = 22
    ws4.column_dimensions["B"].width = 64

    # (A텍스트, B텍스트, A배경, A폰트색, B배경, 헤더여부)
    guide = [
        ("【시스템 구분】", "",
         "1F3864", "FFFFFF", "1F3864", True),

        ("WZ", "우리 시스템 = IPAZON. 기획자가 직접 화면에서 조작하는 곳",
         CLR["wz_badge_bg"], CLR["wz_badge_fg"], "F5F5F5", False),

        ("WF", "외부 연차료 서비스 = WIPSFee. WZ와 데이터를 주고받는 파트너 시스템",
         CLR["wf_badge_bg"], CLR["wf_badge_fg"], "F5F5F5", False),

        ("WF→WZ", "WIPSFee가 IPAZON으로 이벤트(신호)를 보내는 흐름. TC에서 Mock 필요",
         CLR["wf_badge_bg"], CLR["wf_badge_fg"], "F5F5F5", True),

        ("", "", "FFFFFF", "000000", "FFFFFF", False),

        ("【용어 설명】", "",
         "1F3864", "FFFFFF", "1F3864", True),

        ("Ack",
         "WIPSFee가 접수 완료를 IPAZON에 보내는 확인 신호.\n"
         "이 신호를 받아야 TASK 상태가 '접수중 → 접수완료'로 바뀜",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("이벤트",
         "외부 시스템(WIPSFee)이 IPAZON에 상태 변경을 알리는 신호.\n"
         "버튼 클릭이 아닌 시스템 자동 발생 → 테스트 시 Mock으로 대체",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("Mock",
         "실제 WIPSFee 대신 개발자가 테스트용 가짜 이벤트를 발생시키는 것.\n"
         "'Mock 설정 완료' = 개발자가 테스트 이벤트를 발생시킬 준비가 된 상태",
         CLR["wf_badge_bg"], "000000", "F5F5F5", False),

        ("연차건 KEY",
         "WIPSFee가 접수 완료 후 발급하는 연차료 처리 고유번호.\n"
         "Ack 수신 시 IPAZON DB에 저장됨",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("TASK 불러오기",
         "연차료 대상 특허를 WZ에서 불러오는 기능(FZ017).\n"
         "접수조건 Y인 TASK만 목록에 표시됨",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("접수조건 Y / N",
         "Y = 연차료 접수 가능한 TASK (목록 표시)\n"
         "N = 접수 불가 (TASK 불러오기 목록에 아예 미노출)",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("지시여부 Y / N",
         "Y = 납부지시 전송 → 미납부 → 청구 흐름 진행\n"
         "N = 납부포기로 자동 전환 (최종 상태)",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("Tier",
         "TC 중요도 구분\n"
         "T1(빨강) = 핵심 흐름, 반드시 Pass\n"
         "T2(노랑) = 일반 케이스\n"
         "T3(파랑) = 권한·엣지케이스\n"
         "T4(보라) = UI·포맷 확인",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("납부포기",
         "권리를 포기한 최종 상태. 이후 어떤 전이도 불가.\n"
         "지시여부 N 선택 시 또는 권리포기 처리 시 전환",
         CLR["wz_badge_bg"], "000000", "F5F5F5", False),

        ("", "", "FFFFFF", "000000", "FFFFFF", False),

        ("【Mock 테스트 진행 방법】", "",
         CLR["mustnt_hdr"], "FFFFFF", CLR["mustnt_hdr"], True),

        ("Mock이 필요한 TC",
         "TC 실행시트에서 Mock 열 = Y 인 행 (주황 강조)\n"
         "상태 전이 TC ST-TC-009 ~ 017 해당",
         CLR["wf_badge_bg"], CLR["wf_badge_fg"], "F5F5F5", False),

        ("Step 1 — 사전 협의",
         "개발자에게 테스트 일정과 필요한 Mock 이벤트 목록 공유\n"
         "예: 'ST-TC-009 진행 예정 — WIPSFee Ack 이벤트 발생 요청드립니다'",
         "FFF8E1", "000000", "F5F5F5", False),

        ("Step 2 — 환경 확인",
         "DEV 환경에서 Mock 서버 또는 테스트 API 준비 완료 여부 개발자에게 확인",
         "FFF8E1", "000000", "F5F5F5", False),

        ("Step 3 — TASK 상태 확인",
         "WZ 화면에서 테스트 대상 TASK의 현재 상태 확인\n"
         "예: ST-TC-009라면 '접수중' 상태 TASK가 있는지 확인",
         "FFF8E1", "000000", "F5F5F5", False),

        ("Step 4 — 이벤트 발생 요청",
         "개발자에게 해당 Mock 이벤트 발생 요청\n"
         "예: 'FZ007 화면 켜놨습니다. Ack 이벤트 발생 부탁드립니다'",
         "FFF8E1", "000000", "F5F5F5", False),

        ("Step 5 — 결과 확인",
         "이벤트 발생 직후 WZ 화면 새로고침 → 상태 변경 확인\n"
         "기대결과대로 바뀌면 Pass / 안 바뀌면 개발자에게 이벤트 성공 여부 재확인",
         "FFF8E1", "000000", "F5F5F5", False),

        ("", "", "FFFFFF", "000000", "FFFFFF", False),

        ("【결과 입력 기준】", "",
         "1F3864", "FFFFFF", "1F3864", True),

        ("Pass",    "기대결과와 실제 결과 일치",
         CLR["pass_bg"],    "000000", "F5F5F5", False),
        ("Fail",    "기대결과와 다른 결과 발생 — 비고 열에 버그 내용 반드시 기록",
         CLR["fail_bg"],    "000000", "F5F5F5", False),
        ("Blocked", "환경·데이터 문제로 테스트 불가 — 비고 열에 블로커 내용 기록",
         CLR["blocked_bg"], "000000", "F5F5F5", False),
        ("N/A",     "해당 케이스 현재 환경 적용 불가 — 비고에 이유 기록",
         CLR["na_bg"],      "000000", "F5F5F5", False),
    ]

    for ri, (a_text, b_text, a_bg, a_fg, b_bg, is_hdr) in enumerate(guide, 1):
        ca = ws4.cell(row=ri, column=1, value=a_text)
        cb = ws4.cell(row=ri, column=2, value=b_text)
        ca.fill      = fill(a_bg)
        ca.font      = Font(bold=is_hdr, size=11 if is_hdr else 10, color=a_fg)
        ca.alignment = Alignment(vertical="center", horizontal="left",
                                 indent=0 if is_hdr else 1, wrap_text=True)
        cb.fill      = fill(b_bg)
        cb.font      = Font(size=10)
        cb.alignment = Alignment(vertical="center", horizontal="left",
                                 indent=1, wrap_text=True)
        ws4.row_dimensions[ri].height = 24 if is_hdr else 36

    # ═══════════════════════════════════════════════════════════════════════════
    # Sheet 5 — 그룹별 실행 계획
    # ═══════════════════════════════════════════════════════════════════════════
    ws5 = wb.create_sheet("그룹별 실행 계획")

    grp_cols = [
        ("순서",          6),
        ("그룹",         30),
        ("시스템",        16),
        ("대상 화면·TC",  28),
        ("준비 사항",     38),
        ("테스트 집중 포인트", 46),
        ("Mock",          14),
        ("TC 수",          8),
    ]

    for ci, (h, w) in enumerate(grp_cols, 1):
        c = ws5.cell(row=1, column=ci, value=h)
        c.fill      = fill(CLR["header_bg"])
        c.font      = bold(10, "FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = thin_border()
        ws5.column_dimensions[get_column_letter(ci)].width = w

    ws5.row_dimensions[1].height = 22
    ws5.freeze_panes = "A2"

    for ri, grp in enumerate(GROUPS, 2):
        tc_count = sum(1 for tc in tcs if grp["match"](tc))
        bg = CLR[grp["bg"]]

        mock_is_required = "필요" in grp["mock"]
        row_vals = [
            grp["order"],
            grp["name"],
            grp["system"],
            grp["screens"],
            grp["prep"],
            grp["focus"],
            grp["mock"],
            tc_count,
        ]
        for ci, v in enumerate(row_vals, 1):
            c = ws5.cell(row=ri, column=ci, value=v)
            c.border    = thin_border()
            c.fill      = fill(bg)
            c.alignment = wrap_align("center" if ci in (1, 8) else "left")
            if ci == 2:
                c.font = Font(bold=True, size=10)
            elif ci == 7:  # Mock 열 강조
                c.font = Font(
                    bold=mock_is_required,
                    color=CLR["wf_badge_fg"] if mock_is_required else "000000",
                    size=10,
                )
        ws5.row_dimensions[ri].height = 58

    wb.save(OUT_FILE)
    print(f"[완료] {OUT_FILE}")
    print(f"   총 TC: {len(tcs)}개")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tcs = load_all_tcs()
    build_excel(tcs)
    print("\n시트 구성:")
    print("  1. TC 실행시트        — 전체 TC + WF/WZ 색상 구분 + Mock 표시")
    print("  2. 화면별 현황        — Tier별 집계 + 진행률 COUNTIF 자동계산")
    print("  3. MUST NOT 체크리스트 — 금지 패턴 + 기획 확인 방법")
    print("  4. 용어집 & Mock 가이드 — 기획자 눈높이 설명 + Mock 진행 5단계")
    print("  5. 그룹별 실행 계획   — 효율적 테스트 순서 및 준비 사항")

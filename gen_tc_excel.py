"""
TC 파일 → Excel 변환 스크립트
결과: tc-output/기획테스트_TC_실행시트.xlsx
"""
import re
import os
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

BASE = Path(__file__).parent
TC_DIR = BASE / "tc"
OUT_DIR = BASE / "tc-output"
OUT_DIR.mkdir(exist_ok=True)
OUT_FILE = OUT_DIR / "기획테스트_TC_실행시트.xlsx"

# ── 색상 팔레트 ───────────────────────────────────────────────────────────────
CLR = {
    "header_bg":   "1F3864",   # 진남색
    "header_font": "FFFFFF",
    "t1_bg":       "FFE0E0",   # 연빨강  (T1 critical)
    "t2_bg":       "FFF3CD",   # 연노랑  (T2 normal)
    "t3_bg":       "E8F4FD",   # 연파랑  (T3 edge/perm)
    "pass_bg":     "D4EDDA",   # 연초록
    "fail_bg":     "F8D7DA",   # 연빨강
    "blocked_bg":  "FFF3CD",   # 연노랑
    "na_bg":       "E2E3E5",   # 연회색
    "row_alt":     "F8F9FA",   # 격행 배경
    "border":      "CCCCCC",
    "section_bg":  "2E75B6",   # 섹션 구분 헤더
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


# ── TC 파서 ──────────────────────────────────────────────────────────────────
def parse_tc_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    tcs = []

    # 각 TC 블록 분리 (### 로 시작하는 헤딩)
    blocks = re.split(r"\n(?=### )", text)

    for block in blocks:
        header_m = re.match(r"### (.+?):\s*(.+)", block)
        if not header_m:
            continue

        tc_id = header_m.group(1).strip()
        title = header_m.group(2).strip()
        # [대괄호] 제거
        title = re.sub(r"^\[.+?\]\s*", "", title)

        def get_table_val(key):
            m = re.search(rf"\|\s*{key}\s*\|\s*(.+?)\s*\|", block)
            return m.group(1).strip() if m else ""

        tier     = get_table_val("Tier")
        priority = get_table_val("우선순위")
        screen   = get_table_val("담당 화면")
        ref_cond = get_table_val("참조 조건")

        def get_section(label):
            m = re.search(
                rf"\*\*{label}\*\*\n([\s\S]+?)(?=\n\*\*|\Z)", block
            )
            if not m:
                return ""
            raw = m.group(1).strip()
            # 마크다운 불릿/번호 유지, 단 앞뒤 공백 정리
            lines = [l.rstrip() for l in raw.splitlines() if l.strip()]
            return "\n".join(lines)

        pre   = get_section("사전조건")
        steps = get_section("실행 절차")
        expected = get_section("기대결과")

        if not tc_id:
            continue

        # 화면 코드 추출 (FZ007, ST, PERM, E2E …)
        screen_code = tc_id.split("-TC-")[0] if "-TC-" in tc_id else tc_id

        tcs.append({
            "tc_id":    tc_id,
            "screen":   screen or screen_code,
            "title":    title,
            "tier":     tier,
            "priority": priority,
            "ref_cond": ref_cond,
            "pre":      pre,
            "steps":    steps,
            "expected": expected,
        })

    return tcs


# ── 모든 TC 수집 ──────────────────────────────────────────────────────────────
def load_all_tcs():
    all_tcs = []
    # 파일 정렬: FZ 번호 순 → 특수 파일 순
    def sort_key(p):
        n = p.stem
        m = re.search(r"FZ(\d+)", n)
        if m:
            return (0, int(m.group(1)), n)
        if "E2E" in n:
            return (2, 0, n)
        if "state-transition" in n:
            return (3, 0, n)
        if "권한별" in n:
            return (4, 0, n)
        return (1, 0, n)

    files = sorted(TC_DIR.glob("*.md"), key=sort_key)
    for f in files:
        tcs = parse_tc_file(f)
        all_tcs.extend(tcs)

    return all_tcs


# ── Excel 생성 ────────────────────────────────────────────────────────────────
def build_excel(tcs: list[dict]):
    wb = Workbook()

    # ── Sheet 1: 실행 시트 ────────────────────────────────────────────────────
    ws = wb.active
    ws.title = "TC 실행시트"

    COLS = [
        ("No",       5),
        ("TC ID",    18),
        ("화면",      22),
        ("테스트 제목", 42),
        ("Tier",      6),
        ("우선순위",    9),
        ("사전조건",   38),
        ("실행 절차",  52),
        ("기대결과",   38),
        ("결과",       9),   # Pass/Fail/Blocked/N/A
        ("비고",      24),
    ]

    # 헤더 행
    for col_idx, (name, width) in enumerate(COLS, 1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill    = fill(CLR["header_bg"])
        cell.font    = bold(11, CLR["header_font"])
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border  = thin_border()
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    # 결과 드롭다운 (Pass / Fail / Blocked / N/A)
    dv = DataValidation(
        type="list",
        formula1='"Pass,Fail,Blocked,N/A"',
        allow_blank=True,
        showErrorMessage=False,
    )
    ws.add_data_validation(dv)

    # 데이터 행
    tier_bg = {"T1": CLR["t1_bg"], "T2": CLR["t2_bg"], "T3": CLR["t3_bg"], "T4": "EDE7F6"}
    prev_screen = None
    row = 2

    for i, tc in enumerate(tcs, 1):
        # 화면 구분선 (같은 화면이 바뀔 때 옅은 구분)
        bg = tier_bg.get(tc["tier"], "FFFFFF")
        if i % 2 == 0 and tc["tier"] not in tier_bg:
            bg = CLR["row_alt"]

        values = [
            i,
            tc["tc_id"],
            tc["screen"],
            tc["title"],
            tc["tier"],
            tc["priority"],
            tc["pre"],
            tc["steps"],
            tc["expected"],
            "",   # 결과 (빈칸, 테스터 입력)
            "",   # 비고
        ]

        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = thin_border()
            cell.alignment = wrap_align(
                "center" if col_idx in (1, 5, 6, 10) else "left"
            )

            # Tier별 배경 (사전조건~기대결과 열만)
            if col_idx in range(1, 10):
                cell.fill = fill(bg)

        # 결과 열에 드롭다운 적용
        dv.add(ws.cell(row=row, column=10))

        # 행 높이: 줄 수 기반 자동 조절
        max_lines = max(
            len(tc["pre"].splitlines()),
            len(tc["steps"].splitlines()),
            len(tc["expected"].splitlines()),
            1
        )
        ws.row_dimensions[row].height = max(18, min(max_lines * 14, 180))

        prev_screen = tc["screen"]
        row += 1

    # 자동 필터
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}1"

    # ── Sheet 2: 화면별 요약 ──────────────────────────────────────────────────
    ws2 = wb.create_sheet("화면별 현황")
    sum_header = ["화면", "T1", "T2", "T3", "합계", "Pass", "Fail",
                  "Blocked", "N/A", "진행률"]
    for ci, h in enumerate(sum_header, 1):
        c = ws2.cell(row=1, column=ci, value=h)
        c.fill = fill(CLR["header_bg"])
        c.font = bold(10, CLR["header_font"])
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = thin_border()

    ws2.row_dimensions[1].height = 22
    ws2.freeze_panes = "A2"

    # 화면별 집계
    from collections import defaultdict
    screen_stats = defaultdict(lambda: {"T1":0,"T2":0,"T3":0})
    for tc in tcs:
        sc = tc["screen"].split(" ")[0]  # "FZ007 연차료..." → "FZ007"
        t  = tc["tier"] if tc["tier"] in ("T1","T2","T3") else "T2"
        screen_stats[sc][t] += 1

    col_widths2 = [22, 6, 6, 6, 7, 7, 7, 9, 7, 10]
    for ci, w in enumerate(col_widths2, 1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    for ri, (sc, stat) in enumerate(sorted(screen_stats.items()), 2):
        total = stat["T1"] + stat["T2"] + stat["T3"]
        row_vals = [sc, stat["T1"], stat["T2"], stat["T3"], total,
                    "", "", "", "", "0%"]
        bg = CLR["row_alt"] if ri % 2 == 0 else "FFFFFF"
        for ci, v in enumerate(row_vals, 1):
            c = ws2.cell(row=ri, column=ci, value=v)
            c.border = thin_border()
            c.alignment = Alignment(horizontal="center" if ci > 1 else "left",
                                    vertical="center")
            c.fill = fill(bg)

    # ── Sheet 3: MUST NOT 체크리스트 ─────────────────────────────────────────
    ws3 = wb.create_sheet("MUST NOT 체크리스트")
    rules_path = BASE / "domain" / "ipazon-workflow-rules.md"
    must_not_rules = []
    if rules_path.exists():
        text = rules_path.read_text(encoding="utf-8")
        for line in text.splitlines():
            if "MUST NOT" in line or "금지" in line or "불가" in line:
                clean = re.sub(r"^[\s\-\*#>]+", "", line).strip()
                if len(clean) > 10:
                    must_not_rules.append(clean)

    mn_header = ["#", "MUST NOT 규칙", "확인 여부", "비고"]
    mn_widths = [5, 70, 12, 30]
    for ci, (h, w) in enumerate(zip(mn_header, mn_widths), 1):
        c = ws3.cell(row=1, column=ci, value=h)
        c.fill = fill("C00000")
        c.font = bold(10, "FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = thin_border()
        ws3.column_dimensions[get_column_letter(ci)].width = w
    ws3.row_dimensions[1].height = 22
    ws3.freeze_panes = "A2"

    dv3 = DataValidation(type="list", formula1='"확인,위반,해당없음"',
                          allow_blank=True, showErrorMessage=False)
    ws3.add_data_validation(dv3)

    for ri, rule in enumerate(must_not_rules[:50], 2):
        ws3.cell(row=ri, column=1, value=ri-1).border = thin_border()
        c = ws3.cell(row=ri, column=2, value=rule)
        c.border = thin_border()
        c.alignment = wrap_align()
        c.fill = fill("FFF2CC")
        dv3.add(ws3.cell(row=ri, column=3))
        ws3.cell(row=ri, column=3).border = thin_border()
        ws3.cell(row=ri, column=4).border = thin_border()
        ws3.row_dimensions[ri].height = 18

    # ── Sheet 4: 사용 가이드 ──────────────────────────────────────────────────
    ws4 = wb.create_sheet("📋 사용 가이드")
    guide = [
        ("기획테스트 실행 가이드", True, 14, CLR["header_bg"], CLR["header_font"]),
        ("", False, 10, "FFFFFF", "000000"),
        ("【TC 실행시트 사용법】", True, 11, "2E75B6", "FFFFFF"),
        ("1. 'TC 실행시트' 탭에서 테스트 진행", False, 10, "FFFFFF", "000000"),
        ("2. '결과' 열 드롭다운: Pass / Fail / Blocked / N/A 선택", False, 10, "FFFFFF", "000000"),
        ("3. Fail / Blocked 시 '비고' 열에 버그 내용 또는 블로커 기록", False, 10, "FFFFFF", "000000"),
        ("4. 우선순위 필터: T1(빨강) → T2(노랑) → T3(파랑) 순서 권장", False, 10, "FFFFFF", "000000"),
        ("", False, 10, "FFFFFF", "000000"),
        ("【Tier 설명】", True, 11, "2E75B6", "FFFFFF"),
        ("T1 (빨강) — 핵심 흐름. 반드시 Pass되어야 함", False, 10, CLR["t1_bg"], "000000"),
        ("T2 (노랑) — 일반 케이스. 기능 정합성 검증", False, 10, CLR["t2_bg"], "000000"),
        ("T3 (파랑) — 엣지케이스 / 권한 검증", False, 10, CLR["t3_bg"], "000000"),
        ("T4 (보라) — UI/정렬/포맷 등 부가 검증", False, 10, "EDE7F6", "000000"),
        ("", False, 10, "FFFFFF", "000000"),
        ("【결과 입력 기준】", True, 11, "2E75B6", "FFFFFF"),
        ("Pass    — 기대결과와 실제 결과 일치", False, 10, CLR["pass_bg"], "000000"),
        ("Fail    — 기대결과와 다른 결과 발생 (버그 기록 필수)", False, 10, CLR["fail_bg"], "000000"),
        ("Blocked — 환경/데이터 문제로 테스트 불가", False, 10, CLR["blocked_bg"], "000000"),
        ("N/A     — 해당 케이스 적용 불가 (이유 기록)", False, 10, CLR["na_bg"], "000000"),
        ("", False, 10, "FFFFFF", "000000"),
        ("【Mock 필요 항목】", True, 11, "2E75B6", "FFFFFF"),
        ("iz-state-transitions-TC.md의 WIPSFee Actor TC는 Mock 이벤트 필요", False, 10, "FFF3CD", "000000"),
        ("DEV 환경에서 Mock 서버 설정 후 진행", False, 10, "FFF3CD", "000000"),
    ]

    ws4.column_dimensions["A"].width = 70
    for ri, (text, is_header, size, bg_c, fg_c) in enumerate(guide, 1):
        c = ws4.cell(row=ri, column=1, value=text)
        c.font = Font(bold=is_header, size=size, color=fg_c)
        c.fill = fill(bg_c)
        c.alignment = Alignment(vertical="center",
                                 indent=0 if is_header else 2,
                                 wrap_text=True)
        ws4.row_dimensions[ri].height = 22 if is_header else 18

    wb.save(OUT_FILE)
    print(f"[완료] {OUT_FILE}")
    print(f"   TC: {len(tcs)}개")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tcs = load_all_tcs()
    build_excel(tcs)
    print("\n시트 구성:")
    print("  1. TC 실행시트   - 전체 TC + 결과 드롭다운")
    print("  2. 화면별 현황   - Tier별 TC 수 요약")
    print("  3. MUST NOT 체크리스트 - 금지 규칙 확인표")
    print("  4. 사용 가이드   - 작성 방법 안내")

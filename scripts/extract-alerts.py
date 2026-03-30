"""
extract-alerts.py
통합레퍼런스.xlsx의 08_Alert_Confirm 시트에서 Alert/Confirm 문구를 추출하여
feedback/alert-confirm-corpus.md를 생성한다.

실행 전 필수:
  기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx 파일 존재 확인

실행 방법:
  python scripts/extract-alerts.py
"""

import os
import sys

try:
    import openpyxl
except ImportError:
    print("[오류] openpyxl이 설치되어 있지 않습니다. 다음 명령어로 설치하세요:")
    print("  pip install openpyxl")
    sys.exit(1)

# 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILE = os.path.join(BASE_DIR, "기획데이터", "25IZ18_연차료연동_통합레퍼런스.xlsx")
OUTPUT_DIR = os.path.join(BASE_DIR, "feedback")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "alert-confirm-corpus.md")


def find_alert_sheet(wb):
    """08_Alert 또는 Alert 포함 시트명 탐지"""
    for name in wb.sheetnames:
        if "alert" in name.lower() or "confirm" in name.lower() or "08" in name:
            return name
    return None


def extract_alerts():
    if not os.path.exists(SOURCE_FILE):
        print(f"[오류] 파일을 찾을 수 없습니다: {SOURCE_FILE}")
        print("기획데이터/ 폴더에 통합레퍼런스.xlsx 파일을 복사한 후 다시 실행하세요.")
        sys.exit(1)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    wb = openpyxl.load_workbook(SOURCE_FILE, read_only=True, data_only=True)
    sheet_name = find_alert_sheet(wb)

    if not sheet_name:
        print(f"[오류] Alert/Confirm 시트를 찾을 수 없습니다. 전체 시트: {wb.sheetnames}")
        sys.exit(1)

    print(f"처리할 시트: {sheet_name}")
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))

    if not rows:
        print("[오류] 시트가 비어 있습니다.")
        sys.exit(1)

    header = [str(c).strip() if c else "" for c in rows[0]]
    print(f"헤더: {header}")

    # 컬럼 인덱스 탐지
    col_map = {}
    for i, h in enumerate(header):
        h_lower = h.lower()
        if "유형" in h or "type" in h_lower:
            col_map["type"] = i
        elif "트리거" in h or "trigger" in h_lower or "조건" in h:
            col_map["trigger"] = i
        elif "화면" in h or "screen" in h_lower or "fz" in h_lower:
            col_map["screen"] = i
        elif "문구" in h or "message" in h_lower or "텍스트" in h:
            col_map["message"] = i
        elif "버튼" in h or "button" in h_lower:
            col_map["button"] = i

    print(f"컬럼 매핑: {col_map}")

    entries = []
    for row in rows[1:]:
        def get(key):
            idx = col_map.get(key)
            if idx is None or idx >= len(row) or row[idx] is None:
                return ""
            return str(row[idx]).strip()

        msg_type = get("type")
        trigger = get("trigger")
        screen = get("screen")
        message = get("message")
        button = get("button")

        if not message or message == "None":
            continue

        entries.append({
            "type": msg_type or "Alert",
            "trigger": trigger,
            "screen": screen,
            "message": message,
            "button": button,
        })

    wb.close()

    if not entries:
        print("[경고] 추출된 Alert/Confirm 문구가 없습니다. 시트 구조를 확인하세요.")
        return

    # Markdown 출력
    lines = [
        "# Alert / Confirm / Toast 문구 코퍼스",
        "",
        f"> 출처: 25IZ18_연차료연동_통합레퍼런스.xlsx 08_Alert_Confirm 시트",
        f"> 총 {len(entries)}개 문구",
        f"> TC 생성 시 기대결과에 아래 문구를 **정확히** 인용할 것 (백틱으로 감싸기)",
        "",
        "---",
        "",
        "## 문구 목록",
        "",
        "| 유형 | 트리거 | 화면코드 | 문구 | 버튼 |",
        "|------|--------|---------|------|------|",
    ]

    for e in entries:
        msg_escaped = e["message"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {e['type']} | {e['trigger']} | {e['screen']} | {msg_escaped} | {e['button']} |")

    lines += [
        "",
        "---",
        "",
        "## TC 생성 규칙",
        "",
        "- 위 문구가 트리거되는 조건의 TC를 생성할 때, 기대결과에 해당 문구를 **정확히** 포함할 것",
        "- 문구는 백틱(`` ` ``)으로 감싸서 표기",
        "- Alert/Confirm/Toast 유형을 명시",
        "- 버튼 클릭 후 후속 동작도 기대결과에 포함",
        "",
        "**예시:**",
        "```",
        "기대결과:",
        "  alert 메시지 출력:",
        '  `"IPAZON 시스템과 연동이 원활하지 않아 요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요."`',
        "  [확인] 버튼 클릭 후 현재 화면 유지",
        "```",
    ]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\n[완료] {len(entries)}개 문구 추출 → {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_alerts()

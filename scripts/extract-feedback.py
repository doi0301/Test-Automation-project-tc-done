"""
extract-feedback.py
TC정리.xlsx의 Day1·Day2 시트에서 v1.0 raw TC → 실무 수정 TC 페어를 추출하여
feedback/tc-corrections.csv를 생성한다.

실행 전 필수:
  기획데이터/25IZ18_연차료연동_TC정리.xlsx 파일 존재 확인

실행 방법:
  python scripts/extract-feedback.py
"""

import os
import csv
import re
import sys

try:
    import openpyxl
except ImportError:
    print("[오류] openpyxl이 설치되어 있지 않습니다. 다음 명령어로 설치하세요:")
    print("  pip install openpyxl")
    sys.exit(1)

# 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILE = os.path.join(BASE_DIR, "기획데이터", "25IZ18_연차료연동_TC정리.xlsx")
OUTPUT_DIR = os.path.join(BASE_DIR, "feedback")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "tc-corrections.csv")

# fix_category 자동 분류
def classify_fix(field: str, before: str, after: str) -> str:
    after_lower = after.lower()
    before_lower = before.lower()

    if field in ("사전조건", "preconditions"):
        if any(k in after for k in ["test_", "yeon", "mnm", "imdohee", "ID", "계정"]):
            return "account_detail"

    if field in ("실행절차", "steps", "테스트절차"):
        if ">" in after or "탭" in after or "메뉴" in after:
            return "path_correction"

    if field in ("기대결과", "expected_result"):
        if "IPAZON" in after or "alert" in after_lower or "confirm" in after_lower or "\"" in after:
            return "alert_text"

    if any(k in after for k in ["WZ", "WF", "WZ-Admin"]):
        return "system_tag"

    if any(k in after for k in ["Mock", "WF Admin", "개발자 참석"]):
        return "mock_tag"

    return "other"


def extract_corrections():
    if not os.path.exists(SOURCE_FILE):
        print(f"[오류] 파일을 찾을 수 없습니다: {SOURCE_FILE}")
        print("기획데이터/ 폴더에 TC정리.xlsx 파일을 복사한 후 다시 실행하세요.")
        sys.exit(1)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    wb = openpyxl.load_workbook(SOURCE_FILE, read_only=True, data_only=True)
    corrections = []

    target_sheets = [s for s in wb.sheetnames if "Day1" in s or "Day2" in s or "day1" in s or "day2" in s]
    if not target_sheets:
        print(f"[경고] Day1 또는 Day2 시트를 찾을 수 없습니다. 전체 시트 목록: {wb.sheetnames}")
        print("시트명을 확인하고 target_sheets 필터를 수정하세요.")
        return

    print(f"처리할 시트: {target_sheets}")

    for sheet_name in target_sheets:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))

        if not rows:
            continue

        # 헤더 행 탐지
        header = [str(c).strip() if c else "" for c in rows[0]]
        print(f"  [{sheet_name}] 헤더: {header[:10]}")

        # 컬럼 인덱스 탐지 (유연한 매핑)
        col_map = {}
        for i, h in enumerate(header):
            h_lower = h.lower()
            if "tc id" in h_lower or "tc_id" in h_lower:
                col_map["tc_id"] = i
            elif "수정 전" in h or "before" in h_lower or "원본" in h:
                col_map["before"] = i
            elif "수정 후" in h or "after" in h_lower or "수정" in h:
                col_map["after"] = i
            elif "필드" in h or "field" in h_lower or "구분" in h:
                col_map["field"] = i

        if "tc_id" not in col_map:
            print(f"  [{sheet_name}] TC ID 컬럼을 찾을 수 없어 건너뜁니다.")
            continue

        for row in rows[1:]:
            tc_id = str(row[col_map["tc_id"]]).strip() if col_map.get("tc_id") is not None and row[col_map["tc_id"]] else ""
            field = str(row[col_map["field"]]).strip() if col_map.get("field") is not None and row[col_map.get("field", 0)] else ""
            before = str(row[col_map["before"]]).strip() if col_map.get("before") is not None and row[col_map.get("before", 0)] else ""
            after = str(row[col_map["after"]]).strip() if col_map.get("after") is not None and row[col_map.get("after", 0)] else ""

            if not tc_id or tc_id == "None":
                continue
            if not before or not after or before == after:
                continue

            fix_category = classify_fix(field, before, after)
            corrections.append({
                "tc_id": tc_id,
                "field": field,
                "before": before,
                "after": after,
                "fix_category": fix_category,
                "source_sheet": sheet_name,
            })

    wb.close()

    if not corrections:
        print("[경고] 추출된 수정 페어가 없습니다. 시트 구조를 확인하세요.")
        return

    # CSV 출력
    fieldnames = ["tc_id", "field", "before", "after", "fix_category", "source_sheet"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(corrections)

    print(f"\n[완료] {len(corrections)}건 추출 → {OUTPUT_FILE}")

    # fix_category 분포 출력
    from collections import Counter
    dist = Counter(c["fix_category"] for c in corrections)
    print("\nfix_category 분포:")
    for cat, cnt in dist.most_common():
        print(f"  {cat}: {cnt}건")


if __name__ == "__main__":
    extract_corrections()

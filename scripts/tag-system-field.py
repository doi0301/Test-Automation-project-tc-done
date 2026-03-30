"""
tag-system-field.py
통합레퍼런스.xlsx 06시트에서 화면코드 → 시스템(WZ/WF/WZ-Admin) 매핑을 추출하여
specs/*.md 파일의 YAML frontmatter에 system 필드를 일괄 추가한다.

실행 전 필수:
  기획데이터/25IZ18_연차료연동_통합레퍼런스.xlsx 파일 존재 확인

실행 방법:
  python scripts/tag-system-field.py

  # dry-run (실제 파일 수정 없이 결과만 확인)
  python scripts/tag-system-field.py --dry-run
"""

import os
import re
import sys
import argparse

try:
    import openpyxl
except ImportError:
    print("[오류] openpyxl이 설치되어 있지 않습니다.")
    print("  pip install openpyxl")
    sys.exit(1)

# 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILE = os.path.join(BASE_DIR, "기획데이터", "25IZ18_연차료연동_통합레퍼런스.xlsx")
SPECS_DIR = os.path.join(BASE_DIR, "specs")

# 화면코드 범위 기반 기본 매핑 (통합레퍼런스 없을 때 fallback)
DEFAULT_SYSTEM_MAP = {
    # WZ-Admin: 설정·연동 화면
    "FZ001": "WZ-Admin", "FZ002": "WZ-Admin", "FZ003": "WZ-Admin",
    "FZ004": "WZ-Admin", "FZ005": "WZ-Admin",
    # WZ: 나머지 연차료 업무 화면
}

def normalize_system(value: str) -> str:
    """시스템 컬럼 값을 WZ / WF / WZ-Admin 중 하나로 정규화"""
    v = str(value).strip().upper()
    if "ADMIN" in v or "관리" in v:
        return "WZ-Admin"
    if "WF" in v or "WIPSFEE" in v or "FEE" in v:
        return "WF"
    return "WZ"


def load_system_map_from_excel() -> dict:
    """통합레퍼런스 06시트에서 화면코드 → 시스템 매핑 로드"""
    if not os.path.exists(SOURCE_FILE):
        print(f"[경고] 통합레퍼런스 파일 없음: {SOURCE_FILE}")
        print("  기본 매핑(화면코드 범위 기준)을 사용합니다.")
        return {}

    wb = openpyxl.load_workbook(SOURCE_FILE, read_only=True, data_only=True)

    # 06 시트 탐지
    target = None
    for name in wb.sheetnames:
        if "06" in name or "화면" in name or "기능" in name:
            target = name
            break

    if not target:
        print(f"[경고] 06_화면별 시트를 찾을 수 없습니다. 전체 시트: {wb.sheetnames}")
        wb.close()
        return {}

    print(f"참조 시트: {target}")
    ws = wb[target]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        wb.close()
        return {}

    header = [str(c).strip() if c else "" for c in rows[0]]

    # 화면코드, 시스템 컬럼 탐지
    code_col = sys_col = None
    for i, h in enumerate(header):
        h_lower = h.lower()
        if "화면코드" in h or "fz" in h_lower or "screen_code" in h_lower:
            code_col = i
        elif "시스템" in h or "system" in h_lower:
            sys_col = i

    if code_col is None:
        print(f"[경고] 화면코드 컬럼을 찾을 수 없습니다. 헤더: {header}")
        wb.close()
        return {}

    system_map = {}
    for row in rows[1:]:
        code = str(row[code_col]).strip() if row[code_col] else ""
        if not code or code == "None":
            continue
        # FZ 코드만 추출
        match = re.match(r"(FZ\d+)", code.upper())
        if not match:
            continue
        fz_code = match.group(1)
        sys_val = str(row[sys_col]).strip() if sys_col is not None and row[sys_col] else "WZ"
        system_map[fz_code] = normalize_system(sys_val)

    wb.close()
    print(f"  {len(system_map)}개 화면코드 매핑 로드 완료")
    return system_map


def add_system_field_to_spec(filepath: str, system_value: str, dry_run: bool) -> bool:
    """specs/*.md 파일의 YAML frontmatter에 system 필드를 추가"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 이미 system 필드가 있으면 skip
    if re.search(r"^system\s*:", content, re.MULTILINE):
        return False

    # screen_code 또는 screen_name 다음 줄에 삽입
    new_content = re.sub(
        r"(screen_code:\s*.+\n)",
        rf"\1system: {system_value}\n",
        content,
        count=1,
    )

    if new_content == content:
        # screen_code 없으면 YAML 첫 번째 --- 다음에 삽입
        new_content = re.sub(
            r"(---\n)",
            rf"\1system: {system_value}\n",
            content,
            count=1,
        )

    if new_content == content:
        return False

    if not dry_run:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(new_content)

    return True


def main(dry_run: bool):
    system_map = load_system_map_from_excel()

    # Excel 매핑에 없는 화면은 기본 매핑 사용, 그것도 없으면 WZ
    def get_system(fz_code: str) -> str:
        return system_map.get(fz_code) or DEFAULT_SYSTEM_MAP.get(fz_code, "WZ")

    spec_files = sorted([
        f for f in os.listdir(SPECS_DIR)
        if f.endswith(".md")
    ])

    updated = skipped = 0
    for filename in spec_files:
        fz_code = filename.replace(".md", "").upper()
        system_value = get_system(fz_code)
        filepath = os.path.join(SPECS_DIR, filename)

        changed = add_system_field_to_spec(filepath, system_value, dry_run)
        if changed:
            updated += 1
            status = "[DRY-RUN] 추가 예정" if dry_run else "추가됨"
            print(f"  {filename}: system: {system_value} → {status}")
        else:
            skipped += 1

    mode = "DRY-RUN" if dry_run else "완료"
    print(f"\n[{mode}] 업데이트: {updated}개 / 스킵(이미 존재): {skipped}개")
    if dry_run:
        print("실제 적용하려면 --dry-run 옵션 없이 실행하세요.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="specs/*.md에 system 필드 일괄 추가")
    parser.add_argument("--dry-run", action="store_true", help="실제 파일 수정 없이 결과만 확인")
    args = parser.parse_args()
    main(dry_run=args.dry_run)

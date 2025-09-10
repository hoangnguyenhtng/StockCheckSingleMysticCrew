#!/usr/bin/env python3
"""
Import catalog từ THƯ MỤC SETS và THƯ MỤC CARDS (quét đệ quy).
Hỗ trợ JSON: object, list, hoặc {"data":[...]}.

Ví dụ chạy (PowerShell):
  python catalog_import_dirs.py `
    --sets-dir  "D:\datapokemon\pokemon-tcg-data\sets\en" `
    --cards-dir "D:\datapokemon\pokemon-tcg-data\cards\en" `
    --commit-every 300
"""
import os
import sys
import json
import argparse
from typing import Dict, Any, Iterable, List

from app import app, db, CatalogCard  # dùng model & db từ app.py


# --------------------- Helpers chung ---------------------
def walk_json_files(root_dir: str) -> List[str]:
    """Duyệt đệ quy, lấy tất cả đường dẫn *.json, có sort để log ổn định."""
    paths: List[str] = []
    for base, _, files in os.walk(root_dir):
        for fn in files:
            if fn.lower().endswith(".json"):
                paths.append(os.path.join(base, fn))
    paths.sort()
    return paths


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def iter_items(payload: Any) -> Iterable[dict]:
    """
    Chuẩn hoá nhiều kiểu file:
    - [ {...}, {...} ]
    - { "data": [ {...}, ... ] }
    - { ... } (1 object duy nhất)
    """
    if isinstance(payload, list):
        for x in payload:
            if isinstance(x, dict):
                yield x
    elif isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            for x in data:
                if isinstance(x, dict):
                    yield x
        else:
            yield payload


def detect_set_id(card: dict) -> str:
    """Ưu tiên card['set']['id'], fallback cắt từ card['id'] -> 'base1-1' -> 'base1'."""
    set_obj = card.get("set") or {}
    if isinstance(set_obj, dict) and set_obj.get("id"):
        return set_obj["id"]
    cid = card.get("id") or ""
    return cid.split("-")[0] if cid else ""


# --------------------- Xây index SETS ---------------------
def build_set_index_from_dir(sets_dir: str) -> Dict[str, Dict[str, str]]:
    """
    Đọc toàn bộ JSON trong thư mục sets, build index:
    set_id -> { name: ..., code: ptcgoCode/id }
    """
    idx: Dict[str, Dict[str, str]] = {}
    files = walk_json_files(sets_dir)
    total_items = 0
    for path in files:
        try:
            payload = load_json(path)
            for s in iter_items(payload):
                if not isinstance(s, dict):
                    continue
                sid = s.get("id")
                if not sid:
                    continue
                name = s.get("name")
                code = s.get("ptcgoCode") or s.get("id")
                idx[sid] = {"name": name, "code": code}
                total_items += 1
        except Exception as e:
            print(f"[warn] Bỏ qua file sets lỗi {path}: {e}", file=sys.stderr)
    print(f"[sets] Đã lập chỉ mục {len(idx)} sets (đọc {len(files)} file, tổng item hợp lệ {total_items}).")
    # In mẫu vài key cho dễ kiểm tra
    if idx:
        print("[sets] sample keys:", ", ".join(list(idx.keys())[:5]))
    return idx


# --------------------- Upsert từng card ---------------------
def upsert_card(card: dict, set_index: Dict[str, Dict[str, str]]) -> int:
    """
    Ghi/ cập nhật 1 card vào bảng catalog_cards.
    Trả về 1 nếu hợp lệ, 0 nếu bỏ qua.
    """
    cid = card.get("id")
    name = card.get("name")
    if not cid or not name:
        return 0

    # Lấy thông tin set trực tiếp nếu có
    set_obj = card.get("set") or {}
    set_id = None
    direct_set_name = None
    direct_set_code = None
    if isinstance(set_obj, dict):
        set_id = set_obj.get("id")
        direct_set_name = set_obj.get("name")                 # tên set (VD: "Base")
        direct_set_code = set_obj.get("ptcgoCode") or set_obj.get("id")  # mã (VD: "BS") hoặc id

    if not set_id:
        set_id = detect_set_id(card)

    # Mặc định: những gì lấy trực tiếp được từ card
    set_name = direct_set_name
    set_code = direct_set_code or (set_id or None)

    # Nếu thiếu tên, tra cứu từ index build từ --sets-dir
    if (not set_name) and set_id and (set_id in set_index):
        set_name = set_index[set_id]["name"]
        # Chỉ bổ sung code nếu chưa có
        if not direct_set_code:
            set_code = set_index[set_id]["code"]

    number = card.get("number")
    rarity = card.get("rarity")
    supertype = card.get("supertype")
    subtypes = ",".join(card.get("subtypes") or [])
    images = card.get("images") or {}
    images_small = images.get("small")
    images_large = images.get("large")

    cc = db.session.get(CatalogCard, cid)
    if not cc:
        cc = CatalogCard(id=cid)
        db.session.add(cc)

    cc.name = name
    cc.set_name = set_name
    cc.set_code = set_code
    cc.number = number
    cc.rarity = rarity
    cc.supertype = supertype
    cc.subtypes = subtypes
    cc.images_small = images_small
    cc.images_large = images_large

    return 1


# --------------------- Hàm chính import ---------------------
def import_from_dirs(cards_dir: str, sets_dir: str = None, commit_every: int = 300):
    # Bảo đảm DB & bảng đã tạo
    with app.app_context():
        db.create_all()

    # Lập index set nếu có thư mục sets
    set_index: Dict[str, Dict[str, str]] = {}
    if sets_dir and os.path.isdir(sets_dir):
        set_index = build_set_index_from_dir(sets_dir)
    else:
        if sets_dir:
            print(f"[warn] sets-dir không tồn tại hoặc không phải thư mục: {sets_dir}")

    # Tập file card
    files = walk_json_files(cards_dir)
    if not files:
        print(f"[error] Không tìm thấy file JSON nào trong cards-dir: {cards_dir}", file=sys.stderr)
        sys.exit(1)
    print(f"[cards] Số file JSON tìm thấy: {len(files)}")

    imported = 0
    processed_items = 0

    with app.app_context():
        for path in files:
            try:
                payload = load_json(path)
                for card in iter_items(payload):
                    if not isinstance(card, dict):
                        continue
                    imported += upsert_card(card, set_index)
                    processed_items += 1
                    if processed_items % commit_every == 0:
                        db.session.commit()
                        print(f"[{processed_items}] committed… (imported so far: {imported})")
            except Exception as e:
                print(f"[warn] Bỏ qua file cards lỗi {path}: {e}", file=sys.stderr)

        # commit cuối
        db.session.commit()

        # REPORT (đặt trong app_context để đảm bảo bảng tồn tại)
        total = db.session.query(CatalogCard).count()
        missing = db.session.query(CatalogCard).filter(CatalogCard.set_name.is_(None)).count()
        print(f"[report] total={total}, missing_set_name={missing}")

    print(f"Hoàn tất. Upserted={imported}, Processed={processed_items}, Files={len(files)}")


# --------------------- CLI ---------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import catalog từ folder sets & cards (JSON).")
    parser.add_argument("--cards-dir", required=True, help="Thư mục chứa nhiều file JSON card (quét đệ quy)")
    parser.add_argument("--sets-dir", required=False, help="Thư mục chứa nhiều file JSON set (quét đệ quy)")
    parser.add_argument("--commit-every", type=int, default=300, help="Commit mỗi N bản ghi")
    args = parser.parse_args()

    import_from_dirs(cards_dir=args.cards_dir, sets_dir=args.sets_dir, commit_every=args.commit_every)

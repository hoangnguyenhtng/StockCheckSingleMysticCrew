# Pokémon TCG Collection (Local Web App) – Dir Import Edition

Ứng dụng web cục bộ (Flask + SQLite) để quản lý bộ sưu tập thẻ Pokémon TCG: Owners/Binder, Cards, Catalog (import từ thư mục chứa JSON sets & cards), tìm kiếm/lọc và dashboard tổng hợp.

## Chạy nhanh

cd pokemon_tcg_collection_app_dir_import
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
# Mở http://127.0.0.1:5000

## Catalog từ thư mục JSON (sets + cards)

python catalog_import_dirs.py `
  --sets-dir  "D:\datapokemon\pokemon-tcg-data\sets" `
  --cards-dir "D:\datapokemon\pokemon-tcg-data\cards" `
  --commit-every 300

Không có sets? vẫn chạy được:

python catalog_import_dirs.py --cards-dir "D:\datapokemon\pokemon-tcg-data\cards"

#!/usr/bin/env python3
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "collection.db")
UPLOAD_FOLDER = os.path.join("static", "uploads")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + DB_PATH
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "change-me-in-prod"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(os.path.join(BASE_DIR, UPLOAD_FOLDER), exist_ok=True)

db = SQLAlchemy(app)

# ---------- Models ----------
class Owner(db.Model):
    __tablename__ = "owners"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    note = db.Column(db.String(255))
    binders = db.relationship("Binder", backref="owner", cascade="all, delete", passive_deletes=True)

class Binder(db.Model):
    __tablename__ = "binders"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    condition = db.Column(db.String(50), nullable=False, default="Tốt")
    owner_id = db.Column(db.Integer, db.ForeignKey("owners.id", ondelete="SET NULL"), nullable=True)
    cards = db.relationship("Card", backref="binder", cascade="all, delete", passive_deletes=True)

class Card(db.Model):
    __tablename__ = "cards"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    version = db.Column(db.String(200), nullable=False, index=True)  # set name/code + number
    quantity = db.Column(db.Integer, nullable=False, default=1)
    condition = db.Column(db.String(50), nullable=False, default="Near Mint")
    image_path = db.Column(db.String(255))  # can be URL or local path
    binder_id = db.Column(db.Integer, db.ForeignKey("binders.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CatalogCard(db.Model):
    __tablename__ = "catalog_cards"
    id = db.Column(db.String(64), primary_key=True)  # card id like base1-1
    name = db.Column(db.String(200), index=True, nullable=False)
    set_name = db.Column(db.String(120), index=True)
    set_code = db.Column(db.String(40), index=True)
    number = db.Column(db.String(20), index=True)
    rarity = db.Column(db.String(60))
    supertype = db.Column(db.String(40))
    subtypes = db.Column(db.String(120))  # comma-separated
    images_small = db.Column(db.String(255))
    images_large = db.Column(db.String(255))

# ---------- Helpers ----------
def save_image(file_storage):
    if not file_storage or file_storage.filename == "":
        return None
    filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{file_storage.filename}".replace(" ", "_")
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(os.path.join(BASE_DIR, path))
    return path

def is_url(path: str) -> bool:
    return isinstance(path, str) and (path.startswith("http://") or path.startswith("https://"))

# ---------- Routes ----------
@app.route("/")
def index():
    total_cards = db.session.query(func.sum(Card.quantity)).scalar() or 0
    binder_counts = (
        db.session.query(Binder.id, Binder.name, func.coalesce(func.sum(Card.quantity), 0))
        .outerjoin(Card, Card.binder_id == Binder.id)
        .group_by(Binder.id, Binder.name)
        .order_by(Binder.name.asc())
        .all()
    )
    owner_counts = (
        db.session.query(Owner.id, Owner.name, func.coalesce(func.sum(Card.quantity), 0))
        .outerjoin(Binder, Binder.owner_id == Owner.id)
        .outerjoin(Card, Card.binder_id == Binder.id)
        .group_by(Owner.id, Owner.name)
        .order_by(Owner.name.asc())
        .all()
    )
    return render_template("index.html", total_cards=total_cards, binder_counts=binder_counts, owner_counts=owner_counts)

# ----- Owners -----
@app.route("/owners")
def owners_list():
    q = request.args.get("q", "", type=str).strip()
    qry = Owner.query
    if q:
        qry = qry.filter(Owner.name.ilike(f"%{q}%"))
    owners = qry.order_by(Owner.name.asc()).all()
    return render_template("owners.html", owners=owners, q=q)

@app.route("/owners/create", methods=["GET", "POST"])
def owners_create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        note = request.form.get("note", "").strip()
        if not name:
            flash("Tên chủ sở hữu là bắt buộc.", "error")
            return redirect(url_for("owners_create"))
        o = Owner(name=name, note=note or None)
        db.session.add(o)
        try:
            db.session.commit()
            flash("Tạo chủ sở hữu thành công.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("owners_list"))
    return render_template("owner_form.html", owner=None)

@app.route("/owners/<int:owner_id>/edit", methods=["GET", "POST"])
def owners_edit(owner_id):
    o = Owner.query.get_or_404(owner_id)
    if request.method == "POST":
        o.name = request.form.get("name", "").strip() or o.name
        o.note = request.form.get("note", "").strip() or None
        try:
            db.session.commit()
            flash("Cập nhật thành công.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("owners_list"))
    return render_template("owner_form.html", owner=o)

@app.route("/owners/<int:owner_id>/delete", methods=["POST"])
def owners_delete(owner_id):
    o = Owner.query.get_or_404(owner_id)
    db.session.delete(o)
    try:
        db.session.commit()
        flash("Đã xóa.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Không thể xóa: {e}", "error")
    return redirect(url_for("owners_list"))

# ----- Binders -----
@app.route("/binders")
def binders_list():
    owner_id = request.args.get("owner_id", type=int)
    q = request.args.get("q", "", type=str).strip()
    qry = Binder.query
    if owner_id:
        qry = qry.filter(Binder.owner_id == owner_id)
    if q:
        qry = qry.filter(Binder.name.ilike(f"%{q}%"))
    binders = qry.order_by(Binder.name.asc()).all()
    owners = Owner.query.order_by(Owner.name.asc()).all()
    return render_template("binders.html", binders=binders, owners=owners, owner_id=owner_id, q=q)

@app.route("/binders/create", methods=["GET", "POST"])
def binders_create():
    owners = Owner.query.order_by(Owner.name.asc()).all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        condition = request.form.get("condition", "Tốt")
        owner_id = request.form.get("owner_id", type=int)
        if not name:
            flash("Tên binder là bắt buộc.", "error")
            return redirect(url_for("binders_create"))
        b = Binder(name=name, condition=condition, owner_id=owner_id or None)
        db.session.add(b)
        try:
            db.session.commit()
            flash("Tạo binder thành công.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("binders_list"))
    return render_template("binder_form.html", binder=None, owners=owners)

@app.route("/binders/<int:binder_id>/edit", methods=["GET", "POST"])
def binders_edit(binder_id):
    b = Binder.query.get_or_404(binder_id)
    owners = Owner.query.order_by(Owner.name.asc()).all()
    if request.method == "POST":
        b.name = request.form.get("name", "").strip() or b.name
        b.condition = request.form.get("condition", b.condition)
        b.owner_id = request.form.get("owner_id", type=int) or None
        try:
            db.session.commit()
            flash("Cập nhật thành công.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("binders_list"))
    return render_template("binder_form.html", binder=b, owners=owners)

@app.route("/binders/<int:binder_id>/delete", methods=["POST"])
def binders_delete(binder_id):
    b = Binder.query.get_or_404(binder_id)
    db.session.delete(b)
    try:
        db.session.commit()
        flash("Đã xóa.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Không thể xóa: {e}", "error")
    return redirect(url_for("binders_list"))

# ----- Cards -----
CARD_CONDITIONS = ["Mint", "Near Mint", "Lightly Played", "Played", "Damaged"]

@app.route("/cards")
def cards_list():
    q = request.args.get("q", "", type=str).strip()
    binder_id = request.args.get("binder_id", type=int)
    owner_id = request.args.get("owner_id", type=int)
    version = request.args.get("version", "", type=str).strip()
    condition = request.args.get("condition", "", type=str).strip()

    qry = db.session.query(Card, Binder, Owner).outerjoin(Binder, Card.binder_id == Binder.id).outerjoin(Owner, Binder.owner_id == Owner.id)

    if q:
        qry = qry.filter(Card.name.ilike(f"%{q}%"))
    if binder_id:
        qry = qry.filter(Card.binder_id == binder_id)
    if owner_id:
        qry = qry.filter(Binder.owner_id == owner_id)
    if version:
        qry = qry.filter(Card.version.ilike(f"%{version}%"))
    if condition:
        qry = qry.filter(Card.condition == condition)

    rows = qry.order_by(Card.name.asc(), Card.version.asc()).all()
    binders = Binder.query.order_by(Binder.name.asc()).all()
    owners = Owner.query.order_by(Owner.name.asc()).all()

    return render_template("cards.html",
                           rows=rows,
                           binders=binders,
                           owners=owners,
                           q=q, binder_id=binder_id, owner_id=owner_id, version=version, condition=condition,
                           CARD_CONDITIONS=CARD_CONDITIONS, is_url=is_url)

@app.route("/cards/create", methods=["GET", "POST"])
def cards_create():
    binders = Binder.query.order_by(Binder.name.asc()).all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        version = request.form.get("version", "").strip()
        quantity = max(0, int(request.form.get("quantity", 1)))
        condition = request.form.get("condition", "Near Mint")
        binder_id = request.form.get("binder_id", type=int)

        if not name or not version:
            flash("Tên thẻ và phiên bản là bắt buộc.", "error")
            return redirect(url_for("cards_create"))

        img_path = save_image(request.files.get("image"))
        c = Card(name=name, version=version, quantity=quantity, condition=condition, binder_id=binder_id or None, image_path=img_path)
        db.session.add(c)
        try:
            db.session.commit()
            flash("Đã thêm thẻ.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("cards_list"))
    return render_template("card_form.html", card=None, binders=binders, CARD_CONDITIONS=CARD_CONDITIONS)

@app.route("/cards/<int:card_id>/edit", methods=["GET", "POST"])
def cards_edit(card_id):
    c = Card.query.get_or_404(card_id)
    binders = Binder.query.order_by(Binder.name.asc()).all()
    if request.method == "POST":
        c.name = request.form.get("name", "").strip() or c.name
        c.version = request.form.get("version", "").strip() or c.version
        c.quantity = max(0, int(request.form.get("quantity", c.quantity)))
        c.condition = request.form.get("condition", c.condition)
        c.binder_id = request.form.get("binder_id", type=int) or None

        if "image" in request.files:
            new_path = save_image(request.files["image"])
            if new_path:
                c.image_path = new_path

        try:
            db.session.commit()
            flash("Cập nhật thẻ thành công.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Lỗi: {e}", "error")
        return redirect(url_for("cards_list"))
    return render_template("card_form.html", card=c, binders=binders, CARD_CONDITIONS=CARD_CONDITIONS)

@app.route("/cards/<int:card_id>/delete", methods=["POST"])
def cards_delete(card_id):
    c = Card.query.get_or_404(card_id)
    db.session.delete(c)
    try:
        db.session.commit()
        flash("Đã xóa thẻ.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Không thể xóa: {e}", "error")
    return redirect(url_for("cards_list"))

from sqlalchemy import or_

@app.route("/catalog")
def catalog_search():
    q = request.args.get("q", "", type=str).strip()             # tên thẻ
    set_q = request.args.get("set_q", "", type=str).strip()     # set (name/code/id) - mới
    rarity = request.args.get("rarity", "", type=str).strip()

    qry = CatalogCard.query
    if q:
        qry = qry.filter(CatalogCard.name.ilike(f"%{q}%"))

    if set_q:
        # match theo tên set (Base), ptcgoCode (BS), hoặc id (base1)
        qry = qry.filter(or_(
            CatalogCard.set_name.ilike(f"%{set_q}%"),
            CatalogCard.set_code.ilike(f"%{set_q}%")
        ))

    if rarity:
        qry = qry.filter(CatalogCard.rarity.ilike(f"%{rarity}%"))

    items = qry.order_by(CatalogCard.set_name.asc().nullslast(),
                         CatalogCard.set_code.asc().nullslast(),
                         CatalogCard.number.asc()).limit(300).all()

    binders = Binder.query.order_by(Binder.name.asc()).all()
    distinct_sets = db.session.query(CatalogCard.set_name, CatalogCard.set_code).distinct().all()

    return render_template("catalog.html", items=items, q=q, set_q=set_q, rarity=rarity,
                       binders=binders, distinct_sets=distinct_sets)

@app.route("/catalog/add/<string:catalog_id>", methods=["POST"])
def catalog_add_to_binder(catalog_id):
    binder_id = request.form.get("binder_id", type=int)
    quantity = max(1, int(request.form.get("quantity", 1)))
    condition = request.form.get("condition", "Near Mint")

    cc = CatalogCard.query.get_or_404(catalog_id)
    version = f"{(cc.set_name or cc.set_code or '').strip()} {(cc.number or '').strip()}".strip()
    img_path = cc.images_small or cc.images_large  # keep URL in image_path

    card = Card(name=cc.name, version=version, quantity=quantity, condition=condition, binder_id=binder_id or None, image_path=img_path)
    db.session.add(card)
    try:
        db.session.commit()
        flash("Đã thêm thẻ từ Catalog vào bộ sưu tập.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Lỗi: {e}", "error")
    return redirect(url_for("cards_list"))

# Static uploaded files
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

# CLI util to init DB
@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Initialized the database.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="127.0.0.1", port=5000, debug=True)

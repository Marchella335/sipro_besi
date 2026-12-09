from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import (Barang, DetailBarangMasuk, DetailPenjualan, Kategori, MutasiStok, Role, Satuan,
                    Supplier, User, f_aman, f_krisis, f_menipis, get_profil, stok_summary)
from utils import role_required

bp = Blueprint("master", __name__, url_prefix="/master")

# Konfigurasi CRUD sederhana: Kategori, Satuan, Supplier
SIMPLE = {
    "kategori": dict(model=Kategori, title="Kategori Barang", fk="kategori_id", icon="bi-tags",
                     fields=[("nama_kategori", "Nama Kategori", True)]),
    "satuan": dict(model=Satuan, title="Satuan", fk="satuan_id", icon="bi-rulers",
                   fields=[("nama_satuan", "Nama Satuan", True)]),
    "supplier": dict(model=Supplier, title="Supplier", fk="supplier_id", icon="bi-truck",
                     fields=[("nama_supplier", "Nama Supplier", True), ("alamat", "Alamat", False),
                             ("telepon", "Telepon", False)]),
}


def _cfg(entity):
    cfg = SIMPLE.get(entity)
    if not cfg:
        abort(404)
    return cfg


@bp.route("/<entity>")
@role_required("Admin")
def simple(entity):
    cfg = _cfg(entity)
    first = getattr(cfg["model"], cfg["fields"][0][0])
    rows = cfg["model"].query.order_by(first).all()
    items = [(r, {"id": r.id, **{f[0]: getattr(r, f[0]) or "" for f in cfg["fields"]}}) for r in rows]
    return render_template("simple.html", entity=entity, cfg=cfg, items=items)


@bp.post("/<entity>/simpan")
@role_required("Admin")
def simple_save(entity):
    cfg = _cfg(entity)
    model = cfg["model"]
    rid = request.form.get("id", type=int)
    data = {}
    for name, label, required in cfg["fields"]:
        val = request.form.get(name, "").strip()
        if required and not val:
            flash(f"{label} wajib diisi.", "danger")
            return redirect(url_for("master.simple", entity=entity))
        data[name] = val or None
    first = cfg["fields"][0][0]
    dup = model.query.filter(func.lower(getattr(model, first)) == data[first].lower())
    if rid:
        dup = dup.filter(model.id != rid)
    if dup.first():
        flash(f"{cfg['fields'][0][1]} \"{data[first]}\" sudah ada.", "danger")
        return redirect(url_for("master.simple", entity=entity))
    obj = db.get_or_404(model, rid) if rid else model()
    for k, v in data.items():
        setattr(obj, k, v)
    db.session.add(obj)
    db.session.commit()
    flash(f"{cfg['title']} berhasil disimpan.", "success")
    return redirect(url_for("master.simple", entity=entity))


@bp.post("/<entity>/<int:rid>/hapus")
@role_required("Admin")
def simple_delete(entity, rid):
    cfg = _cfg(entity)
    obj = db.get_or_404(cfg["model"], rid)
    if Barang.query.filter(getattr(Barang, cfg["fk"]) == rid).count():
        flash("Data tidak dapat dihapus karena masih dipakai oleh data barang.", "danger")
    else:
        try:
            db.session.delete(obj)
            db.session.commit()
            flash("Data berhasil dihapus.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Data tidak dapat dihapus karena masih dipakai data lain.", "danger")
    return redirect(url_for("master.simple", entity=entity))


# ------------------------------------------------------------------ Data Barang
@bp.route("/barang")
@role_required("Admin", "Pemilik")
def barang():
    q = request.args.get("q", "").strip()
    kat = request.args.get("kategori", type=int)
    status = request.args.get("status", "")
    page = request.args.get("page", 1, type=int)

    query = Barang.query
    if q:
        like = f"%{q}%"
        query = query.filter((Barang.nama_barang.like(like)) | (Barang.kode_barang.like(like)))
    if kat:
        query = query.filter(Barang.kategori_id == kat)
    if status == "Aman":
        query = query.filter(f_aman())
    elif status == "Menipis":
        query = query.filter(f_menipis())
    elif status == "Krisis":
        query = query.filter(f_krisis())

    pagination = query.order_by(Barang.kode_barang).paginate(page=page, per_page=15, error_out=False)
    return render_template(
        "barang.html", p=pagination, s=stok_summary(), q=q, kat=kat, status=status,
        kategori=Kategori.query.order_by(Kategori.nama_kategori).all(),
        satuan=Satuan.query.order_by(Satuan.nama_satuan).all(),
        supplier=Supplier.query.order_by(Supplier.nama_supplier).all(),
    )


def _int(name, minimum=0):
    try:
        v = int(float(request.form.get(name, "0") or 0))
    except ValueError:
        raise ValueError("Angka tidak valid.")
    if v < minimum:
        raise ValueError("Harga dan stok tidak boleh negatif.")
    return v


@bp.post("/barang/simpan")
@role_required("Admin")
def barang_save():
    rid = request.form.get("id", type=int)
    try:
        kode = request.form.get("kode_barang", "").strip().upper()
        nama = request.form.get("nama_barang", "").strip()
        if not kode or not nama:
            raise ValueError("Kode dan nama barang wajib diisi.")
        if not request.form.get("kategori_id") or not request.form.get("satuan_id"):
            raise ValueError("Kategori dan satuan wajib dipilih.")
        dup = Barang.query.filter(Barang.kode_barang == kode)
        if rid:
            dup = dup.filter(Barang.id != rid)
        if dup.first():
            raise ValueError(f"Kode barang {kode} sudah dipakai.")

        obj = db.get_or_404(Barang, rid) if rid else Barang()
        obj.kode_barang, obj.nama_barang = kode, nama
        obj.kategori_id = int(request.form["kategori_id"])
        obj.satuan_id = int(request.form["satuan_id"])
        obj.supplier_id = request.form.get("supplier_id", type=int)
        obj.harga_beli, obj.harga_jual = _int("harga_beli"), _int("harga_jual")
        obj.stok_minimum = _int("stok_minimum")
        if not rid:
            obj.stok = _int("stok")  # stok awal; selanjutnya hanya berubah lewat transaksi
        db.session.add(obj)
        db.session.flush()
        if not rid and obj.stok > 0:  # stok awal dicatat di kartu stok
            db.session.add(MutasiStok(barang_id=obj.id, tanggal=datetime.now(), jenis="masuk", jumlah=obj.stok,
                                      saldo=obj.stok, referensi="STOK-AWAL", keterangan="Stok awal",
                                      user_id=current_user.id))
        db.session.commit()
        flash("Data barang berhasil disimpan.", "success")
    except ValueError as e:
        db.session.rollback()
        flash(str(e), "danger")
    return redirect(url_for("master.barang"))


@bp.post("/barang/<int:rid>/hapus")
@role_required("Admin")
def barang_delete(rid):
    obj = db.get_or_404(Barang, rid)
    used = (DetailPenjualan.query.filter_by(barang_id=rid).count()
            + DetailBarangMasuk.query.filter_by(barang_id=rid).count())
    if used:
        flash("Barang sudah punya riwayat transaksi, tidak dapat dihapus.", "danger")
    else:
        MutasiStok.query.filter_by(barang_id=rid).delete()
        db.session.delete(obj)
        db.session.commit()
        flash("Barang berhasil dihapus.", "success")
    return redirect(url_for("master.barang"))


# ------------------------------------------------------------------ Profil toko
@bp.route("/profil", methods=["GET", "POST"])
@role_required("Admin")
def profil():
    p = get_profil()
    if request.method == "POST":
        nama = request.form.get("nama_toko", "").strip()
        if not nama:
            flash("Nama toko wajib diisi.", "danger")
        else:
            p.nama_toko = nama
            p.alamat = request.form.get("alamat", "").strip() or None
            p.telepon = request.form.get("telepon", "").strip() or None
            p.pesan_struk = request.form.get("pesan_struk", "").strip() or None
            db.session.commit()
            flash("Profil toko berhasil disimpan.", "success")
            return redirect(url_for("master.profil"))
    return render_template("profil.html", p=p)


# ------------------------------------------------------------------ Manajemen user
@bp.route("/users")
@role_required("Admin")
def users():
    return render_template("users.html", users=User.query.order_by(User.username).all(),
                           roles=Role.query.order_by(Role.id).all())


@bp.post("/users/simpan")
@role_required("Admin")
def user_save():
    from flask_login import current_user
    uid = request.form.get("id", type=int)
    nama = request.form.get("nama", "").strip()
    username = request.form.get("username", "").strip()
    role_id = request.form.get("role_id", type=int)
    password = request.form.get("password", "")
    aktif = request.form.get("aktif") == "on"
    if not nama or not username or not role_id:
        flash("Nama, username, dan role wajib diisi.", "danger")
        return redirect(url_for("master.users"))
    if not uid and len(password) < 6:
        flash("Password user baru minimal 6 karakter.", "danger")
        return redirect(url_for("master.users"))
    dup = User.query.filter(func.lower(User.username) == username.lower())
    if uid:
        dup = dup.filter(User.id != uid)
    if dup.first():
        flash("Username sudah dipakai.", "danger")
        return redirect(url_for("master.users"))
    user = db.get_or_404(User, uid) if uid else User()
    if uid and user.id == current_user.id and not aktif:
        flash("Anda tidak dapat menonaktifkan akun sendiri.", "danger")
        return redirect(url_for("master.users"))
    user.nama, user.username, user.role_id, user.aktif = nama, username, role_id, aktif
    if not uid:
        user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash("Data user berhasil disimpan.", "success")
    return redirect(url_for("master.users"))


@bp.post("/users/<int:uid>/reset")
@role_required("Admin")
def user_reset(uid):
    """Reset password oleh Admin (alur alternatif 3b pada SRS)."""
    user = db.get_or_404(User, uid)
    password = request.form.get("password", "")
    if len(password) < 6:
        flash("Password baru minimal 6 karakter.", "danger")
    else:
        user.set_password(password)
        db.session.commit()
        flash(f"Password {user.username} berhasil direset.", "success")
    return redirect(url_for("master.users"))

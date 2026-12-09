from datetime import date, datetime, time, timedelta

from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func

from extensions import db
from models import Barang, Kategori, MutasiStok, f_aman, f_krisis, f_menipis, stok_summary
from utils import parse_date

bp = Blueprint("stok", __name__, url_prefix="/stok")


@bp.route("/")
@login_required
def index():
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
    p = query.order_by(Barang.kode_barang).paginate(page=page, per_page=20, error_out=False)
    return render_template("stok.html", p=p, s=stok_summary(), q=q, kat=kat, status=status,
                           now=datetime.now().strftime("%H:%M:%S"),
                           kategori=Kategori.query.order_by(Kategori.nama_kategori).all())


@bp.route("/minimum")
@login_required
def minimum():
    items = (Barang.query.filter(Barang.stok <= Barang.stok_minimum)
             .order_by(Barang.stok - Barang.stok_minimum).all())
    return render_template("minimum.html", items=items, s=stok_summary())


@bp.route("/kartu")
@login_required
def kartu():
    """Kartu stok / riwayat mutasi per barang."""
    daftar = Barang.query.order_by(Barang.nama_barang).all()
    bid = request.args.get("barang", type=int)
    barang = db.session.get(Barang, bid) if bid else (daftar[0] if daftar else None)
    today = date.today()
    dari = parse_date(request.args.get("dari"), today - timedelta(days=29))
    sampai = parse_date(request.args.get("sampai"), today)
    rows, masuk, keluar = [], 0, 0
    if barang:
        q = MutasiStok.query.filter(MutasiStok.barang_id == barang.id,
                                    MutasiStok.tanggal.between(datetime.combine(dari, time.min),
                                                               datetime.combine(sampai, time.max)))
        rows = q.order_by(MutasiStok.tanggal.desc(), MutasiStok.id.desc()).limit(500).all()
        masuk = sum(r.jumlah for r in q.all() if r.jenis == "masuk")
        keluar = sum(r.jumlah for r in q.all() if r.jenis == "keluar")
    return render_template("kartu.html", daftar=daftar, barang=barang, rows=rows, masuk=masuk, keluar=keluar,
                           dari=dari, sampai=sampai)

from datetime import date, datetime, time, timedelta

from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from extensions import db
from models import Barang, DetailPenjualan, Penjualan, stok_summary

bp = Blueprint("main", __name__)


@bp.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    start_today = datetime.combine(today, time.min)
    start_month = datetime.combine(today.replace(day=1), time.min)
    start_30 = datetime.combine(today - timedelta(days=29), time.min)

    def sum_total(since):
        return db.session.query(func.coalesce(func.sum(Penjualan.total), 0)).filter(Penjualan.tanggal >= since).scalar()

    jual_hari = Penjualan.query.filter(Penjualan.tanggal >= start_today).count()
    omzet_hari = sum_total(start_today)
    omzet_bulan = sum_total(start_month)

    # tren 30 hari terakhir
    rows = (db.session.query(func.date(Penjualan.tanggal), func.sum(Penjualan.total))
            .filter(Penjualan.tanggal >= start_30).group_by(func.date(Penjualan.tanggal)).all())
    by_day = {str(r[0]): int(r[1]) for r in rows}
    labels, values = [], []
    for i in range(30):
        d = today - timedelta(days=29 - i)
        labels.append(d.strftime("%d/%m"))
        values.append(by_day.get(d.isoformat(), 0))

    top = (db.session.query(Barang.nama_barang, func.sum(DetailPenjualan.jumlah).label("qty"))
           .join(DetailPenjualan, DetailPenjualan.barang_id == Barang.id)
           .join(Penjualan, Penjualan.id == DetailPenjualan.penjualan_id)
           .filter(Penjualan.tanggal >= start_30)
           .group_by(Barang.id, Barang.nama_barang).order_by(func.sum(DetailPenjualan.jumlah).desc()).limit(5).all())

    kritis = (Barang.query.filter(Barang.stok <= Barang.stok_minimum)
              .order_by(Barang.stok - Barang.stok_minimum).limit(8).all())

    return render_template(
        "dashboard.html", s=stok_summary(), jual_hari=jual_hari, omzet_hari=omzet_hari,
        omzet_bulan=omzet_bulan, labels=labels, values=values, top=top, kritis=kritis,
    )

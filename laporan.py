from datetime import date, datetime, time, timedelta
from io import BytesIO

from flask import Blueprint, render_template, request, send_file
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from models import Barang, BarangMasuk, DetailBarangMasuk, DetailPenjualan, Penjualan
from utils import parse_date, role_required

bp = Blueprint("laporan", __name__, url_prefix="/laporan")


def _range():
    today = date.today()
    dari = parse_date(request.args.get("dari"), today - timedelta(days=29))
    sampai = parse_date(request.args.get("sampai"), today)
    return dari, sampai, datetime.combine(dari, time.min), datetime.combine(sampai, time.max)


def _xlsx(title, headers, rows, filename):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F2438")
    for r in rows:
        ws.append(list(r))
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col) + 3
        ws.column_dimensions[col[0].column_letter].width = min(width, 45)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=filename,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def _render(title, headers, rows, money_cols, num_cols, total_label, total_value, dari, sampai, dates=True):
    return render_template(
        "laporan.html", title=title, headers=headers, rows=rows, money_cols=money_cols, num_cols=num_cols,
        total_label=total_label, total_value=total_value, dari=dari, sampai=sampai, dates=dates,
        export_url=url_for_export(),
    )


def url_for_export():
    args = request.args.to_dict()
    args["export"] = "xlsx"
    from flask import url_for
    return url_for(request.endpoint, **args)


@bp.route("/penjualan")
@role_required("Admin", "Pemilik")
def penjualan():
    dari, sampai, d1, d2 = _range()
    q = (DetailPenjualan.query.join(Penjualan).filter(Penjualan.tanggal.between(d1, d2))
         .order_by(Penjualan.tanggal.desc()).all())
    headers = ["Tanggal", "No. Nota", "Kode", "Nama Barang", "Jumlah", "Harga Jual", "Subtotal"]
    rows = [[d.penjualan.tanggal.strftime("%Y-%m-%d %H:%M"), d.penjualan.no_nota, d.barang.kode_barang,
             d.barang.nama_barang, d.jumlah, d.harga_jual, d.subtotal] for d in q]
    if request.args.get("export") == "xlsx":
        return _xlsx("Laporan Penjualan", headers, rows, f"laporan_penjualan_{dari}_{sampai}.xlsx")
    return _render("Laporan Penjualan", headers, rows, {5, 6}, {4}, "Total penjualan",
                   sum(r[6] for r in rows), dari, sampai)


@bp.route("/masuk")
@role_required("Admin", "Pemilik")
def masuk():
    dari, sampai, d1, d2 = _range()
    q = (DetailBarangMasuk.query.join(BarangMasuk).filter(BarangMasuk.tanggal.between(d1, d2))
         .order_by(BarangMasuk.tanggal.desc()).all())
    headers = ["Tanggal", "No. Faktur", "Supplier", "Kode", "Nama Barang", "Jumlah", "Harga Beli", "Subtotal"]
    rows = [[d.barang_masuk.tanggal.strftime("%Y-%m-%d %H:%M"), d.barang_masuk.no_faktur,
             d.barang_masuk.supplier.nama_supplier, d.barang.kode_barang, d.barang.nama_barang,
             d.jumlah, d.harga_beli, d.subtotal] for d in q]
    if request.args.get("export") == "xlsx":
        return _xlsx("Laporan Barang Masuk", headers, rows, f"laporan_barang_masuk_{dari}_{sampai}.xlsx")
    return _render("Laporan Barang Masuk", headers, rows, {6, 7}, {5}, "Total pembelian",
                   sum(r[7] for r in rows), dari, sampai)


@bp.route("/persediaan")
@role_required("Admin", "Pemilik")
def persediaan():
    barang = Barang.query.order_by(Barang.kode_barang).all()
    headers = ["Kode", "Nama Barang", "Kategori", "Satuan", "Stok", "Stok Minimum", "Status", "Harga Beli",
               "Nilai Persediaan"]
    rows = [[b.kode_barang, b.nama_barang, b.kategori.nama_kategori, b.satuan.nama_satuan, b.stok,
             b.stok_minimum, b.status_stok, b.harga_beli, b.stok * b.harga_beli] for b in barang]
    if request.args.get("export") == "xlsx":
        return _xlsx("Laporan Persediaan", headers, rows, f"laporan_persediaan_{date.today()}.xlsx")
    return _render("Laporan Persediaan", headers, rows, {7, 8}, {4, 5}, "Total nilai persediaan",
                   sum(r[8] for r in rows), None, None, dates=False)

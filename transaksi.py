from datetime import date, datetime, time, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import (Barang, BarangMasuk, DetailBarangMasuk, DetailPenjualan, MutasiStok, Penjualan, Supplier,
                    get_profil)
from utils import parse_date, role_required, rupiah

bp = Blueprint("transaksi", __name__, url_prefix="/transaksi")


def _range():
    today = date.today()
    dari = parse_date(request.args.get("dari"), today - timedelta(days=29))
    sampai = parse_date(request.args.get("sampai"), today)
    return dari, sampai, datetime.combine(dari, time.min), datetime.combine(sampai, time.max)


def _nomor(col, prefix):
    base = f"{prefix}-{date.today():%Y%m%d}-"
    angka = [int(r[0].rsplit("-", 1)[1]) for r in db.session.query(col).filter(col.like(base + "%")).all()
             if r[0].rsplit("-", 1)[1].isdigit()]
    return f"{base}{(max(angka) if angka else 0) + 1:03d}"


def _parse_items(with_price=False):
    ids = request.form.getlist("barang_id")
    qty = request.form.getlist("jumlah")
    harga = request.form.getlist("harga")
    merged = {}
    for i, (b, q) in enumerate(zip(ids, qty)):
        if not b:
            continue
        try:
            b, q = int(b), int(q)
        except ValueError:
            raise ValueError("Data barang atau jumlah tidak valid.")
        if q <= 0:
            raise ValueError("Jumlah harus lebih dari 0.")
        h = 0
        if with_price:
            try:
                h = int(float(harga[i] or 0))
            except (ValueError, IndexError):
                raise ValueError("Harga tidak valid.")
            if h < 0:
                raise ValueError("Harga tidak boleh negatif.")
        if b in merged:
            merged[b]["jumlah"] += q
            merged[b]["harga"] = h or merged[b]["harga"]
        else:
            merged[b] = {"jumlah": q, "harga": h}
    if not merged:
        raise ValueError("Tambahkan minimal satu barang.")
    return merged


def _barang_json():
    return [dict(id=b.id, kode=b.kode_barang, nama=b.nama_barang, stok=b.stok, satuan=b.satuan.nama_satuan,
                 harga_jual=b.harga_jual, harga_beli=b.harga_beli)
            for b in Barang.query.order_by(Barang.nama_barang).all()]


# ------------------------------------------------------------------ Penjualan
@bp.route("/penjualan")
@role_required("Admin", "Kasir")
def penjualan_list():
    dari, sampai, d1, d2 = _range()
    page = request.args.get("page", 1, type=int)
    p = (Penjualan.query.filter(Penjualan.tanggal.between(d1, d2))
         .order_by(Penjualan.tanggal.desc()).paginate(page=page, per_page=15, error_out=False))
    return render_template("penjualan_list.html", p=p, dari=dari, sampai=sampai)


def _parse_bayar():
    try:
        return int(float(request.form.get("bayar", "0") or 0))
    except ValueError:
        raise ValueError("Uang bayar tidak valid.")


@bp.route("/penjualan/baru", methods=["GET", "POST"])
@role_required("Admin", "Kasir")
def penjualan_baru():
    if request.method == "POST":
        try:
            items = _parse_items()
            bayar = _parse_bayar()
            barang_map = {b.id: b for b in
                          Barang.query.filter(Barang.id.in_(list(items))).with_for_update().all()}
            if len(barang_map) != len(items):
                raise ValueError("Ada barang yang tidak ditemukan.")
            nota = Penjualan(no_nota=_nomor(Penjualan.no_nota, "NJ"), tanggal=datetime.now(),
                             user_id=current_user.id, total=0)
            total = 0
            for bid, it in items.items():
                b = barang_map[bid]
                if b.stok < it["jumlah"]:
                    raise ValueError(f"Stok {b.nama_barang} tidak cukup (tersisa {b.stok} {b.satuan.nama_satuan}).")
                b.stok -= it["jumlah"]  # penjualan mengurangi stok
                nota.detail.append(DetailPenjualan(barang_id=bid, jumlah=it["jumlah"], harga_jual=b.harga_jual))
                db.session.add(MutasiStok(barang_id=bid, tanggal=nota.tanggal, jenis="keluar", jumlah=it["jumlah"],
                                          saldo=b.stok, referensi=nota.no_nota, keterangan="Penjualan",
                                          user_id=current_user.id))
                total += it["jumlah"] * b.harga_jual
            if bayar < total:
                raise ValueError(f"Uang bayar kurang {rupiah(total - bayar)}.")
            nota.total, nota.bayar, nota.kembalian = total, bayar, bayar - total
            db.session.add(nota)
            db.session.commit()  # semua berhasil -> commit; jika error -> rollback
            flash(f"Penjualan {nota.no_nota} berhasil disimpan.", "success")
            return redirect(url_for("transaksi.struk", rid=nota.id, cetak=1))
        except ValueError as e:
            db.session.rollback()
            flash(str(e), "danger")
        except Exception:
            db.session.rollback()
            flash("Terjadi kesalahan saat menyimpan transaksi. Silakan coba lagi.", "danger")
    return render_template("kasir.html", barang=_barang_json())


@bp.route("/struk/<int:rid>")
@role_required("Admin", "Kasir", "Pemilik")
def struk(rid):
    t = db.get_or_404(Penjualan, rid)
    return render_template("struk.html", t=t, toko=get_profil(), cetak=request.args.get("cetak"))


# ------------------------------------------------------------------ Barang masuk
@bp.route("/masuk")
@role_required("Admin")
def masuk_list():
    dari, sampai, d1, d2 = _range()
    page = request.args.get("page", 1, type=int)
    p = (BarangMasuk.query.filter(BarangMasuk.tanggal.between(d1, d2))
         .order_by(BarangMasuk.tanggal.desc()).paginate(page=page, per_page=15, error_out=False))
    return render_template("masuk_list.html", p=p, dari=dari, sampai=sampai)


@bp.route("/masuk/baru", methods=["GET", "POST"])
@role_required("Admin")
def masuk_baru():
    if request.method == "POST":
        try:
            supplier_id = request.form.get("supplier_id", type=int)
            masuk_sup = db.session.get(Supplier, supplier_id) if supplier_id else None
            if not masuk_sup:
                raise ValueError("Pilih supplier terlebih dahulu.")
            items = _parse_items(with_price=True)
            barang_map = {b.id: b for b in
                          Barang.query.filter(Barang.id.in_(list(items))).with_for_update().all()}
            if len(barang_map) != len(items):
                raise ValueError("Ada barang yang tidak ditemukan.")
            masuk = BarangMasuk(no_faktur=_nomor(BarangMasuk.no_faktur, "BM"), tanggal=datetime.now(),
                                supplier_id=supplier_id, user_id=current_user.id, total=0)
            total = 0
            for bid, it in items.items():
                b = barang_map[bid]
                harga = it["harga"] or b.harga_beli
                b.stok += it["jumlah"]  # barang masuk menambah stok
                b.harga_beli = harga
                masuk.detail.append(DetailBarangMasuk(barang_id=bid, jumlah=it["jumlah"], harga_beli=harga))
                db.session.add(MutasiStok(barang_id=bid, tanggal=masuk.tanggal, jenis="masuk", jumlah=it["jumlah"],
                                          saldo=b.stok, referensi=masuk.no_faktur,
                                          keterangan="Barang masuk dari " + masuk_sup.nama_supplier,
                                          user_id=current_user.id))
                total += it["jumlah"] * harga
            masuk.total = total
            db.session.add(masuk)
            db.session.commit()
            flash(f"Barang masuk {masuk.no_faktur} berhasil disimpan. Stok sudah bertambah.", "success")
            return redirect(url_for("transaksi.detail", jenis="masuk", rid=masuk.id))
        except ValueError as e:
            db.session.rollback()
            flash(str(e), "danger")
        except Exception:
            db.session.rollback()
            flash("Terjadi kesalahan saat menyimpan transaksi. Silakan coba lagi.", "danger")
    return render_template("transaksi_form.html", mode="masuk", barang=_barang_json(),
                           suppliers=Supplier.query.order_by(Supplier.nama_supplier).all())


# ------------------------------------------------------------------ Detail & riwayat
@bp.route("/detail/<jenis>/<int:rid>")
@role_required("Admin", "Kasir", "Pemilik")
def detail(jenis, rid):
    if jenis == "penjualan":
        trx = db.get_or_404(Penjualan, rid)
        nomor, pihak = trx.no_nota, "Kasir: " + trx.user.nama
    elif jenis == "masuk":
        trx = db.get_or_404(BarangMasuk, rid)
        nomor, pihak = trx.no_faktur, "Supplier: " + trx.supplier.nama_supplier
    else:
        abort(404)
    return render_template("detail.html", jenis=jenis, trx=trx, nomor=nomor, pihak=pihak)


def _hitung_ulang_saldo(barang_id, nama):
    """Hitung ulang saldo kartu stok satu barang secara berurutan waktu."""
    saldo = 0
    for m in (MutasiStok.query.filter_by(barang_id=barang_id)
              .order_by(MutasiStok.tanggal, MutasiStok.id).all()):
        saldo += m.jumlah if m.jenis == "masuk" else -m.jumlah
        m.saldo = saldo
        if saldo < 0:
            raise ValueError(f"Transaksi tidak dapat dihapus: stok {nama} akan menjadi negatif "
                             f"karena barang dari transaksi ini sudah terjual.")


@bp.post("/hapus/<jenis>/<int:rid>")
@role_required("Admin")
def hapus(jenis, rid):
    """Hapus transaksi: stok dikembalikan, mutasi dihapus, saldo kartu stok dihitung ulang."""
    if jenis == "penjualan":
        trx, nomor, arah = db.get_or_404(Penjualan, rid), None, +1   # penjualan dihapus -> stok bertambah
    elif jenis == "masuk":
        trx, nomor, arah = db.get_or_404(BarangMasuk, rid), None, -1  # barang masuk dihapus -> stok berkurang
    else:
        abort(404)
    nomor = trx.no_nota if jenis == "penjualan" else trx.no_faktur
    try:
        terdampak = {}
        for d in trx.detail:
            b = db.session.get(Barang, d.barang_id, with_for_update=True)
            b.stok += arah * d.jumlah
            if b.stok < 0:
                raise ValueError(f"Transaksi tidak dapat dihapus: stok {b.nama_barang} akan menjadi negatif "
                                 f"karena barang dari transaksi ini sudah terjual.")
            terdampak[b.id] = b.nama_barang
        MutasiStok.query.filter(MutasiStok.referensi == nomor).delete()
        db.session.delete(trx)
        db.session.flush()
        for bid, nama in terdampak.items():
            _hitung_ulang_saldo(bid, nama)
        db.session.commit()
        flash(f"Transaksi {nomor} berhasil dihapus dan stok sudah disesuaikan.", "success")
        return redirect(url_for("transaksi.riwayat"))
    except ValueError as e:
        db.session.rollback()
        flash(str(e), "danger")
    except Exception:
        db.session.rollback()
        flash("Terjadi kesalahan saat menghapus transaksi.", "danger")
    return redirect(url_for("transaksi.detail", jenis=jenis, rid=rid))


@bp.route("/riwayat")
@role_required("Admin", "Kasir", "Pemilik")
def riwayat():
    dari, sampai, d1, d2 = _range()
    jenis = request.args.get("jenis", "semua")
    rows = []
    if jenis in ("semua", "penjualan"):
        for t in Penjualan.query.filter(Penjualan.tanggal.between(d1, d2)).all():
            rows.append(dict(tanggal=t.tanggal, jenis="penjualan", no=t.no_nota, id=t.id,
                             oleh=t.user.nama, total=t.total, items=len(t.detail)))
    if jenis in ("semua", "masuk"):
        for t in BarangMasuk.query.filter(BarangMasuk.tanggal.between(d1, d2)).all():
            rows.append(dict(tanggal=t.tanggal, jenis="masuk", no=t.no_faktur, id=t.id,
                             oleh=t.user.nama, total=t.total, items=len(t.detail)))
    rows.sort(key=lambda r: r["tanggal"], reverse=True)
    return render_template("riwayat.html", rows=rows[:300], total_rows=len(rows),
                           dari=dari, sampai=sampai, jenis=jenis)

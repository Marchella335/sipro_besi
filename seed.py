"""Inisialisasi database SIPRO-BESI.

  python seed.py                 -> buat tabel + 3 role + 3 akun awal
  python seed.py --demo          -> + data master, 52 minggu penjualan dummy, lalu latih model prediksi
  python seed.py --mini          -> + hanya 5 barang dengan sedikit transaksi (cukup untuk uji Sprint 1-2)
  python seed.py --bersihkan     -> hapus SEMUA data master & transaksi (user/role dipertahankan),
                                    dipakai saat data asli toko mulai dimasukkan
  python seed.py --reset         -> hapus semua tabel lalu buat ulang (opsional dikombinasi --demo)
"""
import math
import random
import sys
from datetime import date, datetime, timedelta

import numpy as np

from app import app
from extensions import db
from models import (Barang, BarangMasuk, DetailBarangMasuk, DetailPenjualan, Kategori, MutasiStok, Penjualan,
                    Role, Satuan, Supplier, User, get_profil)

ROLES = ["Kasir", "Admin", "Pemilik"]
USERS = [
    ("Administrator", "admin", "admin123", "Admin"),
    ("Kasir Toko", "kasir", "kasir123", "Kasir"),
    ("Pemilik Toko", "pemilik", "pemilik123", "Pemilik"),
]

KATEGORI = ["Besi & Baja", "Semen & Perekat", "Paku & Baut", "Pipa & Fitting", "Atap & Seng",
            "Cat & Pelapis", "Perkakas", "Kawat & Jaring"]
SATUAN = ["batang", "sak", "kg", "dus", "kaleng", "lembar", "pcs", "roll", "buah"]
SUPPLIER = [
    ("CV Baja Mulia", "Jl. Magelang Km 8, Sleman", "0274-111222"),
    ("PT Semen Nusantara Distributor", "Jl. Godean Km 5, Sleman", "0274-333444"),
    ("UD Sumber Paku", "Jl. Wates Km 10, Kulon Progo", "0274-555666"),
    ("CV Pipa Jaya", "Jl. Kaliurang Km 6, Sleman", "0274-777888"),
    ("Toko Cat Warna Indah", "Jl. Kusumanegara, Yogyakarta", "0274-999000"),
]
# kode, nama, kategori, satuan, supplier(index), harga beli, harga jual, rata-rata terjual per minggu
BARANG = [
    ("BSI-001", "Besi Beton Polos 6 mm", 0, "batang", 0, 38000, 45000, 40),
    ("BSI-002", "Besi Beton Polos 8 mm", 0, "batang", 0, 58000, 68000, 55),
    ("BSI-003", "Besi Beton Ulir 10 mm", 0, "batang", 0, 88000, 100000, 70),
    ("BSI-004", "Besi Beton Ulir 12 mm", 0, "batang", 0, 125000, 142000, 45),
    ("BSI-005", "Besi Beton Ulir 16 mm", 0, "batang", 0, 220000, 245000, 15),
    ("BSI-006", "Besi Hollow 4x4 cm", 0, "batang", 0, 62000, 75000, 20),
    ("BSI-007", "Besi Siku 40x40", 0, "batang", 0, 135000, 155000, 10),
    ("BSI-008", "Baja Ringan C75", 0, "batang", 0, 78000, 92000, 30),
    ("SMN-001", "Semen Gresik 40 kg", 1, "sak", 1, 56000, 62000, 90),
    ("SMN-002", "Semen Tiga Roda 50 kg", 1, "sak", 1, 66000, 73000, 80),
    ("SMN-003", "Perekat Keramik 25 kg", 1, "sak", 1, 85000, 98000, 15),
    ("SMN-004", "Mortar Instan 40 kg", 1, "sak", 1, 52000, 60000, 18),
    ("PKU-001", "Paku Biasa 2 inch", 2, "kg", 2, 17000, 21000, 35),
    ("PKU-002", "Paku Biasa 3 inch", 2, "kg", 2, 17000, 21000, 30),
    ("PKU-003", "Baut Baja Ringan 10x16", 2, "dus", 2, 45000, 55000, 12),
    ("PKU-004", "Paku Seng", 2, "kg", 2, 22000, 27000, 14),
    ("PKU-005", "Sekrup Gypsum", 2, "dus", 2, 30000, 38000, 10),
    ("PIP-001", "Pipa PVC 3/4 inch AW", 3, "batang", 3, 18000, 24000, 25),
    ("PIP-002", "Pipa PVC 1 inch AW", 3, "batang", 3, 26000, 34000, 20),
    ("PIP-003", "Pipa PVC 3 inch AW", 3, "batang", 3, 65000, 80000, 14),
    ("PIP-004", "Pipa PVC 4 inch AW", 3, "batang", 3, 95000, 115000, 10),
    ("PIP-005", "Knee PVC 3/4 inch", 3, "pcs", 3, 2500, 4000, 40),
    ("PIP-006", "Kran Air 1/2 inch", 3, "buah", 3, 15000, 25000, 20),
    ("ATP-001", "Seng Gelombang BJLS 0.20", 4, "lembar", 0, 52000, 65000, 25),
    ("ATP-002", "Genteng Metal Pasir", 4, "lembar", 0, 38000, 48000, 22),
    ("ATP-003", "Talang Air PVC 3 m", 4, "batang", 3, 42000, 55000, 8),
    ("CAT-001", "Cat Tembok Interior 5 kg", 5, "kaleng", 4, 125000, 150000, 22),
    ("CAT-002", "Cat Kayu & Besi 1 kg", 5, "kaleng", 4, 48000, 60000, 25),
    ("CAT-003", "Thinner 1 liter", 5, "kaleng", 4, 18000, 25000, 28),
    ("CAT-004", "Dempul 1 kg", 5, "kaleng", 4, 20000, 28000, 16),
    ("PRK-001", "Palu Konde 1 kg", 6, "pcs", 2, 35000, 48000, 6),
    ("PRK-002", "Gergaji Besi", 6, "pcs", 2, 28000, 40000, 5),
    ("PRK-003", "Meteran 5 m", 6, "pcs", 2, 15000, 25000, 9),
    ("PRK-004", "Gembok 50 mm", 6, "pcs", 2, 22000, 35000, 8),
    ("KWT-001", "Kawat Bendrat", 7, "roll", 0, 280000, 320000, 6),
    ("KWT-002", "Wiremesh M6", 7, "lembar", 0, 185000, 215000, 7),
    ("KWT-003", "Kawat Duri", 7, "roll", 0, 150000, 180000, 4),
]


def seed_basic():
    for nama in ROLES:
        if not Role.query.filter_by(nama_role=nama).first():
            db.session.add(Role(nama_role=nama))
    db.session.commit()
    for nama, uname, pw, role in USERS:
        if not User.query.filter_by(username=uname).first():
            u = User(nama=nama, username=uname, aktif=True,
                     role_id=Role.query.filter_by(nama_role=role).first().id)
            u.set_password(pw)
            db.session.add(u)
    db.session.commit()
    get_profil()
    print("[ok] role, akun awal, dan profil toko siap")


def clear_data():
    for m in (MutasiStok, DetailPenjualan, Penjualan, DetailBarangMasuk, BarangMasuk, Barang, Kategori, Satuan, Supplier):
        db.session.query(m).delete()
    db.session.commit()
    print("[ok] data master & transaksi dihapus")


# kode, stok minimum, stok awal, penjualan [(hari lalu, jumlah), ...]
# hasil akhir: 3 barang Aman, 1 Menipis, 1 Krisis (untuk mencoba indikator stok)
MINI = [
    ("BSI-002", 40, 120, [(7, 15), (5, 20), (3, 12), (1, 18)]),   # sisa 55 -> Aman
    ("SMN-001", 60, 150, [(8, 30), (6, 25), (4, 20), (2, 15), (0, 10)]),  # sisa 50 -> Menipis
    ("PIP-001", 20, 60, [(8, 12), (5, 15), (3, 10), (1, 14)]),    # sisa 9  -> Krisis
    ("ATP-001", 18, 50, [(6, 5), (3, 8), (1, 6)]),                # sisa 31 -> Aman
    ("CAT-002", 18, 40, [(4, 6), (2, 5)]),                        # sisa 29 -> Aman
]


def seed_mini():
    if Barang.query.count():
        print("[!] Data barang sudah ada. Jalankan 'python seed.py --bersihkan --mini' untuk mengulang.")
        return
    master = {b[0]: b for b in BARANG}
    admin = User.query.filter_by(username="admin").first()
    kasir = User.query.filter_by(username="kasir").first()
    today = date.today()

    kat, sat, sup, barang = {}, {}, {}, {}
    for kode, minimum, awal, _ in MINI:
        _, nama, k, s, sp, hb, hj, _ = master[kode]
        if k not in kat:
            kat[k] = Kategori(nama_kategori=KATEGORI[k]); db.session.add(kat[k])
        if s not in sat:
            sat[s] = Satuan(nama_satuan=s); db.session.add(sat[s])
        if sp not in sup:
            n, a, t = SUPPLIER[sp]; sup[sp] = Supplier(nama_supplier=n, alamat=a, telepon=t); db.session.add(sup[sp])
    db.session.flush()
    for kode, minimum, awal, _ in MINI:
        _, nama, k, s, sp, hb, hj, _ = master[kode]
        barang[kode] = Barang(kode_barang=kode, nama_barang=nama, kategori_id=kat[k].id, satuan_id=sat[s].id,
                              supplier_id=sup[sp].id, harga_beli=hb, harga_jual=hj, stok=0, stok_minimum=minimum)
        db.session.add(barang[kode])
    db.session.flush()

    events = []  # (barang_id, tanggal, jenis, jumlah, ref, ket, user_id)
    # stok awal masuk lewat faktur barang masuk (per supplier), 9 hari lalu
    hari_awal = today - timedelta(days=9)
    per_sup = {}
    for kode, minimum, awal, _ in MINI:
        per_sup.setdefault(barang[kode].supplier_id, []).append((barang[kode], awal))
    for i, (sid, lines) in enumerate(per_sup.items(), 1):
        bm = BarangMasuk(no_faktur=f"BM-{hari_awal:%Y%m%d}-{i:02d}", supplier_id=sid, user_id=admin.id, total=0,
                         tanggal=datetime(hari_awal.year, hari_awal.month, hari_awal.day, 7, 30))
        for b, qty in lines:
            bm.detail.append(DetailBarangMasuk(barang_id=b.id, jumlah=qty, harga_beli=b.harga_beli))
            bm.total += qty * b.harga_beli
            b.stok += qty
            events.append((b.id, bm.tanggal, "masuk", qty, bm.no_faktur, "Barang masuk", admin.id))
        db.session.add(bm)

    # penjualan: dikelompokkan per hari, maksimal 2 barang per nota
    per_hari = {}
    for kode, _, _, jual in MINI:
        for hari_lalu, qty in jual:
            per_hari.setdefault(hari_lalu, []).append((barang[kode], qty))
    n = 0
    for hari_lalu in sorted(per_hari, reverse=True):
        d = today - timedelta(days=hari_lalu)
        lines = per_hari[hari_lalu]
        for j in range(0, len(lines), 2):
            n += 1
            pj = Penjualan(no_nota=f"NJ-{d:%Y%m%d}-{n:04d}", user_id=kasir.id, total=0,
                           tanggal=datetime(d.year, d.month, d.day, 9 + (j // 2), 15 + n))
            for b, qty in lines[j:j + 2]:
                pj.detail.append(DetailPenjualan(barang_id=b.id, jumlah=qty, harga_jual=b.harga_jual))
                pj.total += qty * b.harga_jual
                b.stok -= qty
                events.append((b.id, pj.tanggal, "keluar", qty, pj.no_nota, "Penjualan", kasir.id))
            pj.bayar = int(math.ceil(pj.total / 5000.0)) * 5000
            pj.kembalian = pj.bayar - pj.total
            db.session.add(pj)

    events.sort(key=lambda e: (e[0], e[1], 0 if e[2] == "masuk" else 1))
    saldo = {}
    for bid, tgl, jenis, qty, ref, ket, uid in events:
        saldo[bid] = saldo.get(bid, 0) + (qty if jenis == "masuk" else -qty)
        db.session.add(MutasiStok(barang_id=bid, tanggal=tgl, jenis=jenis, jumlah=qty, saldo=saldo[bid],
                                  referensi=ref, keterangan=ket, user_id=uid))
    assert all(saldo[b.id] == b.stok for b in barang.values()), "saldo kartu stok tidak cocok"
    db.session.commit()
    print(f"[ok] {len(barang)} barang, {Penjualan.query.count()} nota penjualan, "
          f"{BarangMasuk.query.count()} faktur barang masuk")
    for b in barang.values():
        print(f"     {b.kode_barang} {b.nama_barang:28s} stok {b.stok:4d} / min {b.stok_minimum:3d}  -> {b.status_stok}")
    print("[i] Prediksi belum aktif (butuh riwayat penjualan minimal 12 minggu).")


def seed_demo():
    if Barang.query.count():
        print("[!] Data barang sudah ada. Jalankan 'python seed.py --bersihkan' dulu bila ingin mengulang.")
        return
    rng = np.random.default_rng(42)
    random.seed(42)

    kat = {i: Kategori(nama_kategori=n) for i, n in enumerate(KATEGORI)}
    sat = {n: Satuan(nama_satuan=n) for n in SATUAN}
    sup = {i: Supplier(nama_supplier=n, alamat=a, telepon=t) for i, (n, a, t) in enumerate(SUPPLIER)}
    db.session.add_all(list(kat.values()) + list(sat.values()) + list(sup.values()))
    db.session.flush()

    items = []
    for kode, nama, k, s, sp, hb, hj, base in BARANG:
        b = Barang(kode_barang=kode, nama_barang=nama, kategori_id=kat[k].id, satuan_id=sat[s].id,
                   supplier_id=sup[sp].id, harga_beli=hb, harga_jual=hj, stok=0,
                   stok_minimum=max(5, round(base * 0.7)))
        items.append((b, base))
    db.session.add_all([b for b, _ in items])
    db.session.flush()

    admin = User.query.filter_by(username="admin").first()
    kasir = User.query.filter_by(username="kasir").first()
    end = date.today()
    start = end - timedelta(days=363)  # 52 minggu
    stok = {b.id: 0 for b, _ in items}
    pending = {start: {b.id: int(base * 5) for b, base in items}}  # stok awal dianggap barang masuk hari pertama
    frozen = set(random.sample([b.id for b, _ in items], 6))       # tidak direstock 12 hari terakhir
    nota_n = 0
    events = []  # untuk kartu stok

    def catat_masuk(d, order):
        by_sup = {}
        for bid, qty in order.items():
            by_sup.setdefault(b_by_id[bid].supplier_id, []).append((bid, qty))
        for i, (sid, lines) in enumerate(by_sup.items(), 1):
            bm = BarangMasuk(no_faktur=f"BM-{d:%Y%m%d}-{i:02d}", supplier_id=sid, user_id=admin.id,
                             tanggal=datetime(d.year, d.month, d.day, 7, 30), total=0)
            for bid, qty in lines:
                bm.detail.append(DetailBarangMasuk(barang_id=bid, jumlah=qty, harga_beli=b_by_id[bid].harga_beli))
                bm.total += qty * b_by_id[bid].harga_beli
                stok[bid] += qty
                events.append((bid, bm.tanggal, "masuk", qty, bm.no_faktur, "Barang masuk", admin.id))
            db.session.add(bm)

    b_by_id = {b.id: b for b, _ in items}
    wd_w = [1.1, 1.0, 1.0, 1.0, 1.1, 1.5, 0.4]   # Sen..Min (Sabtu ramai, Minggu sepi)
    n_days = (end - start).days + 1
    for i in range(n_days):
        d = start + timedelta(days=i)
        if d in pending:
            catat_masuk(d, pending.pop(d))
        season = 1 + 0.18 * math.sin(2 * math.pi * (d.timetuple().tm_yday - 60) / 365) + 0.15 * (i / n_days)
        today_lines = []
        for b, base in items:
            lam = base / 7 * season * wd_w[d.weekday()] / 1.0143
            qty = int(rng.poisson(lam))
            if rng.random() < 0.03:
                qty *= int(rng.integers(3, 6))      # pembelian partai besar sesekali
            qty = min(qty, stok[b.id])
            if qty > 0:
                today_lines.append((b, qty))
                stok[b.id] -= qty
        random.shuffle(today_lines)
        while today_lines:
            k = random.randint(1, 4)
            chunk, today_lines = today_lines[:k], today_lines[k:]
            nota_n += 1
            pj = Penjualan(no_nota=f"NJ-{d:%Y%m%d}-{nota_n:04d}", user_id=kasir.id, total=0,
                           tanggal=datetime(d.year, d.month, d.day, random.randint(8, 16), random.randint(0, 59)))
            for b, qty in chunk:
                pj.detail.append(DetailPenjualan(barang_id=b.id, jumlah=qty, harga_jual=b.harga_jual))
                pj.total += qty * b.harga_jual
                events.append((b.id, pj.tanggal, "keluar", qty, pj.no_nota, "Penjualan", kasir.id))
            pj.bayar = int(math.ceil(pj.total / 5000.0)) * 5000
            pj.kembalian = pj.bayar - pj.total
            db.session.add(pj)
        # kebijakan restock: pesan 4 minggu stok saat stok <= titik pesan ulang (1,2 minggu penjualan), tiba esok hari
        if d < end and not (d >= end - timedelta(days=12)):
            order = {b.id: int(math.ceil(base * 4)) for b, base in items if stok[b.id] <= max(b.stok_minimum, base * 1.2)}
        elif d < end:
            order = {b.id: int(math.ceil(base * 4)) for b, base in items
                     if stok[b.id] <= max(b.stok_minimum, base * 1.2) and b.id not in frozen}
        else:
            order = {}
        if order:
            pending.setdefault(d + timedelta(days=1), {}).update(order)
        if i % 30 == 0:
            db.session.flush()

    for b, _ in items:
        b.stok = stok[b.id]
    # kartu stok: saldo dihitung berurutan waktu per barang
    events.sort(key=lambda e: (e[0], e[1], 0 if e[2] == "masuk" else 1))
    saldo = {}
    for bid, tgl, jenis, qty, ref, ket, uid in events:
        saldo[bid] = saldo.get(bid, 0) + (qty if jenis == "masuk" else -qty)
        db.session.add(MutasiStok(barang_id=bid, tanggal=tgl, jenis=jenis, jumlah=qty, saldo=saldo[bid],
                                  referensi=ref, keterangan=ket, user_id=uid))
    assert all(saldo.get(b.id, 0) == stok[b.id] for b, _ in items), "saldo kartu stok tidak cocok"
    db.session.commit()
    print(f"[ok] {len(items)} barang, {Penjualan.query.count()} nota penjualan, "
          f"{BarangMasuk.query.count()} faktur barang masuk")

    from prediksi import engine
    art = engine.train()
    print("[ok] model prediksi dilatih. Terbaik:", art["best"])
    for k, v in art["metrics"].items():
        print(f"     {k:28s} MAE={v['mae']:.2f}  RMSE={v['rmse']:.2f}  MAPE={v['mape']:.1f}%")


if __name__ == "__main__":
    args = set(sys.argv[1:])
    with app.app_context():
        if "--reset" in args:
            db.drop_all()
            print("[ok] semua tabel dihapus")
        db.create_all()
        seed_basic()
        if "--bersihkan" in args:
            clear_data()
        if "--demo" in args:
            seed_demo()
        if "--mini" in args:
            seed_mini()
    print("Selesai. Jalankan aplikasi dengan: flask run")

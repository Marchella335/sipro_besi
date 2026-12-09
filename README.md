# SIPRO-BESI Fajar Baru

Sistem Informasi Manajemen Persediaan dan Penjualan Berbasis AI untuk Prediksi Kebutuhan Stok
Toko Besi Fajar Baru Godean. Teknologi: Python, Flask, MariaDB (XAMPP), Bootstrap, scikit-learn.

## 1. Persiapan (sekali saja)

1. Install **Python 3.10+** (centang *Add Python to PATH* saat install).
2. Jalankan **XAMPP**, start **Apache** dan **MySQL**.
3. Buka `http://localhost/phpmyadmin`, pastikan database **siprobesi_fajarbaru** sudah ada
   (collation `utf8mb4_unicode_ci`). Tabel tidak perlu dibuat manual.

## 2. Instalasi

Buka terminal di folder proyek ini (di VS Code: Terminal > New Terminal):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Jika XAMPP kamu memakai password untuk user root, ubah `DATABASE_URL` di file `.env`
(`mysql+pymysql://root:PASSWORD@localhost/siprobesi_fajarbaru?charset=utf8mb4`).

## 3. Buat tabel dan isi data awal

Jika sebelumnya sudah menjalankan versi lama (tanpa kasir/struk), pilih salah satu:
`python seed.py --reset --demo` (menghapus semua tabel lalu membuat ulang, cocok bila isinya hanya data dummy),
atau jalankan di phpMyAdmin: `ALTER TABLE penjualan ADD bayar INT NOT NULL DEFAULT 0, ADD kembalian INT NOT NULL DEFAULT 0;`
lalu `python seed.py` untuk membuat tabel baru (profil_toko, mutasi_stok).


Pilih salah satu:

```
python seed.py --demo       # tabel + akun + DATA DUMMY (37 barang, 52 minggu penjualan) + latih model
python seed.py --mini       # tabel + akun + 5 barang dengan sedikit transaksi (cukup untuk uji Sprint 1-2)
python seed.py              # hanya tabel + role + akun (kosong, untuk data asli)
```

Karena data toko belum ada, mulai dengan `--demo` agar semua fitur (grafik, laporan, prediksi) bisa dicoba.

## 4. Jalankan aplikasi

```
flask run
```

Buka `http://127.0.0.1:5000`. Akun awal (**segera ganti passwordnya** lewat menu Manajemen User):

| Role | Username | Password |
|---|---|---|
| Admin | admin | admin123 |
| Kasir | kasir | kasir123 |
| Pemilik | pemilik | pemilik123 |

Opsional: letakkan foto gudang di `static/img/gudang.jpg` untuk latar halaman login (sesuai mockup F01).

## 5. Pemetaan Sprint Backlog

| Sprint | Tugas | Letak di aplikasi |
|---|---|---|
| 1.1 | UI Login & Validasi Form | `templates/login.html`, validasi di `auth.py` |
| 1.2 | DB User & Hak Akses | tabel `roles`, `users` di `models.py` |
| 1.3 | Logika Autentikasi & Sesi | `auth.py`, `utils.py` (`role_required`), sesi 30 menit di `config.py` |
| 1.4 | Frontend Login Bootstrap | `templates/login.html`, `static/css/style.css` |
| 1.5 | UI Data Master Toko | menu Profil Toko, Kategori, Satuan, Supplier, Data Barang (`master.py`) |
| 1.6 | DB Master Barang & Supplier | tabel `barang`, `kategori`, `satuan`, `supplier`, `profil_toko` |
| 1.7 | CRUD Data Master Barang | `master.py` (`barang_save`, `barang_delete`) |
| 1.8 | Frontend Form CRUD Master | modal tambah/ubah di `barang.html`, `simple.html` |
| 1.9 | Analisis Validasi & Kode Unik | kode barang unik, nama master unik, harga tidak negatif (`master.py`) |
| 1.10 | Ujicoba Sprint 1 & Evaluasi | `PENGUJIAN.md` |
| 2.1 | UI Kasir & Keranjang Belanja | `templates/kasir.html`, `static/js/kasir.js` |
| 2.2 | DB Penjualan & Riwayat Mutasi | tabel `penjualan`, `detail_penjualan`, `mutasi_stok`; menu Riwayat Transaksi dan Kartu Stok |
| 2.3 | Logika Pengecekan & Potong Stok | `transaksi.py` (`penjualan_baru`): cek stok, potong stok, catat mutasi, rollback bila gagal |
| 2.4 | Frontend Kasir & Total Belanja | total otomatis, uang bayar, kembalian di `kasir.html` |
| 2.5 | Integrasi Cetak Struk Belanja | `templates/struk.html` (80 mm, kop dari Profil Toko) |

| Backlog | Cakupan |
|---|---|
| PB-01 Autentikasi & Hak Akses | Sprint 1.1 - 1.3 |
| PB-02 Data Master Toko Material | Sprint 1.5 - 1.9 |
| PB-03 Transaksi Penjualan (POS) & Struk | Sprint 2.1 - 2.5 |
| PB-04 Pemantauan Stok & Safety Stock | menu Stok Barang (indikator batas minimum, auto-refresh 30 detik), Stok Minimum, notifikasi lonceng |

Fitur prediksi (ML) dan laporan sudah ada tetapi di luar sprint di atas.

## 6. Hak akses

| Menu | Admin | Pemilik | Kasir |
|---|:-:|:-:|:-:|
| Dashboard, Stok, Stok Minimum, Riwayat | ya | ya | ya |
| Data Barang (lihat) | ya | ya | - |
| Tambah/ubah/hapus Barang, Kategori, Satuan, Supplier | ya | - | - |
| Barang Masuk | ya | - | - |
| Penjualan | ya | - | ya |
| Prediksi Stok, Laporan | ya | ya | - |
| Manajemen User & reset password | ya | - | - |
| Hapus transaksi (dari halaman Detail) | ya | - | - |

## 7. Mengganti data dummy dengan data asli toko

1. `python seed.py --bersihkan` : menghapus semua barang dan transaksi dummy (akun tetap).
2. Login sebagai Admin lalu isi berurutan: **Kategori, Satuan, Supplier, Data Barang** (isi stok awal).
3. Mulai catat **Barang Masuk** dan **Penjualan** lewat aplikasi setiap hari.
4. Bila toko punya nota/buku penjualan lama, masukkan sebagai riwayat agar model punya data latih.
   Ideal 6-12 bulan; minimal 12 minggu. Kalau mau, minta dibuatkan skrip impor dari Excel/CSV.
5. Menu **Prediksi Stok > Latih ulang model** setiap data bertambah banyak (misalnya sebulan sekali).

## 8. Cara kerja prediksi

Penjualan diagregasi per barang per minggu. Fitur: penjualan 4 minggu terakhir, rata-rata bergerak
4 dan 8 minggu, serta posisi minggu dalam setahun. Tiga metode dibandingkan pada data uji
yang diambil dari minggu-minggu terakhir (bukan acak): Moving Average (pembanding),
Linear Regression, dan Random Forest. Model ML dengan MAE terkecil disimpan (`joblib`) dan dipakai
meramal 4 minggu ke depan. Saran beli = kebutuhan 4 minggu + stok minimum - stok saat ini.

Catatan: akurasi pada data dummy tidak mencerminkan kondisi toko karena data dummy dibuat acak.
Jangan memakai angka MAE data dummy sebagai hasil penelitian; ukur ulang dengan data asli.

## 9. Struktur proyek

```
app.py            pembuatan aplikasi Flask
config.py         konfigurasi (database, sesi 30 menit)
models.py         tabel database
auth.py           login, logout
utils.py          decorator role_required, daftar menu per role
main.py           dashboard
master.py         barang, kategori, satuan, supplier, user
transaksi.py      penjualan, barang masuk, riwayat
stok.py           stok dan stok minimum
laporan.py        laporan + ekspor Excel
prediksi/         engine.py (ML), routes.py
templates/ static/
seed.py           inisialisasi database & data dummy
schema.sql        skema SQL (opsional)
```

## 10. Deployment (opsional, Linux)

Gunicorn tidak berjalan di Windows, jadi untuk pengembangan cukup `flask run`. Untuk server Linux:
`gunicorn -w 3 -b 127.0.0.1:8000 app:app`, lalu Apache sebagai reverse proxy (`mod_proxy`),
isi `SECRET_KEY` yang kuat di `.env`, dan aktifkan HTTPS. Jangan jalankan `flask run` debug di server publik.

## 11. Masalah umum

- **Can't connect to MySQL / Access denied**: pastikan MySQL di XAMPP hijau dan `DATABASE_URL` benar.
- **Unknown database**: buat database `siprobesi_fajarbaru` dulu di phpMyAdmin.
- **Ikon/font tidak muncul**: Bootstrap, ikon, dan Chart.js dimuat dari CDN, jadi perlu internet.
- **Halaman prediksi kosong**: latih model dulu (butuh penjualan minimal 12 minggu).

# Daftar Pengujian Black-Box (isi kolom Hasil saat menguji manual)

| ID | Fitur | Skenario | Hasil yang diharapkan | Hasil |
|---|---|---|---|---|
| L-01 | Login | Username & password benar | Masuk ke dashboard sesuai role | |
| L-02 | Login | Password salah | Muncul "Username atau password salah" | |
| L-03 | Login | Field kosong | Muncul peringatan wajib diisi | |
| L-04 | Login | Akun nonaktif | Ditolak, muncul pesan akun nonaktif | |
| L-05 | Hak akses | Kasir membuka /master/users | Halaman 403 | |
| L-06 | Hak akses | Buka halaman tanpa login | Dialihkan ke login | |
| L-07 | Sesi | Diam 30 menit lalu klik menu | Diminta login ulang | |
| U-01 | User | Admin reset password user | User bisa login dengan password baru | |
| M-01 | Barang | Tambah barang valid | Tersimpan, muncul di tabel | |
| M-02 | Barang | Kode barang sudah ada | Ditolak dengan pesan | |
| M-03 | Barang | Harga negatif | Ditolak dengan pesan | |
| M-04 | Barang | Hapus barang yang sudah bertransaksi | Ditolak | |
| M-05 | Kategori/Satuan/Supplier | Tambah, ubah, hapus yang tidak dipakai | Berhasil | |
| M-06 | Kategori | Hapus kategori yang dipakai barang | Ditolak | |
| T-01 | Penjualan | Jual barang, jumlah <= stok | Nota tersimpan, stok berkurang | |
| T-02 | Penjualan | Jumlah melebihi stok | Ditolak, stok tidak berubah | |
| T-03 | Barang masuk | Catat barang masuk | Stok bertambah, harga beli diperbarui | |
| T-05 | Hapus transaksi | Admin hapus nota penjualan | Nota hilang, stok kembali, saldo kartu stok benar | |
| T-06 | Hapus transaksi | Admin hapus barang masuk yang barangnya sudah terjual | Ditolak dengan pesan stok negatif | |
| T-07 | Hapus transaksi | Kasir membuka alamat hapus | Halaman 403 | |
| T-04 | Riwayat | Filter tanggal dan jenis | Data sesuai filter | |
| S-01 | Stok | Stok <= minimum | Status Menipis/Krisis, muncul di lonceng | |
| K-01 | Kasir | Cari barang dengan nama/kode lalu Enter | Barang masuk keranjang | |
| K-02 | Kasir | Ubah jumlah (+, -, ketik) melebihi stok | Jumlah dibatasi stok, muncul pesan | |
| K-03 | Kasir | Uang bayar kurang dari total | Tombol simpan nonaktif; di server ditolak | |
| K-04 | Kasir | Bayar lebih dari total | Kembalian tampil dan tersimpan | |
| K-05 | Struk | Simpan transaksi | Struk 80 mm terbuka, kop sesuai Profil Toko, dialog cetak muncul | |
| K-06 | Kartu stok | Setelah penjualan/barang masuk | Mutasi tercatat, saldo sama dengan stok | |
| K-07 | Profil toko | Admin ubah nama/alamat | Kop struk ikut berubah | |
| S-02 | Stok | Buka halaman Stok Barang | Indikator batas minimum tampil, data menyegar 30 detik | |
| P-01 | Prediksi | Latih model dengan data >= 12 minggu | Metrik MAE/RMSE/MAPE tampil | |
| P-02 | Prediksi | Latih model dengan data kurang | Pesan data belum cukup | |
| P-03 | Prediksi | Buka tabel rekomendasi | Saran beli dan status tampil | |
| R-01 | Laporan | Ekspor Excel penjualan | File .xlsx terunduh dan isinya sesuai | |

Catatan: pengembang sudah menjalankan pengecekan otomatis (login, hak akses per role, transaksi,
validasi, CRUD, reset password, ekspor, dan latih model) pada data dummy. Pengujian manual tetap
perlu dilakukan di browser untuk laporan skripsi.

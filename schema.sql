-- Skema database SIPRO-BESI (MariaDB/MySQL)
-- Opsional: aplikasi sudah membuat tabel otomatis lewat 'python seed.py'.

CREATE DATABASE IF NOT EXISTS siprobesi_fajarbaru CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE siprobesi_fajarbaru;

CREATE TABLE kategori (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama_kategori VARCHAR(80) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nama_kategori)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE profil_toko (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama_toko VARCHAR(120) NOT NULL, 
	alamat VARCHAR(255), 
	telepon VARCHAR(30), 
	pesan_struk VARCHAR(255), 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE roles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama_role VARCHAR(30) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nama_role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE satuan (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama_satuan VARCHAR(30) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nama_satuan)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE supplier (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama_supplier VARCHAR(120) NOT NULL, 
	alamat VARCHAR(255), 
	telepon VARCHAR(30), 
	PRIMARY KEY (id), 
	UNIQUE (nama_supplier)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE barang (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	kode_barang VARCHAR(20) NOT NULL, 
	nama_barang VARCHAR(150) NOT NULL, 
	kategori_id INTEGER NOT NULL, 
	satuan_id INTEGER NOT NULL, 
	supplier_id INTEGER, 
	harga_beli INTEGER NOT NULL, 
	harga_jual INTEGER NOT NULL, 
	stok INTEGER NOT NULL, 
	stok_minimum INTEGER NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(kategori_id) REFERENCES kategori (id), 
	FOREIGN KEY(satuan_id) REFERENCES satuan (id), 
	FOREIGN KEY(supplier_id) REFERENCES supplier (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nama VARCHAR(100) NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role_id INTEGER NOT NULL, 
	aktif BOOL NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE barang_masuk (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	no_faktur VARCHAR(30) NOT NULL, 
	tanggal DATETIME NOT NULL, 
	supplier_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	total INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(supplier_id) REFERENCES supplier (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE mutasi_stok (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	barang_id INTEGER NOT NULL, 
	tanggal DATETIME NOT NULL, 
	jenis VARCHAR(10) NOT NULL, 
	jumlah INTEGER NOT NULL, 
	saldo INTEGER NOT NULL, 
	referensi VARCHAR(30), 
	keterangan VARCHAR(120), 
	user_id INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(barang_id) REFERENCES barang (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE penjualan (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	no_nota VARCHAR(30) NOT NULL, 
	tanggal DATETIME NOT NULL, 
	user_id INTEGER NOT NULL, 
	total INTEGER NOT NULL, 
	bayar INTEGER NOT NULL, 
	kembalian INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE detail_barang_masuk (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	barang_masuk_id INTEGER NOT NULL, 
	barang_id INTEGER NOT NULL, 
	jumlah INTEGER NOT NULL, 
	harga_beli INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(barang_masuk_id) REFERENCES barang_masuk (id), 
	FOREIGN KEY(barang_id) REFERENCES barang (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE detail_penjualan (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	penjualan_id INTEGER NOT NULL, 
	barang_id INTEGER NOT NULL, 
	jumlah INTEGER NOT NULL, 
	harga_jual INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(penjualan_id) REFERENCES penjualan (id), 
	FOREIGN KEY(barang_id) REFERENCES barang (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO roles (nama_role) VALUES ('Kasir'),('Admin'),('Pemilik');

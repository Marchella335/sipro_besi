from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import and_, or_
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager


# ---------------------------------------------------------------- Hak akses & user
class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    nama_role = db.Column(db.String(30), unique=True, nullable=False)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    aktif = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    role = db.relationship("Role")

    @property
    def is_active(self):  # dipakai Flask-Login
        return bool(self.aktif)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)


@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))
    return user if user and user.aktif else None


# ---------------------------------------------------------------- Master data
class Kategori(db.Model):
    __tablename__ = "kategori"
    id = db.Column(db.Integer, primary_key=True)
    nama_kategori = db.Column(db.String(80), unique=True, nullable=False)


class Satuan(db.Model):
    __tablename__ = "satuan"
    id = db.Column(db.Integer, primary_key=True)
    nama_satuan = db.Column(db.String(30), unique=True, nullable=False)


class Supplier(db.Model):
    __tablename__ = "supplier"
    id = db.Column(db.Integer, primary_key=True)
    nama_supplier = db.Column(db.String(120), unique=True, nullable=False)
    alamat = db.Column(db.String(255))
    telepon = db.Column(db.String(30))


class Barang(db.Model):
    __tablename__ = "barang"
    id = db.Column(db.Integer, primary_key=True)
    kode_barang = db.Column(db.String(20), unique=True, nullable=False, index=True)
    nama_barang = db.Column(db.String(150), nullable=False)
    kategori_id = db.Column(db.Integer, db.ForeignKey("kategori.id"), nullable=False)
    satuan_id = db.Column(db.Integer, db.ForeignKey("satuan.id"), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"))
    harga_beli = db.Column(db.Integer, nullable=False, default=0)
    harga_jual = db.Column(db.Integer, nullable=False, default=0)
    stok = db.Column(db.Integer, nullable=False, default=0)
    stok_minimum = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)

    kategori = db.relationship("Kategori")
    satuan = db.relationship("Satuan")
    supplier = db.relationship("Supplier")

    @property
    def status_stok(self):
        if self.stok <= 0 or self.stok <= self.stok_minimum * 0.5:
            return "Krisis"
        if self.stok <= self.stok_minimum:
            return "Menipis"
        return "Aman"


def f_krisis():
    return or_(Barang.stok <= 0, Barang.stok <= Barang.stok_minimum * 0.5)


def f_menipis():
    return and_(~f_krisis(), Barang.stok <= Barang.stok_minimum)


def f_aman():
    return Barang.stok > Barang.stok_minimum


def stok_summary():
    total = Barang.query.count()
    krisis = Barang.query.filter(f_krisis()).count()
    menipis = Barang.query.filter(f_menipis()).count()
    return dict(total=total, krisis=krisis, menipis=menipis, aman=total - krisis - menipis)


# ---------------------------------------------------------------- Transaksi
class ProfilToko(db.Model):
    """Identitas toko (satu baris) - dipakai pada kop struk."""
    __tablename__ = "profil_toko"
    id = db.Column(db.Integer, primary_key=True)
    nama_toko = db.Column(db.String(120), nullable=False)
    alamat = db.Column(db.String(255))
    telepon = db.Column(db.String(30))
    pesan_struk = db.Column(db.String(255))


def get_profil():
    p = ProfilToko.query.first()
    if not p:
        p = ProfilToko(nama_toko="Toko Besi Fajar Baru", alamat="Godean, Sleman, DI Yogyakarta",
                       telepon="", pesan_struk="Terima kasih atas kunjungan Anda")
        db.session.add(p)
        db.session.commit()
    return p


class MutasiStok(db.Model):
    """Kartu stok: setiap perubahan stok (masuk/keluar) dicatat beserta saldo setelahnya."""
    __tablename__ = "mutasi_stok"
    id = db.Column(db.Integer, primary_key=True)
    barang_id = db.Column(db.Integer, db.ForeignKey("barang.id"), nullable=False, index=True)
    tanggal = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    jenis = db.Column(db.String(10), nullable=False)  # 'masuk' | 'keluar'
    jumlah = db.Column(db.Integer, nullable=False)
    saldo = db.Column(db.Integer, nullable=False)
    referensi = db.Column(db.String(30))
    keterangan = db.Column(db.String(120))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    barang = db.relationship("Barang")
    user = db.relationship("User")


class Penjualan(db.Model):
    __tablename__ = "penjualan"
    id = db.Column(db.Integer, primary_key=True)
    no_nota = db.Column(db.String(30), unique=True, nullable=False, index=True)
    tanggal = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    total = db.Column(db.Integer, nullable=False, default=0)
    bayar = db.Column(db.Integer, nullable=False, default=0)
    kembalian = db.Column(db.Integer, nullable=False, default=0)
    user = db.relationship("User")
    detail = db.relationship("DetailPenjualan", backref="penjualan", cascade="all, delete-orphan")


class DetailPenjualan(db.Model):
    __tablename__ = "detail_penjualan"
    id = db.Column(db.Integer, primary_key=True)
    penjualan_id = db.Column(db.Integer, db.ForeignKey("penjualan.id"), nullable=False, index=True)
    barang_id = db.Column(db.Integer, db.ForeignKey("barang.id"), nullable=False, index=True)
    jumlah = db.Column(db.Integer, nullable=False)
    harga_jual = db.Column(db.Integer, nullable=False)
    barang = db.relationship("Barang")

    @property
    def subtotal(self):
        return self.jumlah * self.harga_jual


class BarangMasuk(db.Model):
    __tablename__ = "barang_masuk"
    id = db.Column(db.Integer, primary_key=True)
    no_faktur = db.Column(db.String(30), unique=True, nullable=False, index=True)
    tanggal = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    total = db.Column(db.Integer, nullable=False, default=0)
    supplier = db.relationship("Supplier")
    user = db.relationship("User")
    detail = db.relationship("DetailBarangMasuk", backref="barang_masuk", cascade="all, delete-orphan")


class DetailBarangMasuk(db.Model):
    __tablename__ = "detail_barang_masuk"
    id = db.Column(db.Integer, primary_key=True)
    barang_masuk_id = db.Column(db.Integer, db.ForeignKey("barang_masuk.id"), nullable=False, index=True)
    barang_id = db.Column(db.Integer, db.ForeignKey("barang.id"), nullable=False, index=True)
    jumlah = db.Column(db.Integer, nullable=False)
    harga_beli = db.Column(db.Integer, nullable=False)
    barang = db.relationship("Barang")

    @property
    def subtotal(self):
        return self.jumlah * self.harga_beli

from datetime import date, datetime
from functools import wraps

from flask import abort, request, url_for
from flask_login import current_user, login_required

ALL = ("Admin", "Pemilik", "Kasir")

# (label, ikon, endpoint, kwargs, role yang boleh melihat)
MENU = [
    ("Dashboard", "bi-speedometer2", "main.dashboard", {}, ALL),
    ("Data Barang", "bi-box-seam", "master.barang", {}, ("Admin", "Pemilik")),
    ("Kategori Barang", "bi-tags", "master.simple", {"entity": "kategori"}, ("Admin",)),
    ("Satuan", "bi-rulers", "master.simple", {"entity": "satuan"}, ("Admin",)),
    ("Supplier", "bi-truck", "master.simple", {"entity": "supplier"}, ("Admin",)),
    ("Profil Toko", "bi-shop", "master.profil", {}, ("Admin",)),
    ("Barang Masuk", "bi-box-arrow-in-down", "transaksi.masuk_list", {}, ("Admin",)),
    ("Penjualan", "bi-cart-check", "transaksi.penjualan_list", {}, ("Admin", "Kasir")),
    ("Riwayat Transaksi", "bi-clock-history", "transaksi.riwayat", {}, ALL),
    ("Stok Barang", "bi-boxes", "stok.index", {}, ALL),
    ("Kartu Stok", "bi-journal-text", "stok.kartu", {}, ALL),
    ("Stok Minimum", "bi-exclamation-triangle", "stok.minimum", {}, ALL),
    ("Prediksi Stok", "bi-graph-up-arrow", "prediksi.index", {}, ("Admin", "Pemilik")),
    ("Laporan Penjualan", "bi-receipt", "laporan.penjualan", {}, ("Admin", "Pemilik")),
    ("Laporan Persediaan", "bi-clipboard-data", "laporan.persediaan", {}, ("Admin", "Pemilik")),
    ("Laporan Barang Masuk", "bi-journal-arrow-down", "laporan.masuk", {}, ("Admin", "Pemilik")),
    ("Manajemen User", "bi-people", "master.users", {}, ("Admin",)),
]


def role_required(*roles):
    """Batasi akses halaman berdasarkan role. Contoh: @role_required('Admin')"""

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if current_user.role.nama_role not in roles:
                abort(403)
            return f(*args, **kwargs)

        return login_required(wrapped)

    return decorator


def parse_date(text, default):
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return default


def rupiah(v):
    return "Rp " + f"{int(v or 0):,}".replace(",", ".")


def angka(v):
    return f"{int(v or 0):,}".replace(",", ".")


def register_context(app):
    from models import Barang

    app.jinja_env.filters["rupiah"] = rupiah
    app.jinja_env.filters["angka"] = angka
    app.jinja_env.filters["tgl"] = lambda d: d.strftime("%d/%m/%Y") if d else "-"
    app.jinja_env.filters["tglwaktu"] = lambda d: d.strftime("%d/%m/%Y %H:%M") if d else "-"

    @app.context_processor
    def inject():
        if not current_user.is_authenticated:
            return {}
        role = current_user.role.nama_role
        menu = []
        for label, icon, ep, kw, roles in MENU:
            if role in roles:
                u = url_for(ep, **kw)
                menu.append(dict(label=label, icon=icon, url=u,
                                 active=request.path == u or request.path.startswith(u + "/")))
        low = Barang.query.filter(Barang.stok <= Barang.stok_minimum)
        return dict(
            menu=menu, role=role, is_admin=(role == "Admin"),
            notif_count=low.count(),
            notif_items=low.order_by((Barang.stok - Barang.stok_minimum)).limit(6).all(),
        )

import os

from flask import Flask, render_template

from config import Config
from extensions import csrf, db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Silakan login terlebih dahulu."
    login_manager.login_message_category = "warning"

    import models  # noqa: F401  (agar tabel terdaftar)
    from auth import bp as auth_bp
    from laporan import bp as laporan_bp
    from main import bp as main_bp
    from master import bp as master_bp
    from prediksi.routes import bp as prediksi_bp
    from stok import bp as stok_bp
    from transaksi import bp as transaksi_bp
    from utils import register_context

    for bp in (auth_bp, main_bp, master_bp, transaksi_bp, stok_bp, prediksi_bp, laporan_bp):
        app.register_blueprint(bp)
    register_context(app)

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, pesan="Anda tidak memiliki hak akses ke halaman ini."), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, pesan="Halaman tidak ditemukan."), 404

    os.makedirs(app.config["MODEL_DIR"], exist_ok=True)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

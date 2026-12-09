from flask import Blueprint, flash, redirect, render_template, request, url_for

from prediksi import engine
from utils import role_required

bp = Blueprint("prediksi", __name__, url_prefix="/prediksi")


@bp.route("/")
@role_required("Admin", "Pemilik")
def index():
    art = engine.load_artifact()
    hasil, detail = [], None
    if art:
        hasil = engine.predict_all(art)
        pilih = request.args.get("barang", type=int)
        detail = next((r for r in hasil if r["barang"].id == pilih), hasil[0] if hasil else None)
    return render_template("prediksi.html", art=art, hasil=hasil, detail=detail, baseline=engine.BASELINE,
                           horizon=engine.HORIZON, min_weeks=engine.MIN_WEEKS)


@bp.post("/latih")
@role_required("Admin", "Pemilik")
def latih():
    try:
        art = engine.train()
        flash(f"Model berhasil dilatih ulang. Metode terbaik: {art['best']} "
              f"(MAE {art['metrics'][art['best']]['mae']:.2f}).", "success")
    except ValueError as e:
        flash(str(e), "warning")
    return redirect(url_for("prediksi.index"))

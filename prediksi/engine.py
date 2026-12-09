"""Modul prediksi kebutuhan stok (Machine Learning).

Alur:
1. Data penjualan diagregasi per barang per minggu (pandas).
2. Fitur: penjualan 4 minggu sebelumnya (lag), rata-rata bergerak 4 & 8 minggu, dan musiman (minggu ke-n).
3. Tiga metode dibandingkan pada data uji berurutan waktu: Moving Average (baseline),
   Linear Regression, Random Forest. Model ML dengan MAE terkecil dipakai; baseline sebagai pembanding.
4. Model disimpan dengan joblib, lalu dipakai untuk meramal 4 minggu ke depan secara rekursif.
"""
import math
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from flask import current_app
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from extensions import db
from models import Barang, DetailPenjualan, Penjualan

HORIZON = 4          # minggu ke depan
MIN_WEEKS = 12       # minimal riwayat untuk melatih model
BASELINE = "Moving Average (4 minggu)"


def _path():
    return os.path.join(current_app.config["MODEL_DIR"], "model_prediksi.joblib")


def weekly_matrix():
    """Penjualan per minggu (baris) x barang (kolom). Minggu terakhir yang belum lengkap dibuang."""
    rows = (db.session.query(Penjualan.tanggal, DetailPenjualan.barang_id, DetailPenjualan.jumlah)
            .join(DetailPenjualan, DetailPenjualan.penjualan_id == Penjualan.id).all())
    if not rows:
        return None
    df = pd.DataFrame([tuple(r) for r in rows], columns=["tanggal", "barang_id", "jumlah"])
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    df["minggu"] = df["tanggal"].dt.to_period("W-SUN").dt.start_time  # awal minggu = Senin
    piv = df.pivot_table(index="minggu", columns="barang_id", values="jumlah", aggfunc="sum", fill_value=0)
    piv = piv.reindex(pd.date_range(piv.index.min(), piv.index.max(), freq="7D"), fill_value=0)
    if len(piv) > 1 and df["tanggal"].max().normalize() < piv.index[-1] + pd.Timedelta(days=6):
        piv = piv.iloc[:-1]
    return piv


def _features(hist, week_start):
    h = np.asarray(hist, dtype=float)
    last4 = h[-4:]
    ang = 2 * math.pi * week_start.isocalendar()[1] / 52.0
    return [last4[-1], last4[-2], last4[-3], last4[-4], last4.mean(), h[-8:].mean(), math.sin(ang), math.cos(ang)]


def _dataset(piv):
    X, y, t_idx = [], [], []
    weeks = piv.index
    for col in piv.columns:
        s = piv[col].values.astype(float)
        for t in range(4, len(s)):
            X.append(_features(s[:t], weeks[t]))
            y.append(s[t])
            t_idx.append(t)
    return np.array(X), np.array(y), np.array(t_idx)


def _metrics(y, p):
    err = y - p
    mask = y > 0
    mape = float(np.mean(np.abs(err[mask] / y[mask])) * 100) if mask.any() else float("nan")
    return {"mae": float(np.mean(np.abs(err))), "rmse": float(np.sqrt(np.mean(err ** 2))), "mape": mape}


def train():
    piv = weekly_matrix()
    if piv is None or len(piv) < MIN_WEEKS:
        raise ValueError(f"Data penjualan belum cukup. Dibutuhkan riwayat minimal {MIN_WEEKS} minggu.")
    X, y, t = _dataset(piv)
    n = len(piv)
    n_test = max(4, min(8, n // 6))
    tr = t < n - n_test      # pemisahan berdasarkan waktu (tidak diacak)
    te = ~tr

    results = {BASELINE: _metrics(y[te], X[te, 4])}
    lr = LinearRegression().fit(X[tr], y[tr])
    results["Linear Regression"] = _metrics(y[te], np.maximum(lr.predict(X[te]), 0))
    rf = RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42, n_jobs=1).fit(X[tr], y[tr])
    results["Random Forest"] = _metrics(y[te], np.maximum(rf.predict(X[te]), 0))
    # Model yang dipakai = model ML dengan MAE terkecil. Moving Average hanya pembanding (baseline).
    best = min(("Linear Regression", "Random Forest"), key=lambda k: results[k]["mae"])

    # latih ulang dengan seluruh data
    models = {
        "Linear Regression": LinearRegression().fit(X, y),
        "Random Forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42,
                                               n_jobs=1).fit(X, y),
    }
    artifact = dict(best=best, models=models, metrics=results, trained_at=datetime.now(),
                    n_weeks=n, n_items=int(piv.shape[1]), n_test_weeks=n_test)
    os.makedirs(os.path.dirname(_path()), exist_ok=True)
    joblib.dump(artifact, _path())
    return artifact


def load_artifact():
    return joblib.load(_path()) if os.path.exists(_path()) else None


def predict_all(art, hist_weeks=26):
    piv = weekly_matrix()
    if piv is None:
        return []
    last_week = piv.index[-1]
    hist = {int(c): list(piv[c].values.astype(float)) for c in piv.columns}
    original = {k: list(v) for k, v in hist.items()}
    preds = {k: [] for k in hist}
    ids = list(hist)
    for h in range(HORIZON):
        wk = last_week + pd.Timedelta(days=7 * (h + 1))
        X = np.array([_features(hist[i], wk) for i in ids])
        p = X[:, 4] if art["best"] == BASELINE else art["models"][art["best"]].predict(X)
        p = np.maximum(p, 0)
        for i, v in zip(ids, p):
            hist[i].append(float(v))
            preds[i].append(float(v))

    labels = [d.strftime("%d/%m") for d in piv.index[-hist_weeks:]]
    f_labels = [(last_week + pd.Timedelta(days=7 * (h + 1))).strftime("%d/%m") for h in range(HORIZON)]
    out = []
    for b in Barang.query.order_by(Barang.kode_barang).all():
        p = preds.get(b.id, [0.0] * HORIZON)
        total4 = int(math.ceil(sum(p) - 1e-9))
        avg_week = total4 / HORIZON
        restock = max(0, int(total4 + b.stok_minimum - b.stok))
        # Segera: stok tidak cukup untuk 2 minggu ke depan. Pantau: stok belum mencakup 4 minggu + minimum.
        if b.stok < sum(p[:2]):
            status = "Segera restock"
        elif restock > 0:
            status = "Pantau"
        else:
            status = "Cukup"
        out.append(dict(
            barang=b, prediksi=[round(v, 1) for v in p], total4=total4, avg_week=round(avg_week, 1),
            restock=restock, status=status,
            hari_habis=int(b.stok / (avg_week / 7)) if avg_week > 0 else None,
            hist=original.get(b.id, [])[-hist_weeks:], labels=labels, f_labels=f_labels,
        ))
    order = {"Segera restock": 0, "Pantau": 1, "Cukup": 2}
    out.sort(key=lambda r: (order[r["status"]], -r["restock"], r["barang"].kode_barang))
    return out

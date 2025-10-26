from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.sql import func, text
from sqlalchemy import Date
from app.db import models
import pytz
import numpy as np

def calculate_acwr(db: Session, user_id: int):
    """
    Menghitung ACWR + indikator tambahan:
    - ACWR = beban akut / beban kronis
    - Mean RPE = rata-rata intensitas subjektif (7 hari terakhir)
    - Var Load = variasi beban mingguan (std / mean)
    - Spike Freq = jumlah lonjakan >1.5x antar minggu
    """

    # --- Zona waktu Jakarta ---
    tz_jakarta = pytz.timezone("Asia/Jakarta")
    today_jakarta = datetime.now(tz_jakarta).date()
    start_date_jakarta = today_jakarta - timedelta(days=27)

    # Konversi tanggal di database ke zona waktu Jakarta
    jakarta_date = (
        models.Training.created_at.op("AT TIME ZONE")("Asia/Jakarta").cast(Date)
    )

    # --- Ambil data 28 hari terakhir ---
    daily_query = (
        db.query(
            jakarta_date.label("training_date"),
            func.sum(models.Training.duration * models.Training.intensity).label("daily_load"),
            func.avg(models.Training.intensity).label("daily_rpe"),
        )
        .filter(models.Training.user_id == user_id)
        .filter(jakarta_date >= start_date_jakarta)
        .filter(jakarta_date <= today_jakarta)
        .group_by(text("training_date"))
        .order_by(text("training_date ASC"))
        .all()
    )

    if not daily_query:
        return {"acwr": None, "zone": "Belum ada data latihan."}

    # --- Mapping hasil query ke dict ---
    daily_loads = {row.training_date: row.daily_load for row in daily_query}
    daily_rpe = {row.training_date: row.daily_rpe for row in daily_query}

    # --- Hitung beban mingguan (4 minggu ke belakang) ---
    weekly_loads = []
    for week_index in range(4):
        week_load = 0
        for day_index in range(7):
            current_day = today_jakarta - timedelta(days=(week_index * 7) + day_index)
            week_load += daily_loads.get(current_day, 0)
        weekly_loads.append(week_load)

    acute_load = weekly_loads[0]
    chronic_load = sum(weekly_loads) / 4 if any(weekly_loads) else 0

    # --- Tangani jika belum cukup data kronis ---
    if chronic_load == 0:
        return {
            "acwr": None,
            "acute_load": round(acute_load, 2),
            "chronic_load": 0,
            "zone": "Data kronis belum cukup (kurang dari 4 minggu).",
        }

    # --- Hitung ACWR ---
    acwr = round(acute_load / chronic_load, 2)

    # --- Tentukan zona risiko (tanpa kategori Undertraining) ---
    # Semua nilai ACWR sampai dan termasuk 1.3 dianggap Optimal
    if acwr <= 1.3:
        zone = "Optimal (Aman)"
    elif 1.3 < acwr <= 1.5:
        zone = "Elevated (Hati-hati)"
    else:
        zone = "Overtraining (Tinggi)"

    # --- Mean RPE 28 hari terakhir ---
    rpe_28_days = [daily_rpe.get(today_jakarta - timedelta(days=i), 0) for i in range(28)]
    mean_rpe = float(np.mean([r for r in rpe_28_days if r > 0])) if any(rpe_28_days) else 0


    # --- Var Load (berdasarkan variasi mingguan) ---
    valid_weeks = [w for w in weekly_loads if w > 0]
    if len(valid_weeks) >= 2:
        var_load = float(np.std(valid_weeks) / np.mean(valid_weeks))
    else:
        var_load = 0

    # --- Spike Frequency ---
    spike_freq = 0
    for i in range(1, len(weekly_loads)):
        if weekly_loads[i-1] > 0 and (weekly_loads[i] / weekly_loads[i-1]) > 1.5:
            spike_freq += 1
    spike_freq = spike_freq / (len(weekly_loads) - 1)

    # --- Hasil akhir ---
    result = {
        "acwr": acwr,
        "acute_load": round(acute_load, 2),
        "chronic_load": round(chronic_load, 2),
        "weeks": {
            "W-0": round(weekly_loads[0], 2),
            "W-1": round(weekly_loads[1], 2),
            "W-2": round(weekly_loads[2], 2),
            "W-3": round(weekly_loads[3], 2),
        },
        "mean_rpe": round(mean_rpe, 2),
        "var_load": round(var_load, 3),
        "spike_freq": round(spike_freq, 3),
        "zone": zone,
    }

    return result

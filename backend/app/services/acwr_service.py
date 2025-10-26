from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.sql import func, text
from sqlalchemy import Date
from app.db import models
import pytz 

def calculate_acwr(db: Session, user_id: int):
    """
    Menghitung ACWR (Acute:Chronic Workload Ratio) berbasis waktu berjalan:
    - Akut = total beban 7 hari terakhir (termasuk hari ini)
    - Kronis = rata-rata total beban per minggu selama 4 minggu terakhir (28 hari)
    """
    
    # --- 1. Tentukan Zona Waktu dan Tanggal dengan Benar ---
    # Ini adalah langkah paling penting
    tz_jakarta = pytz.timezone("Asia/Jakarta")
    today_jakarta = datetime.now(tz_jakarta).date()
    start_date_jakarta = today_jakarta - timedelta(days=27) 

    # --- 2. Definisikan Ekspresi SQL untuk Tanggal Jakarta ---
    # Kita beri tahu SQL untuk mengkonversi 'created_at' ke 'Asia/Jakarta' SEBELUM mengambil tanggalnya
    jakarta_date = (
        models.Training.created_at.op("AT TIME ZONE")("Asia/Jakarta").cast(Date)
    )

    # --- 3. Query Efisien: Biarkan DB yang Menghitung Total Harian ---
    # Query ini hanya akan mengembalikan maksimal 28 baris (satu per hari)
    daily_loads_query = (
        db.query(
            jakarta_date.label("training_date"),
            func.sum(models.Training.duration * models.Training.intensity).label(
                "daily_load"
            ),
        )
        .filter(models.Training.user_id == user_id)
        .filter(jakarta_date >= start_date_jakarta)
        .filter(jakarta_date <= today_jakarta) # Pastikan tidak ada data masa depan
        .group_by(text("training_date")) # Grup berdasarkan hasil konversi
        .order_by(text("training_date ASC"))
        .all()
    )

    if not daily_loads_query:
        return {"acwr": None, "zone": "Belum ada data latihan."}

    # --- 4. Ubah hasil query menjadi dictionary agar mudah diakses ---
    # Ini akan otomatis menangani hari-hari tanpa latihan
    daily_loads = {row.training_date: row.daily_load for row in daily_loads_query}

    # --- 5. Hitung Beban Mingguan (Akut dan Kronis) ---
    weekly_loads = []
    for week_index in range(4): # Loop 4 kali (untuk 4 minggu)
        week_load = 0
        for day_index in range(7): # Loop 7 kali (untuk 7 hari dlm seminggu)
            # Hitung mundur hari dari 'today_jakarta'
            # Minggu 1 (i=0): hari 0-6
            # Minggu 2 (i=1): hari 7-13
            # ...dst
            current_day = today_jakarta - timedelta(days=(week_index * 7) + day_index)
            
            # Gunakan .get() untuk mendapatkan 0 jika tidak ada latihan di hari itu
            week_load += daily_loads.get(current_day, 0)
            
        weekly_loads.append(week_load)

    acute_load = weekly_loads[0] # Minggu pertama adalah beban akut
    chronic_load = sum(weekly_loads) / 4 if any(weekly_loads) else 0

    if chronic_load == 0:
        return {
            "acwr": None,
            "acute_load": round(acute_load, 2),
            "chronic_load": 0,
            "zone": "Data kronis belum cukup (kurang dari 4 minggu).",
        }

    acwr = round(acute_load / chronic_load, 2)

    # --- 6. Tentukan zona risiko ---
    if acwr < 0.8:
        zone = "Undertraining (Rendah)"
    elif 0.8 <= acwr <= 1.3:
        zone = "Optimal (Aman)"
    elif 1.3 < acwr <= 1.5:
        zone = "Elevated (Hati-hati)"
    else:
        zone = "Overtraining (Tinggi)"

    # --- 7. Hasil akhir ---
    result = {
        "acwr": acwr,
        "acute_load": round(acute_load, 2),
        "chronic_load": round(chronic_load, 2),
        "weeks": {
            # weekly_loads[0] adalah W1 (terbaru)
            "W-0": round(weekly_loads[0], 2), 
            "W-1": round(weekly_loads[1], 2),
            "W-2": round(weekly_loads[2], 2),
            "W-3": round(weekly_loads[3], 2),
        },
        "zone": zone,
    }

    return result
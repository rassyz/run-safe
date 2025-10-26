from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import models, database
from app.services.similarity_service import cosine_similarity_user
from app.services.acwr_service import calculate_acwr
import numpy as np

router = APIRouter()

# Dummy archetype vectors (bisa dipindahkan ke DB nanti)
archetypes = {
    "beginner": np.array([3.0, 2.0, 1.0]),
    "endurance": np.array([6.0, 4.0, 2.0]),
    "speed": np.array([8.0, 6.0, 3.0]),
    "marathon": np.array([10.0, 7.0, 4.0])
}

@router.get("/{user_id}")
def get_recommendation(user_id: int, db: Session = Depends(database.get_db)):
    # Ambil semua data latihan user
    trainings = (
        db.query(models.Training)
        .filter(models.Training.user_id == user_id)
        .order_by(models.Training.date.asc())
        .all()
    )

    if not trainings:
        return {
            "message": "Belum ada data latihan. Silakan input minimal 1 minggu latihan terlebih dahulu."
        }

    # Hitung load harian
    loads = [t.distance * t.intensity for t in trainings]

    # --- Hitung ACWR (menggunakan fungsi minggu W1–W4 dari acwr_service.py)
    acwr_result = calculate_acwr(db, user_id)

    # --- Hitung Cosine Similarity ---
    # Ambil 3 nilai terakhir dari beban latihan (jika cukup)
    user_vector = np.array(loads[-3:]) if len(loads) >= 3 else np.array(loads)
    sim_result = cosine_similarity_user(user_vector, archetypes)

    # --- Hitung jumlah minggu dengan data latihan (untuk cek cold start)
    week_data = acwr_result.get("weeks", {})
    total_weeks_with_data = len([w for w in week_data.values() if w > 0])

    # ------------------------------------------------------
    # CASE 1️⃣: DATA CUKUP (4 MINGGU) — Rekomendasi Akurat
    # ------------------------------------------------------
    if total_weeks_with_data >= 4:
        zone = acwr_result["zone"]

        if zone.startswith("Undertraining"):
            recommendation = "Tingkatkan volume latihan secara bertahap (5–10%)."
        elif zone.startswith("Optimal"):
            recommendation = "Pertahankan pola latihan saat ini."
        elif zone.startswith("Elevated"):
            recommendation = "Kurangi intensitas sedikit dan perbanyak recovery."
        else:
            recommendation = "Risiko tinggi cedera! Lakukan deload week."

        return {
            "accuracy": "✅ Akurat (berdasarkan 4 minggu data latihan)",
            "acwr": acwr_result,
            "similarity": sim_result,
            "recommendation": f"{recommendation} Pola latihan kamu mirip dengan tipe {sim_result['best_match']}."
        }

    # ------------------------------------------------------
    # CASE 2️⃣: DATA BELUM CUKUP (1–3 MINGGU) — Cold Start
    # ------------------------------------------------------
    elif total_weeks_with_data >= 1:
        zone = acwr_result["zone"]

        if zone.startswith("Undertraining"):
            base_reco = "Mulailah dengan latihan ringan dan tingkatkan secara bertahap."
        elif zone.startswith("Optimal"):
            base_reco = "Pola latihan sudah baik, pertahankan konsistensi latihan."
        elif zone.startswith("Elevated"):
            base_reco = "Latihan cukup berat, tambahkan recovery di antara sesi latihan."
        else:
            base_reco = "Latihan terlalu berat, kurangi intensitas untuk sementara waktu."

        return {
            "accuracy": "⚠️ Belum akurat (baru 1–3 minggu data latihan)",
            "note": "Rekomendasi bersifat sementara. Hasil akurat memerlukan data minimal 4 minggu.",
            "progress": f"{(total_weeks_with_data / 4) * 100:.0f}%",
            "acwr": acwr_result,
            "similarity": sim_result,
            "recommendation": f"{base_reco} Pola latihan kamu cenderung ke tipe {sim_result['best_match']}."
        }

    # ------------------------------------------------------
    # CASE 3️⃣: DATA SANGAT SEDIKIT (<7 HARI)
    # ------------------------------------------------------
    else:
        return {
            "message": "Belum cukup data untuk rekomendasi. Silakan kumpulkan data minimal 1 minggu latihan."
        }

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import models, database
from app.services.acwr_service import calculate_acwr
import numpy as np

router = APIRouter()

# --- Definisi arketipe berdasarkan literatur (Gabbett, 2016; Bourdon et al., 2017) ---
archetypes = {
    "Steady Builder": np.array([1.0, 0.7, 0.2, 0.1]),   # Beban stabil, adaptif jangka panjang
    "Spiker": np.array([1.4, 0.8, 0.6, 0.7]),           # Lonjakan beban mendadak
    "Undertrainer": np.array([0.6, 0.4, 0.1, 0.1]),     # Latihan rendah, kurang stimulus
    "Overtrainer": np.array([1.6, 0.9, 0.5, 0.6])       # Latihan berat, risiko cedera tinggi
}

# --- Fungsi cosine similarity antara user dan semua arketipe ---
def cosine_similarity_user(user_vector, archetypes):
    similarities = {}
    for name, vector in archetypes.items():
        sim = np.dot(user_vector, vector) / (np.linalg.norm(user_vector) * np.linalg.norm(vector))
        similarities[name] = round(sim, 3)

    best_match = max(similarities, key=similarities.get)
    return {
        "similarities": similarities,
        "best_match": best_match,
    }

# --- ROUTER UTAMA ---
@router.get("/{user_id}")
def get_recommendation(user_id: int, db: Session = Depends(database.get_db)):
    """
    Menghasilkan rekomendasi latihan berdasarkan hasil ACWR dan arketipe pelari.
    """
    acwr_result = calculate_acwr(db, user_id)

    if not acwr_result or not acwr_result.get("acwr"):
        return {"message": "Belum ada cukup data latihan untuk menghitung ACWR."}

    # Pastikan data tambahan tersedia (mean_rpe, var_load, spike_freq)
    mean_rpe = acwr_result.get("mean_rpe", 0)
    var_load = acwr_result.get("var_load", 0)
    spike_freq = acwr_result.get("spike_freq", 0)
    acwr_value = acwr_result["acwr"]

    # --- Bentuk vektor pengguna ---
    user_vector = np.array([
        acwr_value,
        mean_rpe / 10,  # Normalisasi RPE 0–10 ke 0–1
        var_load,
        spike_freq
    ])

    # --- Hitung kemiripan dengan arketipe ---
    sim_result = cosine_similarity_user(user_vector, archetypes)

    # --- Tentukan rekomendasi berdasarkan zona ACWR + arketipe ---
    zone = acwr_result["zone"]
    best_match = sim_result["best_match"]

    recommendations = {
        "Steady Builder": "Pertahankan konsistensi latihan. Tambahkan variasi kecil agar adaptasi tetap optimal.",
        "Spiker": "Kurangi lonjakan beban mingguan (>1.5x). Naikkan volume latihan secara bertahap.",
        "Undertrainer": "Tambahkan intensitas atau durasi latihan untuk meningkatkan kapasitas tubuh.",
        "Overtrainer": "Perbanyak recovery dan deload selama 1 minggu untuk mencegah kelelahan berlebih.",
    }

    # --- Penilaian akurasi berdasarkan jumlah minggu data ---
    week_data = acwr_result.get("weeks", {})
    total_weeks_with_data = len([w for w in week_data.values() if w > 0])

    if total_weeks_with_data >= 4:
        accuracy = "✅ Akurat (berdasarkan 4 minggu data latihan)"
    elif total_weeks_with_data >= 1:
        accuracy = f"⚠️ Belum akurat ({total_weeks_with_data}/4 minggu data tersedia)"
    else:
        return {"message": "Belum cukup data untuk rekomendasi. Kumpulkan minimal 1 minggu latihan."}

    # --- Hasil akhir ---
    return {
        "accuracy": accuracy,
        "acwr_result": acwr_result,
        "user_vector": user_vector.tolist(),
        "similarity": sim_result,
        "best_match": best_match,
        "recommendation": recommendations[best_match],
    }

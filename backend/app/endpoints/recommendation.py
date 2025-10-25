from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import models, database
from app.services.similarity_service import cosine_similarity_user
from app.services.acwr_service import calculate_acwr
import numpy as np

router = APIRouter()

# Dummy archetype vectors (nanti bisa diambil dari DB)
archetypes = {
    "beginner": np.array([3.0, 2.0, 1.0]),
    "endurance": np.array([6.0, 4.0, 2.0]),
    "speed": np.array([8.0, 6.0, 3.0]),
    "marathon": np.array([10.0, 7.0, 4.0])
}

@router.get("/{user_id}")
def get_recommendation(user_id: int, db: Session = Depends(database.get_db)):
    trainings = db.query(models.Training).filter(models.Training.user_id == user_id).order_by(models.Training.created_at).all()
    loads = [t.distance * t.intensity for t in trainings]
    
    if len(loads) < 28:
        return {"message": "Belum cukup data untuk rekomendasi"}

    acwr_result = calculate_acwr(loads)
    
    # ambil 3 nilai terakhir sebagai vektor pengguna
    user_vector = np.array(loads[-3:])
    sim_result = cosine_similarity_user(user_vector, archetypes)

    # rekomendasi sederhana berdasarkan hasil similarity
    recommended_type = sim_result["best_match"]
    recommendation = {
        "beginner": "Lanjutkan latihan ringan dengan durasi stabil.",
        "endurance": "Tambah jarak mingguan 10%, perhatikan pemulihan.",
        "speed": "Lakukan interval training 2x seminggu.",
        "marathon": "Fokus pada long run dan nutrisi pemulihan."
    }

    return {
        "acwr": acwr_result,
        "similarity": sim_result,
        "recommendation": recommendation[recommended_type]
    }

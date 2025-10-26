from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import models, schemas, database
from app.services.acwr_service import calculate_acwr

router = APIRouter()

# ============================================================
# 🟢 1️⃣ ADD TRAINING (POST)
# ============================================================

@router.post("/{user_id}", response_model=schemas.TrainingResponse)
def add_training(user_id: int, training: schemas.TrainingCreate, db: Session = Depends(database.get_db)):
    """
    Menambahkan data latihan baru untuk user tertentu.
    Beban (load) dihitung berdasarkan jarak x intensitas (diolah di level service).
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")

    new_training = models.Training(user_id=user_id, **training.dict())
    db.add(new_training)
    db.commit()
    db.refresh(new_training)
    return new_training


# ============================================================
# 🟠 2️⃣ GET ACWR PER USER (GET)
# ============================================================

@router.get("/{user_id}/acwr")
def get_acwr(user_id: int, db: Session = Depends(database.get_db)):
    """
    Menghitung nilai ACWR (Acute:Chronic Workload Ratio) berbasis minggu:
    - Akut: beban 7 hari terakhir
    - Kronis: rata-rata beban 4 minggu terakhir
    """

    # ✅ Pastikan user ada
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")

    # ✅ Ambil seluruh data latihan user (urut berdasarkan waktu dibuat)
    trainings = (
        db.query(models.Training)
        .filter(models.Training.user_id == user_id)
        .order_by(models.Training.created_at.asc())  # ← Ganti 'date' jadi 'created_at'
        .all()
    )

    # ✅ Minimal 7 hari data latihan agar bisa hitung beban akut
    if not trainings or len(trainings) < 7:
        return {
            "message": "Belum cukup data untuk menghitung ACWR (minimal 7 hari latihan)."
        }

    # ✅ Panggil fungsi ACWR mingguan dari service
    acwr_result = calculate_acwr(db, user_id)

    return {
        "user_id": user_id,
        "acwr": acwr_result
    }


# ============================================================
# 🟣 3️⃣ UPDATE TRAINING (PUT)
# ============================================================

@router.put("/update/{training_id}", response_model=schemas.TrainingResponse)
def update_training(training_id: int, training_update: schemas.TrainingUpdate, db: Session = Depends(database.get_db)):
    """
    Memperbarui data latihan tertentu berdasarkan ID.
    Hanya field yang dikirim di body yang akan di-update.
    """
    training = db.query(models.Training).filter(models.Training.id == training_id).first()
    if not training:
        raise HTTPException(status_code=404, detail="Training tidak ditemukan")

    update_data = training_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(training, key, value)

    db.commit()
    db.refresh(training)
    return training


# ============================================================
# 🔵 4️⃣ OPSIONAL: GET SEMUA LATIHAN USER (LIST)
# ============================================================

@router.get("/{user_id}/history", response_model=list[schemas.TrainingResponse])
def get_training_history(user_id: int, db: Session = Depends(database.get_db)):
    """
    Mengambil seluruh riwayat latihan user untuk keperluan visualisasi ACWR atau laporan mingguan.
    """
    trainings = (
        db.query(models.Training)
        .filter(models.Training.user_id == user_id)
        .order_by(models.Training.created_at.asc())
        .all()
    )
    if not trainings:
        raise HTTPException(status_code=404, detail="Belum ada data latihan.")
    return trainings

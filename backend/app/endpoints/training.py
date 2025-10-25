from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import models, schemas, database
from app.services.acwr_service import calculate_acwr

router = APIRouter()

@router.post("/{user_id}", response_model=schemas.TrainingResponse)
def add_training(user_id: int, training: schemas.TrainingCreate, db: Session = Depends(database.get_db)):
    new_training = models.Training(user_id=user_id, **training.dict())
    db.add(new_training)
    db.commit()
    db.refresh(new_training)
    return new_training

@router.get("/{user_id}/acwr")
def get_acwr(user_id: int, db: Session = Depends(database.get_db)):
    trainings = db.query(models.Training).filter(models.Training.user_id == user_id).order_by(models.Training.created_at).all()
    loads = [t.distance * t.intensity for t in trainings]  # contoh perhitungan beban
    if len(loads) < 28:
        return {"message": "Belum cukup data (butuh 28 hari)"}
    result = calculate_acwr(loads)
    return result

@router.put("/update/{training_id}", response_model=schemas.TrainingResponse)
def update_training(training_id: int, training_update: schemas.TrainingUpdate, db: Session = Depends(database.get_db)):
    training = db.query(models.Training).filter(models.Training.id == training_id).first()
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")

    update_data = training_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(training, key, value)

    db.commit()
    db.refresh(training)
    return training
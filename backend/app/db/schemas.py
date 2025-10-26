from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class TrainingBase(BaseModel):
    distance: float
    duration: float
    intensity: float

class TrainingCreate(TrainingBase):
    pass

class TrainingUpdate(BaseModel):
    distance: float | None = None
    duration: float | None = None
    intensity: float | None = None

class TrainingResponse(TrainingBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class UserBase(BaseModel):
    name: str
    age: int
    weight: float
    experience: str

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    name: str | None = None
    age: int | None = None
    weight: float | None = None
    experience: str | None = None

class UserResponse(UserBase):
    id: int
    trainings: List[TrainingResponse] = []

    class Config:
        orm_mode = True




from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
import models, schemas
from fastapi_jwt_auth2 import AuthJWT
from typing import List, Optional
from fastapi.encoders import jsonable_encoder

debts_router = APIRouter(prefix="/api", tags=["debts"])

@debts_router.get("/debts/", response_model=List[schemas.DebtResponse])
async def list_debts(
    debt_type: Optional[str] = Query(None, description="owed_to, owed_by yoki individual"),
    person_name: Optional[str] = Query(None, description="Faqat individual filtr uchun"),
    db: Session = Depends(get_db),
    Authorize: AuthJWT = Depends()
):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    
    query = db.query(models.Debt).filter(models.Debt.user_id == user_id)

    if debt_type == "owed_to":
        query = query.filter(models.Debt.debt_type == "owed_to")
    elif debt_type == "owed_by":
        query = query.filter(models.Debt.debt_type == "owed_by")
    elif debt_type == "individual" and person_name:
        query = query.filter(models.Debt.person_name.ilike(f"%{person_name}%"))

    return query.all()

@debts_router.post("/debts/", status_code=status.HTTP_201_CREATED, response_model=schemas.DebtResponse)
async def create_debt(debt: schemas.DebtCreate, db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())

    new_debt = models.Debt(**debt.model_dump(), user_id=user_id)
    db.add(new_debt)
    db.commit()
    db.refresh(new_debt)
    return new_debt

@debts_router.get("/monitoring/", response_model=schemas.MonitoringResponse)
async def get_dashboard(db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())

    # Userning valyuta sozlamasini olish
    user_settings = db.query(models.UserSetting).filter(models.UserSetting.user_id == user_id).first()
    currency = user_settings.default_currency if user_settings else "UZS"

    total_to = db.query(func.sum(models.Debt.amount)).filter(
        models.Debt.user_id == user_id, 
        models.Debt.debt_type == "owed_to"
    ).scalar() or 0

    total_by = db.query(func.sum(models.Debt.amount)).filter(
        models.Debt.user_id == user_id, 
        models.Debt.debt_type == "owed_by"
    ).scalar() or 0

    return {
        "total_owed_to": total_to,
        "total_owed_by": total_by,
        "balance": total_to - total_by,
        "currency": str(currency.value) if hasattr(currency, 'value') else str(currency)
    }
    
@debts_router.put("/debts/{debt_id}", response_model=schemas.DebtResponse)
async def update_debt(
    debt_id: int, 
    debt_update: schemas.DebtCreate, 
    db: Session = Depends(get_db), 
    Authorize: AuthJWT = Depends()
):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    
    db_debt = db.query(models.Debt).filter(models.Debt.id == debt_id, models.Debt.user_id == user_id).first()
    if not db_debt:
        raise HTTPException(status_code=404, detail="Debt not found")
    
    update_data = debt_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_debt, key, value)
        
    db.commit()
    db.refresh(db_debt)
    return db_debt

@debts_router.delete("/debts/{debt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_debt(debt_id: int, db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    
    db_debt = db.query(models.Debt).filter(models.Debt.id == debt_id, models.Debt.user_id == user_id).first()
    if not db_debt:
        raise HTTPException(status_code=404, detail="Debt not found")
    
    db.delete(db_debt)
    db.commit()
    return None

@debts_router.get("/debts/summary/", response_model=List[schemas.DebtSummaryResponse])
async def get_debts_summary(db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    
    summary = db.query(
        models.Debt.person_name.label("person"),
        func.sum(models.Debt.amount).label("total")
    ).filter(models.Debt.user_id == user_id).group_by(models.Debt.person_name).all()
    
    return [schemas.DebtSummaryResponse(person=row.person, total=row.total) for row in summary]
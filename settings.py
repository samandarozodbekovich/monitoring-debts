from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
import models, schemas
from fastapi_jwt_auth2 import AuthJWT
from debts_route import debite_router

@debite_router.get("/settings/")
async def get_settings(db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    settings = db.query(models.UserSetting).filter(models.UserSetting.user_id == user_id).first()
    return settings

@debite_router.put("/settings/")
async def update_settings(
    default_currency: str, 
    db: Session = Depends(get_db), 
    Authorize: AuthJWT = Depends()
):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    settings = db.query(models.UserSetting).filter(models.UserSetting.user_id == user_id).first()
    
    if not settings:
        settings = models.UserSetting(user_id=user_id, default_currency=default_currency)
        db.add(settings)
    else:
        settings.default_currency = default_currency
    
    db.commit()
    return {"message": "Settings updated"}
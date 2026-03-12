from datetime import timedelta
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi_jwt_auth2 import AuthJWT
from passlib.context import CryptContext

import models
import schemas
from database import get_db

auth_router = APIRouter(tags=["auth"]) 

pwd_context = CryptContext(schemes=["bcrypt", "sha256_crypt"], deprecated="auto")

@auth_router.post("/signup/", status_code=status.HTTP_201_CREATED)
async def register(user: schemas.SignupModel, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(
        or_(models.User.email == user.email, models.User.username == user.username)
    ).first()
    
    if db_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # 1. Foydalanuvchini yaratish
    new_user = models.User(
        username=user.username,
        email=user.email,
        password=pwd_context.hash(user.password), 
        full_name=user.full_name
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # 2. Foydalanuvchi sozlamalarini (default) avtomatik yaratish
    new_settings = models.UserSetting(user_id=new_user.id)
    db.add(new_settings)
    db.commit()
    
    return {"success": True, "message": "User created successfully", "data": {"id": new_user.id, "username": new_user.username}}

@auth_router.post("/login/")
async def login(user: schemas.LoginModel, db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    db_user = db.query(models.User).filter(
        or_(models.User.username == user.username_or_email, models.User.email == user.username_or_email)
    ).first()
    
    if not db_user or not pwd_context.verify(user.password, db_user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    access_token = Authorize.create_access_token(subject=str(db_user.id))
    refresh_token = Authorize.create_refresh_token(subject=str(db_user.id))
    
    return {"success": True, "data": {"access_token": access_token, "refresh_token": refresh_token}}

@auth_router.get("/settings/", response_model=schemas.UserSettingResponse)
async def get_settings(db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    
    settings = db.query(models.UserSetting).filter(models.UserSetting.user_id == user_id).first()
    
    if not settings:
        raise HTTPException(status_code=404, detail="Settings not found")
    
    return {
        "id": settings.id,
        "user_id": settings.user_id,
        "default_currency": str(settings.default_currency.value) if hasattr(settings.default_currency, 'value') else str(settings.default_currency),
        "language": settings.language  
    }
    

@auth_router.put("/settings/", response_model=schemas.UserSettingResponse)
async def update_settings(data: schemas.UserSettingUpdate, db: Session = Depends(get_db), Authorize: AuthJWT = Depends()):
    Authorize.jwt_required()
    user_id = int(Authorize.get_jwt_subject())
    settings = db.query(models.UserSetting).filter(models.UserSetting.user_id == user_id).first()
    
    if not settings:
        raise HTTPException(status_code=404, detail="Settings not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(settings, key, value)
        
    db.commit()
    db.refresh(settings)

    return {
        "id": settings.id,
        "user_id": settings.user_id,
        "default_currency": str(settings.default_currency.value) if hasattr(settings.default_currency, 'value') else str(settings.default_currency),
        "language": settings.language
    }
    
    
@auth_router.post("/refresh/")
async def refresh(Authorize: AuthJWT = Depends(), db: Session = Depends(get_db)):
    try:
        Authorize.jwt_refresh_token_required()
        current_user_id = Authorize.get_jwt_subject()
        
        db_user = db.query(models.User).filter(models.User.id == current_user_id).first()
        if not db_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        new_access_token = Authorize.create_access_token(
            subject=str(db_user.id), 
            expires_time=timedelta(minutes=60)
        )
        
        return jsonable_encoder({
            "success": True,
            "data": {"access_token": new_access_token}
        })
        
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))
from fastapi import FastAPI
from fastapi_jwt_auth2 import AuthJWT
from database import engine, Base
import models 
from auth_route import auth_router
from debts_route import debts_router
from schemas import Settings


Base.metadata.create_all(bind=engine)

app = FastAPI()

@AuthJWT.load_config
def get_config():
    return Settings()

app.include_router(debts_router)
app.include_router(auth_router, prefix="/auth", tags=["auth"])
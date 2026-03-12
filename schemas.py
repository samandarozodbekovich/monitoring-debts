from enum import Enum
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field, field_validator

# --- AUTH & USER SCHEMAS ---

class SignupModel(BaseModel):
    username: str
    full_name: str
    email: str
    password: str
    is_active: Optional[bool] = True
    
    model_config = ConfigDict(from_attributes=True)

class LoginModel(BaseModel):
    username_or_email: str
    password: str

# --- SETTINGS SCHEMAS ---

class UserSettingResponse(BaseModel):
    default_currency: str
    language: str
    
    model_config = ConfigDict(from_attributes=True)

class UserSettingUpdate(BaseModel):
    default_currency: Optional[str] = "UZS"
    language: Optional[str] = "uz"

# --- DEBT SCHEMAS ---

class DebtTypeEnum(str, Enum):
    owed_to = "owed_to"   
    owed_by = "owed_by"   

class DebtCreate(BaseModel):
    person_name: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="UZS", max_length=3)
    debt_type: DebtTypeEnum
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    reminder_at: Optional[datetime] = None
    is_settled: bool = False

    model_config = ConfigDict(from_attributes=True)

class DebtResponse(DebtCreate):
    id: int
    created_at: datetime

    @field_validator('currency', mode='before')
    @classmethod
    def convert_currency_to_str(cls, v):
        # SQLAlchemy-utils yoki boshqa obyektlardan kodni sug'urib olish
        if hasattr(v, 'code'): 
            return v.code
        return str(v)

# --- DASHBOARD & SUMMARY SCHEMAS ---

class MonitoringResponse(BaseModel):
    total_owed_to: float
    total_owed_by: float
    balance: float
    currency: str

class DebtSummaryResponse(BaseModel):
    person: str
    total: float
    
    model_config = ConfigDict(from_attributes=True)

# --- JWT SETTINGS ---
class Settings(BaseModel):
    authjwt_secret_key: str = "c1b13e492890c866b575d673f113ccfa64e7b92a02f9aeb51503a0399162f3e7"
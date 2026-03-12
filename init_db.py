from database import Base, engine
from models import User, UserSetting, Debt, DebtType

Base.metadata.create_all(bind=engine)
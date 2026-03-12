import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from main import app
from models import User
from passlib.hash import sha256_crypt


SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module")
def client_with_token():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    user = User(username="samandar", email="samandar@gmail.com", password=sha256_crypt.hash("saman.11"))
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try: yield db
        finally: db.close()
            
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        login_res = c.post("/auth/login", json={"username_or_email": "samandar", "password": "saman.11"})
        token = login_res.json()["data"]["access_token"]
        c.headers = {"Authorization": f"Bearer {token}"}
        yield c
    
    app.dependency_overrides.clear()

# --- TESTLAR ---
def test_create_debt(client_with_token):
    debt_data = {
        "person_name": "Ali",
        "amount": 100000,
        "debt_type": "owed_to",
        "description": "Qarz"
    }
    res = client_with_token.post("/api/debts/", json=debt_data)
    assert res.status_code == 201

def test_list_debts(client_with_token):
    res = client_with_token.get("/api/debts/")
    assert res.status_code == 200

def test_get_dashboard(client_with_token):
    res = client_with_token.get("/api/monitoring/")
    assert res.status_code == 200
    
    
def test_list_debts_filter(client_with_token):
    res = client_with_token.get("/api/debts/?debt_type=owed_to")
    assert res.status_code == 200
    for debt in res.json():
        assert debt["debt_type"] == "owed_to"
        
        
def test_create_debt_invalid(client_with_token):
    res = client_with_token.post("/api/debts/", json={"person_name": "Samandar", "amount": "invalid"})
    assert res.status_code == 422
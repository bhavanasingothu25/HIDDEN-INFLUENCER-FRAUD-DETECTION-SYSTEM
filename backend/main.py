import csv
import io
import json
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from ai.router import router as ai_router
from phase3 import router as phase3_router
from ai import services as ai_services

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nexus.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Influencer(Base):
    __tablename__ = "influencers"
    id: Mapped[int] = mapped_column(primary_key=True)
    handle: Mapped[str] = mapped_column(String(255))
    platform: Mapped[str] = mapped_column(String(64))
    profile_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    brand: Mapped[str] = mapped_column(String(255))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"
    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    format: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(32))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    influencer_id: Mapped[int] = mapped_column(ForeignKey("influencers.id"))
    summary: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AnalysisHistory(Base):
    __tablename__ = "analysis_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(64))
    filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    result_json: Mapped[str] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
SECRET = os.getenv("JWT_SECRET", "change-this-development-secret")

allowed_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
app = FastAPI(title="Nexus Intelligence API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(ai_router)
app.include_router(phase3_router)

class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "analyst"

class InfluencerRequest(BaseModel):
    handle: str
    platform: str
    profile_url: Optional[str] = None

class CampaignRequest(BaseModel):
    name: str
    brand: str

def session():
    with Session(engine) as db:
        yield db

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(session)):
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        email = payload.get("sub")
    except JWTError:
        raise HTTPException(401, "Invalid or expired token")
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(401, "Invalid user")
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(403, "Insufficient role")
        return user
    return dependency

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/auth/register")
def register(req: RegisterRequest, db: Session = Depends(session)):
    if db.scalar(select(User).where(User.email == req.email)):
        raise HTTPException(409, "Email already registered")
    user = User(name=req.name, email=str(req.email), password_hash=pwd_context.hash(req.password), role=req.role)
    db.add(user); db.commit(); db.refresh(user)
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}

@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(session)):
    user = db.scalar(select(User).where(User.email == form.username))
    if not user or not pwd_context.verify(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    token = jwt.encode({"sub": user.email, "exp": datetime.utcnow()+timedelta(hours=8)}, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type":"bearer"}

@app.post("/auth/forgot-password")
def forgot_password(email: dict):
    # Deliberately non-disclosing; integrate a transactional email provider in deployment.
    return {"status":"If an account exists for that email, reset instructions will be sent"}

@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}

@app.get("/influencers")
def influencers(db: Session = Depends(session), user: User = Depends(current_user)):
    return [{"id":i.id,"handle":i.handle,"platform":i.platform,"profile_url":i.profile_url} for i in db.scalars(select(Influencer).where(Influencer.owner_id==user.id))]

@app.post("/influencers")
def create_influencer(req: InfluencerRequest, db: Session = Depends(session), user: User = Depends(current_user)):
    item = Influencer(handle=req.handle, platform=req.platform, profile_url=req.profile_url, owner_id=user.id)
    db.add(item); db.commit(); db.refresh(item)
    return {"id":item.id,"handle":item.handle,"platform":item.platform,"profile_url":item.profile_url}

@app.put("/influencers/{influencer_id}")
def update_influencer(influencer_id: int, req: InfluencerRequest, db: Session = Depends(session), user: User = Depends(current_user)):
    item = db.scalar(select(Influencer).where(Influencer.id == influencer_id, Influencer.owner_id == user.id))
    if not item:
        raise HTTPException(404, "Influencer not found")
    item.handle = req.handle; item.platform = req.platform; item.profile_url = req.profile_url
    db.commit(); db.refresh(item)
    return {"id":item.id,"handle":item.handle,"platform":item.platform,"profile_url":item.profile_url}

@app.delete("/influencers/{influencer_id}")
def delete_influencer(influencer_id: int, db: Session = Depends(session), user: User = Depends(current_user)):
    item = db.scalar(select(Influencer).where(Influencer.id == influencer_id, Influencer.owner_id == user.id))
    if not item:
        raise HTTPException(404, "Influencer not found")
    db.delete(item); db.commit()
    return {"status":"deleted"}

@app.get("/campaigns")
def campaigns(db: Session = Depends(session), user: User = Depends(current_user)):
    return [{"id":i.id,"name":i.name,"brand":i.brand} for i in db.scalars(select(Campaign).where(Campaign.owner_id == user.id))]

@app.post("/campaigns")
def create_campaign(req: CampaignRequest, db: Session = Depends(session), user: User = Depends(current_user)):
    item = Campaign(name=req.name, brand=req.brand, owner_id=user.id)
    db.add(item); db.commit(); db.refresh(item)
    return {"id":item.id,"name":item.name,"brand":item.brand}

@app.put("/campaigns/{campaign_id}")
def update_campaign(campaign_id: int, req: CampaignRequest, db: Session = Depends(session), user: User = Depends(current_user)):
    item = db.scalar(select(Campaign).where(Campaign.id == campaign_id, Campaign.owner_id == user.id))
    if not item:
        raise HTTPException(404, "Campaign not found")
    item.name=req.name; item.brand=req.brand
    db.commit(); db.refresh(item)
    return {"id":item.id,"name":item.name,"brand":item.brand}

@app.delete("/campaigns/{campaign_id}")
def delete_campaign(campaign_id: int, db: Session = Depends(session), user: User = Depends(current_user)):
    item = db.scalar(select(Campaign).where(Campaign.id == campaign_id, Campaign.owner_id == user.id))
    if not item:
        raise HTTPException(404, "Campaign not found")
    db.delete(item); db.commit()
    return {"status":"deleted"}

@app.get("/analyses")
def analyses(db: Session = Depends(session), user: User = Depends(current_user)):
    rows=db.scalars(select(AnalysisHistory).where(AnalysisHistory.owner_id == user.id).order_by(AnalysisHistory.created_at.desc()))
    return [{"id":i.id,"module":i.module,"filename":i.filename,"result":json.loads(i.result_json),"created_at":i.created_at.isoformat()} for i in rows]

class AnalysisSaveRequest(BaseModel):
    module: str
    filename: Optional[str] = None
    result: dict

@app.post("/analyses")
def save_analysis(req: AnalysisSaveRequest, db: Session = Depends(session), user: User = Depends(current_user)):
    item=AnalysisHistory(module=req.module[:64],filename=req.filename,result_json=json.dumps(req.result),owner_id=user.id)
    db.add(item); db.commit(); db.refresh(item)
    return {"id":item.id,"module":item.module,"created_at":item.created_at.isoformat()}

@app.post("/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(session), user: User = Depends(current_user)):
    if not file.filename or not file.filename.lower().endswith((".csv",".json")):
        raise HTTPException(400, "Only CSV and JSON files are supported")
    content = await file.read()
    if len(content)>5*1024*1024:
        raise HTTPException(400, "File exceeds 5 MB limit")
    text = content.decode("utf-8")
    fmt = "csv" if file.filename.lower().endswith(".csv") else "json"
    try:
        if fmt=="json": json.loads(text)
        else:
            rows=list(csv.reader(io.StringIO(text)))
            if not rows: raise ValueError("empty")
    except Exception:
        raise HTTPException(400, f"Invalid {fmt.upper()} file")
    dataset=UploadedDataset(filename=file.filename,format=fmt,status="validated",owner_id=user.id)
    db.add(dataset);db.commit()
    return {"filename":file.filename,"format":fmt,"status":"validated"}


@app.post("/datasets/upload-and-analyze")
async def upload_and_analyze(module: str = Form(...), file: UploadFile = File(...),
                             db: Session = Depends(session), user: User = Depends(current_user)):
    allowed = {"fake-followers":"fake_followers","audience-interests":"audience_interests","locations":"location",
               "campaigns":"campaign","conversations":"conversations","promotions":"promotions",
               "account-classification":"account_classification"}
    if module not in allowed:
        raise HTTPException(400, "Unsupported analysis module")
    if not file.filename or not file.filename.lower().endswith((".csv",".json")):
        raise HTTPException(400, "Only CSV and JSON files are supported")
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, "File exceeds 5 MB limit")
    try:
        text = content.decode("utf-8")
        if file.filename.lower().endswith(".json"):
            payload = json.loads(text)
        else:
            rows = list(csv.DictReader(io.StringIO(text)))
            payload = rows[0] if len(rows) == 1 else {"records": rows}
    except (UnicodeDecodeError, json.JSONDecodeError, csv.Error):
        raise HTTPException(400, "File is not valid UTF-8 CSV or JSON")
    if not isinstance(payload, dict):
        raise HTTPException(400, "CSV/JSON must describe an analysis object")
    method = getattr(ai_services, allowed[module])
    result = method(payload)
    dataset = UploadedDataset(filename=file.filename, format="json" if file.filename.lower().endswith(".json") else "csv",
                              status="analyzed", owner_id=user.id)
    db.add(dataset); db.commit()
    history = AnalysisHistory(module=module, filename=file.filename, result_json=json.dumps(result),
                              owner_id=user.id)
    db.add(history); db.commit()
    return {"dataset": {"filename": file.filename, "status": "analyzed"},
            "module": module, "result": result}

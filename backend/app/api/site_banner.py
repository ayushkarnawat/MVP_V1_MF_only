from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.admin.banners import active

router = APIRouter(tags=["site-banner"])

@router.get("/site-banner")
def site_banner(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    row = active(db, datetime.now(timezone.utc))
    return {"text":row.text, "tone":row.tone} if row else None

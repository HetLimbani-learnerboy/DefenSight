from fastapi import APIRouter
from app.services.logic import dashboard_summary

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/summary")
def report_summary():
    return dashboard_summary()

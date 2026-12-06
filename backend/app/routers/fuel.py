from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import FuelPrice
from ..schemas import FuelLocalOut, FuelOut
from ..services.geo import resolve_ip

router = APIRouter(prefix="/api/fuel", tags=["fuel"])
settings = get_settings()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real = request.headers.get("x-real-ip")
    if real:
        return real.strip()
    return request.client.host if request.client else ""


def _national_avg(rows: list[FuelPrice]) -> dict[str, float]:
    def avg(attr: str) -> float:
        vals = [getattr(r, attr) for r in rows if getattr(r, attr) is not None]
        return round(sum(vals) / len(vals), 3) if vals else 0.0

    return {"p92": avg("p92"), "p95": avg("p95"), "p98": avg("p98"), "p0": avg("p0")}


@router.get("/local", response_model=FuelLocalOut)
def local_fuel(request: Request, db: Session = Depends(get_db)):
    geo = resolve_ip(db, _client_ip(request))
    all_rows = db.query(FuelPrice).all()
    row = next((r for r in all_rows if r.province == geo["province"]), None)
    if row is None:
        row = next((r for r in all_rows if r.province == settings.default_province), None)
    return FuelLocalOut(
        province=geo["province"],
        city=geo.get("city", ""),
        detected=geo.get("detected", False),
        prices=FuelOut.model_validate(row) if row else None,
        national_avg=_national_avg(all_rows),
    )


@router.get("/all", response_model=list[FuelOut])
def all_fuel(db: Session = Depends(get_db)):
    rows = db.query(FuelPrice).order_by(FuelPrice.p92.desc()).all()
    return [FuelOut.model_validate(r) for r in rows]

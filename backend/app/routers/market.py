from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import GoldMinute, GoldPoint, GoldPrice, PricePoint, QuoteSnapshot
from ..schemas import (
    GoldCnOut,
    GoldKlineOut,
    GoldPriceOut,
    KlineOut,
    KlinePoint,
    QuoteOut,
)

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/gold-cn", response_model=GoldCnOut)
def get_gold_cn(db: Session = Depends(get_db)):
    """国内金价：品牌首饰金与四大行账户金。"""
    from ..services.collectors.gold_cn import BANK_PRODUCTS, FEE_NOTES

    rows = db.query(GoldPrice).order_by(GoldPrice.price.desc()).all()
    jewelry = [GoldPriceOut.model_validate(r) for r in rows if r.kind == "jewelry"]

    bank_rows = sorted(
        (r for r in rows if r.kind == "bank"),
        key=lambda r: list(BANK_PRODUCTS).index(r.code) if r.code in BANK_PRODUCTS else 99,
    )
    banks = []
    for r in bank_rows:
        item = GoldPriceOut.model_validate(r)
        item.product = BANK_PRODUCTS.get(r.code, r.name)
        item.fee_note = FEE_NOTES.get(r.code, "")
        # 建行只有单一价，卖出价为推算值
        item.sell_estimated = r.code in ("JO_62286",)
        banks.append(item)

    # 统计只取主流首饰金区间，过滤掉混入的投资金条等异常价
    valid = [r.price for r in jewelry if 500 <= r.price <= 3000]
    avg = round(sum(valid) / len(valid), 2) if valid else 0.0
    return GoldCnOut(
        jewelry=jewelry,
        banks=banks,
        jewelry_avg=avg,
        jewelry_high=max(valid) if valid else 0.0,
        jewelry_low=min(valid) if valid else 0.0,
    )


@router.get("/quotes", response_model=list[QuoteOut])
def get_quotes(db: Session = Depends(get_db)):
    rows = db.query(QuoteSnapshot).order_by(QuoteSnapshot.id).all()
    return [QuoteOut.model_validate(r) for r in rows]


@router.get("/gold-cn/intraday")
def get_gold_cn_intraday(
    code: str | None = Query(None, description="银行代码，默认中行"),
    bars: int = Query(300, ge=20, le=800),
    db: Session = Depends(get_db),
):
    """国内金价 5 分钟分时，用于看盘中波动。"""
    from ..services.collectors.gold_cn import BANKS, TREND_CODE

    target = code if code in BANKS else TREND_CODE
    rows = (
        db.query(GoldMinute)
        .filter(GoldMinute.code == target)
        .order_by(GoldMinute.bar_time.desc())
        .limit(bars)
        .all()
    )
    rows.reverse()
    points = [
        {
            "date": r.bar_time,
            "time": r.bar_time[11:],
            "close": r.close,
            "high": r.high,
            "low": r.low,
        }
        for r in rows
    ]
    last = rows[-1].bar_time if rows else ""
    return {"code": target, "points": points, "last_bar": last}


@router.get("/gold-cn/kline", response_model=GoldKlineOut)
def get_gold_cn_kline(
    days: int = Query(30, ge=7, le=180),
    code: str | None = Query(None, description="银行代码，默认中行"),
    db: Session = Depends(get_db),
):
    """国内金价日线走势，按银行切换。"""
    from ..services.collectors.gold_cn import BANKS, TREND_CODE

    target = code if code in BANKS else TREND_CODE
    rows = (
        db.query(GoldPoint)
        .filter(GoldPoint.code == target)
        .order_by(GoldPoint.trade_date.desc())
        .limit(days)
        .all()
    )
    rows.reverse()
    points = [
        KlinePoint(date=r.trade_date, open=r.open, high=r.high, low=r.low, close=r.close)
        for r in rows
    ]
    return GoldKlineOut(code=target, points=points)


@router.get("/kline/{symbol}", response_model=KlineOut)
def get_kline(
    symbol: str,
    limit: int = Query(120, ge=20, le=500),
    db: Session = Depends(get_db),
):
    sym = symbol.upper()
    rows = (
        db.query(PricePoint)
        .filter(PricePoint.symbol == sym)
        .order_by(PricePoint.trade_date.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    points = [
        KlinePoint(date=r.trade_date, open=r.open, high=r.high, low=r.low, close=r.close)
        for r in rows
    ]
    return KlineOut(symbol=sym, points=points)

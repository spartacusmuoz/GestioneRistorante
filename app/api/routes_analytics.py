from datetime import datetime, timedelta

import pandas as pd
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_role
from app.models.reservation import Reservation

router = APIRouter(
    prefix="/analytics",
    tags=["analytics"],
    dependencies=[Depends(require_role("staff"))],
)


@router.get("/summary")
def summary(
    days: int = Query(default=90, ge=7, le=365),
    db: Session = Depends(get_db),
):
    since = datetime.now() - timedelta(days=days)
    rows = (
        db.query(Reservation)
        .filter(Reservation.start_time >= since)
        .filter(Reservation.status != "cancelled")
        .all()
    )

    if not rows:
        return {"days": days, "total_reservations": 0, "by_weekday": {}, "by_hour": {}, "by_day": {}}

    df = pd.DataFrame(
        [
            {
                "start_time": r.start_time,
                "weekday": r.start_time.strftime("%A"),
                "hour": r.start_time.hour,
                "day": r.start_time.date().isoformat(),
            }
            for r in rows
        ]
    )

    by_weekday = df.groupby("weekday").size().sort_values(ascending=False).to_dict()
    by_hour = df.groupby("hour").size().sort_index().to_dict()
    by_day = df.groupby("day").size().sort_index().to_dict()

    return {
        "days": days,
        "total_reservations": int(len(df)),
        "by_weekday": {k: int(v) for k, v in by_weekday.items()},
        "by_hour": {str(k): int(v) for k, v in by_hour.items()},
        "by_day": {k: int(v) for k, v in by_day.items()},
    }

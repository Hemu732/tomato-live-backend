
import asyncio

from datetime import datetime, timezone

from app.database import SessionLocal
from app.models.dispatch_job import DispatchJob
from app.models.rider_offer import RiderOffer
from app.models.order import Order
from app.services.dispatch_service import dispatch_order


async def process_dispatch_jobs():
    db = SessionLocal()

    try:
        jobs = db.query(DispatchJob).filter(
            DispatchJob.status == "PENDING"
        ).order_by(
            DispatchJob.created_at.asc()
        ).limit(10).all()

        for job in jobs:
            order = db.query(Order).filter(
                Order.order_id == job.order_id
            ).with_for_update().first()

            if not order:
                job.status = "FAILED"
                db.commit()
                continue

            if order.delivery_partner_id:
                job.status = "COMPLETED"
                db.commit()
                continue

            if order.status != "READY":
                job.status = "FAILED"
                db.commit()
                continue

            now = datetime.now(timezone.utc)

            pending_offers = db.query(RiderOffer).filter(
                RiderOffer.order_id == job.order_id,
                RiderOffer.status == "PENDING"
            ).all()

            active_offer = False

            for offer in pending_offers:
                expires_at = offer.expires_at

                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(
                        tzinfo=timezone.utc
                    )

                if expires_at > now:
                    active_offer = True
                else:
                    offer.status = "EXPIRED"

            db.commit()

            if active_offer:
                continue

            result = dispatch_order(db, job.order_id)

            if result:
                continue

    except Exception:
        db.rollback()

    finally:
        db.close()


async def run_dispatch_worker():
    while True:
        await process_dispatch_jobs()
        await asyncio.sleep(2)

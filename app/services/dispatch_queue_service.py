
from sqlalchemy.orm import Session

from app.models.dispatch_job import DispatchJob


def enqueue_dispatch_job(db: Session, order_id: str):
    existing_job = db.query(DispatchJob).filter(
        DispatchJob.order_id == order_id
    ).first()

    if existing_job:
        if existing_job.status in ["COMPLETED", "FAILED"]:
            existing_job.status = "PENDING"
            db.commit()

        return existing_job

    job = DispatchJob(
        order_id=order_id,
        status="PENDING"
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)
    except Exception:
        db.rollback()

        existing_job = db.query(DispatchJob).filter(
            DispatchJob.order_id == order_id
        ).first()

        if existing_job:
            return existing_job

        raise

    return job


def get_pending_dispatch_jobs(db: Session, limit: int = 10):
    return db.query(DispatchJob).filter(
        DispatchJob.status == "PENDING"
    ).order_by(
        DispatchJob.created_at.asc()
    ).limit(limit).all()


def update_dispatch_job_status(
    db: Session,
    job: DispatchJob,
    status: str
):
    job.status = status
    db.commit()
    db.refresh(job)

    return job

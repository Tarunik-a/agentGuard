import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base


# Load database credentials
load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "agentguard_db")

# Build database URL
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create database engine
engine = create_engine(DATABASE_URL, pool_pre_ping=True, echo=False)

# Create database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for database models
Base = declarative_base()

from models import AuditRecord

def create_tables():
    Base.metadata.create_all(bind=engine)


def get_all_audit_records():
    session = SessionLocal()

    try:
        records = (
            session.query(AuditRecord)
            .order_by(AuditRecord.timestamp.desc())
            .all()
        )

        return [
            {
                "record_id": record.record_id,
                "task_id": record.task_id,
                "decision": record.decision,
                "execution": record.execution,
                "verification": record.verification,
                "outcome": record.outcome,
                "evidence": record.evidence,
                "timestamp": (
                    record.timestamp.isoformat()
                    if record.timestamp else None
                )
            }
            for record in records
        ]

    finally:
        session.close()

def get_audit_records_for_task(task_id):
    session = SessionLocal()

    try:
        records = (
            session.query(AuditRecord)
            .filter(AuditRecord.task_id == task_id)
            .order_by(AuditRecord.timestamp.desc())
            .all()
        )

        return [
            {
                "record_id": record.record_id,
                "task_id": record.task_id,
                "decision": record.decision,
                "execution": record.execution,
                "verification": record.verification,
                "outcome": record.outcome,
                "evidence": record.evidence,
                "timestamp": (
                    record.timestamp.isoformat()
                    if record.timestamp else None
                )
            }
            for record in records
        ]

    finally:
        session.close()
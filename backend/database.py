from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from config import DB_PATH, DEFAULT_RSS_FEEDS
from backend.models import Base, RSSSource
from backend.utils.logger import get_logger

logger = get_logger("database")

# SQLite URL
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    pool_pre_ping=True
)

SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
)

def init_db():
    """Create all tables and seed default RSS feeds if empty."""
    logger.info("Initializing database schema...")
    Base.metadata.create_all(bind=engine)
    
    session = SessionLocal()
    try:
        # Check if RSS sources are seeded
        rss_count = session.query(RSSSource).count()
        if rss_count == 0:
            logger.info("Seeding default RSS feeds...")
            for feed in DEFAULT_RSS_FEEDS:
                source = RSSSource(
                    name=feed["name"],
                    url=feed["url"],
                    category=feed["category"],
                    enabled=feed["enabled"]
                )
                session.add(source)
            session.commit()
            logger.info("Default RSS feeds successfully seeded.")
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to seed initial database: {e}", exc_info=True)
    finally:
        session.close()

def get_db():
    """Dependency / context manager for db sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

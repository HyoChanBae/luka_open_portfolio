import snowflake.sqlalchemy  # noqa: F401  Register the Snowflake dialect

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import DATABASE_URL, SNOWFLAKE_CONNECT_ARGS


if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL이 없습니다. .env Snowflake 설정을 확인하세요.")

engine = create_engine(DATABASE_URL, connect_args=SNOWFLAKE_CONNECT_ARGS)
SessionLocal = sessionmaker(bind=engine)

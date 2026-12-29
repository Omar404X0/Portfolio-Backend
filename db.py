from sqlalchemy import Column, Integer, String, create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from pgvector.sqlalchemy import Vector
import os 
from dotenv import load_dotenv
load_dotenv()

eng = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
SessionLocal = sessionmaker(bind=eng)


class Base(DeclarativeBase):
    pass


class Chunks(Base):
    __tablename__ = 'chunks'
    id = Column(Integer, primary_key=True)
    content = Column(String, nullable=False)
    emp = Column(Vector(1024), nullable=False)


if __name__ == '__main__':
    with eng.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    print("Database is ready")
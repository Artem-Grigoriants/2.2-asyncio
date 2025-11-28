"""Импорт модулей"""
import os

from sqlalchemy import String, Text
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

"""Настройка подключений"""
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "aeg19802402")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "postgres")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")

"""Определение строки подключения (DSN)"""
# Добавляем ?ssl=disable в конец строки
PG_DSN = f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}?ssl=disable"

"""Создание движка и сессий"""
engine = create_async_engine(PG_DSN, connect_args={"ssl": False})
Session = async_sessionmaker(engine, expire_on_commit=False)

"""Определение базового класса и модели"""
class Base(DeclarativeBase, AsyncAttrs):
    pass


class SwapiPeople(Base):
    __tablename__ = "swapi_people"

    id: Mapped[int] = mapped_column(primary_key=True)
    birth_year: Mapped[str] = mapped_column(String(100))
    eye_color: Mapped[str] = mapped_column(String(50))
    films: Mapped[str] = mapped_column(Text)
    gender: Mapped[str] = mapped_column(String(50))
    hair_color: Mapped[str] = mapped_column(String(50))
    height: Mapped[str] = mapped_column(String(50))
    homeworld: Mapped[str] = mapped_column(String(50))
    mass: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(50))
    skin_color: Mapped[str] = mapped_column(String(50))
    species: Mapped[str] = mapped_column(Text)
    starships: Mapped[str] = mapped_column(Text)
    vehicles: Mapped[str] = mapped_column(Text)

"""Инициализация базы данных"""
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

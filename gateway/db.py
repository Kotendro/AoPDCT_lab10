from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Purchase(Base):
    __tablename__ = "purchase"

    id: Mapped[str] = mapped_column(primary_key=True)  # уникальный id
    user_id: Mapped[int] = mapped_column()
    ticket_id: Mapped[int] = mapped_column()
    amount: Mapped[int] = mapped_column()
    status: Mapped[str] = mapped_column()  # started / ticket_reserved / done / cancelled


DIR = Path(__file__).parent / "data"
DIR.mkdir(exist_ok=True)
engine = create_engine("sqlite:///data/data.db", echo=True)


@contextmanager
def get_session() -> Generator[Session]:
    if not engine:
        raise ValueError("engine missing")
    with Session(engine) as session:
        try:
            yield session
        except:
            session.rollback()
            raise


# не пересоздаем,
# в ней должны сохраняться незавершенные покупки после падения.
Base.metadata.create_all(engine)

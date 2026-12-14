from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Ticket(Base):
    __tablename__ = "ticket"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_name: Mapped[str] = mapped_column()
    quantity: Mapped[int] = mapped_column()


class Reservation(Base):
    __tablename__ = "reservation"

    id: Mapped[str] = mapped_column(primary_key=True) # purchase_id
    ticket_id: Mapped[int] = mapped_column()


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


def seed():
    """Создаем БД по новой при вызове, заполняя даными"""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with get_session() as session:
        session.add_all(
            [
                Ticket(event_name="Concert", quantity=10),
                Ticket(event_name="Theatre", quantity=1),
            ]
        )
        session.commit()


# Импортируя файлик, мы создаем БД, заполняя даными.
seed()

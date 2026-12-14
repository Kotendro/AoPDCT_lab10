from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int] = mapped_column()


class Payment(Base):
    __tablename__ = "payment"

    id: Mapped[str] = mapped_column(primary_key=True) # purchase_id
    user_id: Mapped[int] = mapped_column()
    amount: Mapped[int] = mapped_column()
    status: Mapped[str] = mapped_column()  # charged / refunded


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
                User(balance=0),
                User(balance=1000),
            ]
        )
        session.commit()


# Импортируя файлик, мы создаем БД, заполняя даными.
seed()

from typing import cast

from db import Payment, User, get_session
from flask import Flask, request
from sqlalchemy import CursorResult, select, update

app = Flask(__name__)


@app.get("/balance/<int:user_id>")
def balance(user_id: int):
    with get_session() as session:
        statement = select(User).where(User.id == user_id)
        user: User | None = session.scalars(statement).one_or_none()

    if user is None:
        return {"status": "error", "message": "User not found"}, 404
    else:
        return {"balance": user.balance}, 200


@app.post("/debit")
def debit():
    data: dict = request.get_json()
    try:
        purchase_id = str(data["purchase_id"])
        user_id = int(data["user_id"])
        amount = int(data["amount"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Проверка на дубль
        payment: Payment | None = session.get(Payment, purchase_id)
        if payment is not None:
            return {"status": "success"}, 200

        statement = select(User).where(User.id == user_id)
        user: User | None = session.scalars(statement).one_or_none()
        if user is None:
            return {"status": "error", "message": "User not found"}, 404

        # Атомарная операция для избежания гонки
        stmt = (
            update(User)
            .where(User.id == user_id, User.balance >= amount)
            .values(balance=User.balance - amount)
        )
        res = session.execute(stmt)

        if cast(CursorResult, res).rowcount == 0: # Тут просто IDE жаловался на тип, поэтому явно привел
            return {"status": "error", "message": "Insufficient funds"}, 404

        session.add(
            Payment(id=purchase_id, user_id=user_id, amount=amount, status="charged")
        )
        session.commit()

    return {"status": "success"}, 200


@app.post("/refund")
def refund():
    data: dict = request.get_json()
    try:
        purchase_id = str(data["purchase_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Проверка на дубль
        payment: Payment | None = session.get(Payment, purchase_id)
        if payment is None or payment.status == "refunded":
            return {"status": "success"}, 200

        statement = select(User).where(User.id == payment.user_id)
        user: User | None = session.scalars(statement).one_or_none()
        if user is None:
            return {"status": "error", "message": "User not found"}, 404

        user.balance += payment.amount
        payment.status = "refunded"
        session.commit()

    return {"status": "success"}, 200


@app.post("/credit")
def credit():
    data: dict = request.get_json()
    try:
        user_id = int(data["user_id"])
        amount = int(data["amount"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        statement = select(User).where(User.id == user_id)
        user: User | None = session.scalars(statement).one_or_none()
        if user is None:
            return {"status": "error", "message": "User not found"}, 404

        user.balance += amount
        session.commit()

    return {"status": "success"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001, debug=False)

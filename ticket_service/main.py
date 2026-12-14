from typing import cast

from db import Reservation, Ticket, get_session
from flask import Flask, jsonify, request
from sqlalchemy import CursorResult, select, update

app = Flask(__name__)


@app.get("/available")
def available():
    with get_session() as session:
        statement = select(Ticket.id, Ticket.event_name, Ticket.quantity)
        tickets = session.execute(statement).all()

        return jsonify(
            [
                {"id": row.id, "event_name": row.event_name, "quantity": row.quantity}
                for row in tickets
            ]
        ), 200


@app.post("/buy")
def buy():
    data: dict = request.get_json()
    try:
        purchase_id = str(data["purchase_id"])
        ticket_id = int(data["ticket_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Проверка на дубль
        if session.get(Reservation, purchase_id) is not None:
            return {"status": "success"}, 200

        # Атомарная операция для избежания гонки
        stmt = (
            update(Ticket)
            .where(Ticket.id == ticket_id, Ticket.quantity > 0)
            .values(quantity=Ticket.quantity - 1)
        )
        res = session.execute(stmt)

        if cast(CursorResult, res).rowcount == 0:  # Тут просто IDE жаловался на тип, поэтому явно привел
            return {"status": "error", "message": "Sold out"}, 404

        session.add(Reservation(id=purchase_id, ticket_id=ticket_id))
        session.commit()

    return {"status": "success"}, 200


@app.post("/cancel")
def cancel():
    data: dict = request.get_json()
    try:
        purchase_id = str(data["purchase_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Проверка на дубль
        reservation: Reservation | None = session.get(Reservation, purchase_id)
        if reservation is None:
            return {"status": "success"}, 200

        session.execute(
            update(Ticket)
            .where(Ticket.id == reservation.ticket_id)
            .values(quantity=Ticket.quantity + 1)
        )
        session.delete(reservation)
        session.commit()

    return {"status": "success"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8002, debug=False)

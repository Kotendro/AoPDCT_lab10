from db import Ticket, get_session
from flask import Flask, jsonify, request
from sqlalchemy import select, update

app = Flask(__name__)


@app.get("/available")
def available():
    with get_session() as session:
        statement = select(Ticket.event_name, Ticket.quantity)
        tickets = session.execute(statement).all()

        return jsonify(
            [
                {"event_name": row.event_name, "quantity": row.quantity}
                for row in tickets
            ]
        ), 200


@app.post("/buy")
def buy():
    data: dict = request.get_json()
    try:
        ticket_id = int(data["ticket_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Атомарная операция для избежания гонки
        stmt = (
            update(Ticket)
            .where(Ticket.id == ticket_id, Ticket.quantity > 0)
            .values(quantity=Ticket.quantity - 1)
        )
        res = session.execute(stmt).first()
        session.commit()

        if res is None:
            return {"status": "error", "message": "Sold out"}, 404

    return {"status": "success"}, 200


@app.post("/return")
def return_():
    data: dict = request.get_json()
    try:
        ticket_id = int(data["ticket_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    with get_session() as session:
        # Атомарная операция для избежания гонки
        stmt = (
            update(Ticket)
            .where(Ticket.id == ticket_id)
            .values(quantity=Ticket.quantity + 1)
        )
        res = session.execute(stmt).first()
        session.commit()

        if res is None:
            return {"status": "error", "message": "Ticket not found"}, 404

    return {"status": "success"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8002, debug=True)

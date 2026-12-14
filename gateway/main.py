import uuid

import requests
from db import Purchase, get_session
from flask import Flask, request
from sqlalchemy import select, update

app = Flask(__name__)

TICKET_SERVICE_URL__BUY = "http://ticket:8002/buy"
TICKET_SERVICE_URL__CANCEL = "http://ticket:8002/cancel"

WALLET_SERVICE_URL__DEBIT = "http://wallet:8001/debit"
WALLET_SERVICE_URL__REFUND = "http://wallet:8001/refund"

TICKET_PRICE = 200


def set_status(purchase_id: str, status: str):
    with get_session() as session:
        session.execute(
            update(Purchase).where(Purchase.id == purchase_id).values(status=status)
        )
        session.commit()


@app.post("/purchase")
def purchase():

    data: dict = request.get_json()
    try:
        user_id = int(data["user_id"])
        ticket_id = int(data["ticket_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    # Создаем уникальную покупку
    purchase_id = str(uuid.uuid4())
    with get_session() as session:
        session.add(
            Purchase(
                id=purchase_id,
                user_id=user_id,
                ticket_id=ticket_id,
                amount=TICKET_PRICE,
                status="started",
            )
        )
        session.commit()

    # Пытаемся купить билет у ticket_service
    buy_payload = {"purchase_id": purchase_id, "ticket_id": ticket_id}
    buy_res = None
    for _ in range(2):
        try:
            buy_res = requests.post(
                TICKET_SERVICE_URL__BUY, json=buy_payload, timeout=2
            )
            break
        except requests.RequestException:
            pass

    if buy_res is None:  # ticket_service не ответил
        try:
            requests.post(
                TICKET_SERVICE_URL__CANCEL,
                json={"purchase_id": purchase_id},
                timeout=2,
            )
            set_status(purchase_id, "cancelled")
        except requests.RequestException:
            pass
        return {"status": "error", "message": "Ticket is unavailable"}, 504

    if buy_res.status_code == 200:
        set_status(purchase_id, "ticket_reserved")

        # Пытаемся списать деньги у wallet_service
        debit_payload = {
            "purchase_id": purchase_id,
            "user_id": user_id,
            "amount": TICKET_PRICE,
        }
        debit_res = None
        for _ in range(2):
            try:
                debit_res = requests.post(
                    WALLET_SERVICE_URL__DEBIT, json=debit_payload, timeout=2
                )
                break
            except requests.RequestException:
                pass

        if debit_res is None:  # wallet_service не ответил
            refund_ok = False
            cancel_ok = False

            try:
                r = requests.post(
                    WALLET_SERVICE_URL__REFUND,
                    json={"purchase_id": purchase_id},
                    timeout=2,
                )
                refund_ok = r.status_code == 200
            except requests.RequestException:
                pass

            try:
                r = requests.post(
                    TICKET_SERVICE_URL__CANCEL,
                    json={"purchase_id": purchase_id},
                    timeout=2,
                )
                cancel_ok = r.status_code == 200
            except requests.RequestException:
                pass

            if refund_ok and cancel_ok:
                set_status(purchase_id, "cancelled")

            return {"status": "error", "message": "Wallet is unavailable"}, 504

        if debit_res.status_code == 200:
            set_status(purchase_id, "done")
            return {"message": "Ticket purchased!"}, 200
        else:  # Денег не хватило
            requests.post(TICKET_SERVICE_URL__CANCEL, json={"purchase_id": purchase_id})
            set_status(purchase_id, "cancelled")
            return debit_res.json(), debit_res.status_code
    else:  # ticket_service ошибка
        set_status(purchase_id, "cancelled")
        return buy_res.json(), buy_res.status_code


def recover():
    """Компенсируем покупки, не завершенные до падения Gateway"""
    with get_session() as session:
        statement = select(Purchase).where(
            Purchase.status.not_in(["done", "cancelled"])
        )
        purchases = session.scalars(statement).all()

    for purchase in purchases:
        refund_ok = False
        cancel_ok = False

        try:
            r = requests.post(
                WALLET_SERVICE_URL__REFUND,
                json={"purchase_id": purchase.id},
                timeout=2,
            )
            refund_ok = r.status_code == 200
        except requests.RequestException:
            pass

        try:
            r = requests.post(
                TICKET_SERVICE_URL__CANCEL,
                json={"purchase_id": purchase.id},
                timeout=2,
            )
            cancel_ok = r.status_code == 200
        except requests.RequestException:
            pass

        if refund_ok and cancel_ok:
            set_status(purchase.id, "cancelled")


if __name__ == "__main__":
    recover()
    app.run(host="0.0.0.0", port=8003, debug=False)

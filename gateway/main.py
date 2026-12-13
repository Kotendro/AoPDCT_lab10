import requests
from flask import Flask, request

app = Flask(__name__)

TICKET_SERVICE_URL__BUY = "http://ticket:8002/buy"
TICKET_SERVICE_URL__RETURN = "http://ticket:8002/return"

WALLET_SERVICE_URL__DEBIT = "http://wallet:8001/debit"

TICKET_PRICE = 200

@app.post("/purchase")
def purchase():

    data: dict = request.get_json()
    try:
        user_id = int(data["user_id"])
        ticket_id = int(data["ticket_id"])
    except:
        return {"status": "error", "message": "Incorrect data"}, 404

    buy_payload = {"ticket_id": ticket_id}
    buy_res = requests.post(TICKET_SERVICE_URL__BUY, json=buy_payload)
    if buy_res.status_code == 200:
        
        debit_payload = {"user_id": user_id, "amount": TICKET_PRICE}
        debit_ret = requests.post(WALLET_SERVICE_URL__DEBIT, json=debit_payload)
        if debit_ret.status_code == 200:
            return {"message": "Ticket purchased!"}, 200
        else:
            requests.post(TICKET_SERVICE_URL__RETURN, json=data)
            return debit_ret.json(), debit_ret.status_code
    else:
        return buy_res.json(), buy_res.status_code
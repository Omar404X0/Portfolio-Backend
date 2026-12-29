from dotenv import load_dotenv
from db import Chunks, SessionLocal
from pdf import pdf
import os
import requests

load_dotenv()
ACCOUNT_ID = os.environ['CF_ACCOUNT_ID']
TOKEN = os.environ['CF_API_TOKEN']

url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/@cf/baai/bge-m3"
headers = {"Authorization": f"Bearer {TOKEN}"}


def send_req(text):
    req = requests.post(url, headers=headers, json={'text': [text]}, timeout=20)
    req.raise_for_status()
    return req.json()["result"]["data"][0]


if __name__ == "__main__":
    parts = pdf()

    with SessionLocal() as session:
        session.query(Chunks).delete()
        for part in parts:
            row = Chunks(content=part, emp=send_req(part))
            session.add(row)
        session.commit()

    print("Done", len(parts))
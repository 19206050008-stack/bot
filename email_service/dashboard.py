from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from email_service.db import get_db
import uvicorn
from pathlib import Path

app = FastAPI()

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@app.get("/", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/active-emails")
async def get_active_emails():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT address, expires_at FROM active_emails")
    rows = cursor.fetchall()
    conn.close()
    return [{"address": r["address"], "expires_at": r["expires_at"]} for r in rows]

@app.get("/api/messages")
async def get_messages(email: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM messages WHERE recipient = ? ORDER BY received_at DESC", (email.lower(),))
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "sender": r["sender"],
            "recipient": r["recipient"],
            "subject": r["subject"],
            "body": r["body"],
            "received_at": r["received_at"]
        } for r in rows
    ]

def start_dashboard():
    print("[FastAPI] Web Dashboard starting on port 3000...")
    uvicorn.run(app, host="0.0.0.0", port=3000)

if __name__ == "__main__":
    start_dashboard()

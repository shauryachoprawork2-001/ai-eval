import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

load_dotenv()

from . import agent, db  # noqa: E402

app = FastAPI(title="Customer Support Agent")
db.init_db()

# Kept in memory: restarting the server logs everyone out.
SESSIONS = {}


class Login(BaseModel):
    customer_id: int


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


def get_model():
    try:
        return agent.make_model()
    except RuntimeError as e:
        raise HTTPException(503, str(e))


def session(x_session: str = Header()):
    if x_session not in SESSIONS:
        raise HTTPException(401, "Please log in again.")
    return SESSIONS[x_session]


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent.parent / "static" / "index.html")


@app.get("/customers")
def list_customers():
    return db.customers()


@app.post("/login")
def login(body: Login):
    # DEMO ONLY: no password. Use real authentication before any real use.
    if body.customer_id not in {c["id"] for c in db.customers()}:
        raise HTTPException(404, "Unknown customer")
    token = secrets.token_urlsafe(24)
    SESSIONS[token] = {"customer_id": body.customer_id, "history": []}
    return {"token": token}


@app.post("/chat")
def chat(body: Chat, s=Depends(session), model=Depends(get_model)):
    result = agent.answer(model, s["customer_id"], s["history"], body.message)
    if not result.get("blocked"):
        s["history"] += [{"role": "user", "content": body.message},
                         {"role": "assistant", "content": result["reply"]}]
        del s["history"][:-12]  # sliding window memory
    return result

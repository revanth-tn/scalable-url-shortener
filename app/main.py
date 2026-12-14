import secrets
import string

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="Scalable URL Shortener")

# Temporary in-memory storage (replaced by PostgreSQL + Redis in later steps)
links: dict[str, str] = {}   # code -> long URL
clicks: dict[str, int] = {}  # code -> number of clicks


ALPHABET = string.ascii_letters + string.digits  # 62 characters
CODE_LENGTH = 7

class ShortenRequest(BaseModel):
    url: HttpUrl

class ShortenResponse(BaseModel):
    code: str
    short_url: str

def new_code() -> str:
    """Generate a random 7-character code that is not already used."""
    while True:
        code = ""
        for i in range(CODE_LENGTH):
            random_char = secrets.choice(ALPHABET)
            code = code +random_char

        if code in links:
            continue

        return code


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(request: ShortenRequest) -> ShortenResponse:
    code = new_code()
    links[code] = str(request.url)
    clicks[code] = 0
    return ShortenResponse(code=code, short_url=f"http://localhost:8000/{code}")


@app.get("/stats/{code}")
def stats(code: str) -> dict:
    if code not in links:
        raise HTTPException(status_code=404, detail="Short link not found")
    return {"code": code, "url": links[code], "clicks": clicks[code]}


@app.get("/{code}")
def redirect(code: str) -> RedirectResponse:
    long_url = links.get(code)
    if long_url is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    clicks[code] += 1
    return RedirectResponse(url=long_url, status_code=302)
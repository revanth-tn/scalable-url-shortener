import os 
import secrets
import string
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

from app.cache import CACHE_TTL_SECONDS, cache

from app.db import pool

ALPHABET = string.ascii_letters + string.digits  # 62 characters
CODE_LENGTH = 7
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

@asynccontextmanager
async def lifespan(app:FastAPI):
    pool.open()
    yield
    pool.close()

app = FastAPI(title="Scalable URL Shortener", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl

class ShortenResponse(BaseModel):
    code: str
    short_url: str

def random_code() -> str:
    """Generate a random 7-character code that is not already used."""
    code=""
    for i in range(CODE_LENGTH):
        random_char=secrets.choice(ALPHABET)
        code = code+random_char
    return code 


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(request: ShortenRequest) -> ShortenResponse:
    with pool.connection() as conn:
        while True:
            code = random_code()
            row = conn.execute(
                "INSERT INTO links (code, long_url) VALUES (%s, %s) "
                "ON CONFLICT (code) DO NOTHING RETURNING code",
                (code, str(request.url)),
            ).fetchone()
            if row is not None:         
                break                    
    return ShortenResponse(code=code, short_url=f"{BASE_URL}/{code}")   

@app.get("/stats/{code}")
def stats(code: str) -> dict:
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT long_url, clicks FROM links WHERE code = %s", (code,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    long_url, clicks = row
    pending = int(cache.get(f"clicks:{code}") or 0)
    return {"code": code, "url": long_url, "clicks": clicks + pending}


@app.get("/{code}")
def redirect(code: str) -> RedirectResponse:
    long_url = cache.get(f"url:{code}")                

    with pool.connection() as conn:
        if long_url is None:                           
            row = conn.execute(
                "SELECT long_url FROM links WHERE code = %s", (code,)
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Short link not found")
            long_url = row[0]
            cache.set(f"url:{code}", long_url, ex=CACHE_TTL_SECONDS) 

        cache.incr(f"clicks:{code}")

    return RedirectResponse(url=long_url, status_code=302)



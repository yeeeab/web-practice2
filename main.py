from fastapi import FastAPI, Request, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict
import random
import time

app = FastAPI(
    title="Gacha API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

char_data: Dict[int, dict] = {}
my_char_data: Dict[int, dict] = {}

char_id_seq: int = 1
my_char_id_seq: int = 1


def make_resp(data, status_code: int = 200):
    status_text = "success" if status_code < 400 else "error"
    return JSONResponse(
        status_code=status_code,
        content={
            "status": status_text,
            "data": data,
        }
    )


@app.middleware("http")
async def log_req(request: Request, call_next):
    start = time.time()
    print(f"[REQ] {request.method} {request.url.path}")

    try:
        resp = await call_next(request)
    except Exception as e:
        print("[ERROR]", e)
        return make_resp(None, 500)

    elapsed = time.time() - start
    resp.headers["X-Time"] = str(round(elapsed, 4))
    return resp


class CharCreate(BaseModel):
    name: str
    rarity: Optional[str] = "N"


class CharNameUpdate(BaseModel):
    name: Optional[str] = None


class FavUpdate(BaseModel):
    favorite: Optional[bool] = None


# POST

@app.post("/gacha/draw")
def draw_gacha(count: int = Query(1, ge=1, le=10)):
    if not char_data:
        return make_resp(None, 503)

    if count > 10:
        return make_resp(None, 500)

    global my_char_id_seq
    pool = list(char_data.values())
    result = []

    for _ in range(count):
        base = random.choice(pool)
        my_char = {
            "owned_id": my_char_id_seq,
            "char_id": base["id"],
            "name": base["name"],
            "rarity": base["rarity"],
            "favorite": False,
        }
        my_char_data[my_char_id_seq] = my_char
        result.append(my_char)
        my_char_id_seq += 1

    return make_resp(result, 200)


@app.post("/characters")
def add_char(body: CharCreate):
    global char_id_seq

    if not body.name.strip():
        return make_resp(None, 400)

    c = {
        "id": char_id_seq,
        "name": body.name,
        "rarity": body.rarity,
    }
    char_data[char_id_seq] = c
    char_id_seq += 1

    return make_resp(c, 201)


# GET

@app.get("/characters")
def get_chars():
    return make_resp(list(char_data.values()), 200)


@app.get("/owned")
def get_my_chars():
    return make_resp(list(my_char_data.values()), 200)


# PUT

@app.put("/characters/{char_id}")
def update_char_name(char_id: int, body: CharNameUpdate):
    c = char_data.get(char_id)
    if not c:
        return make_resp(None, 404)

    if body.name is None or body.name == "":
        return make_resp(None, 400)

    c["name"] = body.name
    return make_resp(c, 200)


@app.put("/owned/{owned_id}")
def update_my_fav(owned_id: int, body: FavUpdate):
    c = my_char_data.get(owned_id)
    if not c:
        return make_resp(None, 404)

    if body.favorite is None:
        return make_resp(None, 400)

    c["favorite"] = body.favorite
    return make_resp(c, 200)


# DELETE

@app.delete("/characters/{char_id}")
def delete_char(char_id: int):
    c = char_data.pop(char_id, None)
    if not c:
        return make_resp(None, 404)
    return make_resp(c, 200)


@app.delete("/owned/{owned_id}")
def delete_my_char(owned_id: int):
    c = my_char_data.pop(owned_id, None)
    if not c:
        return make_resp(None, 404)
    return make_resp(c, 200)

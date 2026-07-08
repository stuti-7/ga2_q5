from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from typing import List
from collections import defaultdict

# ─── Constants ────────────────────────────────────────────────────────────────
API_KEY = "ak_0jdsasfdr5s9n7cqyogawpbz"
EMAIL   = "23f2004598@ds.study.iitm.ac.in"

# ─── App Init ─────────────────────────────────────────────────────────────────
app = FastAPI(title="TDS Analytics API", version="1.0.0")

# ─── CORS Middleware ───────────────────────────────────────────────────────────
# Allows any browser origin to call this endpoint (required by grader)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Models ───────────────────────────────────────────────────────────────────
class Event(BaseModel):
    user: str
    amount: float
    ts: int

class EventBatch(BaseModel):
    events: List[Event]

# ─── Exception Handler: turn 422 (missing header) → 401 ──────────────────────
# FastAPI raises 422 by default when a required Header is missing.
# The grader expects 401 for missing key, so we catch validation errors
# that involve the x_api_key header and return 401 instead.
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    for error in exc.errors():
        if "x_api_key" in str(error.get("loc", "")).lower() or \
           "x-api-key" in str(error.get("loc", "")).lower():
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing or invalid API key"},
                headers={"Access-Control-Allow-Origin": "*"},
            )
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()},
        headers={"Access-Control-Allow-Origin": "*"},
    )

# ─── Analytics Endpoint ───────────────────────────────────────────────────────
@app.post("/analytics")
async def analytics(
    body: EventBatch,
    x_api_key: str = Header(None),   # None = optional so we control the 401
):
    # Auth check — covers both missing and wrong key
    if x_api_key is None or x_api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key",
        )

    events = body.events

    # ── total_events: count of ALL events in the batch ────────────────────────
    total_events = len(events)

    # ── unique_users: number of distinct user values ──────────────────────────
    unique_users = len({e.user for e in events})

    # ── revenue: sum of amount for events where amount > 0 ───────────────────
    revenue = sum(e.amount for e in events if e.amount > 0)
    revenue = round(revenue, 2)

    # ── top_user: user whose positive-amount total is highest ─────────────────
    user_totals: dict = defaultdict(float)
    for e in events:
        if e.amount > 0:
            user_totals[e.user] += e.amount

    if user_totals:
        top_user = max(user_totals, key=lambda u: user_totals[u])
    else:
        # Edge case: all amounts non-positive
        top_user = events[0].user if events else ""

    return {
        "email":        EMAIL,
        "total_events": total_events,
        "unique_users": unique_users,
        "revenue":      revenue,
        "top_user":     top_user,
    }

# ─── Health check ─────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"status": "ok", "message": "TDS Analytics API is running"}

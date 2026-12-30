"""Local educational orders API; prices are integer cents."""
from contextlib import asynccontextmanager, closing
from enum import Enum
from pathlib import Path
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field

class OrderStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    shipped = "shipped"
    cancelled = "cancelled"

class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    product: str = Field(min_length=1, max_length=100)
    quantity: int = Field(strict=True, ge=1, le=100)
    unit_price_cents: int = Field(strict=True, ge=1, le=1_000_000)

class OrderResponse(OrderCreate):
    id: int
    total_cents: int
    status: OrderStatus

class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity: int = Field(strict=True, ge=1, le=100)

class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: OrderStatus

TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"shipped", "cancelled"},
    "shipped": set(),
    "cancelled": set(),
}

def create_app(database: str | Path) -> FastAPI:
    database = str(database)

    def connect():
        connection = sqlite3.connect(database, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        with closing(connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 100),
                unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents BETWEEN 1 AND 1000000),
                status TEXT NOT NULL CHECK(status IN ('pending','confirmed','shipped','cancelled'))
            )""")
        yield

    app = FastAPI(title="Orders QA Demo", version="0.1.0", lifespan=lifespan)

    def read_order(db, order_id):
        row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Order not found")
        return dict(row)

    def response(row):
        return OrderResponse(**row, total_cents=row["quantity"] * row["unit_price_cents"])

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/orders", response_model=OrderResponse, status_code=201)
    def create_order(order: OrderCreate):
        with closing(connect()) as db, db:
            cursor = db.execute(
                "INSERT INTO orders(product, quantity, unit_price_cents, status) VALUES (?, ?, ?, 'pending')",
                (order.product, order.quantity, order.unit_price_cents),
            )
            return response(read_order(db, cursor.lastrowid))

    @app.get("/orders", response_model=list[OrderResponse])
    def list_orders():
        with closing(connect()) as db:
            return [response(dict(row)) for row in db.execute("SELECT * FROM orders ORDER BY id")]

    @app.get("/orders/{order_id}", response_model=OrderResponse)
    def get_order(order_id: int):
        with closing(connect()) as db:
            return response(read_order(db, order_id))

    @app.patch("/orders/{order_id}", response_model=OrderResponse)
    def update_order(order_id: int, update: OrderUpdate):
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = read_order(db, order_id)
            if row["status"] != "pending":
                raise HTTPException(status_code=409, detail="Only pending orders can be edited")
            db.execute("UPDATE orders SET quantity = ? WHERE id = ?", (update.quantity, order_id))
            return response(read_order(db, order_id))

    @app.patch("/orders/{order_id}/status", response_model=OrderResponse)
    def update_status(order_id: int, update: StatusUpdate):
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = read_order(db, order_id)
            if update.status.value not in TRANSITIONS[row["status"]]:
                raise HTTPException(status_code=409, detail="Invalid status transition")
            db.execute("UPDATE orders SET status = ? WHERE id = ?", (update.status.value, order_id))
            return response(read_order(db, order_id))

    @app.delete("/orders/{order_id}", status_code=204)
    def delete_order(order_id: int):
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = read_order(db, order_id)
            if row["status"] != "pending":
                raise HTTPException(status_code=409, detail="Only pending orders can be deleted")
            db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app

app = create_app(os.environ.get("ORDERS_DB_PATH", "orders.sqlite3"))

from datetime import datetime, timezone
from uuid import uuid4
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Header, Query, status
from pydantic import BaseModel, Field
from typing import List, Optional


class ProductIn(BaseModel):
    name: str = Field(min_length = 1, max_length = 225)
    price: int = Field(gt=0)
    
class ProductOut(ProductIn):
    id: str
    created_at: datetime

class Pagination(BaseModel):
    page: int = Field(1, ge=1)
    limit: int = Field(10, ge=1, le=100)
    sort: str | None = None
    
app = FastAPI()

@app.get("/hello/{name}", tags=['Status'])
def hello(name: str, shout: bool = Query(False), user_agent: str | None = Header(None)):
    return f"Hallo My Name is {name} and my shout is {shout}"

@app.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED, tags=['Products'])
def create_product(p: ProductIn):
    now = datetime.now(timezone.utc)
    dict_product_in = p.model_dump()
    return ProductOut(id=str(uuid4()), created_at=now, **dict_product_in)

def get_pagination(
        page: int  = Query(1, ge=1),
        limit: int  = Query(1, ge=1, le=100),
        sort: str | None = None
) -> Pagination:
    return Pagination(page=page, limit=limit, sort=sort)

FAKE = [
    {"id": i, "name": f"item-{i}"} for i in range(1, 101)
]

@app.get("/products-items",tags=['Products'])
def list_items(p: Pagination = Depends(get_pagination)):
    start = (p.page - 1) * p.limit
    end = start + p.limit
    data = FAKE[start:end]
    meta = {
        "page": p.page,
        "limit": p.limit,
        "total": len(FAKE)
    }
    return{"data": data, "meta": meta}

if __name__ == '__main__':
    uvicorn.run(
        "main:app", host="0.0.0.0", port=32112
    )
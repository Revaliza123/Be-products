from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime

class ItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    price: int
    stok: int
    stok_thinning: int
    status: bool
    satuan: Optional[str] = None

class ItemCreate(ItemBase):
    pass

class ItemUpdate(BaseModel):
    id: UUID 
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    stok: Optional[int] = None
    stok_thinning: Optional[int] = None
    satuan: Optional[str] = None
    status: Optional[bool] = None

class Item(ItemBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PaginationRequest(BaseModel):
    page: int = 1
    size: int = 10
    order: str = "DESC"
    orderBy: Optional[str] = None
    search: Optional[str] = None
    searchBy: Optional[List[str]] = None

class ProductListResponse(BaseModel):
    data: List[Item]
    metaData: dict
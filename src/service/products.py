from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
import uuid
from datetime import datetime
from typing import Optional, List

from database.database import get_db
from models.models import ItemDB
from schemas.products import Item, ItemCreate, ItemUpdate, ProductListResponse, PaginationRequest

router = APIRouter(prefix="/products", tags=['Products'])

@router.post("/create", response_model=Item)
async def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    db_item = ItemDB(
        id=uuid.uuid4(),
        name=item.name,
        description=item.description,
        category=item.category,
        price=item.price,
        stok=item.stok,
        stok_thinning=item.stok_thinning,
        status=item.status,
        satuan=item.satuan,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@router.get("/get-one", response_model=Item)
async def read_item(id: uuid.UUID, db: Session = Depends(get_db)):
    item = db.query(ItemDB).filter(ItemDB.id == id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@router.put("/update", response_model=Item)
async def update_item(item: ItemUpdate, db: Session = Depends(get_db)):
    db_item = db.query(ItemDB).filter(ItemDB.id == item.id).first()
    if db_item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    
    update_data = item.model_dump(exclude_unset=True, exclude={'id'})
    for field, value in update_data.items():
        setattr(db_item, field, value)
    
    db_item.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_item)
    return db_item

@router.delete("/delete")
async def delete_item(id: uuid.UUID, db: Session = Depends(get_db)):
    db_item = db.query(ItemDB).filter(ItemDB.id == id).first()
    if db_item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(db_item)
    db.commit()
    return {"message": "Item deleted"}

@router.post("/get-all", response_model=ProductListResponse)
async def read_all_items(
    pagination: PaginationRequest,
    db: Session = Depends(get_db)
):
    from sqlalchemy import or_
    
    query = db.query(ItemDB)
    
    # Search functionality
    if pagination.search and pagination.searchBy:
        search_conditions = []
        search_term = f"%{pagination.search}%"
        
        for field in pagination.searchBy:
            if field == "name":
                search_conditions.append(ItemDB.name.ilike(search_term))
            elif field == "description":
                search_conditions.append(ItemDB.description.ilike(search_term))
            elif field == "category":
                search_conditions.append(ItemDB.category.ilike(search_term))
        
        if search_conditions:
            query = query.filter(or_(*search_conditions))
    
    # Order by functionality
    order_by_field = None
    if pagination.orderBy == "name":
        order_by_field = ItemDB.name
    elif pagination.orderBy == "created_at":
        order_by_field = ItemDB.created_at
    elif pagination.orderBy == "updated_at":
        order_by_field = ItemDB.updated_at
    elif pagination.orderBy == "price":
        order_by_field = ItemDB.price
    elif pagination.orderBy == "stok":
        order_by_field = ItemDB.stok
    elif pagination.orderBy == "category":
        order_by_field = ItemDB.category
    
    if order_by_field:
        if pagination.order == "DESC":
            query = query.order_by(order_by_field.desc())
        else:
            query = query.order_by(order_by_field.asc())
    else:
        query = query.order_by(ItemDB.created_at.desc())
    
    # Pagination
    total_items = query.count()
    start = (pagination.page - 1) * pagination.size
    items = query.offset(start).limit(pagination.size).all()
    
    # Metadata
    metaData = {
        "page": pagination.page,
        "size": pagination.size,
        "total": total_items,
        "pages": (total_items + pagination.size - 1) // pagination.size,
        "order": pagination.order,
        "orderBy": pagination.orderBy,
        "search": pagination.search,
        "searchBy": pagination.searchBy,
        "has_next": pagination.page < ((total_items + pagination.size - 1) // pagination.size),
        "has_prev": pagination.page > 1
    }   
    
    return ProductListResponse(data=items, metaData=metaData)
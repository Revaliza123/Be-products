# users.py
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
import uuid
from typing import Optional, List
from datetime import datetime, timedelta

from database.database import get_db
from models.models import UserDB
from schemas.users import (
    User, UserCreate, UserUpdate, UserListResponse, 
    UserPaginationRequest, UserOrderDirection, UserOrderByField,
    UserLogin, LoginResponse
)
from service.auth import (
    verify_password, 
    create_access_token, 
    get_password_hash,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    get_current_user,
    get_current_active_user
)

router = APIRouter(prefix="/users", tags=['Users'])

@router.post("/create", response_model=User)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    # Check if email already exists
    existing_user = db.query(UserDB).filter(UserDB.email == user.email).first()
    if existing_user:
        raise HTTPException(
            status_code=400, 
            detail="Email already registered"
        )
    
    # Check if phone already exists
    existing_phone = db.query(UserDB).filter(UserDB.phone == user.phone).first()
    if existing_phone:
        raise HTTPException(
            status_code=400,
            detail="Phone number already registered"
        )
    
    db_user = UserDB(
        id=uuid.uuid4(),
        name=user.name,
        email=user.email,
        phone=user.phone,
        password=get_password_hash(user.password),
        status=user.status,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    try:
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {str(e)}"
        )

@router.get("/get-one", response_model=User)
async def read_user(id: uuid.UUID, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.id == id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/update", response_model=User)
async def update_user(user: UserUpdate, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.id == user.id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_data = user.model_dump(exclude_unset=True, exclude={'id'})
    
    # Validasi phone number jika diupdate
    if 'phone' in update_data and update_data['phone'] != db_user.phone:
        existing_user = db.query(UserDB).filter(
            UserDB.phone == update_data['phone'],
            UserDB.id != user.id
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=400, 
                detail="Phone number already registered by another user"
            )
    
    # Validasi email jika diupdate
    if 'email' in update_data and update_data['email'] != db_user.email:
        existing_user = db.query(UserDB).filter(
            UserDB.email == update_data['email'],
            UserDB.id != user.id
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=400, 
                detail="Email already registered by another user"
            )
    
    # Hash password baru jika diupdate
    if 'password' in update_data and update_data['password']:
        update_data['password'] = get_password_hash(update_data['password'])
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db_user.updated_at = datetime.utcnow()
    
    try:
        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating user: {str(e)}"
        )

@router.delete("/delete")
async def delete_user(id: uuid.UUID, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.id == id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    try:
        db.delete(db_user)
        db.commit()
        return {"message": "User deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting user: {str(e)}"
        )

@router.post("/login", response_model=LoginResponse)
async def login_user(login_data: UserLogin, db: Session = Depends(get_db)):
    # Cari user by email
    user = db.query(UserDB).filter(UserDB.email == login_data.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Validasi password
    if not verify_password(login_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Validasi user status
    if not user.status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account"
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": str(user.id)},
        expires_delta=access_token_expires
    )
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user
    )

@router.get("/me", response_model=User)
async def read_users_me(current_user: UserDB = Depends(get_current_active_user)):
    return current_user

@router.post("/get-all", response_model=UserListResponse)
async def read_all_users(
    pagination: UserPaginationRequest,
    db: Session = Depends(get_db)
):
    from sqlalchemy import or_
    
    # Pisahkan query untuk count dan data
    count_query = db.query(UserDB)
    data_query = db.query(UserDB)
    
    # Handle search jika ada (apply ke kedua query)
    if pagination.search and pagination.searchBy:
        search_conditions = []
        search_term = f"%{pagination.search}%"
        
        for field in pagination.searchBy:
            if field == "name":
                search_conditions.append(UserDB.name.ilike(search_term))
            elif field == "email":
                search_conditions.append(UserDB.email.ilike(search_term))
        
        if search_conditions:
            count_query = count_query.filter(or_(*search_conditions))
            data_query = data_query.filter(or_(*search_conditions))
    
    # Hitung total users SEBELUM apply sorting
    total_users = count_query.count()
    
    # Handle sorting hanya untuk data query
    order_by_field = None
    if pagination.orderBy == UserOrderByField.NAME:
        order_by_field = UserDB.name
    elif pagination.orderBy == UserOrderByField.EMAIL:
        order_by_field = UserDB.email
    elif pagination.orderBy == UserOrderByField.CREATED_AT:
        order_by_field = UserDB.created_at
    
    # Apply order direction hanya untuk data query
    if order_by_field:
        if pagination.order == UserOrderDirection.DESC:
            data_query = data_query.order_by(order_by_field.desc())
        else:
            data_query = data_query.order_by(order_by_field.asc())
    else:
        # Default sorting by created_at descending
        data_query = data_query.order_by(UserDB.created_at.desc())
    
    # Apply pagination
    start = (pagination.page - 1) * pagination.size
    users = data_query.offset(start).limit(pagination.size).all()
    
    # Calculate pagination info dengan safety check
    total_pages = (total_users + pagination.size - 1) // pagination.size if pagination.size > 0 else 0
    has_next = pagination.page < total_pages if pagination.size > 0 else False
    has_prev = pagination.page > 1
    
    # Meta information
    metaData = {
        "page": pagination.page,
        "size": pagination.size,
        "total": total_users,
        "pages": total_pages,
        "order": pagination.order.value,
        "orderBy": pagination.orderBy.value,
        "search": pagination.search,
        "searchBy": pagination.searchBy,
        "has_next": has_next,
        "has_prev": has_prev
    }   
    
    return UserListResponse(data=users, metaData=metaData)
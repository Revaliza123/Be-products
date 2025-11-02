# schemas/users.py
from pydantic import BaseModel, Field, EmailStr, validator
from typing import List, Optional
from datetime import datetime
from enum import Enum
from uuid import UUID
import re

class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    status: bool = True
    phone: str = Field(..., min_length=1, max_length=20)

class UserCreate(UserBase):
    password: str = Field(..., min_length=1, max_length=100)

    @validator('phone')
    def validate_phone(cls, v):
        # Basic phone validation (optional)
        if not re.match(r'^[\d\s\-\+\(\)]+$', v):
            raise ValueError('Phone number contains invalid characters')
        return v

class UserUpdate(BaseModel):
    id: UUID
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=1, max_length=20)
    status: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=1, max_length=100)

    @validator('phone')
    def validate_phone(cls, v):
        if v is not None and not re.match(r'^[\d\s\-\+\(\)]+$', v):
            raise ValueError('Phone number contains invalid characters')
        return v

class User(UserBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=100)

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

class TokenData(BaseModel):
    email: str
    user_id: UUID

class UserOrderDirection(str, Enum):
    ASC = "ASC"
    DESC = "DESC"

class UserOrderByField(str, Enum):
    NAME = "name"
    EMAIL = "email"
    PHONE = "phone"
    STATUS = "status"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"

class UserPaginationRequest(BaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)
    order: UserOrderDirection = Field(default=UserOrderDirection.DESC)
    orderBy: UserOrderByField = Field(default=UserOrderByField.CREATED_AT)
    search: Optional[str] = None
    searchBy: Optional[List[str]] = Field(default=None)

class UserListResponse(BaseModel):
    data: List[User]
    metaData: dict

class MetaData(BaseModel):
    page: int
    size: int
    total: int
    totalPages: int
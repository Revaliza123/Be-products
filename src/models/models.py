import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Integer, UUID as SQLUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from database.database import Base

class ItemDB(Base):
    __tablename__ = "akbar_products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String(100), index=True, nullable=False)
    description = Column(String(500))
    category = Column(String(100))
    price = Column(Integer, nullable=False)  # int4
    stok = Column(Integer, nullable=False)   # int4
    stok_thinning = Column(Integer, nullable=False) 
    status = Column(Boolean, nullable=False)
    satuan = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow) 

class UserDB(Base):
    __tablename__ = "akbar_users"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)  # Added length limit
    email = Column(String(100), unique=True, nullable=False)  # Added length limit and unique
    phone = Column(String(20), unique=True, nullable=False)  # Added length limit
    password = Column(String(255), nullable=False)  # Added for password storage
    status = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
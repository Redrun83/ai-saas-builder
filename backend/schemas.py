from pydantic import BaseModel, EmailStr
from typing import Optional, List
import datetime

class OrganizationBase(BaseModel):
    name: str

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationRead(OrganizationBase):
    id: int
    created_at: datetime.datetime
    class Config:
        from_attributes = True

class UserBase(BaseModel):
    email: EmailStr
    is_active: Optional[bool] = True
    is_superuser: Optional[bool] = False

class UserCreate(UserBase):
    password: str

class UserRead(UserBase):
    id: int
    created_at: datetime.datetime
    class Config:
        from_attributes = True

class MembershipBase(BaseModel):
    user_id: int
    organization_id: int
    role: str = "member"

class MembershipCreate(MembershipBase):
    pass

class MembershipRead(MembershipBase):
    id: int
    created_at: datetime.datetime
    class Config:
        from_attributes = True

class EvidenceBase(BaseModel):
    filename: str
    path: str
    control_id: int
    uploaded_by: Optional[int] = None

class EvidenceCreate(EvidenceBase):
    pass

class EvidenceOut(EvidenceBase):
    id: int
    uploaded_at: datetime.datetime
    class Config:
        from_attributes = True

class ControlBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "pending"
    organization_id: Optional[int] = None

class ControlCreate(ControlBase):
    pass

class ControlRead(ControlBase):
    id: int
    evidences: List[EvidenceOut] = []
    class Config:
        from_attributes = True

class ScoreOut(BaseModel):
    total_controls: int
    passed_controls: int
    score: float

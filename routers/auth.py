from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session

from database.mysql import get_db
from database.models import User
from schemas.auth import UserRegister
from services.auth_service import hash_password
from schemas.auth import UserLogin
from services.auth_service import verify_password
from services.token_service import create_access_token
from core.dependencies import get_current_user

router=APIRouter()

@router.post("/register")
def register_user(request:UserRegister,db:Session= Depends(get_db)):
    existing_user=db.query(User).filter(User.email== request.email).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already Registered"
        )

    # Hash the password
    hashed_password=hash_password(request.password)

    new_user=User(
        email=request.email,
        hashed_password=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return{
        "message":"User Created Successfully",
        "user_id":new_user.id,
        "email":new_user.email
    }

@router.post("/login")
def login_user(request:UserLogin,db: Session= Depends(get_db)):
    user=db.query(User).filter(User.email == request.email).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    is_password_correct=verify_password(
        request.password,user.hashed_password
    )

    if not is_password_correct:
        raise HTTPException(
            status_code=404,
            detail="Invalid email or password"
        )

    #Generate jwt token
    access_token=create_access_token(
        data={"sub":str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

@router.get("/me")
def get_user_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "created_at": current_user.created_at
    }
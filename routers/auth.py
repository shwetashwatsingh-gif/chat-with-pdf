
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database.mysql import get_db
from datetime import datetime, timezone

from fastapi.security import HTTPAuthorizationCredentials

from database.models import RevokedToken, User
from schemas.auth import UserRegister, UserLogin
from services.auth_service import hash_password, verify_password
from services.token_service import create_access_token
from core.dependencies import bearer_scheme, get_current_user
from services.token_service import verify_access_token


router = APIRouter()


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(
    request: UserRegister,
    db: Session = Depends(get_db)
):
    try:
        # Check whether the email is already registered.
        existing_user = (
            db.query(User)
            .filter(User.email == request.email)
            .first()
        )

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered"
            )

        hashed_password = hash_password(request.password)

        new_user = User(
            email=request.email,
            hashed_password=hashed_password
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "message": "User created successfully",
            "user_id": new_user.id,
            "email": new_user.email
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        # Handles two registration requests arriving at nearly the same time.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        )


@router.post("/login")
def login_user(
    request: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        user = (
            db.query(User)
            .filter(User.email == request.email)
            .first()
        )

        # Use the same response for an unknown email and a wrong password.
        if not user or not verify_password(
            request.password,
            user.hashed_password
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        access_token = create_access_token(
            data={"sub": str(user.id)}
        )

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process login"
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process login"
        )


@router.get("/me")
def get_user_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "created_at": current_user.created_at
    }


@router.post("/logout")
def logout_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # get_current_user already validated the token, so it is safe to decode here.
    payload = verify_access_token(credentials.credentials)

    try:
        now = datetime.now(timezone.utc)

        # Drop blocklist rows for tokens that have expired on their own.
        db.query(RevokedToken).filter(
            RevokedToken.expires_at < now
        ).delete(synchronize_session=False)

        db.add(
            RevokedToken(
                jti=payload["jti"],
                expires_at=datetime.fromtimestamp(
                    payload["exp"], tz=timezone.utc
                )
            )
        )
        db.commit()

    except IntegrityError:
        # Token was already revoked by a concurrent request.
        db.rollback()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to log out"
        )

    return {"message": "Logged out successfully"}

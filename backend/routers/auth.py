from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from ..auth import authenticate_user, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginPayload(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(payload: LoginPayload):
    if not authenticate_user(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(payload.username)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def me(current_user: str = Depends(get_current_user)):
    return {"username": current_user}

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.player import Player
from app.models.player_badge import PlayerBadge
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str
    display_name: str
    country: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def get_current_player(
    authorization: str = Header(default=None),
    db: Session = Depends(get_db)
):
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization.replace("Bearer ", "").strip()

    try:
        payload = decode_access_token(token)
        player_id = int(payload["sub"])
    except Exception:
        return None

    return db.query(Player).filter(Player.id == player_id).first()


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    try:
        email = payload.email.lower().strip()
        username = payload.username.strip().lower()
        password = payload.password

        if len(password.strip()) < 6:
            return {
                "status": "error",
                "message": "Password must be at least 6 characters"
            }

        existing_email = db.query(Player).filter(Player.email == email).first()
        if existing_email:
            return {
                "status": "error",
                "message": "Email already registered"
            }

        existing_username = db.query(Player).filter(Player.username == username).first()
        if existing_username:
            return {
                "status": "error",
                "message": "Username already taken"
            }

        player = Player(
            email=email,
            username=username,
            password_hash=hash_password(password),
            display_name=payload.display_name.strip(),
            country=payload.country.strip(),
            total_xp=0,
            level=1,
            rank_title="Seeker"
        )

        db.add(player)
        db.commit()
        db.refresh(player)

        token = create_access_token(player.id)

        return {
            "status": "success",
            "data": {
                "player_id": player.id,
                "email": player.email,
                "username": player.username,
                "display_name": player.display_name,
                "country": player.country,
                "total_xp": player.total_xp,
                "level": player.level,
                "rank_title": player.rank_title,
                "access_token": token
            }
        }

    except Exception as e:
        db.rollback()
        return {
            "status": "error",
            "message": str(e)
        }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.email == payload.email.lower().strip()).first()

    if not player:
        return {
            "status": "error",
            "message": "Invalid email or password"
        }

    if not verify_password(payload.password, player.password_hash):
        return {
            "status": "error",
            "message": "Invalid email or password"
        }

    token = create_access_token(player.id)

    return {
        "status": "success",
        "data": {
            "player_id": player.id,
            "email": player.email,
            "username": player.username,
            "display_name": player.display_name,
            "country": player.country,
            "total_xp": player.total_xp,
            "level": player.level,
            "rank_title": player.rank_title,
            "access_token": token
        }
    }


@router.get("/me")
def me(current_player: Player = Depends(get_current_player), db: Session = Depends(get_db)):
    if not current_player:
        return {
            "status": "error",
            "message": "Unauthorized"
        }

    badges = (
        db.query(PlayerBadge)
        .filter(PlayerBadge.player_id == current_player.id)
        .order_by(PlayerBadge.created_at.asc())
        .all()
    )

    return {
        "status": "success",
        "data": {
            "player_id": current_player.id,
            "email": current_player.email,
            "username": current_player.username,
            "display_name": current_player.display_name,
            "country": current_player.country,
            "total_xp": current_player.total_xp,
            "level": current_player.level,
            "rank_title": current_player.rank_title,
            "badges": [
                {
                    "code": b.badge_code,
                    "name": b.badge_name,
                    "description": b.badge_description
                }
                for b in badges
            ]
        }
    }
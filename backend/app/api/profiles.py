from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from app.api.deps import DbSession
from app.crud import user_profile as profile_crud
from app.schemas.user_profile import (
    PreferencesUpdate,
    ProfileCreate,
    ProfileRead,
    SkillsUpdate,
)

router = APIRouter(prefix="/profiles", tags=["User Profiles"])


def _get_profile_or_404(db: DbSession, profile_id: int):
    profile = profile_crud.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")
    return profile


@router.post("", response_model=ProfileRead, status_code=status.HTTP_201_CREATED)
def create_profile(profile_in: ProfileCreate, db: DbSession):
    duplicate = HTTPException(
        status_code=409, detail="A profile with this email already exists"
    )
    if profile_crud.get_profile_by_email(db, profile_in.email):
        raise duplicate
    try:
        return profile_crud.create_profile(db, profile_in)
    except IntegrityError:
        # Two requests with the same email got past the check above at the same time.
        db.rollback()
        raise duplicate


@router.get("", response_model=list[ProfileRead])
def list_profiles(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return profile_crud.list_profiles(db, skip=skip, limit=limit)


@router.get("/{profile_id}", response_model=ProfileRead)
def get_profile(profile_id: int, db: DbSession):
    return _get_profile_or_404(db, profile_id)


@router.put("/{profile_id}/skills", response_model=ProfileRead)
def update_skills(profile_id: int, data: SkillsUpdate, db: DbSession):
    profile = _get_profile_or_404(db, profile_id)
    return profile_crud.update_skills(db, profile, data)


@router.put("/{profile_id}/preferences", response_model=ProfileRead)
def update_preferences(profile_id: int, data: PreferencesUpdate, db: DbSession):
    profile = _get_profile_or_404(db, profile_id)
    return profile_crud.update_preferences(db, profile, data)
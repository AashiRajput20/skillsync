from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user_profile import UserProfile
from app.schemas.user_profile import PreferencesUpdate, ProfileCreate, SkillsUpdate


def create_profile(db: Session, profile_in: ProfileCreate) -> UserProfile:
    profile = UserProfile(**profile_in.model_dump(mode="json"))
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_profile(db: Session, profile_id: int) -> UserProfile | None:
    return db.get(UserProfile, profile_id)


def get_profile_by_email(db: Session, email: str) -> UserProfile | None:
    return db.scalar(select(UserProfile).where(UserProfile.email == email.lower()))


def list_profiles(db: Session, skip: int = 0, limit: int = 20) -> list[UserProfile]:
    stmt = select(UserProfile).order_by(UserProfile.id).offset(skip).limit(limit)
    return list(db.scalars(stmt))


def update_skills(db: Session, profile: UserProfile, data: SkillsUpdate) -> UserProfile:
    profile.skills = data.skills
    db.commit()
    db.refresh(profile)
    return profile


def update_preferences(
    db: Session, profile: UserProfile, data: PreferencesUpdate
) -> UserProfile:
    changes = data.model_dump(exclude_unset=True, mode="json")
    for field, value in changes.items():
        if value is not None:
            setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
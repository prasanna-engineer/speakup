"""
routers/progress.py — XP, streaks, badges and the weekly leaderboard.

Endpoints (all need login, all start with /api/v1/progress):
  GET /summary       your XP, today's goal, streak and badges
  GET /leaderboard   top learners by XP this week
"""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.gamification import BADGES, BADGES_BY_KEY, current_streak, total_xp, update_badges, week_start, xp_since
from app.models import User, XpEvent
from app.schemas import BadgeOut, Leaderboard, LeaderboardRow, ProgressSummary

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/summary", response_model=ProgressSummary)
def summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    earned, new_keys = update_badges(db, user)
    db.commit()  # Save any badges earned just now

    def badge_out(key: str) -> BadgeOut:
        b = BADGES_BY_KEY[key]
        row = earned.get(key)
        return BadgeOut(key=b.key, name=b.name, emoji=b.emoji, description=b.description,
                        earned_at=row.earned_at if row else None)

    return ProgressSummary(
        total_xp=total_xp(db, user),
        today_xp=xp_since(db, user, date.today()),
        week_xp=xp_since(db, user, week_start()),
        daily_goal_xp=user.daily_goal_xp,
        streak=current_streak(db, user),
        badges=[badge_out(b.key) for b in BADGES],
        new_badges=[badge_out(k) for k in new_keys],
    )


@router.get("/leaderboard", response_model=Leaderboard)
def leaderboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    start = week_start()
    # SQL: total XP per user since Monday, biggest first. Only people who chose to be shown.
    rows = db.execute(
        select(User.id, User.display_name, func.sum(XpEvent.amount).label("xp"))
        .join(XpEvent, XpEvent.user_id == User.id)
        .where(XpEvent.day >= start, User.show_on_leaderboard.is_(True))
        .group_by(User.id, User.display_name)
        .order_by(func.sum(XpEvent.amount).desc(), User.id)
    ).all()

    my_rank = next((i + 1 for i, r in enumerate(rows) if r.id == user.id), None)
    top = [
        # Only first names/display names are shown, never emails.
        LeaderboardRow(rank=i + 1, display_name=r.display_name, xp=r.xp, is_me=r.id == user.id)
        for i, r in enumerate(rows[:10])
    ]
    return Leaderboard(week_start=start, rows=top, my_rank=my_rank)

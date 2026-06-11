"""
Dashboard routes - main hub showing summaries of all modules.
"""

from datetime import date, datetime, timedelta
from flask import render_template, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import Expense, JournalEntry, LearningGoal, Habit, HabitLog, Goal
from app.blueprints.dashboard import dashboard_bp


@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    """Main dashboard with all module summaries."""
    today = date.today()
    now = datetime.now()
    month_start = today.replace(day=1)
    uid = current_user.id

    # ── Today's Expenses ──
    today_expenses = Expense.query.filter(
        Expense.user_id == uid,
        Expense.expense_date == today
    ).all()
    today_total = sum(e.amount for e in today_expenses)

    # ── Monthly Expenses ──
    monthly_expenses = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == uid,
        Expense.expense_date >= month_start
    ).scalar() or 0

    # ── Today's Journal ──
    today_journal = JournalEntry.query.filter(
        JournalEntry.user_id == uid,
        JournalEntry.entry_date == today
    ).first()

    # ── Learning Progress ──
    active_goals = LearningGoal.query.filter(
        LearningGoal.user_id == uid,
        LearningGoal.is_completed == False
    ).all()
    total_study_hours = sum(g.completed_hours for g in active_goals)

    # ── Habits ──
    all_habits = Habit.query.filter_by(user_id=uid, is_active=True).all()
    completed_today = sum(1 for h in all_habits if h.is_completed_today())
    habit_rate = round((completed_today / len(all_habits) * 100) if all_habits else 0)

    # ── Goals ──
    active_goals_count = Goal.query.filter(
        Goal.user_id == uid,
        Goal.status.in_(['Not Started', 'In Progress'])
    ).count()
    completed_goals = Goal.query.filter_by(user_id=uid, status='Completed').count()

    # ── Monthly Expense Chart (last 7 days) ──
    last_7 = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == uid,
            Expense.expense_date == day
        ).scalar() or 0
        last_7.append({'date': day.strftime('%d %b'), 'amount': round(total, 2)})

    # ── Recent Expenses ──
    recent_expenses = Expense.query.filter_by(user_id=uid)\
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc()).limit(5).all()

    # ── Recent Journal Entries ──
    recent_journals = JournalEntry.query.filter_by(user_id=uid)\
        .order_by(JournalEntry.entry_date.desc()).limit(3).all()

    # ── Upcoming Goal Deadlines ──
    upcoming_goals = Goal.query.filter(
        Goal.user_id == uid,
        Goal.status != 'Completed',
        Goal.deadline.isnot(None)
    ).order_by(Goal.deadline.asc()).limit(3).all()

    return render_template('dashboard/index.html',
        today=today,
        now=now,
        today_total=today_total,
        monthly_expenses=monthly_expenses,
        today_journal=today_journal,
        active_goals=active_goals,
        total_study_hours=total_study_hours,
        all_habits=all_habits,
        completed_today=completed_today,
        habit_rate=habit_rate,
        active_goals_count=active_goals_count,
        completed_goals=completed_goals,
        last_7=last_7,
        recent_expenses=recent_expenses,
        recent_journals=recent_journals,
        upcoming_goals=upcoming_goals,
    )

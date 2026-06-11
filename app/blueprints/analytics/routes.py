"""
Analytics routes: trend charts across all modules.
"""

from datetime import date, timedelta
from flask import render_template, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import Expense, JournalEntry, LearningGoal, Habit, HabitLog, StudySession
from app.blueprints.analytics import analytics_bp


@analytics_bp.route('/')
@login_required
def index():
    """Analytics dashboard."""
    return render_template('analytics/index.html')


@analytics_bp.route('/api/all')
@login_required
def api_all():
    """Return all analytics data as JSON for Chart.js."""
    uid = current_user.id
    today = date.today()

    # ── Expense trend (last 12 months) ──
    expense_trend = db.session.query(
        func.strftime('%Y-%m', Expense.expense_date).label('month'),
        func.sum(Expense.amount).label('total')
    ).filter_by(user_id=uid).group_by('month').order_by('month').limit(12).all()

    # ── Expense category breakdown ──
    cat_breakdown = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).filter_by(user_id=uid).group_by(Expense.category).all()

    # ── Mood trend (last 30 days) ──
    entries_30 = JournalEntry.query.filter(
        JournalEntry.user_id == uid,
        JournalEntry.entry_date >= today - timedelta(days=30)
    ).order_by(JournalEntry.entry_date.asc()).all()

    mood_trend = {
        mood: JournalEntry.query.filter_by(user_id=uid, mood=mood).count()
        for mood in JournalEntry.MOODS
    }

    # ── Learning trend (hours per week, last 8 weeks) ──
    learning_trend = []
    for i in range(7, -1, -1):
        week_start = today - timedelta(weeks=i + 1)
        week_end = today - timedelta(weeks=i)
        hrs = db.session.query(func.sum(StudySession.hours)).filter(
            StudySession.user_id == uid,
            StudySession.session_date >= week_start,
            StudySession.session_date < week_end,
        ).scalar() or 0
        learning_trend.append({
            'week': f'W-{i + 1}' if i > 0 else 'This Wk',
            'hours': round(hrs, 1),
        })

    # ── Habit completion (last 30 days) ──
    habits = Habit.query.filter_by(user_id=uid, is_active=True).all()
    habit_completion = []
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        count = HabitLog.query.filter(
            HabitLog.user_id == uid,
            HabitLog.completed_date == day
        ).count()
        habit_completion.append({
            'date': day.strftime('%d %b'),
            'count': count,
            'total': len(habits),
            'rate': round(count / len(habits) * 100) if habits else 0,
        })

    return jsonify({
        'expense_trend': [{'month': r[0], 'total': round(r[1], 2)} for r in expense_trend],
        'cat_breakdown': {r[0]: round(r[1], 2) for r in cat_breakdown},
        'mood_trend': mood_trend,
        'learning_trend': learning_trend,
        'habit_completion': habit_completion,
    })

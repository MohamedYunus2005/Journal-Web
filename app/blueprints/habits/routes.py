"""
Habit tracker routes: create habits, mark completion, track streaks.
"""

from datetime import date, datetime, timedelta
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import Habit, HabitLog
from app.blueprints.habits import habits_bp


@habits_bp.route('/')
@login_required
def index():
    """Habit tracker main view."""
    habits = Habit.query.filter_by(user_id=current_user.id, is_active=True)\
        .order_by(Habit.created_at.asc()).all()

    today = date.today()

    # Calculate completion rate for last 30 days
    stats = []
    for habit in habits:
        logs_30 = HabitLog.query.filter(
            HabitLog.habit_id == habit.id,
            HabitLog.completed_date >= today - timedelta(days=30)
        ).count()
        stats.append({
            'habit': habit,
            'rate_30': round(logs_30 / 30 * 100),
            'completed_today': habit.is_completed_today(),
        })

    # Monthly calendar data (current month)
    month_start = today.replace(day=1)
    all_logs = HabitLog.query.filter(
        HabitLog.user_id == current_user.id,
        HabitLog.completed_date >= month_start
    ).all()

    calendar = {}
    for log in all_logs:
        key = log.completed_date.isoformat()
        if key not in calendar:
            calendar[key] = 0
        calendar[key] += 1

    return render_template('habits/index.html',
        stats=stats,
        habits=habits,
        today=today,
        calendar=calendar,
        total_habits=len(habits),
        completed_today=sum(1 for s in stats if s['completed_today']),
    )


@habits_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new habit."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        icon = request.form.get('icon', '✅').strip() or '✅'
        color = request.form.get('color', '#6C63FF')
        frequency = request.form.get('frequency', 'Daily')

        if not name:
            flash('Habit name is required.', 'error')
            return redirect(url_for('habits.add'))

        habit = Habit(
            user_id=current_user.id,
            name=name,
            description=description,
            icon=icon,
            color=color,
            frequency=frequency,
        )
        db.session.add(habit)
        db.session.commit()
        flash(f'Habit "{name}" created! 🎯', 'success')
        return redirect(url_for('habits.index'))

    return render_template('habits/add.html',
                           colors=Habit.COLORS,
                           frequencies=Habit.FREQUENCIES)


@habits_bp.route('/toggle/<int:habit_id>', methods=['POST'])
@login_required
def toggle(habit_id):
    """Toggle habit completion for today."""
    habit = Habit.query.filter_by(id=habit_id, user_id=current_user.id).first_or_404()
    today = date.today()

    existing_log = HabitLog.query.filter_by(
        habit_id=habit_id, completed_date=today
    ).first()

    if existing_log:
        # Un-complete the habit
        db.session.delete(existing_log)
        habit.last_completed = None
        # Recalculate streak
        yesterday_log = HabitLog.query.filter_by(
            habit_id=habit_id
        ).filter(HabitLog.completed_date == today - timedelta(days=1)).first()
        if not yesterday_log:
            habit.current_streak = max(0, habit.current_streak - 1)
        habit.total_completions = max(0, habit.total_completions - 1)
        db.session.commit()
        return jsonify({'status': 'unchecked', 'streak': habit.current_streak})
    else:
        # Complete the habit
        try:
            log = HabitLog(
                habit_id=habit_id,
                user_id=current_user.id,
                completed_date=today,
            )
            db.session.add(log)

            # Update streak
            yesterday = today - timedelta(days=1)
            yesterday_log = HabitLog.query.filter_by(
                habit_id=habit_id, completed_date=yesterday
            ).first()

            if yesterday_log or habit.last_completed == yesterday:
                habit.current_streak += 1
            else:
                habit.current_streak = 1

            if habit.current_streak > habit.longest_streak:
                habit.longest_streak = habit.current_streak

            habit.last_completed = today
            habit.total_completions += 1
            db.session.commit()
            return jsonify({'status': 'checked', 'streak': habit.current_streak})
        except IntegrityError:
            db.session.rollback()
            return jsonify({'status': 'already_done', 'streak': habit.current_streak})


@habits_bp.route('/delete/<int:habit_id>', methods=['POST'])
@login_required
def delete(habit_id):
    """Delete a habit."""
    habit = Habit.query.filter_by(id=habit_id, user_id=current_user.id).first_or_404()
    db.session.delete(habit)
    db.session.commit()
    flash('Habit deleted.', 'info')
    return redirect(url_for('habits.index'))


@habits_bp.route('/edit/<int:habit_id>', methods=['GET', 'POST'])
@login_required
def edit(habit_id):
    """Edit a habit."""
    habit = Habit.query.filter_by(id=habit_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        habit.name = request.form.get('name', habit.name).strip()
        habit.description = request.form.get('description', '').strip()
        habit.icon = request.form.get('icon', habit.icon).strip() or '✅'
        habit.color = request.form.get('color', habit.color)
        habit.frequency = request.form.get('frequency', habit.frequency)
        db.session.commit()
        flash('Habit updated!', 'success')
        return redirect(url_for('habits.index'))

    return render_template('habits/edit.html', habit=habit,
                           colors=Habit.COLORS, frequencies=Habit.FREQUENCIES)

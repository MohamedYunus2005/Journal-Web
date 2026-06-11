"""
Learning tracker routes: goals, study sessions, streaks.
"""

from datetime import date, datetime, timedelta
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import LearningGoal, StudySession
from app.blueprints.learning import learning_bp


def update_streak(goal):
    """Recalculate streak for a learning goal."""
    today = date.today()
    if goal.last_study_date == today:
        pass  # Already studied today
    elif goal.last_study_date == today - timedelta(days=1):
        goal.current_streak += 1
    else:
        goal.current_streak = 1

    if goal.current_streak > goal.longest_streak:
        goal.longest_streak = goal.current_streak
    goal.last_study_date = today


@learning_bp.route('/')
@login_required
def index():
    """Learning goals overview."""
    goals = LearningGoal.query.filter_by(user_id=current_user.id)\
        .order_by(LearningGoal.created_at.desc()).all()

    total_hours = sum(g.completed_hours for g in goals)
    active_goals = [g for g in goals if not g.is_completed]
    completed_goals = [g for g in goals if g.is_completed]

    # Today's study sessions
    today_sessions = StudySession.query.filter_by(
        user_id=current_user.id
    ).filter(StudySession.session_date == date.today()).all()
    today_hours = sum(s.hours for s in today_sessions)

    return render_template('learning/index.html',
        goals=goals,
        active_goals=active_goals,
        completed_goals=completed_goals,
        total_hours=total_hours,
        today_hours=today_hours,
    )


@learning_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new learning goal."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        target_hours_str = request.form.get('target_hours', '0')
        total_lessons_str = request.form.get('total_lessons', '0')
        start_date_str = request.form.get('start_date', '')
        target_date_str = request.form.get('target_date', '')

        if not title:
            flash('Goal title is required.', 'error')
            return redirect(url_for('learning.add'))

        try:
            target_hours = float(target_hours_str)
        except ValueError:
            target_hours = 0

        try:
            total_lessons = int(total_lessons_str)
        except ValueError:
            total_lessons = 0

        start_date = None
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        target_date = None
        if target_date_str:
            try:
                target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        goal = LearningGoal(
            user_id=current_user.id,
            title=title,
            description=description,
            category=category,
            target_hours=target_hours,
            total_lessons=total_lessons,
            start_date=start_date or date.today(),
            target_date=target_date,
        )
        db.session.add(goal)
        db.session.commit()
        flash('Learning goal added! 📚', 'success')
        return redirect(url_for('learning.index'))

    return render_template('learning/add.html', today=date.today().isoformat())


@learning_bp.route('/log-session/<int:goal_id>', methods=['POST'])
@login_required
def log_session(goal_id):
    """Log a study session for a goal."""
    goal = LearningGoal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()

    try:
        hours = float(request.form.get('hours', 0))
        lessons = int(request.form.get('lessons', 0))
    except (ValueError, TypeError):
        flash('Invalid session data.', 'error')
        return redirect(url_for('learning.index'))

    notes = request.form.get('notes', '').strip()

    # Create session record
    session = StudySession(
        goal_id=goal.id,
        user_id=current_user.id,
        hours=hours,
        lessons_completed=lessons,
        notes=notes,
        session_date=date.today(),
    )
    db.session.add(session)

    # Update goal progress
    goal.completed_hours += hours
    goal.completed_lessons += lessons

    # Update streak
    update_streak(goal)

    # Check if goal is completed
    if goal.total_lessons > 0 and goal.completed_lessons >= goal.total_lessons:
        goal.is_completed = True
        flash('🎉 Congratulations! You completed this learning goal!', 'success')
    elif goal.target_hours > 0 and goal.completed_hours >= goal.target_hours:
        goal.is_completed = True
        flash('🎉 Congratulations! You reached your study hours target!', 'success')
    else:
        flash(f'Session logged: {hours}h, {lessons} lessons. Keep going! 🔥', 'success')

    db.session.commit()
    return redirect(url_for('learning.index'))


@learning_bp.route('/edit/<int:goal_id>', methods=['GET', 'POST'])
@login_required
def edit(goal_id):
    """Edit a learning goal."""
    goal = LearningGoal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        goal.title = request.form.get('title', goal.title).strip()
        goal.description = request.form.get('description', '').strip()
        goal.category = request.form.get('category', '').strip()

        try:
            goal.target_hours = float(request.form.get('target_hours', goal.target_hours))
            goal.total_lessons = int(request.form.get('total_lessons', goal.total_lessons))
        except ValueError:
            pass

        target_date_str = request.form.get('target_date', '')
        if target_date_str:
            try:
                goal.target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        db.session.commit()
        flash('Learning goal updated!', 'success')
        return redirect(url_for('learning.index'))

    return render_template('learning/edit.html', goal=goal)


@learning_bp.route('/delete/<int:goal_id>', methods=['POST'])
@login_required
def delete(goal_id):
    """Delete a learning goal."""
    goal = LearningGoal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()
    db.session.delete(goal)
    db.session.commit()
    flash('Learning goal deleted.', 'info')
    return redirect(url_for('learning.index'))

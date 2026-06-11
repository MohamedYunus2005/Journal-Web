"""
Goal tracker routes: short/long term goals, deadlines, progress.
"""

from datetime import date, datetime
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Goal
from app.blueprints.goals import goals_bp


@goals_bp.route('/')
@login_required
def index():
    """Goals overview."""
    filter_type = request.args.get('type', 'All')
    filter_status = request.args.get('status', 'All')

    q = Goal.query.filter_by(user_id=current_user.id)
    if filter_type != 'All':
        q = q.filter_by(goal_type=filter_type)
    if filter_status != 'All':
        q = q.filter_by(status=filter_status)

    goals = q.order_by(Goal.deadline.asc().nullsfirst(), Goal.created_at.desc()).all()

    # Stats
    total = Goal.query.filter_by(user_id=current_user.id).count()
    completed = Goal.query.filter_by(user_id=current_user.id, status='Completed').count()
    in_progress = Goal.query.filter_by(user_id=current_user.id, status='In Progress').count()
    overdue = [g for g in Goal.query.filter_by(user_id=current_user.id).all() if g.is_overdue]

    return render_template('goals/index.html',
        goals=goals,
        total=total,
        completed=completed,
        in_progress=in_progress,
        overdue_count=len(overdue),
        filter_type=filter_type,
        filter_status=filter_status,
        goal_types=Goal.TYPES,
        goal_statuses=Goal.STATUSES,
        goal_priorities=Goal.PRIORITIES,
        today=date.today(),
    )


@goals_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new goal."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        goal_type = request.form.get('goal_type', 'Short-term')
        category = request.form.get('category', '').strip()
        priority = request.form.get('priority', 'Medium')
        deadline_str = request.form.get('deadline', '')
        start_date_str = request.form.get('start_date', '')

        if not title:
            flash('Goal title is required.', 'error')
            return redirect(url_for('goals.add'))

        deadline = None
        if deadline_str:
            try:
                deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        start_date = date.today()
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        goal = Goal(
            user_id=current_user.id,
            title=title,
            description=description,
            goal_type=goal_type,
            category=category,
            priority=priority,
            deadline=deadline,
            start_date=start_date,
            status='Not Started',
        )
        db.session.add(goal)
        db.session.commit()
        flash('Goal added! 🎯 Let\'s crush it!', 'success')
        return redirect(url_for('goals.index'))

    return render_template('goals/add.html',
                           goal_types=Goal.TYPES,
                           goal_priorities=Goal.PRIORITIES,
                           today=date.today().isoformat())


@goals_bp.route('/edit/<int:goal_id>', methods=['GET', 'POST'])
@login_required
def edit(goal_id):
    """Edit a goal."""
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        goal.title = request.form.get('title', goal.title).strip()
        goal.description = request.form.get('description', '').strip()
        goal.goal_type = request.form.get('goal_type', goal.goal_type)
        goal.category = request.form.get('category', '').strip()
        goal.priority = request.form.get('priority', goal.priority)
        goal.status = request.form.get('status', goal.status)

        try:
            goal.progress = min(100, max(0, int(request.form.get('progress', goal.progress))))
        except ValueError:
            pass

        deadline_str = request.form.get('deadline', '')
        if deadline_str:
            try:
                goal.deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        else:
            goal.deadline = None

        if goal.status == 'Completed' and not goal.completed_at:
            goal.completed_at = datetime.utcnow()
            goal.progress = 100

        goal.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Goal updated!', 'success')
        return redirect(url_for('goals.index'))

    return render_template('goals/edit.html', goal=goal,
                           goal_types=Goal.TYPES,
                           goal_statuses=Goal.STATUSES,
                           goal_priorities=Goal.PRIORITIES)


@goals_bp.route('/update-progress/<int:goal_id>', methods=['POST'])
@login_required
def update_progress(goal_id):
    """Quick progress update via AJAX."""
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()
    try:
        progress = min(100, max(0, int(request.json.get('progress', goal.progress))))
        goal.progress = progress
        if progress == 100:
            goal.status = 'Completed'
            goal.completed_at = datetime.utcnow()
        elif progress > 0:
            goal.status = 'In Progress'
        goal.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'success': True, 'progress': progress, 'status': goal.status})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@goals_bp.route('/delete/<int:goal_id>', methods=['POST'])
@login_required
def delete(goal_id):
    """Delete a goal."""
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()
    db.session.delete(goal)
    db.session.commit()
    flash('Goal deleted.', 'info')
    return redirect(url_for('goals.index'))

"""
Settings routes: profile, password change, theme, data export/backup.
"""

import io
import json
import zipfile
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, session, send_file
from flask_login import login_required, current_user
from app import db
from app.models import User, Expense, JournalEntry, LearningGoal, Habit, Goal
from app.blueprints.settings import settings_bp


@settings_bp.route('/')
@login_required
def index():
    """Settings overview page."""
    return render_template('settings/index.html')


@settings_bp.route('/profile', methods=['POST'])
@login_required
def update_profile():
    """Update user profile."""
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    currency = request.form.get('currency', '₹')
    timezone = request.form.get('timezone', 'Asia/Kolkata')

    if not email or '@' not in email:
        flash('Please provide a valid email.', 'error')
        return redirect(url_for('settings.index'))

    # Check email uniqueness (excluding self)
    existing = User.query.filter(
        User.email == email, User.id != current_user.id
    ).first()
    if existing:
        flash('Email already in use by another account.', 'error')
        return redirect(url_for('settings.index'))

    current_user.full_name = full_name
    current_user.email = email
    current_user.currency = currency
    current_user.timezone = timezone
    db.session.commit()
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password."""
    current_password = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')

    if not current_user.check_password(current_password):
        flash('Current password is incorrect.', 'error')
        return redirect(url_for('settings.index'))

    if len(new_password) < 6:
        flash('New password must be at least 6 characters.', 'error')
        return redirect(url_for('settings.index'))

    if new_password != confirm_password:
        flash('New passwords do not match.', 'error')
        return redirect(url_for('settings.index'))

    current_user.set_password(new_password)
    db.session.commit()
    flash('Password changed successfully!', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/theme', methods=['POST'])
@login_required
def set_theme():
    """Save user's theme preference."""
    theme = request.form.get('theme', 'dark')
    if theme not in ('dark', 'light'):
        theme = 'dark'
    current_user.theme = theme
    db.session.commit()
    session['theme'] = theme
    return redirect(request.referrer or url_for('settings.index'))


@settings_bp.route('/export-backup')
@login_required
def export_backup():
    """Export all user data as a JSON backup inside a ZIP."""
    uid = current_user.id

    data = {
        'exported_at': datetime.utcnow().isoformat(),
        'user': {
            'username': current_user.username,
            'email': current_user.email,
            'full_name': current_user.full_name,
        },
        'expenses': [e.to_dict() for e in Expense.query.filter_by(user_id=uid).all()],
        'journal_entries': [
            {
                'title': j.title, 'content': j.content, 'mood': j.mood,
                'entry_date': j.entry_date.isoformat(), 'tags': j.tags,
            }
            for j in JournalEntry.query.filter_by(user_id=uid).all()
        ],
        'learning_goals': [
            {
                'title': g.title, 'description': g.description,
                'completed_hours': g.completed_hours, 'target_hours': g.target_hours,
                'completed_lessons': g.completed_lessons, 'total_lessons': g.total_lessons,
                'is_completed': g.is_completed,
            }
            for g in LearningGoal.query.filter_by(user_id=uid).all()
        ],
        'goals': [
            {
                'title': g.title, 'description': g.description, 'goal_type': g.goal_type,
                'status': g.status, 'progress': g.progress,
                'deadline': g.deadline.isoformat() if g.deadline else None,
            }
            for g in Goal.query.filter_by(user_id=uid).all()
        ],
    }

    json_bytes = json.dumps(data, indent=2).encode('utf-8')

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('life_management_backup.json', json_bytes)
    zip_buffer.seek(0)

    filename = f'lms_backup_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.zip'
    return send_file(zip_buffer, mimetype='application/zip',
                     as_attachment=True, download_name=filename)

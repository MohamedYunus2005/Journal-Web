"""
Journal routes: CRUD for journal entries with mood tracking and image upload.
"""

import os
import uuid
from datetime import date, datetime
from flask import (render_template, redirect, url_for, flash, request,
                   jsonify, current_app)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import JournalEntry
from app.blueprints.journal import journal_bp

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image(file):
    """Save uploaded image and return relative path."""
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'journal')
        os.makedirs(upload_dir, exist_ok=True)
        file.save(os.path.join(upload_dir, filename))
        return f'uploads/journal/{filename}'
    return None


@journal_bp.route('/')
@login_required
def index():
    """Journal entry list with search."""
    search = request.args.get('search', '').strip()
    mood_filter = request.args.get('mood', 'All')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    q = JournalEntry.query.filter_by(user_id=current_user.id)

    if search:
        term = f'%{search}%'
        q = q.filter(
            (JournalEntry.title.ilike(term)) | (JournalEntry.content.ilike(term))
        )
    if mood_filter != 'All':
        q = q.filter_by(mood=mood_filter)
    if date_from:
        try:
            q = q.filter(JournalEntry.entry_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            pass
    if date_to:
        try:
            q = q.filter(JournalEntry.entry_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            pass

    entries = q.order_by(JournalEntry.entry_date.desc()).all()

    # Stats
    total_entries = JournalEntry.query.filter_by(user_id=current_user.id).count()
    total_words = sum(e.word_count for e in JournalEntry.query.filter_by(user_id=current_user.id).all())

    # Mood breakdown
    mood_counts = {}
    for mood in JournalEntry.MOODS:
        mood_counts[mood] = JournalEntry.query.filter_by(user_id=current_user.id, mood=mood).count()

    return render_template('journal/index.html',
        entries=entries,
        search=search,
        mood_filter=mood_filter,
        moods=JournalEntry.MOODS,
        mood_emojis=JournalEntry.MOOD_EMOJIS,
        total_entries=total_entries,
        total_words=total_words,
        mood_counts=mood_counts,
    )


@journal_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    """Create a new journal entry."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        mood = request.form.get('mood', 'Neutral')
        tags = request.form.get('tags', '').strip()
        entry_date_str = request.form.get('entry_date', '')

        if not title or not content:
            flash('Title and content are required.', 'error')
            return redirect(url_for('journal.new'))

        try:
            entry_date = datetime.strptime(entry_date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            entry_date = date.today()

        image_path = None
        if 'image' in request.files:
            image_path = save_image(request.files['image'])

        entry = JournalEntry(
            user_id=current_user.id,
            title=title,
            content=content,
            mood=mood,
            tags=tags,
            entry_date=entry_date,
            image_path=image_path,
        )
        entry.update_word_count()
        db.session.add(entry)
        db.session.commit()
        flash('Journal entry created! ✍️', 'success')
        return redirect(url_for('journal.view', entry_id=entry.id))

    return render_template('journal/new.html',
                           moods=JournalEntry.MOODS,
                           today=date.today().isoformat())


@journal_bp.route('/view/<int:entry_id>')
@login_required
def view(entry_id):
    """View a single journal entry."""
    entry = JournalEntry.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    return render_template('journal/view.html', entry=entry,
                           mood_emojis=JournalEntry.MOOD_EMOJIS)


@journal_bp.route('/edit/<int:entry_id>', methods=['GET', 'POST'])
@login_required
def edit(entry_id):
    """Edit an existing journal entry."""
    entry = JournalEntry.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        entry.title = request.form.get('title', entry.title).strip()
        entry.content = request.form.get('content', entry.content).strip()
        entry.mood = request.form.get('mood', entry.mood)
        entry.tags = request.form.get('tags', '').strip()

        try:
            entry.entry_date = datetime.strptime(
                request.form.get('entry_date', ''), '%Y-%m-%d'
            ).date()
        except ValueError:
            pass

        if 'image' in request.files and request.files['image'].filename:
            image_path = save_image(request.files['image'])
            if image_path:
                entry.image_path = image_path

        entry.update_word_count()
        entry.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Journal entry updated!', 'success')
        return redirect(url_for('journal.view', entry_id=entry.id))

    return render_template('journal/edit.html', entry=entry,
                           moods=JournalEntry.MOODS)


@journal_bp.route('/delete/<int:entry_id>', methods=['POST'])
@login_required
def delete(entry_id):
    """Delete a journal entry."""
    entry = JournalEntry.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    flash('Journal entry deleted.', 'info')
    return redirect(url_for('journal.index'))


@journal_bp.route('/calendar')
@login_required
def calendar():
    """Calendar view of journal entries."""
    entries = JournalEntry.query.filter_by(user_id=current_user.id).all()
    calendar_data = {
        e.entry_date.isoformat(): {
            'mood': e.mood,
            'emoji': JournalEntry.MOOD_EMOJIS.get(e.mood, '😐'),
            'id': e.id,
            'title': e.title
        } for e in entries
    }
    return render_template('journal/calendar.html', calendar_data=calendar_data)

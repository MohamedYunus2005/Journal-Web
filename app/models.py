"""
Database Models for Life Management System.
All SQLAlchemy ORM models defined here with proper relationships.
"""

from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


# ─────────────────────────────────────────────
# USER LOADER (required by Flask-Login)
# ─────────────────────────────────────────────

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ─────────────────────────────────────────────
# USER MODEL
# ─────────────────────────────────────────────

class User(UserMixin, db.Model):
    """User account model with authentication support."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=True)
    avatar = db.Column(db.String(255), nullable=True)
    theme = db.Column(db.String(10), default='dark')  # 'dark' or 'light'
    currency = db.Column(db.String(10), default='₹')
    timezone = db.Column(db.String(50), default='Asia/Kolkata')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    expenses = db.relationship('Expense', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    journal_entries = db.relationship('JournalEntry', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    learning_goals = db.relationship('LearningGoal', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    habits = db.relationship('Habit', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    goals = db.relationship('Goal', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and store password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify password against hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def display_name(self):
        return self.full_name or self.username

    def __repr__(self):
        return f'<User {self.username}>'


# ─────────────────────────────────────────────
# EXPENSE MODEL
# ─────────────────────────────────────────────

class Expense(db.Model):
    """Expense tracking model."""
    __tablename__ = 'expenses'

    CATEGORIES = [
        'Food', 'Travel', 'Shopping', 'Bills',
        'Education', 'Entertainment', 'Health', 'Others'
    ]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False, default='Others')
    description = db.Column(db.Text, nullable=True)
    expense_date = db.Column(db.Date, nullable=False, default=date.today)
    payment_method = db.Column(db.String(50), default='Cash')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'amount': self.amount,
            'category': self.category,
            'description': self.description,
            'expense_date': self.expense_date.isoformat(),
            'payment_method': self.payment_method,
        }

    def __repr__(self):
        return f'<Expense {self.title}: {self.amount}>'


# ─────────────────────────────────────────────
# JOURNAL ENTRY MODEL
# ─────────────────────────────────────────────

class JournalEntry(db.Model):
    """Daily journal entry model with mood tracking."""
    __tablename__ = 'journal_entries'

    MOODS = ['Happy', 'Neutral', 'Sad', 'Excited', 'Stressed']
    MOOD_EMOJIS = {
        'Happy': '😊', 'Neutral': '😐', 'Sad': '😢',
        'Excited': '🤩', 'Stressed': '😰'
    }

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(300), nullable=False)
    content = db.Column(db.Text, nullable=False)
    mood = db.Column(db.String(20), nullable=True, default='Neutral')
    entry_date = db.Column(db.Date, nullable=False, default=date.today)
    image_path = db.Column(db.String(255), nullable=True)
    tags = db.Column(db.String(500), nullable=True)  # comma-separated tags
    word_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def mood_emoji(self):
        return self.MOOD_EMOJIS.get(self.mood, '😐')

    @property
    def tag_list(self):
        if self.tags:
            return [t.strip() for t in self.tags.split(',') if t.strip()]
        return []

    def update_word_count(self):
        """Calculate word count from content (stripping HTML)."""
        import re
        plain = re.sub(r'<[^>]+>', '', self.content or '')
        self.word_count = len(plain.split())

    def __repr__(self):
        return f'<JournalEntry {self.entry_date}: {self.title[:30]}>'


# ─────────────────────────────────────────────
# LEARNING GOAL MODEL
# ─────────────────────────────────────────────

class LearningGoal(db.Model):
    """Learning goal and progress tracking."""
    __tablename__ = 'learning_goals'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(100), nullable=True)  # e.g., Programming, Design
    target_hours = db.Column(db.Float, default=0)  # Total target study hours
    completed_hours = db.Column(db.Float, default=0)
    total_lessons = db.Column(db.Integer, default=0)
    completed_lessons = db.Column(db.Integer, default=0)
    start_date = db.Column(db.Date, nullable=True)
    target_date = db.Column(db.Date, nullable=True)
    is_completed = db.Column(db.Boolean, default=False)
    current_streak = db.Column(db.Integer, default=0)
    longest_streak = db.Column(db.Integer, default=0)
    last_study_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Related study sessions
    study_sessions = db.relationship('StudySession', backref='goal', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def progress_percentage(self):
        """Calculate progress based on lessons or hours."""
        if self.total_lessons > 0:
            return min(100, round((self.completed_lessons / self.total_lessons) * 100, 1))
        if self.target_hours > 0:
            return min(100, round((self.completed_hours / self.target_hours) * 100, 1))
        return 0

    def __repr__(self):
        return f'<LearningGoal {self.title}>'


class StudySession(db.Model):
    """Individual study session log."""
    __tablename__ = 'study_sessions'

    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey('learning_goals.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    hours = db.Column(db.Float, nullable=False)
    lessons_completed = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, nullable=True)
    session_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<StudySession {self.session_date}: {self.hours}h>'


# ─────────────────────────────────────────────
# HABIT TRACKER MODEL
# ─────────────────────────────────────────────

class Habit(db.Model):
    """Habit definition model."""
    __tablename__ = 'habits'

    FREQUENCIES = ['Daily', 'Weekly']
    COLORS = ['#6C63FF', '#FF6584', '#43C6AC', '#F7971E', '#56CCF2', '#BB6BD9', '#EB5757', '#27AE60']

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(10), default='✅')
    color = db.Column(db.String(20), default='#6C63FF')
    frequency = db.Column(db.String(20), default='Daily')
    target_per_week = db.Column(db.Integer, default=7)
    current_streak = db.Column(db.Integer, default=0)
    longest_streak = db.Column(db.Integer, default=0)
    total_completions = db.Column(db.Integer, default=0)
    last_completed = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Habit completion logs
    logs = db.relationship('HabitLog', backref='habit', lazy='dynamic', cascade='all, delete-orphan')

    def is_completed_today(self):
        """Check if habit was completed today."""
        today = date.today()
        return self.last_completed == today

    def __repr__(self):
        return f'<Habit {self.name}>'


class HabitLog(db.Model):
    """Daily habit completion log."""
    __tablename__ = 'habit_logs'

    id = db.Column(db.Integer, primary_key=True)
    habit_id = db.Column(db.Integer, db.ForeignKey('habits.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    completed_date = db.Column(db.Date, nullable=False, default=date.today)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('habit_id', 'completed_date', name='unique_habit_per_day'),
    )

    def __repr__(self):
        return f'<HabitLog {self.habit_id} on {self.completed_date}>'


# ─────────────────────────────────────────────
# GOAL TRACKER MODEL
# ─────────────────────────────────────────────

class Goal(db.Model):
    """Personal goal tracking model."""
    __tablename__ = 'goals'

    TYPES = ['Short-term', 'Long-term']
    STATUSES = ['Not Started', 'In Progress', 'Completed', 'Abandoned']
    PRIORITIES = ['Low', 'Medium', 'High']

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=True)
    goal_type = db.Column(db.String(20), default='Short-term')
    category = db.Column(db.String(100), nullable=True)
    priority = db.Column(db.String(20), default='Medium')
    status = db.Column(db.String(20), default='Not Started')
    progress = db.Column(db.Integer, default=0)  # 0–100 percentage
    start_date = db.Column(db.Date, nullable=True, default=date.today)
    deadline = db.Column(db.Date, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    milestones = db.Column(db.Text, nullable=True)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def days_remaining(self):
        if self.deadline:
            delta = self.deadline - date.today()
            return delta.days
        return None

    @property
    def is_overdue(self):
        if self.deadline and self.status != 'Completed':
            return date.today() > self.deadline
        return False

    def __repr__(self):
        return f'<Goal {self.title[:30]}>'

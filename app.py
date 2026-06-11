"""
Life Management System - Main Application Entry Point
Run: python app.py
"""

import os
from app import create_app, db
from app.models import User, Expense, JournalEntry, LearningGoal, Habit, HabitLog, Goal

# Create the Flask application
app = create_app(os.getenv('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """Make models available in Flask shell."""
    return {
        'db': db,
        'User': User,
        'Expense': Expense,
        'JournalEntry': JournalEntry,
        'LearningGoal': LearningGoal,
        'Habit': Habit,
        'HabitLog': HabitLog,
        'Goal': Goal,
    }


if __name__ == '__main__':
    with app.app_context():
        # Create all database tables
        db.create_all()
        print("✅ Database initialized successfully!")
        print("🚀 Starting Life Management System...")
        print("🌐 Open http://localhost:5000 in your browser")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

"""
Script to populate the Life Management System database with sample data.
Run this script to add a demo user with expenses, journal entries, goals, etc.
Usage: python seed.py
"""

import os
from datetime import date, timedelta
from app import create_app, db
from app.models import User, Expense, JournalEntry, LearningGoal, Habit, HabitLog, Goal

app = create_app('development')

def seed_data():
    with app.app_context():
        # Create tables if they don't exist
        db.create_all()

        # Check if we already have users
        if User.query.first():
            print("Database already contains data. Skipping seeding.")
            return

        print("Seeding database with sample data...")

        # 1. Create a demo user
        demo_user = User(
            username="demo",
            email="demo@example.com",
            full_name="Demo User",
            currency="$"
        )
        demo_user.set_password("password")
        db.session.add(demo_user)
        db.session.commit()
        
        user_id = demo_user.id
        today = date.today()

        # 2. Add Expenses
        expenses = [
            Expense(user_id=user_id, title="Groceries", amount=55.20, category="Food", expense_date=today - timedelta(days=1)),
            Expense(user_id=user_id, title="Netflix Subscription", amount=14.99, category="Entertainment", expense_date=today - timedelta(days=3)),
            Expense(user_id=user_id, title="Gas", amount=40.00, category="Travel", expense_date=today - timedelta(days=5)),
            Expense(user_id=user_id, title="Lunch", amount=12.50, category="Food", expense_date=today),
            Expense(user_id=user_id, title="Electricity Bill", amount=85.00, category="Bills", expense_date=today - timedelta(days=10)),
        ]
        db.session.bulk_save_objects(expenses)

        # 3. Add Journal Entries
        journals = [
            JournalEntry(
                user_id=user_id,
                title="Started a new habit",
                content="<p>Today I started running. It was tough but I feel great now!</p>",
                mood="Happy",
                tags="health, running",
                entry_date=today - timedelta(days=2),
                word_count=13
            ),
            JournalEntry(
                user_id=user_id,
                title="Long day at work",
                content="<p>Lots of meetings today, couldn't get much focused work done. Need to prioritize better tomorrow.</p>",
                mood="Stressed",
                tags="work",
                entry_date=today - timedelta(days=1),
                word_count=15
            ),
            JournalEntry(
                user_id=user_id,
                title="Weekend plans",
                content="<p>Looking forward to resting this weekend and maybe reading that new book.</p>",
                mood="Excited",
                tags="weekend, chill",
                entry_date=today,
                word_count=12
            )
        ]
        db.session.bulk_save_objects(journals)

        # 4. Add Learning Goals
        learning_goals = [
            LearningGoal(
                user_id=user_id,
                title="Learn Flask",
                category="Programming",
                target_hours=50,
                completed_hours=15,
                start_date=today - timedelta(days=15)
            ),
            LearningGoal(
                user_id=user_id,
                title="Read 'Atomic Habits'",
                category="Self-Improvement",
                total_lessons=10,
                completed_lessons=4,
                start_date=today - timedelta(days=5)
            )
        ]
        db.session.bulk_save_objects(learning_goals)

        # 5. Add Habits and Logs
        habit1 = Habit(user_id=user_id, name="Drink Water", icon="💧", color="#56CCF2")
        habit2 = Habit(user_id=user_id, name="Read 20 pages", icon="📚", color="#9B9B9B")
        db.session.add_all([habit1, habit2])
        db.session.commit()

        habit_logs = [
            HabitLog(habit_id=habit1.id, user_id=user_id, completed_date=today),
            HabitLog(habit_id=habit1.id, user_id=user_id, completed_date=today - timedelta(days=1)),
            HabitLog(habit_id=habit2.id, user_id=user_id, completed_date=today - timedelta(days=1))
        ]
        db.session.bulk_save_objects(habit_logs)

        # 6. Add Goals
        goals = [
            Goal(
                user_id=user_id,
                title="Save $1000 for vacation",
                goal_type="Short-term",
                priority="High",
                status="In Progress",
                progress=40,
                deadline=today + timedelta(days=60)
            ),
            Goal(
                user_id=user_id,
                title="Run a 5k marathon",
                goal_type="Long-term",
                priority="Medium",
                status="Not Started",
                progress=0,
                deadline=today + timedelta(days=180)
            )
        ]
        db.session.bulk_save_objects(goals)
        
        db.session.commit()
        print("✅ Sample data successfully added.")
        print("Login with:")
        print("Username: demo")
        print("Password: password")

if __name__ == '__main__':
    seed_data()

"""Habits blueprint."""
from flask import Blueprint

habits_bp = Blueprint('habits', __name__, template_folder='../../templates/habits')

from app.blueprints.habits import routes  # noqa: F401, E402

"""Expenses blueprint."""
from flask import Blueprint

expenses_bp = Blueprint('expenses', __name__, template_folder='../../templates/expenses')

from app.blueprints.expenses import routes  # noqa: F401, E402

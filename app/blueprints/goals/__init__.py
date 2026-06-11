"""Goals blueprint."""
from flask import Blueprint

goals_bp = Blueprint('goals', __name__, template_folder='../../templates/goals')

from app.blueprints.goals import routes  # noqa: F401, E402

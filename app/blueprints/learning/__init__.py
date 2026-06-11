"""Learning blueprint."""
from flask import Blueprint

learning_bp = Blueprint('learning', __name__, template_folder='../../templates/learning')

from app.blueprints.learning import routes  # noqa: F401, E402

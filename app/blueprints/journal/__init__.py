"""Journal blueprint."""
from flask import Blueprint

journal_bp = Blueprint('journal', __name__, template_folder='../../templates/journal')

from app.blueprints.journal import routes  # noqa: F401, E402

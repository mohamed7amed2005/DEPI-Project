from flask import Blueprint, render_template, request

views_bp = Blueprint('views', __name__)

@views_bp.route('/')
def index():
    """Serves the marketing landing page."""
    return render_template('index.html')

@views_bp.route('/prediction')
def prediction():
    """Serves the multi-step prediction wizard page."""
    return render_template('prediction.html')

@views_bp.route('/results')
def results():
    """Serves the clinical results dashboard page."""
    return render_template('results.html')

@views_bp.route('/history')
def history():
    """Serves the user prediction logs history page."""
    return render_template('history.html')

@views_bp.route('/chat')
def chat():
    """Serves the dedicated AI Health Assistant chat interface page."""
    return render_template('chat.html')

@views_bp.route('/about')
def about():
    """Serves the About and Team details page."""
    return render_template('about.html')

@views_bp.route('/faq')
def faq():
    """Serves the Frequently Asked Questions page."""
    return render_template('faq.html')

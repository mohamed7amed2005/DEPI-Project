import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_fallback_key_change_in_production')

    # SQLite — stored in instance/ folder (excluded from git)
    INSTANCE_PATH = os.path.join(BASE_DIR, 'instance')
    os.makedirs(INSTANCE_PATH, exist_ok=True)

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{os.path.join(INSTANCE_PATH, "diabetes_ai.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # DeepSeek AI — key loaded from .env only, never hardcoded here
    CHAT_PROVIDER = os.environ.get('CHAT_PROVIDER', 'AgentRouter')
    CHAT_API_KEY = (
        os.environ.get('CHAT_API_KEY')
        or os.environ.get('AGENTROUTER_API_KEY')
        or os.environ.get('DEEPSEEK_API_KEY', '')
    )
    CHAT_URL = (
        os.environ.get('CHAT_URL')
        or os.environ.get('AGENTROUTER_URL')
        or os.environ.get('DEEPSEEK_URL')
        or 'https://api.deepseek.com/chat/completions'
    )
    CHAT_MODEL = (
        os.environ.get('CHAT_MODEL')
        or os.environ.get('AGENTROUTER_MODEL')
        or os.environ.get('DEEPSEEK_MODEL')
        or 'deepseek-chat'
    )

# API Configuration
GITHUB_API_KEY = "REDACTED_SECRET_0"
LINKEDIN_API_KEY = "your_linkedin_api_key_here"
TWITTER_BEARER_TOKEN = "your_twitter_bearer_token_here"

# Database Configuration
DATABASE_URI = "postgresql://user:password@localhost:5432/recruitment_db"

# Analysis Parameters
SKILL_PERCENTILE_THRESHOLD = 80
SALARY_PERCENTILE_THRESHOLD = 50
MIN_EXPERIENCE = 5

# Celery Configuration
CELERY_BROKER_URL = "redis://localhost:6379/0"

# Cost of Living Adjustment Factors (example values)
COST_OF_LIVING_ADJUSTMENTS = {
    "india": 0.65,
    "indonesia": 0.70,
    "vietnam": 0.75,
    "philippines": 0.72,
    "brazil": 0.80
}
# Talent Scout – Data-Driven Developer Discovery

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-lightgrey)](https://flask.palletsprojects.com)
[![Celery](https://img.shields.io/badge/Celery-5.0%2B-green)](https://docs.celeryproject.org)

**Talent Scout** is a recruitment analytics system that identifies undervalued software developers by analyzing their GitHub, LinkedIn, and Twitter activity. It calculates an “undervalued score” and predicts salary based on skills, experience, and location.

## Key Features

- **Multi-Source Data Collection**
  - GitHub profile analysis (repos, PRs, code quality)
  - LinkedIn experience tracking (skills, endorsements)
  - Twitter engagement & passion indicators

- **Advanced Analytics**
  - Undervalued Score calculation
  - Salary prediction with location adjustment
  - Code quality assessment (tests, docs, CI/CD)

- **Admin Dashboard**
  - Search/filter candidates by skills/location
  - Detailed developer profiles
  - Interactive data visualizations

- **Scalable Architecture**
  - Distributed task queue with Celery
  - PostgreSQL database
  - Redis broker for async processing

## Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL
- Redis
- GitHub API token
- LinkedIn API credentials
- Twitter API credentials

### Installation

1. Clone repo:
```bash
git clone https://github.com/yourusername/talent-scout.git
cd talent-scout
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment:
```bash
cp .env.example .env
# Edit .env with your credentials
```

4. Initialize database:
```bash
python -m hiringagent.database.models init
```

### Usage

Start components in separate terminals:

1. Redis server:
```bash
redis-server
```

2. Celery worker:
```bash
celery -A hiringagent.crawlers.tasks worker --loglevel=info
```

3. Dashboard:
```bash
python -m hiringagent.dashboard.app
```

4. Main crawler:
```bash
python -m hiringagent.main
```

Access dashboard at: http://localhost:5000

## Configuration

Edit `.env` file:
```ini
DATABASE_URI=postgresql://user:pass@localhost:5432/recruitment
GITHUB_API_KEY=your_github_token
LINKEDIN_API_KEY=your_linkedin_token
TWITTER_BEARER_TOKEN=your_twitter_bearer_token
CELERY_BROKER_URL=redis://localhost:6379/0
```

## Development

1. Fork the project
2. Create feature branch (`git checkout -b feature/improvement`)
3. Commit changes (`git commit -m 'Add feature'`)
4. Push branch (`git push origin feature/improvement`)
5. Open Pull Request

## License

Apache-2.0 – see [LICENSE](LICENSE) for details

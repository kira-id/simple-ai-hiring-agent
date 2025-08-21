# Talent Scout Recruitment Analytics System

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-lightgrey)](https://flask.palletsprojects.com)
[![Celery](https://img.shields.io/badge/Celery-5.0%2B-green)](https://docs.celeryproject.org)

A data-driven recruitment system that identifies undervalued software developers by analyzing their GitHub, LinkedIn, and Stack Overflow activity.

![Dashboard Screenshot](docs/screenshots/dashboard.png) <!-- Add actual screenshot path -->

## Features

- **Multi-Source Data Collection**
  - GitHub profile analysis (repos, PRs, code quality)
  - LinkedIn experience tracking (skills, endorsements)
  - Stack Overflow reputation monitoring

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

## Getting Started

### Prerequisites

- Python 3.9+
- PostgreSQL
- Redis
- GitHub API token
- LinkedIn API credentials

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
python -m recruitment_system.database.models init
```

### Usage

Start components in separate terminals:

1. Redis server:
```bash
redis-server
```

2. Celery worker:
```bash
celery -A recruitment_system.crawlers.tasks worker --loglevel=info
```

3. Dashboard:
```bash
python -m recruitment_system.dashboard.app
```

4. Main crawler:
```bash
python -m recruitment_system.main
```

Access dashboard at: http://localhost:5000

## Architecture

```mermaid
graph TD
    A[User] --> B[Admin Dashboard]
    B --> C[Database]
    D[Celery Workers] --> C
    D --> E[GitHub API]
    D --> F[LinkedIn API]
    D --> G[Stack Overflow API]
    C --> H[Analytics Engine]
    H --> I[Undervalued Scores]
    H --> J[Salary Predictions]
```

## Configuration

Edit `.env` file:
```ini
DATABASE_URI=postgresql://user:pass@localhost:5432/recruitment
GITHUB_API_KEY=your_github_token
LINKEDIN_API_KEY=your_linkedin_token
CELERY_BROKER_URL=redis://localhost:6379/0
```

## Contributing

1. Fork the project
2. Create feature branch (`git checkout -b feature/improvement`)
3. Commit changes (`git commit -m 'Add feature'`)
4. Push branch (`git push origin feature/improvement`)
5. Open Pull Request

## License

Property License - see [LICENSE](LICENSE) for details

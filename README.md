# AI-Powered Hiring Agent: Discover Undervalued Developers

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-lightgrey)](https://flask.palletsprojects.com)
[![Celery](https://img.shields.io/badge/Celery-5.0%2B-green)](https://docs.celeryproject.org)

**AI-Powered Hiring Agent** is a recruitment analytics system that identifies undervalued software developers by analyzing their GitHub, LinkedIn, and Twitter activity. It calculates an “undervalued score” and predicts salary based on skills, experience, and location.

## Why This Repository

This repository provides a data-driven approach to talent acquisition, helping recruiters and hiring managers identify high-potential developers who may be overlooked by traditional hiring methods. By analyzing multiple data sources, the system provides a comprehensive view of a developer's skills, experience, and potential.

## Background

In today's competitive job market, identifying top talent is crucial for the success of any organization. However, traditional hiring methods often rely on subjective assessments and limited data, leading to missed opportunities. This project aims to address this challenge by leveraging AI and data analytics to provide a more objective and comprehensive evaluation of software developers.

## Use Cases

- **Recruitment Agencies**: Identify undervalued developers for clients.
- **Tech Companies**: Discover hidden talent for your engineering teams.
- **Freelance Platforms**: Match developers with suitable projects based on their skills and experience.
- **HR Departments**: Enhance your hiring process with data-driven insights.

## Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL
- Redis
- GitHub API token
- LinkedIn API credentials
- Twitter API credentials

### Installation

1. Clone the repository:
```bash
git clone https://github.com/kira4i/hiringagent.git
cd hiringagent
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

## Detailed Installation and Usage

### Database Setup

1. Ensure PostgreSQL is installed and running.
2. Create a database for the project:
```sql
CREATE DATABASE recruitment_db;
```
3. Update the `DATABASE_URI` in your `.env` file to point to your PostgreSQL instance.

### API Credentials

1. Obtain API keys for GitHub, LinkedIn, and Twitter.
2. Update the respective environment variables in your `.env` file.

### Running the System

1. Start the Redis server for task queue management.
2. Launch the Celery worker to handle background tasks.
3. Start the Flask dashboard for data visualization and management.
4. Run the main crawler to begin collecting and analyzing data.

### Data Collection

The system collects data from multiple sources:

- **GitHub**: Repositories, pull requests, issues, and reviews.
- **LinkedIn**: Skills, endorsements, and experience.
- **Twitter**: Engagement and passion indicators.

### Data Analysis

The system analyzes the collected data to calculate:

- **Undervalued Score**: A metric indicating the potential value of a developer.
- **Salary Prediction**: An estimate of the developer's market value.
- **Code Quality Assessment**: Evaluation of the developer's code quality based on tests, documentation, and CI/CD practices.

## Development Progress

The project is currently in the alpha stage. Key features implemented include:

- Multi-source data collection from GitHub, LinkedIn, and Twitter.
- Advanced analytics for calculating undervalued scores and predicting salaries.
- Admin dashboard for searching, filtering, and visualizing candidate data.
- Scalable architecture with distributed task queue and PostgreSQL database.

## What This Repository Not Yet Solved

- **Real-time Data Updates**: Currently, data collection is batch-oriented. Real-time updates are not yet implemented.
- **Advanced Machine Learning**: While the system uses basic analytics, advanced machine learning models for more accurate predictions are still in development.
- **User Authentication**: The dashboard currently lacks user authentication and authorization features.
- **Comprehensive Testing**: While basic tests are in place, comprehensive test coverage is still needed.

## Contributing

We welcome contributions from the community. To contribute:

1. Fork the project.
2. Create a feature branch (`git checkout -b feature/improvement`).
3. Commit your changes (`git commit -m 'Add feature'`).
4. Push the branch (`git push origin feature/improvement`).
5. Open a Pull Request.

Please ensure your code adheres to the project's coding standards and includes appropriate tests.

## License

This project is licensed under the Apache-2.0 License. See the [LICENSE](LICENSE) file for details.

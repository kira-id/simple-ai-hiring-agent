import pytest
from flask import Flask
from hiringagent.dashboard.app import app as dashboard_app
from hiringagent.database.models import init_db, Developer, Base
from hiringagent.config import DATABASE_URI

@pytest.fixture(scope="module")
def test_client():
    # Set up a test database (in-memory SQLite for simplicity)
    test_db_uri = "sqlite:///:memory:"
    session_factory = init_db(test_db_uri)
    # Create a test developer with excitement metrics
    dev = Developer(
        github_handle="testdev",
        linkedin_url="https://linkedin.com/in/testdev",
        twitter_handle="testdev_tw",
        languages={"Python": 100},
        code_quality_score=9.0,
        technical_debt_ratio=5.0,
        documentation_coverage=80.0,
        activity_metrics={"prs": 10},
        community_metrics={"code_reviews": 20},
        project_metrics={"repos_with_tests": 2},
        language_distribution={"Python": 100},
        twitter_metrics={"coding_engagement_score": 85},
        experience=5,
        location="Testland",
        predicted_salary=70000,
        undervalued_score=75.0,
        excitement_score=88.5,
        primary_interests=["Python", "Machine Learning"]
    )
    session = session_factory()
    session.add(dev)
    session.commit()
    session.close()

    dashboard_app.config['TESTING'] = True
    with dashboard_app.test_client() as client:
        yield client

def test_dashboard_excitement_display(test_client):
    """Ensure the dashboard index page shows the excitement_score column."""
    response = test_client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    # Check that the excitement column header is present
    assert "Excitement" in html
    # Check that the test developer's excitement score appears
    assert "88.5" in html

def test_dashboard_min_excitement_filter(test_client):
    """Filter developers by a minimum excitement score."""
    response = test_client.get("/?min_excitement=90")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    # The test developer has excitement_score 88.5, so should be filtered out
    assert "testdev" not in html

def test_dashboard_sort_by_excitement(test_client):
    """Sort developers by excitement_score descending."""
    # Add a second developer with higher excitement
    session_factory = init_db("sqlite:///:memory:")
    session = session_factory()
    dev_high = Developer(
        github_handle="highdev",
        linkedin_url="https://linkedin.com/in/highdev",
        twitter_handle="highdev_tw",
        languages={"Go": 100},
        code_quality_score=9.5,
        technical_debt_ratio=2.0,
        documentation_coverage=90.0,
        activity_metrics={"prs": 20},
        community_metrics={"code_reviews": 30},
        project_metrics={"repos_with_tests": 5},
        language_distribution={"Go": 100},
        twitter_metrics={"coding_engagement_score": 92},
        experience=7,
        location="Highland",
        predicted_salary=90000,
        undervalued_score=85.0,
        excitement_score=95.0,
        primary_interests=["Go", "Distributed Systems"]
    )
    session.add(dev_high)
    session.commit()
    session.close()

    response = test_client.get("/?sort_by=excitement")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    # The first row should be the high excitement developer
    first_row_index = html.find("highdev")
    second_row_index = html.find("testdev")
    assert first_row_index < second_row_index
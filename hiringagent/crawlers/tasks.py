from celery import Celery
from hiringagent.config import CELERY_BROKER_URL, DATABASE_URI
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.crawlers.linkedin_crawler import LinkedInCrawler
from hiringagent.database.models import Developer, init_db
from hiringagent.analysis.metrics_calculator import MetricsCalculator
import json

app = Celery('crawler_tasks', broker=CELERY_BROKER_URL)
app.conf.task_serializer = 'json'
app.conf.result_persistent = True

# Initialize database session
Session = init_db(DATABASE_URI)
calculator = MetricsCalculator()

@app.task
def crawl_github_user(username):
    """Crawl GitHub profile and save to database"""
    session = Session()
    try:
        crawler = GitHubCrawler()
        gh_data = crawler.get_user_details(username)
        
        # Create/update developer record
        developer = session.query(Developer).filter_by(github_handle=username).first() or Developer()
        developer.github_handle = username
        developer.languages = gh_data.get('language_distribution', {})
        developer.activity_metrics = gh_data.get('activity_metrics', {})
        developer.project_metrics = gh_data.get('project_metrics', {})
        
        # Calculate scores
        calculator.predict_salary(developer)
        developer.undervalued_score = calculator.calculate_undervalued_score(developer, [developer])
        
        session.add(developer)
        session.commit()
        return f"Processed GitHub user: {username}"
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

@app.task
def crawl_linkedin_profile(public_id):
    """Crawl LinkedIn profile and update database"""
    session = Session()
    try:
        crawler = LinkedInCrawler()
        li_data = crawler.get_profile(public_id)
        
        developer = session.query(Developer).filter_by(linkedin_url=f"https://linkedin.com/in/{public_id}").first()
        if developer:
            developer.years_experience = li_data.get('years_experience', 0)
            developer.skills = list(li_data.get('skills', []))
            developer.endorsements = li_data.get('endorsements', {})
            session.commit()
            
        return f"Updated LinkedIn profile: {public_id}"
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
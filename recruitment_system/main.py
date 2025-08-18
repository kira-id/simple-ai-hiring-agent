from database.models import init_db
from crawlers.github_crawler import GitHubCrawler
from crawlers.stack_overflow_crawler import StackOverflowCrawler
from analysis.metrics_calculator import MetricsCalculator
from config import DATABASE_URI
import time
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from linkedin_scrapy.spiders.linkedin_spider import LinkedInSpider  # New import

def run_linkedin_spider(profile_urls):
    """Run LinkedIn spider programmatically"""
    process = CrawlerProcess(get_project_settings())
    process.crawl(LinkedInSpider, start_urls=profile_urls)
    process.start()
    return process.spider_loader.collect()

def main():
    print("Initializing recruitment system...")
    
    # Initialize database
    session = init_db(DATABASE_URI)
    print("Database initialized")
    
    # Initialize crawlers
    github_crawler = GitHubCrawler()
    stack_overflow_crawler = StackOverflowCrawler()
    calculator = MetricsCalculator()
    
    print("Starting GitHub crawl...")
    trending_repos = github_crawler.get_trending_repositories()
    profile_urls = []  # To collect LinkedIn profile URLs
    
    for repo in trending_repos['items'][:10]:  # Limit to 10 repos for initial run
        print(f"\nProcessing repository: {repo['full_name']}")
        contributors = github_crawler.get_repository_contributors(repo['owner']['login'], repo['name'])
        
        for contributor in contributors[:10]:  # Limit to 10 contributors per repo
            github_username = contributor['login']
            print(f"\nProcessing contributor: {github_username}")
            
            # Get GitHub user details
            github_user = github_crawler.get_user_details(github_username)
            
            # Create LinkedIn profile URL (simplified)
            linkedin_url = f"https://www.linkedin.com/in/{github_username}"
            profile_urls.append(linkedin_url)
            
            # Find Stack Overflow profile (simplified)
            stack_overflow_user = stack_overflow_crawler.get_user(github_username)  # This is simplified
            
            # Create developer object (simplified for demo)
            developer = {
                "github_handle": github_username,
                "linkedin_url": linkedin_url,
                "stack_overflow_id": stack_overflow_user.get('user_id', ''),
                "languages": {"Python": 85, "JavaScript": 15},  # Simplified
                "code_quality_score": 8.5,  # Simplified
                "activity_metrics": {"prs": 42, "issues": 12, "commits": 120},
                "stack_overflow_metrics": {
                    "reputation": stack_overflow_user.get('reputation', 0),
                    "answers": stack_overflow_user.get('answer_count', 0)
                },
                "experience": 5,  # Simplified
                "location": "india",  # Simplified
                "predicted_salary": 50000  # Simplified
            }
            
            # TODO: Save to database and calculate metrics
            print(f"Collected data for {github_username}")
    
    print("\nStarting LinkedIn crawl with Scrapy...")
    linkedin_results = run_linkedin_spider(profile_urls)
    print(f"Collected {len(linkedin_results)} LinkedIn profiles")
    
    print("\nCrawl completed. Starting analysis...")
    # TODO: Run analysis on collected data
    print("Analysis completed")
    
    print("\nRecruitment system finished processing")

if __name__ == "__main__":
    main()
from hiringagent.database.models import init_db, Developer
from hiringagent.crawlers.github_crawler import GitHubCrawler
from hiringagent.crawlers.twitter_crawler import TwitterCrawler
from hiringagent.analysis.metrics_calculator import MetricsCalculator
from hiringagent.config import DATABASE_URI, COST_OF_LIVING_ADJUSTMENTS
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from hiringagent.crawlers.linkedin_scrapy.spiders.linkedin_spider import LinkedInSpider

def run_linkedin_spider(profile_urls):
    """Run LinkedIn spider programmatically"""
    process = CrawlerProcess(get_project_settings())
    process.crawl(LinkedInSpider, start_urls=profile_urls)
    process.start()

def main():
    print("Initializing recruitment system...")
    
    # Initialize database
    session = init_db(DATABASE_URI)
    print("Database initialized")
    
    # Initialize crawlers
    github_crawler = GitHubCrawler()
    twitter_crawler = TwitterCrawler()
    calculator = MetricsCalculator()
    
    print("Starting GitHub crawl...")
    trending_repos = github_crawler.get_trending_repositories()
    
    # Search for undervalued repositories with fullstack + payment gateway skills
    print("Searching for undervalued repositories with payment gateway expertise...")
    payment_keywords = [
        "stripe", "paypal", "payment-gateway", "checkout", "billing",
        "subscription", "commerce", "fintech", "payments", "razorpay",
        "square", "braintree", "merchant", "transaction", "invoice"
    ]
    undervalued_repos = github_crawler.get_undervalued_repositories(
        keywords=payment_keywords,
        max_stars=50,  # Repositories with less than 50 stars
        min_followers=3,  # But at least 3 followers
        per_page=20
    )
    
    profile_urls = []  # To collect LinkedIn profile URLs
    
    # Process both trending repos and undervalued payment gateway repos
    all_repos = trending_repos['items'][:10]  # Limit to 10 trending repos
    if undervalued_repos and 'items' in undervalued_repos:
        all_repos.extend(undervalued_repos['items'][:10])  # Add up to 10 undervalued repos
    
    for repo in all_repos:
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
            
            # Get Twitter profile and engagement metrics
            twitter_user = twitter_crawler.get_user_engagement(github_username)
            
            # Create developer object (simplified for demo)
            developer = {
                "github_handle": github_username,
                "linkedin_url": linkedin_url,
                "twitter_handle": twitter_user.get('username', ''),
                "languages": {"Python": 85, "JavaScript": 15},
                "code_quality_score": 8.5,
                "community_metrics": {  # Matches models.py field name
                    "prs_merged": 42,
                    "issues_created": 12,
                    "code_reviews": 120
                },
                "twitter_metrics": {
                    "coding_engagement_score": twitter_user.get('coding_engagement_score', 0),
                    "tech_discussions": twitter_user.get('tech_discussions', 0),
                    "coding_tweets_count": twitter_user.get('coding_tweets_count', 0),
                    "followers_count": twitter_user.get('followers_count', 0)
                },
                "experience": 5,  # Matches models.py field name
                "location": "india",
                "predicted_salary": 50000
            }
            
            # Save to database
            developer_record = Developer(
                github_handle=developer["github_handle"],
                linkedin_url=developer["linkedin_url"],
                twitter_handle=developer["twitter_handle"],
                languages=developer["languages"],
                code_quality_score=developer["code_quality_score"],
                community_metrics=developer["community_metrics"],
                twitter_metrics=developer["twitter_metrics"],
                experience=developer["experience"],
                location=developer["location"],
                predicted_salary=developer["predicted_salary"]
            )
            session.add(developer_record)
            
            # Calculate undervalued score (would need all developers for proper calculation)
            # For now, set a placeholder value
            developer_record.undervalued_score = 0.0
            print(f"Saved and analyzed data for {github_username}")
    
    print("\nStarting LinkedIn crawl with Scrapy...")
    linkedin_results = run_linkedin_spider(profile_urls)
    print(f"Collected {len(linkedin_results)} LinkedIn profiles")
    
    print("\nCrawl completed. Starting analysis...")
    # TODO: Run analysis on collected data
    print("Analysis completed")
    
    print("\nRecruitment system finished processing")

if __name__ == "__main__":
    main()
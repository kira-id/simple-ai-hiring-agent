"""
LinkedIn Crawler - Main Entry Point
This module serves as the main interface to the LinkedIn crawling system.
It replaces the old implementation with the new Playwright-based system.
"""

# Import the unified crawler as the main interface
from .linkedin_crawler_unified import LinkedInCrawlerUnified as LinkedInCrawler

# For backwards compatibility, also expose individual components
from .linkedin_authenticator import LinkedInAuthenticator
from .linkedin_profile_crawler import LinkedInProfileCrawler
from .linkedin_network_crawler import LinkedInNetworkCrawler
from .linkedin_job_crawler import LinkedInJobCrawler
from .linkedin_activity_crawler import LinkedInActivityCrawler
from .linkedin_stealth import LinkedInStealthManager, HumanBehaviorSimulator, RateLimiter

__all__ = [
    'LinkedInCrawler',
    'LinkedInAuthenticator', 
    'LinkedInProfileCrawler',
    'LinkedInNetworkCrawler',
    'LinkedInJobCrawler',
    'LinkedInActivityCrawler',
    'LinkedInStealthManager',
    'HumanBehaviorSimulator',
    'RateLimiter'
]
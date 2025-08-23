"""
Unified LinkedIn Crawler using Playwright
Main orchestration class that brings together all LinkedIn crawling capabilities
"""

import asyncio
import logging
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any, Union

from playwright.async_api import async_playwright, Browser, BrowserContext

from .linkedin_authenticator import LinkedInAuthenticator
from .linkedin_profile_crawler import LinkedInProfileCrawler
from .linkedin_network_crawler import LinkedInNetworkCrawler
from .linkedin_job_crawler import LinkedInJobCrawler
from .linkedin_activity_crawler import LinkedInActivityCrawler
from .linkedin_stealth import LinkedInStealthManager, StealthBrowserConfig, ActionType
from ..database.models import Developer, init_db


class LinkedInCrawlerUnified:
    """Unified LinkedIn crawler with comprehensive data extraction capabilities"""
    
    def __init__(self, email: str, password: str, session_dir: str = "./linkedin_sessions"):
        self.email = email
        self.password = password
        self.session_dir = session_dir
        
        # Initialize components
        self.auth = LinkedInAuthenticator(email, password, session_dir)
        self.stealth_manager = LinkedInStealthManager()
        
        # Crawlers (initialized after authentication)
        self.profile_crawler = None
        self.network_crawler = None
        self.job_crawler = None
        self.activity_crawler = None
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Session data
        self.session_data = {
            'start_time': datetime.now(),
            'profiles_crawled': 0,
            'jobs_crawled': 0,
            'posts_crawled': 0,
            'connections_analyzed': 0,
            'total_data_points': 0
        }
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.end_session()
    
    async def start_session(self):
        """Initialize the crawling session"""
        try:
            self.logger.info("Starting LinkedIn crawler session...")
            
            # Start browser with stealth settings
            playwright = await async_playwright().start()
            
            browser = await playwright.chromium.launch(
                headless=False,  # Set to True for production
                args=StealthBrowserConfig.get_stealth_args()
            )
            
            # Create stealth context
            context = await browser.new_context(
                viewport=StealthBrowserConfig.get_random_viewport(),
                user_agent=StealthBrowserConfig.get_random_user_agent(),
                extra_http_headers=StealthBrowserConfig.get_stealth_headers()
            )
            
            # Apply stealth settings
            await self.stealth_manager.setup_stealth_browser(context)
            
            # Initialize authenticator with stealth-enabled browser
            self.auth.browser = browser
            self.auth.context = context
            self.auth.page = await context.new_page()
            
            # Authenticate
            login_success = await self.auth.login()
            if not login_success:
                raise Exception("Authentication failed")
            
            # Initialize crawlers
            self.profile_crawler = LinkedInProfileCrawler(self.auth)
            self.network_crawler = LinkedInNetworkCrawler(self.auth)
            self.job_crawler = LinkedInJobCrawler(self.auth)
            self.activity_crawler = LinkedInActivityCrawler(self.auth)
            
            self.logger.info("✅ LinkedIn crawler session started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to start session: {e}")
            raise
    
    async def end_session(self):
        """Clean up the crawling session"""
        try:
            # Export session statistics
            stats_file = os.path.join(self.session_dir, f"session_stats_{int(datetime.now().timestamp())}.json")
            self.export_session_stats(stats_file)
            
            # Close browser
            await self.auth.close()
            
            self.logger.info("✅ LinkedIn crawler session ended successfully")
            
        except Exception as e:
            self.logger.error(f"Error ending session: {e}")
    
    # Profile-related methods
    async def crawl_profile_comprehensive(self, profile_url: str) -> Dict[str, Any]:
        """Crawl comprehensive profile data"""
        try:
            self.logger.info(f"Crawling comprehensive profile: {profile_url}")
            
            profile_data = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.profile_crawler.extract_profile,
                await self.auth.get_page(),
                profile_url=profile_url
            )
            
            if profile_data:
                self.session_data['profiles_crawled'] += 1
                self.session_data['total_data_points'] += len(str(profile_data))
                
                # Add excitement and interest analysis
                profile_data['excitement_analysis'] = self._analyze_profile_excitement(profile_data)
                profile_data['interest_analysis'] = self._analyze_profile_interests(profile_data)
                
                self.logger.info(f"✅ Profile crawled successfully: {profile_data.get('basic_info', {}).get('name', 'Unknown')}")
            
            return profile_data
            
        except Exception as e:
            self.logger.error(f"Error crawling profile {profile_url}: {e}")
            return {}
    
    async def crawl_multiple_profiles(self, profile_urls: List[str], delay_range: tuple = (5, 15)) -> List[Dict[str, Any]]:
        """Crawl multiple profiles with intelligent delays"""
        results = []
        
        for i, profile_url in enumerate(profile_urls):
            try:
                self.logger.info(f"Crawling profile {i+1}/{len(profile_urls)}: {profile_url}")
                
                profile_data = await self.crawl_profile_comprehensive(profile_url)
                if profile_data:
                    results.append(profile_data)
                
                # Intelligent delay between profiles
                if i < len(profile_urls) - 1:  # Don't delay after the last profile
                    delay = await self.stealth_manager.behavior_simulator.human_delay(delay_range[0], delay_range[1])
                    self.logger.info(f"Waiting {delay:.1f}s before next profile...")
                
            except Exception as e:
                self.logger.error(f"Failed to crawl profile {profile_url}: {e}")
                # Add longer delay after errors
                if i < len(profile_urls) - 1:
                    await self.stealth_manager.behavior_simulator.human_delay(10, 30)
                continue
        
        self.logger.info(f"✅ Completed crawling {len(results)}/{len(profile_urls)} profiles")
        return results
    
    # Network-related methods
    async def analyze_network_comprehensive(self, max_connections: int = 500) -> Dict[str, Any]:
        """Perform comprehensive network analysis"""
        try:
            self.logger.info("Starting comprehensive network analysis...")
            
            # Extract connections
            connections_data = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.network_crawler.extract_connections,
                await self.auth.get_page(),
                max_connections=max_connections
            )
            
            # Extract network insights
            network_insights = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.network_crawler.extract_network_insights,
                await self.auth.get_page()
            )
            
            # Extract following list
            following_data = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.network_crawler.extract_following_list,
                await self.auth.get_page(),
                max_following=200
            )
            
            # Combine all network data
            comprehensive_network = {
                'connections': connections_data,
                'insights': network_insights,
                'following': following_data,
                'analysis_timestamp': datetime.now().isoformat(),
                'comprehensive_metrics': self._calculate_network_metrics(connections_data, network_insights, following_data)
            }
            
            if connections_data.get('connections'):
                self.session_data['connections_analyzed'] += len(connections_data['connections'])
            
            self.logger.info("✅ Network analysis completed successfully")
            return comprehensive_network
            
        except Exception as e:
            self.logger.error(f"Error in network analysis: {e}")
            return {}
    
    async def find_mutual_connections_batch(self, profile_urls: List[str]) -> Dict[str, Dict[str, Any]]:
        """Find mutual connections for multiple profiles"""
        mutual_connections_data = {}
        
        for profile_url in profile_urls:
            try:
                self.logger.info(f"Finding mutual connections for: {profile_url}")
                
                mutual_data = await self.stealth_manager.safe_action(
                    ActionType.PAGE_LOAD,
                    self.network_crawler.extract_mutual_connections,
                    await self.auth.get_page(),
                    profile_url=profile_url
                )
                
                mutual_connections_data[profile_url] = mutual_data
                
                # Delay between requests
                await self.stealth_manager.behavior_simulator.human_delay(3, 8)
                
            except Exception as e:
                self.logger.error(f"Error finding mutual connections for {profile_url}: {e}")
                mutual_connections_data[profile_url] = {}
        
        return mutual_connections_data
    
    # Job-related methods
    async def search_jobs_comprehensive(self, search_criteria: Dict[str, Any], max_jobs: int = 100) -> Dict[str, Any]:
        """Perform comprehensive job search"""
        try:
            self.logger.info(f"Searching jobs with criteria: {search_criteria}")
            
            job_search_results = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.job_crawler.search_jobs,
                await self.auth.get_page(),
                keywords=search_criteria.get('keywords', ''),
                location=search_criteria.get('location', ''),
                job_type=search_criteria.get('job_type', ''),
                experience_level=search_criteria.get('experience_level', ''),
                max_jobs=max_jobs
            )
            
            if job_search_results.get('jobs'):
                self.session_data['jobs_crawled'] += len(job_search_results['jobs'])
            
            self.logger.info(f"✅ Found {len(job_search_results.get('jobs', []))} jobs")
            return job_search_results
            
        except Exception as e:
            self.logger.error(f"Error searching jobs: {e}")
            return {}
    
    async def extract_job_details_batch(self, job_urls: List[str]) -> List[Dict[str, Any]]:
        """Extract detailed information for multiple jobs"""
        job_details = []
        
        for job_url in job_urls:
            try:
                self.logger.info(f"Extracting job details: {job_url}")
                
                job_data = await self.stealth_manager.safe_action(
                    ActionType.PAGE_LOAD,
                    self.job_crawler.extract_job_details,
                    await self.auth.get_page(),
                    job_url=job_url
                )
                
                if job_data:
                    job_details.append(job_data)
                
                # Delay between job extractions
                await self.stealth_manager.behavior_simulator.human_delay(2, 6)
                
            except Exception as e:
                self.logger.error(f"Error extracting job details from {job_url}: {e}")
                continue
        
        return job_details
    
    async def analyze_company_comprehensive(self, company_url: str) -> Dict[str, Any]:
        """Perform comprehensive company analysis"""
        try:
            self.logger.info(f"Analyzing company: {company_url}")
            
            # Extract company profile
            company_data = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.job_crawler.extract_company_profile,
                await self.auth.get_page(),
                company_url=company_url
            )
            
            # Extract company posts if available
            if company_data:
                company_posts = await self.stealth_manager.safe_action(
                    ActionType.PAGE_LOAD,
                    self.activity_crawler.extract_company_posts,
                    await self.auth.get_page(),
                    company_url=company_url,
                    max_posts=20
                )
                
                company_data['social_activity'] = company_posts
                
                # Analyze hiring insights
                company_name = company_data.get('basic_info', {}).get('name', '')
                if company_name:
                    hiring_insights = await self.stealth_manager.safe_action(
                        ActionType.PAGE_LOAD,
                        self.job_crawler.extract_hiring_insights,
                        await self.auth.get_page(),
                        company_name=company_name
                    )
                    company_data['hiring_insights'] = hiring_insights
            
            self.logger.info("✅ Company analysis completed")
            return company_data
            
        except Exception as e:
            self.logger.error(f"Error analyzing company {company_url}: {e}")
            return {}
    
    # Activity-related methods
    async def monitor_activity_feed(self, max_posts: int = 50) -> Dict[str, Any]:
        """Monitor and analyze activity feed"""
        try:
            self.logger.info("Monitoring activity feed...")
            
            activity_data = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.activity_crawler.extract_activity_feed,
                await self.auth.get_page(),
                max_posts=max_posts
            )
            
            if activity_data.get('feed_posts'):
                self.session_data['posts_crawled'] += len(activity_data['feed_posts'])
                
                # Add advanced analysis
                activity_data['advanced_analysis'] = self._analyze_feed_trends(activity_data['feed_posts'])
            
            self.logger.info(f"✅ Monitored {len(activity_data.get('feed_posts', []))} posts from feed")
            return activity_data
            
        except Exception as e:
            self.logger.error(f"Error monitoring activity feed: {e}")
            return {}
    
    async def extract_user_activity_comprehensive(self, profile_url: str, max_posts: int = 30) -> Dict[str, Any]:
        """Extract comprehensive user activity data"""
        try:
            self.logger.info(f"Extracting user activity: {profile_url}")
            
            user_activity = await self.stealth_manager.safe_action(
                ActionType.PAGE_LOAD,
                self.activity_crawler.extract_user_posts,
                await self.auth.get_page(),
                profile_url=profile_url,
                max_posts=max_posts
            )
            
            if user_activity.get('user_posts'):
                self.session_data['posts_crawled'] += len(user_activity['user_posts'])
                
                # Add engagement analysis
                user_activity['engagement_insights'] = self._analyze_user_engagement_patterns(user_activity['user_posts'])
            
            self.logger.info("✅ User activity extraction completed")
            return user_activity
            
        except Exception as e:
            self.logger.error(f"Error extracting user activity {profile_url}: {e}")
            return {}
    
    async def track_hashtag_trends(self, hashtags: List[str], max_posts_per_hashtag: int = 30) -> Dict[str, Any]:
        """Track trends for multiple hashtags"""
        hashtag_trends = {}
        
        for hashtag in hashtags:
            try:
                self.logger.info(f"Tracking hashtag: {hashtag}")
                
                hashtag_data = await self.stealth_manager.safe_action(
                    ActionType.PAGE_LOAD,
                    self.activity_crawler.extract_hashtag_posts,
                    await self.auth.get_page(),
                    hashtag=hashtag,
                    max_posts=max_posts_per_hashtag
                )
                
                hashtag_trends[hashtag] = hashtag_data
                
                if hashtag_data.get('posts'):
                    self.session_data['posts_crawled'] += len(hashtag_data['posts'])
                
                # Delay between hashtag searches
                await self.stealth_manager.behavior_simulator.human_delay(5, 12)
                
            except Exception as e:
                self.logger.error(f"Error tracking hashtag {hashtag}: {e}")
                hashtag_trends[hashtag] = {}
        
        # Cross-hashtag analysis
        hashtag_trends['cross_analysis'] = self._analyze_hashtag_trends(hashtag_trends)
        
        return hashtag_trends
    
    # Database integration methods
    async def save_profile_to_database(self, profile_data: Dict[str, Any], db_session) -> Optional[Developer]:
        """Save profile data to database"""
        try:
            # Extract key information for database
            basic_info = profile_data.get('basic_info', {})
            
            developer = Developer(
                github_handle=None,  # Will be populated by other crawlers
                linkedin_url=profile_data.get('url', ''),
                twitter_handle=None,  # Will be populated by other crawlers
                languages=profile_data.get('profile_metrics', {}).get('skills', []),
                code_quality_score=None,  # Will be calculated later
                technical_debt_ratio=None,  # Will be calculated later
                documentation_coverage=None,  # Will be calculated later
                activity_metrics=profile_data.get('passion_indicators', {}),
                community_metrics=profile_data.get('network_info', {}),
                project_metrics=profile_data.get('projects', []),
                language_distribution={},  # Will be populated from skills
                twitter_metrics={},  # Will be populated by Twitter crawler
                experience=profile_data.get('profile_metrics', {}).get('total_experience_years', 0),
                location=basic_info.get('location', ''),
                predicted_salary=None,  # Will be calculated
                undervalued_score=None,  # Will be calculated
                cost_of_living_adjustment=None,  # Will be calculated
                
                # Excitement metrics
                excitement_score=profile_data.get('excitement_analysis', {}).get('overall_score', 0),
                excitement_consistency=profile_data.get('excitement_analysis', {}).get('consistency_score', 0),
                excitement_intensity=profile_data.get('excitement_analysis', {}).get('intensity_score', 0),
                weekend_activity_ratio=0,  # Will be calculated from activity patterns
                evening_activity_ratio=0,  # Will be calculated from activity patterns
                activity_velocity=0,  # Will be calculated from posting patterns
                
                # Interest metrics
                interests=profile_data.get('interest_analysis', {}),
                tech_domains=profile_data.get('skills', []),
                learning_patterns=profile_data.get('certifications', []),
                passion_indicators=profile_data.get('passion_indicators', {}),
                primary_interests=profile_data.get('interest_analysis', {}).get('top_interests', []),
                interest_diversity=profile_data.get('interest_analysis', {}).get('diversity_score', 0)
            )
            
            db_session.add(developer)
            db_session.commit()
            
            self.logger.info(f"✅ Profile saved to database: {basic_info.get('name', 'Unknown')}")
            return developer
            
        except Exception as e:
            self.logger.error(f"Error saving profile to database: {e}")
            db_session.rollback()
            return None
    
    # Analysis methods
    def _analyze_profile_excitement(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze excitement indicators from profile"""
        excitement_analysis = {
            'overall_score': 0,
            'consistency_score': 0,
            'intensity_score': 0,
            'indicators': []
        }
        
        try:
            # Analyze passion indicators
            passion_data = profile_data.get('passion_indicators', {})
            if passion_data:
                excitement_analysis['overall_score'] = passion_data.get('passion_score', 0)
                excitement_analysis['indicators'] = passion_data.get('enthusiasm_keywords', [])
            
            # Analyze activity patterns
            certifications = len(profile_data.get('certifications', []))
            projects = len(profile_data.get('projects', []))
            volunteer = len(profile_data.get('volunteer_experience', []))
            
            # Calculate intensity based on activities
            activity_intensity = min(100, (certifications * 15) + (projects * 10) + (volunteer * 8))
            excitement_analysis['intensity_score'] = activity_intensity
            
            # Calculate consistency based on profile completeness
            metrics = profile_data.get('profile_metrics', {})
            completeness = metrics.get('completeness_score', 0)
            excitement_analysis['consistency_score'] = completeness
            
        except Exception as e:
            self.logger.warning(f"Error analyzing profile excitement: {e}")
        
        return excitement_analysis
    
    def _analyze_profile_interests(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze interest patterns from profile"""
        interest_analysis = {
            'top_interests': [],
            'diversity_score': 0,
            'learning_orientation': 0,
            'technical_focus': []
        }
        
        try:
            # Analyze skills for technical interests
            skills = profile_data.get('skills', [])
            if skills:
                # Categorize skills
                categories = {
                    'programming': ['python', 'java', 'javascript', 'react', 'angular', 'node'],
                    'data': ['sql', 'tableau', 'analytics', 'data science', 'machine learning'],
                    'cloud': ['aws', 'azure', 'gcp', 'docker', 'kubernetes'],
                    'management': ['project management', 'agile', 'scrum', 'leadership']
                }
                
                skill_categories = {}
                for skill in skills:
                    skill_lower = skill.lower()
                    for category, keywords in categories.items():
                        if any(keyword in skill_lower for keyword in keywords):
                            skill_categories[category] = skill_categories.get(category, 0) + 1
                            break
                
                interest_analysis['technical_focus'] = list(skill_categories.keys())
                interest_analysis['diversity_score'] = len(skill_categories) * 20  # Max 100
            
            # Analyze learning orientation
            certifications = len(profile_data.get('certifications', []))
            courses = len(profile_data.get('courses', []))
            learning_score = min(100, (certifications * 20) + (courses * 10))
            interest_analysis['learning_orientation'] = learning_score
            
            # Extract top interests
            all_interests = []
            all_interests.extend(profile_data.get('skills', [])[:5])  # Top 5 skills
            all_interests.extend([cert.get('name', '') for cert in profile_data.get('certifications', [])][:3])
            interest_analysis['top_interests'] = all_interests
            
        except Exception as e:
            self.logger.warning(f"Error analyzing profile interests: {e}")
        
        return interest_analysis
    
    def _calculate_network_metrics(self, connections_data: Dict, insights_data: Dict, following_data: Dict) -> Dict[str, Any]:
        """Calculate comprehensive network metrics"""
        metrics = {
            'network_strength': 0,
            'influence_score': 0,
            'diversity_index': 0,
            'engagement_level': 0
        }
        
        try:
            # Network strength based on connection quality
            connections = connections_data.get('connections', [])
            if connections:
                mutual_connections = sum(conn.get('mutual_connections', 0) for conn in connections)
                avg_mutual = mutual_connections / len(connections) if connections else 0
                metrics['network_strength'] = min(100, avg_mutual * 10)
            
            # Influence score based on followers/following ratio
            following_list = following_data.get('following_list', [])
            total_following = len(following_list)
            
            # Estimate followers from connections (simplified)
            estimated_followers = len(connections) * 2  # Rough estimate
            
            if total_following > 0:
                influence_ratio = estimated_followers / total_following
                metrics['influence_score'] = min(100, influence_ratio * 20)
            
            # Diversity index based on connection locations/companies
            analysis = connections_data.get('connection_analysis', {})
            unique_companies = len(analysis.get('companies', {}))
            unique_locations = len(analysis.get('locations', {}))
            
            diversity_score = min(100, (unique_companies * 2) + (unique_locations * 3))
            metrics['diversity_index'] = diversity_score
            
        except Exception as e:
            self.logger.warning(f"Error calculating network metrics: {e}")
        
        return metrics
    
    def _analyze_feed_trends(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze trends from activity feed"""
        trends = {
            'trending_topics': {},
            'engagement_patterns': {},
            'content_types': {},
            'posting_times': {}
        }
        
        try:
            # Analyze hashtags for trending topics
            all_hashtags = []
            for post in posts:
                hashtags = post.get('content', {}).get('hashtags', [])
                all_hashtags.extend(hashtags)
            
            hashtag_frequency = {}
            for hashtag in all_hashtags:
                hashtag_frequency[hashtag] = hashtag_frequency.get(hashtag, 0) + 1
            
            # Get top trending hashtags
            trending = sorted(hashtag_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
            trends['trending_topics'] = dict(trending)
            
            # Analyze content types
            content_types = {}
            for post in posts:
                post_type = post.get('metadata', {}).get('post_type', 'unknown')
                content_types[post_type] = content_types.get(post_type, 0) + 1
            
            trends['content_types'] = content_types
            
            # Analyze engagement patterns
            total_engagement = 0
            engagement_posts = 0
            
            for post in posts:
                engagement = post.get('engagement', {})
                post_engagement = (
                    engagement.get('total_reactions', 0) +
                    engagement.get('comments', 0) +
                    engagement.get('shares', 0)
                )
                if post_engagement > 0:
                    total_engagement += post_engagement
                    engagement_posts += 1
            
            if engagement_posts > 0:
                trends['engagement_patterns']['average_engagement'] = total_engagement / engagement_posts
                trends['engagement_patterns']['engagement_rate'] = (engagement_posts / len(posts)) * 100
            
        except Exception as e:
            self.logger.warning(f"Error analyzing feed trends: {e}")
        
        return trends
    
    def _analyze_user_engagement_patterns(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze user's engagement patterns"""
        patterns = {
            'avg_engagement_per_post': 0,
            'best_performing_content_type': '',
            'posting_consistency': 0,
            'audience_response_quality': 0
        }
        
        try:
            if not posts:
                return patterns
            
            # Calculate average engagement
            total_engagement = 0
            content_type_engagement = {}
            
            for post in posts:
                engagement = post.get('engagement', {})
                post_engagement = (
                    engagement.get('total_reactions', 0) +
                    engagement.get('comments', 0) +
                    engagement.get('shares', 0)
                )
                total_engagement += post_engagement
                
                # Track by content type
                post_type = post.get('metadata', {}).get('post_type', 'unknown')
                if post_type not in content_type_engagement:
                    content_type_engagement[post_type] = {'total': 0, 'count': 0}
                content_type_engagement[post_type]['total'] += post_engagement
                content_type_engagement[post_type]['count'] += 1
            
            patterns['avg_engagement_per_post'] = total_engagement / len(posts)
            
            # Find best performing content type
            best_type = ''
            best_avg = 0
            for content_type, data in content_type_engagement.items():
                if data['count'] > 0:
                    avg_engagement = data['total'] / data['count']
                    if avg_engagement > best_avg:
                        best_avg = avg_engagement
                        best_type = content_type
            
            patterns['best_performing_content_type'] = best_type
            
            # Calculate posting consistency (simplified)
            patterns['posting_consistency'] = min(100, len(posts) * 5)  # 5 points per post, max 100
            
        except Exception as e:
            self.logger.warning(f"Error analyzing user engagement patterns: {e}")
        
        return patterns
    
    def _analyze_hashtag_trends(self, hashtag_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze trends across multiple hashtags"""
        cross_analysis = {
            'most_active_hashtag': '',
            'highest_engagement_hashtag': '',
            'trending_themes': [],
            'content_overlap': {}
        }
        
        try:
            hashtag_stats = {}
            
            for hashtag, data in hashtag_data.items():
                if hashtag == 'cross_analysis':  # Skip our own analysis key
                    continue
                
                posts = data.get('posts', [])
                metrics = data.get('hashtag_metrics', {})
                
                hashtag_stats[hashtag] = {
                    'post_count': len(posts),
                    'avg_engagement': metrics.get('avg_engagement_per_post', 0),
                    'total_contributors': len(metrics.get('top_contributors', {}))
                }
            
            # Find most active hashtag
            if hashtag_stats:
                most_active = max(hashtag_stats.items(), key=lambda x: x[1]['post_count'])
                cross_analysis['most_active_hashtag'] = most_active[0]
                
                # Find highest engagement hashtag
                highest_engagement = max(hashtag_stats.items(), key=lambda x: x[1]['avg_engagement'])
                cross_analysis['highest_engagement_hashtag'] = highest_engagement[0]
            
        except Exception as e:
            self.logger.warning(f"Error analyzing hashtag trends: {e}")
        
        return cross_analysis
    
    # Utility methods
    def export_session_stats(self, filepath: str):
        """Export comprehensive session statistics"""
        try:
            session_stats = {
                'session_info': {
                    'start_time': self.session_data['start_time'].isoformat(),
                    'end_time': datetime.now().isoformat(),
                    'duration_minutes': (datetime.now() - self.session_data['start_time']).total_seconds() / 60,
                    'email_account': self.email,
                    'session_directory': self.session_dir
                },
                'crawling_statistics': self.session_data,
                'stealth_statistics': self.stealth_manager.get_session_stats(),
                'performance_metrics': {
                    'avg_profiles_per_minute': self.session_data['profiles_crawled'] / max(1, (datetime.now() - self.session_data['start_time']).total_seconds() / 60),
                    'avg_jobs_per_minute': self.session_data['jobs_crawled'] / max(1, (datetime.now() - self.session_data['start_time']).total_seconds() / 60),
                    'avg_posts_per_minute': self.session_data['posts_crawled'] / max(1, (datetime.now() - self.session_data['start_time']).total_seconds() / 60),
                    'total_data_points': self.session_data['total_data_points']
                }
            }
            
            with open(filepath, 'w') as f:
                json.dump(session_stats, f, indent=2, default=str)
            
            self.logger.info(f"✅ Session statistics exported to {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error exporting session stats: {e}")
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get a summary of the current session"""
        duration = datetime.now() - self.session_data['start_time']
        
        return {
            'session_duration_minutes': duration.total_seconds() / 60,
            'profiles_crawled': self.session_data['profiles_crawled'],
            'jobs_crawled': self.session_data['jobs_crawled'],
            'posts_crawled': self.session_data['posts_crawled'],
            'connections_analyzed': self.session_data['connections_analyzed'],
            'total_data_points': self.session_data['total_data_points'],
            'current_risk_level': self.stealth_manager.detection_monitor.get_current_risk_level(),
            'actions_per_minute': self.stealth_manager.get_session_stats().get('actions_per_minute', 0)
        }


# Example usage and comprehensive testing
async def main():
    """Example usage of the unified LinkedIn crawler"""
    
    # Configuration
    email = input("Enter LinkedIn email: ")
    password = input("Enter LinkedIn password: ")
    
    async with LinkedInCrawlerUnified(email, password) as crawler:
        print("🚀 LinkedIn crawler session started successfully!")
        
        # Example 1: Crawl a single profile comprehensively
        print("\n📊 Example 1: Comprehensive Profile Analysis")
        profile_url = input("Enter a LinkedIn profile URL to analyze: ")
        if profile_url:
            profile_data = await crawler.crawl_profile_comprehensive(profile_url)
            print(f"✅ Profile analysis completed. Data points collected: {len(str(profile_data))}")
        
        # Example 2: Network analysis
        print("\n🌐 Example 2: Network Analysis")
        if input("Analyze your network? (y/n): ").lower() == 'y':
            network_data = await crawler.analyze_network_comprehensive(max_connections=100)
            print(f"✅ Network analysis completed. Connections analyzed: {len(network_data.get('connections', {}).get('connections', []))}")
        
        # Example 3: Job search
        print("\n💼 Example 3: Job Search")
        if input("Search for jobs? (y/n): ").lower() == 'y':
            keywords = input("Enter job keywords: ")
            location = input("Enter location (optional): ")
            
            search_criteria = {
                'keywords': keywords,
                'location': location,
                'job_type': 'full-time',
                'experience_level': 'mid-senior level'
            }
            
            job_results = await crawler.search_jobs_comprehensive(search_criteria, max_jobs=20)
            print(f"✅ Job search completed. Jobs found: {len(job_results.get('jobs', []))}")
        
        # Example 4: Activity feed monitoring
        print("\n📱 Example 4: Activity Feed Monitoring")
        if input("Monitor activity feed? (y/n): ").lower() == 'y':
            activity_data = await crawler.monitor_activity_feed(max_posts=20)
            print(f"✅ Activity feed monitored. Posts analyzed: {len(activity_data.get('feed_posts', []))}")
        
        # Session summary
        print("\n📈 Session Summary:")
        summary = crawler.get_session_summary()
        for key, value in summary.items():
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
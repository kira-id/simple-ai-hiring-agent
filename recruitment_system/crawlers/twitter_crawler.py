import time
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import requests
from config import (
    TWITTER_BEARER_TOKEN
)


class TwitterCrawler:
    def __init__(self, bearer_token: str = None):
        self.bearer_token = bearer_token or TWITTER_BEARER_TOKEN
        self.base_url = "https://api.twitter.com/2"
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.bearer_token}",
            "User-Agent": "TwitterCrawler/1.0"
        })
        
        # Rate limiting tracking
        self.rate_limit_remaining = None
        self.rate_limit_reset = 0
        
        # Coding-related keywords and hashtags for engagement analysis
        self.coding_keywords = {
            'programming_languages': [
                'python', 'javascript', 'java', 'cpp', 'csharp', 'ruby', 'go', 'rust', 'php', 
                'swift', 'kotlin', 'typescript', 'scala', 'haskell', 'clojure', 'perl', 'lua'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'spring', 'laravel', 'rails',
                'express', 'nextjs', 'nuxt', 'gatsby', 'svelte', 'fastapi', 'nodejs'
            ],
            'technologies': [
                'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'terraform', 'ansible',
                'jenkins', 'gitlab', 'github', 'cicd', 'devops', 'microservices', 'api',
                'database', 'mongodb', 'postgresql', 'mysql', 'redis', 'elasticsearch'
            ],
            'concepts': [
                'algorithm', 'datastructures', 'machinelearning', 'ai', 'blockchain',
                'cybersecurity', 'frontend', 'backend', 'fullstack', 'mobile', 'web',
                'testing', 'tdd', 'agile', 'scrum', 'opensource'
            ]
        }
        
        self.coding_hashtags = [
            '#coding', '#programming', '#developer', '#webdev', '#javascript', '#python',
            '#reactjs', '#nodejs', '#machinelearning', '#ai', '#opensource', '#github',
            '#webdevelopment', '#softwaredevelopment', '#coding', '#tech', '#devlife',
            '#100daysofcode', '#learntocode', '#webdesign', '#frontend', '#backend'
        ]

    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Get user information by username"""
        try:
            self._check_rate_limit()
            
            url = f"{self.base_url}/users/by/username/{username}"
            params = {
                'user.fields': 'created_at,description,location,public_metrics,verified,profile_image_url'
            }
            
            response = self._make_request(url, params)
            if response and 'data' in response:
                return response['data']
            return None
        except Exception as e:
            print(f"Error getting user {username}: {e}")
            return None

    def get_user_tweets(self, user_id: str, max_results: int = 100, days_back: int = 30) -> List[Dict]:
        """Get recent tweets from a user"""
        try:
            self._check_rate_limit()
            
            # Calculate start time (X API uses ISO format)
            start_time = (datetime.now() - timedelta(days=days_back)).isoformat() + 'Z'
            
            url = f"{self.base_url}/users/{user_id}/tweets"
            params = {
                'max_results': min(max_results, 100),  # API limit is 100 per request
                'start_time': start_time,
                'tweet.fields': 'created_at,public_metrics,context_annotations,lang',
                'expansions': 'referenced_tweets.id',
                'exclude': 'retweets,replies'  # Focus on original content
            }
            
            response = self._make_request(url, params)
            if response and 'data' in response:
                return response['data']
            return []
        except Exception as e:
            print(f"Error getting tweets for user {user_id}: {e}")
            return []

    def get_user_engagement(self, github_username: str) -> Dict:
        """
        Analyze a user's Twitter engagement with coding content
        Returns engagement metrics and coding activity score
        """
        try:
            # Try to find user by GitHub username (many devs use same handle)
            user_data = self.get_user_by_username(github_username)
            if not user_data:
                return self._empty_engagement_data()
            
            user_id = user_data['id']
            tweets = self.get_user_tweets(user_id, max_results=200, days_back=90)
            
            if not tweets:
                return self._empty_engagement_data()
            
            # Analyze tweets for coding engagement
            engagement_metrics = self._analyze_coding_engagement(tweets, user_data)
            
            return {
                'username': user_data.get('username', ''),
                'user_id': user_id,
                'coding_engagement_score': engagement_metrics['coding_engagement_score'],
                'tech_discussions': engagement_metrics['tech_discussions'],
                'coding_tweets_count': engagement_metrics['coding_tweets_count'],
                'followers_count': user_data.get('public_metrics', {}).get('followers_count', 0),
                'following_count': user_data.get('public_metrics', {}).get('following_count', 0),
                'tweet_count': user_data.get('public_metrics', {}).get('tweet_count', 0),
                'avg_engagement_rate': engagement_metrics['avg_engagement_rate'],
                'top_coding_topics': engagement_metrics['top_coding_topics'],
                'activity_consistency': engagement_metrics['activity_consistency'],
                'profile_coding_indicators': engagement_metrics['profile_coding_indicators']
            }
            
        except Exception as e:
            print(f"Error analyzing engagement for {github_username}: {e}")
            return self._empty_engagement_data()

    def _analyze_coding_engagement(self, tweets: List[Dict], user_data: Dict) -> Dict:
        """Analyze tweets for coding-related content and engagement"""
        
        coding_tweets = []
        total_engagement = 0
        topic_mentions = {}
        
        for tweet in tweets:
            text = tweet.get('text', '').lower()
            metrics = tweet.get('public_metrics', {})
            
            # Check if tweet is coding-related
            coding_score = self._calculate_tweet_coding_score(text)
            if coding_score > 0:
                coding_tweets.append({
                    'text': text,
                    'coding_score': coding_score,
                    'metrics': metrics,
                    'created_at': tweet.get('created_at')
                })
                
                # Track engagement
                engagement = (
                    metrics.get('like_count', 0) + 
                    metrics.get('retweet_count', 0) * 2 +  # Retweets weighted more
                    metrics.get('reply_count', 0) * 1.5 +
                    metrics.get('quote_count', 0) * 1.5
                )
                total_engagement += engagement
                
                # Track topics mentioned
                topics = self._extract_coding_topics(text)
                for topic in topics:
                    topic_mentions[topic] = topic_mentions.get(topic, 0) + 1
        
        # Calculate metrics
        coding_tweets_count = len(coding_tweets)
        total_tweets = len(tweets)
        
        # Coding engagement score (0-100)
        coding_ratio = coding_tweets_count / max(total_tweets, 1)
        avg_engagement = total_engagement / max(coding_tweets_count, 1)
        followers_impact = min(user_data.get('public_metrics', {}).get('followers_count', 0) / 1000, 10)
        
        coding_engagement_score = min(100, (
            coding_ratio * 40 +  # 40% weight on coding content ratio
            min(avg_engagement / 10, 30) +  # 30% weight on engagement per tweet
            min(followers_impact, 20) +  # 20% weight on follower count
            min(coding_tweets_count / 5, 10)  # 10% weight on volume of coding tweets
        ))
        
        # Profile analysis
        bio = user_data.get('description', '').lower()
        profile_indicators = self._analyze_profile_coding_indicators(bio)
        
        # Activity consistency (tweets spread over time)
        consistency_score = self._calculate_activity_consistency(coding_tweets)
        
        return {
            'coding_engagement_score': round(coding_engagement_score, 2),
            'tech_discussions': sum(1 for tweet in coding_tweets if tweet['coding_score'] > 0.7),
            'coding_tweets_count': coding_tweets_count,
            'avg_engagement_rate': round(avg_engagement, 2),
            'top_coding_topics': sorted(topic_mentions.items(), key=lambda x: x[1], reverse=True)[:5],
            'activity_consistency': consistency_score,
            'profile_coding_indicators': profile_indicators
        }

    def _calculate_tweet_coding_score(self, text: str) -> float:
        """Calculate how coding-related a tweet is (0.0 to 1.0)"""
        score = 0.0
        text_lower = text.lower()
        
        # Check for direct coding keywords
        for category, keywords in self.coding_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # Weight different categories differently
                    weights = {
                        'programming_languages': 0.3,
                        'frameworks': 0.25,
                        'technologies': 0.2,
                        'concepts': 0.15
                    }
                    score += weights.get(category, 0.1)
        
        # Check for coding hashtags
        for hashtag in self.coding_hashtags:
            if hashtag.lower() in text_lower:
                score += 0.2
        
        # Check for code patterns (basic detection)
        code_patterns = [
            r'`[^`]+`',  # Inline code
            r'```[\s\S]*?```',  # Code blocks
            r'function\s*\(',  # Function declarations
            r'class\s+\w+',  # Class declarations
            r'import\s+\w+',  # Import statements
            r'from\s+\w+\s+import',  # Python imports
            r'\w+\(\)',  # Function calls
            r'{\s*[\w\s:,]+\s*}',  # Object literals
        ]
        
        for pattern in code_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 0.15
                break  # Don't double count
        
        # Check for tech discussion indicators
        discussion_indicators = [
            'best practices', 'code review', 'debugging', 'performance', 
            'optimization', 'architecture', 'design pattern', 'tutorial',
            'learning', 'documentation', 'testing', 'deployment'
        ]
        
        for indicator in discussion_indicators:
            if indicator in text_lower:
                score += 0.1
                break
        
        return min(score, 1.0)  # Cap at 1.0

    def _extract_coding_topics(self, text: str) -> List[str]:
        """Extract coding topics mentioned in text"""
        topics = []
        text_lower = text.lower()
        
        for category, keywords in self.coding_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    topics.append(keyword)
        
        return list(set(topics))  # Remove duplicates

    def _analyze_profile_coding_indicators(self, bio: str) -> Dict:
        """Analyze user bio for coding-related indicators"""
        indicators = {
            'mentions_programming': False,
            'mentions_languages': [],
            'mentions_role': [],
            'mentions_company_type': False
        }
        
        bio_lower = bio.lower()
        
        # Check for programming mentions
        prog_terms = ['developer', 'programmer', 'engineer', 'coder', 'architect', 'devops']
        indicators['mentions_programming'] = any(term in bio_lower for term in prog_terms)
        
        # Extract mentioned languages
        for lang in self.coding_keywords['programming_languages']:
            if lang in bio_lower:
                indicators['mentions_languages'].append(lang)
        
        # Check for tech roles
        roles = ['frontend', 'backend', 'fullstack', 'mobile', 'web', 'data', 'ml', 'ai']
        for role in roles:
            if role in bio_lower:
                indicators['mentions_role'].append(role)
        
        # Check for tech company indicators
        company_indicators = ['startup', 'tech', 'software', 'saas', 'fintech', 'edtech']
        indicators['mentions_company_type'] = any(term in bio_lower for term in company_indicators)
        
        return indicators

    def _calculate_activity_consistency(self, coding_tweets: List[Dict]) -> float:
        """Calculate how consistently user posts coding content (0-100)"""
        if not coding_tweets:
            return 0.0
        
        # Group tweets by date
        dates = {}
        for tweet in coding_tweets:
            if 'created_at' in tweet:
                date = tweet['created_at'][:10]  # Extract YYYY-MM-DD
                dates[date] = dates.get(date, 0) + 1
        
        if len(dates) <= 1:
            return 50.0  # Neutral score for limited data
        
        # Calculate variance in posting frequency
        daily_counts = list(dates.values())
        avg_daily = sum(daily_counts) / len(daily_counts)
        variance = sum((count - avg_daily) ** 2 for count in daily_counts) / len(daily_counts)
        
        # Convert variance to consistency score (lower variance = higher consistency)
        consistency = max(0, 100 - (variance * 10))
        return min(consistency, 100)

    def _empty_engagement_data(self) -> Dict:
        """Return empty engagement data structure"""
        return {
            'username': '',
            'user_id': '',
            'coding_engagement_score': 0,
            'tech_discussions': 0,
            'coding_tweets_count': 0,
            'followers_count': 0,
            'following_count': 0,
            'tweet_count': 0,
            'avg_engagement_rate': 0.0,
            'top_coding_topics': [],
            'activity_consistency': 0.0,
            'profile_coding_indicators': {}
        }

    def _make_request(self, url: str, params: Dict = None) -> Optional[Dict]:
        """Make API request with error handling"""
        try:
            response = self.session.get(url, params=params)
            self._update_rate_limits(response.headers)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:  # Rate limited
                print("Rate limited. Waiting...")
                time.sleep(60)  # Wait 1 minute
                return self._make_request(url, params)  # Retry
            else:
                print(f"API request failed with status {response.status_code}: {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Request error: {e}")
            return None

    def _update_rate_limits(self, headers: Dict):
        """Update rate limit tracking from response headers"""
        self.rate_limit_remaining = int(headers.get('x-rate-limit-remaining', 0))
        self.rate_limit_reset = int(headers.get('x-rate-limit-reset', 0))

    def _check_rate_limit(self):
        """Check if we need to wait for rate limit reset"""
        if (self.rate_limit_remaining is not None and 
            self.rate_limit_remaining < 5 and 
            self.rate_limit_reset > 0):
            
            wait_time = max(0, self.rate_limit_reset - int(time.time()) + 1)
            if wait_time > 0:
                print(f"Rate limit approaching. Waiting {wait_time} seconds...")
                time.sleep(wait_time)


# Example usage and testing
if __name__ == "__main__":
    # Example usage
    crawler = TwitterCrawler()
    
    # Test with a known developer's Twitter handle
    test_username = "gvanrossum"  # Python creator
    engagement = crawler.get_user_engagement(test_username)
    
    print(f"Engagement analysis for @{test_username}:")
    print(f"Coding engagement score: {engagement['coding_engagement_score']}")
    print(f"Coding tweets count: {engagement['coding_tweets_count']}")
    print(f"Tech discussions: {engagement['tech_discussions']}")
    print(f"Top coding topics: {engagement['top_coding_topics'][:3]}")
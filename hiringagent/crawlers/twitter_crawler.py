import time
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import requests
from hiringagent.config import (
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
            
            # Enhanced excitement analysis
            excitement_metrics = self._analyze_twitter_excitement(tweets, user_data)
            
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
                'profile_coding_indicators': engagement_metrics['profile_coding_indicators'],
                # Enhanced excitement metrics
                'excitement_score': excitement_metrics['excitement_score'],
                'weekend_tweet_ratio': excitement_metrics['weekend_tweet_ratio'],
                'evening_tweet_ratio': excitement_metrics['evening_tweet_ratio'],
                'original_content_ratio': excitement_metrics['original_content_ratio'],
                'content_diversity_score': excitement_metrics['content_diversity_score'],
                'learning_content_ratio': excitement_metrics['learning_content_ratio'],
                'tech_hashtag_usage': excitement_metrics['tech_hashtag_usage'],
                'retweet_vs_original_ratio': excitement_metrics['retweet_vs_original_ratio']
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

    def _analyze_twitter_excitement(self, tweets: List[Dict], user_data: Dict) -> Dict:
        """Analyze Twitter data for excitement indicators"""
        try:
            if not tweets:
                return self._empty_excitement_data()
            
            excitement_metrics = {
                'excitement_score': 0.0,
                'weekend_tweet_ratio': 0.0,
                'evening_tweet_ratio': 0.0,
                'original_content_ratio': 0.0,
                'content_diversity_score': 0.0,
                'learning_content_ratio': 0.0,
                'tech_hashtag_usage': 0.0,
                'retweet_vs_original_ratio': 0.0
            }
            
            # Analyze tweet patterns
            total_tweets = len(tweets)
            weekend_tweets = 0
            evening_tweets = 0
            original_tweets = 0
            retweets = 0
            tech_hashtag_count = 0
            learning_content_count = 0
            
            # Content diversity tracking
            content_types = set()
            topics_mentioned = Counter()
            
            from datetime import datetime
            
            for tweet in tweets:
                # Extract tweet information
                created_at = tweet.get('created_at', '')
                text = tweet.get('text', '').lower()
                public_metrics = tweet.get('public_metrics', {})
                
                # Parse timestamp
                if created_at:
                    try:
                        dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        weekday = dt.weekday()
                        hour = dt.hour
                        
                        # Weekend activity check
                        if weekday >= 5:  # Saturday or Sunday
                            weekend_tweets += 1
                        
                        # Evening activity check
                        if hour >= 18:  # 6 PM or later
                            evening_tweets += 1
                        
                    except Exception:
                        pass
                
                # Content type analysis
                if 'retweeted_status' in tweet:
                    retweets += 1
                else:
                    original_tweets += 1
                
                # Tech hashtag analysis
                tech_hashtags = [tag for tag in self.coding_hashtags if tag.lower() in text]
                tech_hashtag_count += len(tech_hashtags)
                
                # Learning content analysis
                learning_indicators = [
                    'tutorial', 'guide', 'how to', 'learn', 'study', 'course',
                    'documentation', 'docs', 'reference', 'example', 'demo'
                ]
                if any(indicator in text for indicator in learning_indicators):
                    learning_content_count += 1
                
                # Topic tracking
                for category, keywords in self.coding_keywords.items():
                    for keyword in keywords:
                        if keyword in text:
                            topics_mentioned[keyword] += 1
                            content_types.add(category)
            
            # Calculate ratios
            excitement_metrics['weekend_tweet_ratio'] = weekend_tweets / max(total_tweets, 1)
            excitement_metrics['evening_tweet_ratio'] = evening_tweets / max(total_tweets, 1)
            excitement_metrics['original_content_ratio'] = original_tweets / max(total_tweets, 1)
            excitement_metrics['learning_content_ratio'] = learning_content_count / max(total_tweets, 1)
            excitement_metrics['tech_hashtag_usage'] = tech_hashtag_count / max(total_tweets, 1)
            excitement_metrics['retweet_vs_original_ratio'] = retweets / max(original_tweets, 1) if original_tweets > 0 else 0
            
            # Content diversity score
            diversity_score = min(len(content_types) / 8 * 100, 100)  # 8 categories max
            excitement_metrics['content_diversity_score'] = diversity_score
            
            # Calculate overall excitement score
            excitement_score = (
                excitement_metrics['weekend_tweet_ratio'] * 25 +  # Weekend activity
                excitement_metrics['evening_tweet_ratio'] * 20 +  # Evening activity
                excitement_metrics['original_content_ratio'] * 20 +  # Original content
                excitement_metrics['content_diversity_score'] * 15 +  # Content diversity
                excitement_metrics['learning_content_ratio'] * 10 +  # Learning content
                excitement_metrics['tech_hashtag_usage'] * 10  # Tech hashtag usage
            )
            
            excitement_metrics['excitement_score'] = min(excitement_score, 100)
            
            return excitement_metrics
            
        except Exception as e:
            print(f"Error analyzing Twitter excitement: {e}")
            return self._empty_excitement_data()
    
    def _empty_excitement_data(self) -> Dict:
        """Return empty excitement data structure"""
        return {
            'excitement_score': 0.0,
            'weekend_tweet_ratio': 0.0,
            'evening_tweet_ratio': 0.0,
            'original_content_ratio': 0.0,
            'content_diversity_score': 0.0,
            'learning_content_ratio': 0.0,
            'tech_hashtag_usage': 0.0,
            'retweet_vs_original_ratio': 0.0
        }


if __name__ == "__main__":
    from collections import Counter
    
    # Initialize the crawler
    crawler = TwitterCrawler()
    
    print("=" * 80)
    print("Twitter Crawler - Comprehensive Testing")
    print("=" * 80)
    
    # List of test usernames (mix of famous and moderate developers)
    test_users = [
        ("gvanrossum", "Python Creator"),
        ("dan_abramov", "React Core Team"),
        ("kentcdodds", "JavaScript/Testing Expert"),
        ("addyosmani", "Google Chrome Team"),
        ("sindresorhus", "Open Source Maintainer"),
        ("wesbos", "JavaScript Teacher"),
        ("sarah_edo", "Vue Core Team")
    ]
    
    print(f"\n🐦 Testing Twitter engagement analysis for {len(test_users)} developers...")
    print("-" * 80)
    
    results = []
    
    for i, (username, description) in enumerate(test_users, 1):
        print(f"\n{i}. Testing @{username} ({description})")
        print("=" * 50)
        
        try:
            # Get comprehensive engagement data
            engagement = crawler.get_user_engagement(username)
            
            if engagement['coding_engagement_score'] > 0:
                results.append((username, engagement))
                
                # Basic profile info
                print(f"📊 Profile Information:")
                print(f"   Username: @{engagement['username']}")
                print(f"   Followers: {engagement['followers_count']:,}")
                print(f"   Following: {engagement['following_count']:,}")
                print(f"   Total Tweets: {engagement['tweet_count']:,}")
                
                # Coding engagement metrics
                print(f"\n💻 Coding Engagement:")
                print(f"   Engagement Score: {engagement['coding_engagement_score']:.1f}/100")
                print(f"   Coding Tweets: {engagement['coding_tweets_count']}")
                print(f"   Tech Discussions: {engagement['tech_discussions']}")
                print(f"   Avg Engagement Rate: {engagement['avg_engagement_rate']:.1f}")
                print(f"   Activity Consistency: {engagement['activity_consistency']:.1f}%")
                
                # Excitement metrics
                print(f"\n🚀 Developer Excitement Indicators:")
                print(f"   Overall Excitement Score: {engagement.get('excitement_score', 0):.1f}/100")
                print(f"   Weekend Coding Activity: {engagement.get('weekend_tweet_ratio', 0) * 100:.1f}%")
                print(f"   Evening Coding Activity: {engagement.get('evening_tweet_ratio', 0) * 100:.1f}%")
                print(f"   Original Content Ratio: {engagement.get('original_content_ratio', 0) * 100:.1f}%")
                print(f"   Content Diversity Score: {engagement.get('content_diversity_score', 0):.1f}/100")
                print(f"   Learning Content Ratio: {engagement.get('learning_content_ratio', 0) * 100:.1f}%")
                print(f"   Tech Hashtag Usage: {engagement.get('tech_hashtag_usage', 0) * 100:.1f}%")
                
                # Top coding topics
                if engagement['top_coding_topics']:
                    print(f"\n🔧 Top Coding Topics:")
                    for topic, count in engagement['top_coding_topics'][:5]:
                        print(f"   • {topic.title()}: {count} mentions")
                
                # Profile indicators
                indicators = engagement.get('profile_coding_indicators', {})
                if indicators:
                    print(f"\n👨‍💻 Profile Analysis:")
                    print(f"   Mentions Programming: {indicators.get('mentions_programming', False)}")
                    if indicators.get('mentions_languages'):
                        print(f"   Languages Mentioned: {', '.join(indicators['mentions_languages'])}")
                    if indicators.get('mentions_role'):
                        print(f"   Tech Roles: {', '.join(indicators['mentions_role'])}")
                    print(f"   Tech Company Indicators: {indicators.get('mentions_company_type', False)}")
                
            else:
                print(f"   ⚠️  No coding engagement found for @{username}")
                
        except Exception as e:
            print(f"   ❌ Error analyzing @{username}: {e}")
        
        # Add a small delay to respect rate limits
        if i < len(test_users):
            print(f"   ⏳ Waiting 2 seconds to respect rate limits...")
            time.sleep(2)
    
    # Summary analysis
    print("\n" + "=" * 80)
    print("📈 COMPREHENSIVE ANALYSIS SUMMARY")
    print("=" * 80)
    
    if results:
        print(f"\n✅ Successfully analyzed {len(results)} out of {len(test_users)} developers")
        
        # Top performers by different metrics
        sorted_by_engagement = sorted(results, key=lambda x: x[1]['coding_engagement_score'], reverse=True)
        sorted_by_followers = sorted(results, key=lambda x: x[1]['followers_count'], reverse=True)
        sorted_by_excitement = sorted(results, key=lambda x: x[1].get('excitement_score', 0), reverse=True)
        
        print(f"\n🏆 TOP 3 BY CODING ENGAGEMENT SCORE:")
        for i, (username, data) in enumerate(sorted_by_engagement[:3], 1):
            score = data['coding_engagement_score']
            tweets = data['coding_tweets_count']
            print(f"   {i}. @{username}: {score:.1f}/100 ({tweets} coding tweets)")
        
        print(f"\n👥 TOP 3 BY FOLLOWER COUNT:")
        for i, (username, data) in enumerate(sorted_by_followers[:3], 1):
            followers = data['followers_count']
            engagement = data['coding_engagement_score']
            print(f"   {i}. @{username}: {followers:,} followers (Engagement: {engagement:.1f})")
        
        print(f"\n🔥 TOP 3 BY EXCITEMENT SCORE:")
        for i, (username, data) in enumerate(sorted_by_excitement[:3], 1):
            excitement = data.get('excitement_score', 0)
            weekend = data.get('weekend_tweet_ratio', 0) * 100
            print(f"   {i}. @{username}: {excitement:.1f}/100 (Weekend activity: {weekend:.1f}%)")
        
        # Aggregate statistics
        total_engagement = sum(r[1]['coding_engagement_score'] for r in results)
        avg_engagement = total_engagement / len(results)
        total_followers = sum(r[1]['followers_count'] for r in results)
        total_coding_tweets = sum(r[1]['coding_tweets_count'] for r in results)
        
        print(f"\n📊 AGGREGATE STATISTICS:")
        print(f"   Average Coding Engagement Score: {avg_engagement:.1f}/100")
        print(f"   Total Followers Analyzed: {total_followers:,}")
        print(f"   Total Coding Tweets Found: {total_coding_tweets:,}")
        
        # Technology landscape analysis
        all_topics = {}
        for _, data in results:
            for topic, count in data['top_coding_topics']:
                all_topics[topic] = all_topics.get(topic, 0) + count
        
        if all_topics:
            print(f"\n🌐 TECHNOLOGY LANDSCAPE (Most Discussed):")
            top_global_topics = sorted(all_topics.items(), key=lambda x: x[1], reverse=True)[:8]
            for topic, total_mentions in top_global_topics:
                print(f"   • {topic.title()}: {total_mentions} total mentions")
    
    else:
        print("❌ No successful analyses completed")
    
    # API usage summary
    print(f"\n📊 API USAGE SUMMARY:")
    print(f"   Rate Limit Remaining: {crawler.rate_limit_remaining}")
    if crawler.rate_limit_reset > 0:
        reset_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(crawler.rate_limit_reset))
        print(f"   Rate Limit Resets At: {reset_time}")
    
    print("\n" + "=" * 80)
    print("✅ Twitter Crawler Testing Complete!")
    print("💡 Usage Tips:")
    print("   - Use get_user_engagement() for comprehensive developer analysis")
    print("   - Monitor rate limits when analyzing multiple users")
    print("   - Higher engagement scores indicate more active tech community participation")
    print("   - Excitement metrics help identify passionate developers")
    print("   - Profile indicators validate coding background claims")
    print("=" * 80)
    
    # Example of specific use cases
    print("\n🎯 EXAMPLE USE CASES:")
    print("-" * 40)
    print("# Find highly engaged developers for hiring:")
    print("engagement = crawler.get_user_engagement('username')")
    print("if engagement['coding_engagement_score'] > 70:")
    print("    print('High potential candidate!')")
    print()
    print("# Identify weekend/evening coders (passion indicator):")
    print("if engagement['weekend_tweet_ratio'] > 0.3:")
    print("    print('Codes on weekends - shows passion!')")
    print()
    print("# Find developers with specific tech expertise:")
    print("for topic, count in engagement['top_coding_topics']:")
    print("    if topic in ['react', 'python', 'kubernetes'] and count > 5:")
    print("        print(f'Expert in {topic}')")
    print("=" * 80)
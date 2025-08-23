import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import statistics

class ExcitementMetricsCalculator:
    """
    Calculate excitement metrics based on developer activity patterns across platforms.
    Excitement measures passion, enthusiasm, and consistency in technical work.
    """
    
    def __init__(self):
        # Time boundaries for activity analysis
        self.weekend_days = [5, 6]  # Saturday, Sunday
        self.evening_start = 18  # 6 PM
        self.evening_end = 24    # 12 AM
        
    def calculate_excitement_score(self, developer: Dict) -> float:
        """
        Calculate overall excitement score (0-100) based on multiple factors
        
        Args:
            developer: Developer data with activity metrics from all platforms
            
        Returns:
            Overall excitement score (0-100)
        """
        try:
            # Extract activity data from different platforms
            github_activity = developer.get('activity_metrics', {})
            twitter_activity = developer.get('twitter_metrics', {})
            linkedin_activity = developer.get('linkedin_data', {})
            
            # Calculate platform-specific excitement scores
            github_score = self._calculate_github_excitement(github_activity)
            twitter_score = self._calculate_twitter_excitement(twitter_activity)
            linkedin_score = self._calculate_linkedin_excitement(linkedin_activity)
            
            # Weighted combination (GitHub 40%, Twitter 30%, LinkedIn 30%)
            overall_score = (
                github_score * 0.4 + 
                twitter_score * 0.3 + 
                linkedin_score * 0.3
            )
            
            return round(min(max(overall_score, 0), 100), 2)
            
        except Exception as e:
            print(f"Error calculating excitement score: {e}")
            return 0.0
    
    def _calculate_github_excitement(self, github_data: Dict) -> float:
        """Calculate GitHub-based excitement score"""
        try:
            score = 0.0
            
            # Commit frequency and consistency (30%)
            commits = github_data.get('commits', 0)
            prs = github_data.get('prs', 0)
            
            # Normalize commit frequency (assuming 100 commits/week is high activity)
            commit_score = min(commits / 100 * 30, 30)
            
            # PR creation vs merging ratio (20%)
            prs_merged = github_data.get('prs_merged', 0)
            if prs > 0:
                pr_ratio = prs_merged / prs
                # Sweet spot around 0.7-0.8 (not too low, not too high)
                pr_score = 20 * (1 - abs(pr_ratio - 0.75) * 2)
                pr_score = max(0, pr_score)
            else:
                pr_score = 0
            
            # Repository diversity (20%)
            repos_contributed = github_data.get('repos_with_contributions', 0)
            diversity_score = min(repos_contributed / 10 * 20, 20)
            
            # Weekend activity (15%)
            weekend_ratio = github_data.get('weekend_commit_ratio', 0)
            weekend_score = weekend_ratio * 15  # Higher weekend activity = more excitement
            
            # Evening activity (15%)
            evening_ratio = github_data.get('evening_commit_ratio', 0)
            evening_score = evening_ratio * 15  # Higher evening activity = more excitement
            
            score = commit_score + pr_score + diversity_score + weekend_score + evening_score
            return round(min(max(score, 0), 100), 2)
            
        except Exception as e:
            print(f"Error calculating GitHub excitement: {e}")
            return 0.0
    
    def _calculate_twitter_excitement(self, twitter_data: Dict) -> float:
        """Calculate Twitter-based excitement score"""
        try:
            score = 0.0
            
            # Tweet frequency (25%)
            coding_tweets = twitter_data.get('coding_tweets_count', 0)
            tweet_score = min(coding_tweets / 20 * 25, 25)  # Normalize to 20 tweets/week
            
            # Engagement rate (25%)
            engagement_score = twitter_data.get('coding_engagement_score', 0)
            
            # Content diversity (20%)
            tech_discussions = twitter_data.get('tech_discussions', 0)
            diversity_score = min(tech_discussions / 10 * 20, 20)
            
            # Weekend activity (15%)
            weekend_ratio = twitter_data.get('weekend_tweet_ratio', 0)
            weekend_score = weekend_ratio * 15
            
            # Original content ratio (15%)
            original_ratio = twitter_data.get('original_content_ratio', 0)
            original_score = original_ratio * 15
            
            score = tweet_score + engagement_score + diversity_score + weekend_score + original_score
            return round(min(max(score, 0), 100), 2)
            
        except Exception as e:
            print(f"Error calculating Twitter excitement: {e}")
            return 0.0
    
    def _calculate_linkedin_excitement(self, linkedin_data: Dict) -> float:
        """Calculate LinkedIn-based excitement score"""
        try:
            score = 0.0
            
            # Profile updates (30%)
            profile_updates = linkedin_data.get('profile_updates_count', 0)
            update_score = min(profile_updates / 5 * 30, 30)
            
            # Article posting (25%)
            articles = linkedin_data.get('articles_posted', 0)
            article_score = min(articles / 2 * 25, 25)
            
            # Network growth (25%)
            network_growth = linkedin_data.get('network_growth_rate', 0)
            network_score = network_growth * 25
            
            # Recommendation count (20%)
            recommendations = linkedin_data.get('recommendations', 0)
            recommendation_score = min(recommendations / 5 * 20, 20)
            
            score = update_score + article_score + network_score + recommendation_score
            return round(min(max(score, 0), 100), 2)
            
        except Exception as e:
            print(f"Error calculating LinkedIn excitement: {e}")
            return 0.0
    
    def calculate_excitement_consistency(self, activity_data: List[Dict]) -> float:
        """
        Calculate consistency of activity over time (0-100)
        
        Args:
            activity_data: List of activity data points with timestamps
            
        Returns:
            Consistency score (0-100)
        """
        try:
            if not activity_data:
                return 0.0
            
            # Extract activity counts by day
            daily_activity = {}
            for entry in activity_data:
                date = entry.get('date', '')
                if date:
                    daily_activity[date] = daily_activity.get(date, 0) + entry.get('count', 0)
            
            if len(daily_activity) < 7:  # Need at least a week of data
                return 50.0  # Neutral score for insufficient data
            
            # Calculate coefficient of variation
            activity_values = list(daily_activity.values())
            mean_activity = statistics.mean(activity_values)
            stdev_activity = statistics.stdev(activity_values)
            
            # Convert to consistency score (lower variance = higher consistency)
            cv = stdev_activity / mean_activity if mean_activity > 0 else 1
            consistency = max(0, 100 - (cv * 100))
            
            return round(consistency, 2)
            
        except Exception as e:
            print(f"Error calculating excitement consistency: {e}")
            return 0.0
    
    def calculate_activity_velocity(self, activity_data: List[Dict]) -> float:
        """
        Calculate velocity of activity change (growth rate)
        
        Args:
            activity_data: List of activity data points with timestamps and counts
            
        Returns:
            Activity velocity (-100 to 100, positive for growth, negative for decline)
        """
        try:
            if len(activity_data) < 2:
                return 0.0
            
            # Sort by date
            sorted_data = sorted(activity_data, key=lambda x: x.get('date', ''))
            
            # Compare first and last periods
            first_period = sorted_data[:len(sorted_data)//2]
            last_period = sorted_data[len(sorted_data)//2:]
            
            first_avg = statistics.mean([d.get('count', 0) for d in first_period])
            last_avg = statistics.mean([d.get('count', 0) for d in last_period])
            
            if first_avg == 0:
                return 100.0 if last_avg > 0 else 0.0
            
            # Calculate percentage change
            velocity = ((last_avg - first_avg) / first_avg) * 100
            return round(min(max(velocity, -100), 100), 2)
            
        except Exception as e:
            print(f"Error calculating activity velocity: {e}")
            return 0.0
    
    def analyze_activity_patterns(self, commit_data: List[Dict]) -> Dict:
        """
        Analyze commit patterns to extract excitement indicators
        
        Args:
            commit_data: List of commit data with timestamps
            
        Returns:
            Dictionary with activity pattern analysis
        """
        try:
            patterns = {
                'weekend_commit_ratio': 0.0,
                'evening_commit_ratio': 0.0,
                'commit_frequency': 0.0,
                'most_active_hour': 0,
                'activity_consistency': 0.0
            }
            
            if not commit_data:
                return patterns
            
            total_commits = len(commit_data)
            weekend_commits = 0
            evening_commits = 0
            hourly_activity = [0] * 24
            
            for commit in commit_data:
                timestamp = commit.get('timestamp')
                if timestamp:
                    # Parse timestamp (assuming ISO format)
                    try:
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        weekday = dt.weekday()
                        hour = dt.hour
                        
                        # Check weekend
                        if weekday in self.weekend_days:
                            weekend_commits += 1
                        
                        # Check evening
                        if self.evening_start <= hour < self.evening_end:
                            evening_commits += 1
                        
                        # Track hourly activity
                        hourly_activity[hour] += 1
                        
                    except Exception:
                        continue
            
            # Calculate ratios
            patterns['weekend_commit_ratio'] = weekend_commits / max(total_commits, 1)
            patterns['evening_commit_ratio'] = evening_commits / max(total_commits, 1)
            patterns['commit_frequency'] = total_commits
            
            # Find most active hour
            patterns['most_active_hour'] = hourly_activity.index(max(hourly_activity))
            
            # Calculate consistency
            patterns['activity_consistency'] = self.calculate_excitement_consistency(
                [{'date': commit.get('date', ''), 'count': 1} for commit in commit_data]
            )
            
            return patterns
            
        except Exception as e:
            print(f"Error analyzing activity patterns: {e}")
            return patterns
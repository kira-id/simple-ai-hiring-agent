import requests
from config import STACK_OVERFLOW_API_KEY
import time

class StackOverflowCrawler:
    def __init__(self):
        self.base_url = "https://api.stackexchange.com/2.3"
        self.key = STACK_OVERFLOW_API_KEY
        self.rate_limit_remaining = 10000  # Stack Overflow has high limits
        self.rate_limit_reset = 0

    def get_user(self, user_id):
        """Get user details by ID"""
        params = {
            "key": self.key,
            "site": "stackoverflow",
            "filter": "!9Z(-wzu0T"  # Includes reputation, badges, etc.
        }
        return self._make_request(f"/users/{user_id}", params)

    def get_user_answers(self, user_id):
        """Get user's answers with quality metrics"""
        params = {
            "key": self.key,
            "site": "stackoverflow",
            "filter": "!3ykawHfZ3uD5Qk2q",
            "sort": "votes",
            "order": "desc"
        }
        return self._make_request(f"/users/{user_id}/answers", params)

    def calculate_answer_quality(self, answers):
        """Calculate answer quality score based on votes and acceptance"""
        if not answers:
            return 0
            
        total_score = 0
        for answer in answers:
            score = answer['score']
            if answer['is_accepted']:
                score *= 2  # Weight accepted answers higher
            total_score += score
            
        return total_score / len(answers)  # Average quality score

    def _make_request(self, endpoint, params=None):
        """Handle API requests with rate limiting"""
        if self.rate_limit_remaining < 10:
            sleep_time = max(self.rate_limit_reset - time.time(), 0) + 5
            print(f"Rate limit low. Sleeping for {sleep_time} seconds")
            time.sleep(sleep_time)
        
        response = requests.get(self.base_url + endpoint, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Update rate limit info
        if 'quota_remaining' in data:
            self.rate_limit_remaining = data['quota_remaining']
        if 'backoff' in data:
            self.rate_limit_reset = time.time() + data['backoff']
        
        return data

# Example usage:
# crawler = StackOverflowCrawler()
# user = crawler.get_user(12345)
# answers = crawler.get_user_answers(12345)
# quality = crawler.calculate_answer_quality(answers['items'])
# print(f"User: {user['items'][0]['display_name']}, Rep: {user['items'][0]['reputation']}, Quality: {quality}")
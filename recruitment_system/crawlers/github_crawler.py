import requests
from config import GITHUB_API_KEY
import time

class GitHubCrawler:
    def __init__(self):
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {GITHUB_API_KEY}",
            "Accept": "application/vnd.github.v3+json"
        }
        self.rate_limit_remaining = 30  # Initial safe value
        self.rate_limit_reset = 0

    def get_trending_repositories(self, since="daily"):
        """Fetch trending repositories on GitHub"""
        # Note: GitHub doesn't have direct trending API, so we'll use search as alternative
        params = {
            "q": f"stars:>1000 created:>{self._get_date_range(since)}",
            "sort": "stars",
            "order": "desc",
            "per_page": 50
        }
        return self._make_request("/search/repositories", params=params)

    def get_repository_contributors(self, owner, repo):
        """Get contributors for a repository"""
        return self._make_request(f"/repos/{owner}/{repo}/contributors")

    def get_user_details(self, username):
        """Get detailed information about a user"""
        return self._make_request(f"/users/{username}")

    def _get_date_range(self, since):
        """Calculate date range for trending search"""
        if since == "daily":
            return time.strftime("%Y-%m-%d", time.gmtime(time.time() - 86400))
        elif since == "weekly":
            return time.strftime("%Y-%m-%d", time.gmtime(time.time() - 604800))
        else:  # monthly
            return time.strftime("%Y-%m-%d", time.gmtime(time.time() - 2592000))

    def _make_request(self, endpoint, params=None):
        """Handle API requests with rate limiting"""
        if self.rate_limit_remaining < 5:
            sleep_time = max(self.rate_limit_reset - time.time(), 0) + 10
            print(f"Rate limit low. Sleeping for {sleep_time} seconds")
            time.sleep(sleep_time)
        
        response = requests.get(
            self.base_url + endpoint,
            headers=self.headers,
            params=params
        )
        
        # Update rate limit info
        if 'X-RateLimit-Remaining' in response.headers:
            self.rate_limit_remaining = int(response.headers['X-RateLimit-Remaining'])
        if 'X-RateLimit-Reset' in response.headers:
            self.rate_limit_reset = int(response.headers['X-RateLimit-Reset'])
        
        response.raise_for_status()
        return response.json()

# Example usage:
# crawler = GitHubCrawler()
# trending_repos = crawler.get_trending_repositories()
# for repo in trending_repos['items']:
#     print(f"Repo: {repo['full_name']}, Stars: {repo['stargazers_count']}")
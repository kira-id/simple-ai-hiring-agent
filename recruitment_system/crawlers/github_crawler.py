import time
from urllib.parse import urljoin

import requests
from config import GITHUB_API_KEY


class GitHubCrawler:
    def __init__(self, token: str | None = None):
        self.base_url = "https://api.github.com/"
        self.session = requests.Session()
        self.session.headers.update(
            {
                # PATs work with either 'token' or 'Bearer'; use Bearer for modern tokens.
                "Authorization": f"Bearer {token or GITHUB_API_KEY}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "GitHubCrawler/1.0",
            }
        )
        # Will be populated after the first request
        self.rate_limit_remaining: int | None = None
        self.rate_limit_reset: int = 0

    # -------------------------- Public API --------------------------

    def get_trending_repositories(self, since="daily", min_stars=50, per_page=50):
        cutoff = self._get_date_cutoff(since)
        params = {
            "q": f"stars:>={min_stars} pushed:>{cutoff}",
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
        }
        return self._make_request("/search/repositories", params=params)

    def get_undervalued_repositories(self, keywords: list, max_stars: int = 25, min_followers: int = 5, per_page: int = 100):
        """Search for repositories with target technologies but low popularity."""
        query = " OR ".join([f'{kw} in:name,description,topics' for kw in keywords])
        query += f" stars:<{max_stars} followers:>={min_followers}"
        
        params = {
            "q": query,
            "sort": "updated",
            "order": "desc",
            "per_page": per_page,
        }
        return self._make_request("/search/repositories", params=params)

    def get_repository_contributors(self, owner: str, repo: str, per_page: int = 100, max_pages: int = 10) -> list:
        """Get contributors for a repository (handles pagination)."""
        return self._paginate(f"/repos/{owner}/{repo}/contributors", per_page=per_page, max_pages=max_pages)

    def get_user_details(self, username: str) -> dict:
        """Get detailed information about a user with extended metrics."""
        user_basic = self._make_request(f"/users/{username}")

        # Collect extended data (with modest pagination caps to avoid API abuse)
        repos = self._paginate(f"/users/{username}/repos", params={"type": "owner", "sort": "updated"}, per_page=100, max_pages=5)
        orgs = self._paginate(f"/users/{username}/orgs", per_page=100, max_pages=5)
        received_events = self._paginate(f"/users/{username}/received_events", per_page=100, max_pages=3)

        basic_info = dict(user_basic)
        basic_info.update(
            {
                "repositories": repos,
                "organizations": orgs,
                "received_events": received_events,
            }
        )

        return {
            "basic_info": basic_info,
            "languages": self._get_user_language_distribution(repos),
            "community_activity": {
                "pull_requests": self._get_user_pull_requests(username),
                "issues_created": self._get_user_issues(username),
                "code_reviews": self._get_user_reviews(username),
            },
            "project_metadata": self._analyze_repo_metadata(repos),
        }

    # -------------------------- Derived metrics --------------------------

    def _get_user_language_distribution(self, repositories: list) -> dict:
        """Calculate language distribution across the user's repositories."""
        lang_stats: dict[str, int] = {}

        for repo in repositories:
            langs = self._make_request(repo["languages_url"])
            if not isinstance(langs, dict):
                continue
            for lang, size_bytes in langs.items():
                lang_stats[lang] = lang_stats.get(lang, 0) + int(size_bytes)

        total_bytes = sum(lang_stats.values())
        if total_bytes == 0:
            return {}

        return {lang: (size / total_bytes) * 100 for lang, size in lang_stats.items()}

    def _get_user_pull_requests(self, username: str) -> dict:
        """Get merged pull requests authored by the user (top 5 by recency)."""
        params = {
            "q": f"author:{username} type:pr is:merged",
            "sort": "updated",
            "order": "desc",
            "per_page": 5,
        }
        prs = self._make_request("/search/issues", params=params)
        return {
            "total_merged": int(prs.get("total_count", 0)),
            "recent_merged": [pr.get("html_url") for pr in prs.get("items", [])],
        }

    def _get_user_issues(self, username: str) -> dict:
        """Get issues created by the user (top 5 by recency)."""
        params = {
            "q": f"author:{username} type:issue",
            "sort": "updated",
            "order": "desc",
            "per_page": 5,
        }
        issues = self._make_request("/search/issues", params=params)
        return {
            "total_created": int(issues.get("total_count", 0)),
            "recent_issues": [issue.get("html_url") for issue in issues.get("items", [])],
        }

    def _get_user_reviews(self, username: str) -> dict:
        """Get PRs reviewed by the user (top 5 by recency)."""
        params = {
            "q": f"reviewed-by:{username} type:pr",
            "sort": "updated",
            "order": "desc",
            "per_page": 5,
        }
        reviews = self._make_request("/search/issues", params=params)
        return {
            "total_reviews": int(reviews.get("total_count", 0)),
            "recent_reviews": [review.get("html_url") for review in reviews.get("items", [])],
        }

    def _analyze_repo_metadata(self, repositories: list) -> dict:
        """Analyze repository documentation, testing, and CI status.

        Heuristics:
          - has_readme: any README file at repo root
          - has_tests: presence of a /tests or /test directory at root (best effort)
          - has_ci: .github/workflows/ exists OR common CI config files at root
        """
        analysis = {
            "has_readme": 0,
            "has_tests": 0,
            "has_ci": 0,
            "total_repos": len(repositories),
        }

        for repo in repositories:
            full_name = repo["full_name"]
            contents = self._make_request(f"/repos/{full_name}/contents/", params=None)
            contents = contents if isinstance(contents, list) else []

            # Documentation analysis
            readme_files = [item for item in contents if item.get("type") == "file"
                          and item.get("name", "").lower().startswith("readme")]
            analysis["has_readme"] += 1 if readme_files else 0
            
            # Calculate documentation coverage score
            doc_files = len([item for item in contents if any(sub in item["name"].lower() for sub in {"doc", "docs", "documentation"})])
            analysis.setdefault("doc_coverage", 0)
            analysis["doc_coverage"] += min(100, int((doc_files / (len(contents) or 1)) * 100))

            # Test infrastructure analysis
            test_dirs = {"test", "tests", "spec", "specs", "__tests__"}
            test_files = {"test", "spec", "cypress", "jest.config"}
            test_paths = sum(
                1 for item in contents
                if (item["type"] == "dir" and item["name"].lower() in test_dirs) or
                (item["type"] == "file" and any(sub in item["name"].lower() for sub in test_files))
            )
            analysis["has_tests"] += 1 if test_paths else 0

            # Code complexity heuristics
            linter_configs = {".eslintrc", ".pylintrc", "tsconfig.json", "rubocop.yml"}
            has_linter = any(item["name"] in linter_configs for item in contents)
            
            complexity_indicators = {
                "avg_function_length": 0,
                "nested_blocks": 0,
                "total_files": len(contents)
            }
            
            # Estimate complexity based on file types
            code_files = [item for item in contents if item["name"].split(".")[-1] in {"py", "js", "ts", "java", "go"}]
            complexity_indicators["total_code_files"] = len(code_files)
            
            analysis.setdefault("complexity", {})
            analysis["complexity"][full_name] = complexity_indicators

            # CI/CD analysis
            ci_patterns = {".github/workflows", ".circleci", ".travis.yml", "azure-pipelines.yml"}
            has_ci = any(
                item["name"] in ci_patterns or
                any(p in item["path"].lower() for p in ci_patterns)
                for item in contents
            )
            analysis["has_ci"] += 1 if has_ci else 0

            # Technical debt estimation
            analysis.setdefault("tech_debt", 0)
            analysis["tech_debt"] += (
                (0.3 if not has_linter else 0) +
                (0.2 if not test_paths else 0) +
                (0.5 if not readme_files else 0)
            )

        return analysis

    # -------------------------- Utilities --------------------------

    def _get_date_cutoff(self, since: str) -> str:
        """Return a YYYY-MM-DD string for the search cutoff date."""
        now = time.time()
        if since == "daily":
            delta = 86400
        elif since == "weekly":
            delta = 7 * 86400
        else:  # monthly
            delta = 30 * 86400
        return time.strftime("%Y-%m-%d", time.gmtime(now - delta))

    def _paginate(self, endpoint: str, params: dict | None = None, per_page: int = 100, max_pages: int = 10) -> list:
        """Generic pagination helper for list-returning endpoints."""
        results: list = []
        page = 1
        while page <= max_pages:
            q = dict(params or {})
            q.update({"per_page": per_page, "page": page})
            data = self._make_request(endpoint, params=q)
            # Some endpoints return a list directly; search returns a dict with 'items'
            batch = data.get("items") if isinstance(data, dict) else data
            if not batch:
                break
            results.extend(batch)
            if len(batch) < per_page:
                break
            page += 1
        return results

    def _path_exists(self, full_repo_name: str, path: str) -> bool:
        """Return True if a given path exists in the repo contents API; False if 404."""
        try:
            self._make_request(f"/repos/{full_repo_name}/contents/{path}")
            return True
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                return False
            raise

    def _respect_rate_limit(self) -> None:
        if self.rate_limit_remaining is not None and self.rate_limit_remaining < 5:
            # Sleep until reset time + small buffer
            sleep_time = max(self.rate_limit_reset - time.time(), 0) + 1
            print(f"Rate limit low. Sleeping for {sleep_time:.1f} seconds...")
            time.sleep(sleep_time)

    def _update_rate_limit(self, response: requests.Response) -> None:
        remaining = response.headers.get("X-RateLimit-Remaining")
        reset = response.headers.get("X-RateLimit-Reset")
        if remaining is not None:
            try:
                self.rate_limit_remaining = int(remaining)
            except ValueError:
                self.rate_limit_remaining = None
        if reset is not None:
            try:
                self.rate_limit_reset = int(reset)
            except ValueError:
                self.rate_limit_reset = 0

    def _build_url(self, endpoint: str) -> str:
        # Allow passing full URLs (e.g., languages_url) OR API-relative paths.
        if endpoint.startswith("http://") or endpoint.startswith("https://"):
            return endpoint
        return urljoin(self.base_url, endpoint.lstrip("/"))

    def _make_request(self, endpoint: str, params: dict | None = None) -> dict | list:
        """Handle API requests with rate limiting and flexible endpoints."""
        self._respect_rate_limit()

        url = self._build_url(endpoint)
        response = self.session.get(url, params=params)

        self._update_rate_limit(response)

        response.raise_for_status()

        return response.json()


if __name__ == "__main__":
    # Initialize the crawler
    crawler = GitHubCrawler()
    
    print("=" * 80)
    print("GitHub Crawler - Testing All Functions")
    print("=" * 80)
    
    try:
        # Test 1: Get trending repositories (daily)
        print("\n1. Testing get_trending_repositories (daily)...")
        print("-" * 40)
        trending_daily = crawler.get_trending_repositories(since="daily", min_stars=100, per_page=5)
        print(f"Found {trending_daily.get('total_count', 0)} trending repositories (showing top 5)")
        for i, repo in enumerate(trending_daily.get("items", [])[:5], 1):
            print(f"  {i}. {repo['full_name']}")
            print(f"     ⭐ Stars: {repo['stargazers_count']:,}")
            print(f"     📝 Description: {repo.get('description', 'No description')[:60]}...")
        
        # Test 2: Get trending repositories (weekly)
        print("\n2. Testing get_trending_repositories (weekly)...")
        print("-" * 40)
        trending_weekly = crawler.get_trending_repositories(since="weekly", min_stars=500, per_page=3)
        print(f"Found {trending_weekly.get('total_count', 0)} trending repositories this week")
        for repo in trending_weekly.get("items", [])[:3]:
            print(f"  - {repo['full_name']} (⭐ {repo['stargazers_count']:,})")
        
        # Test 3: Get repository contributors
        print("\n3. Testing get_repository_contributors...")
        print("-" * 40)
        # Using a popular repository as example
        test_owner = "microsoft"
        test_repo = "vscode"
        print(f"Getting contributors for {test_owner}/{test_repo}...")
        contributors = crawler.get_repository_contributors(test_owner, test_repo, per_page=10, max_pages=1)
        print(f"Top {len(contributors)} contributors:")
        for i, contributor in enumerate(contributors[:5], 1):
            print(f"  {i}. {contributor.get('login', 'Unknown')} - {contributor.get('contributions', 0)} contributions")
        
        # Test 4: Get detailed user information
        print("\n4. Testing get_user_details...")
        print("-" * 40)
        # Using a well-known GitHub user
        test_username = "torvalds"  # Linus Torvalds
        print(f"Getting detailed information for user: {test_username}")
        user_details = crawler.get_user_details(test_username)
        
        # Basic info
        basic = user_details["basic_info"]
        print(f"\nBasic Information:")
        print(f"  Name: {basic.get('name', 'N/A')}")
        print(f"  Company: {basic.get('company', 'N/A')}")
        print(f"  Location: {basic.get('location', 'N/A')}")
        print(f"  Public Repos: {basic.get('public_repos', 0)}")
        print(f"  Followers: {basic.get('followers', 0):,}")
        print(f"  Following: {basic.get('following', 0)}")
        
        # Language distribution
        print(f"\nTop Programming Languages:")
        languages = user_details["languages"]
        sorted_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]
        for lang, percentage in sorted_langs:
            print(f"  {lang}: {percentage:.1f}%")
        
        # Community activity
        print(f"\nCommunity Activity:")
        activity = user_details["community_activity"]
        print(f"  Total Merged PRs: {activity['pull_requests']['total_merged']}")
        print(f"  Total Issues Created: {activity['issues_created']['total_created']}")
        print(f"  Total Code Reviews: {activity['code_reviews']['total_reviews']}")
        
        # Project metadata
        print(f"\nRepository Analysis:")
        metadata = user_details["project_metadata"]
        total = metadata["total_repos"]
        if total > 0:
            readme_pct = (metadata["has_readme"] / total) * 100
            tests_pct = (metadata["has_tests"] / total) * 100
            ci_pct = (metadata["has_ci"] / total) * 100
            print(f"  Total repositories analyzed: {total}")
            print(f"  With README: {metadata['has_readme']} ({readme_pct:.1f}%)")
            print(f"  With Tests: {metadata['has_tests']} ({tests_pct:.1f}%)")
            print(f"  With CI: {metadata['has_ci']} ({ci_pct:.1f}%)")
        
        # Test 5: Test a different user with less activity
        print("\n5. Testing with a different user...")
        print("-" * 40)
        test_username2 = "octocat"  # GitHub's mascot account
        print(f"Getting information for user: {test_username2}")
        user_details2 = crawler.get_user_details(test_username2)
        basic2 = user_details2["basic_info"]
        # Test 6: Get undervalued repositories
        print("\n6. Testing get_undervalued_repositories...")
        print("-" * 40)
        keywords = ["tensorflow", "node js", "stripe integration", "flutter", "next js"]
        undervalued = crawler.get_undervalued_repositories(keywords, max_stars=25, min_followers=5, per_page=5)
        print(f"Found {undervalued.get('total_count', 0)} undervalued repositories (showing top 5)")
        for i, repo in enumerate(undervalued.get("items", [])[:5], 1):
            print(f"  {i}. {repo['full_name']}")
            print(f"     ⭐ Stars: {repo['stargazers_count']}")
            print(f"     👀 Watchers: {repo['watchers_count']}")
            print(f"     📝 Description: {repo.get('description', 'No description')[:60]}...")
        print(f"  Name: {basic2.get('name', 'N/A')}")
        print(f"  Public Repos: {basic2.get('public_repos', 0)}")
        print(f"  Organizations: {len(basic2.get('organizations', []))}")
        
        # Rate limit status
        print("\n" + "=" * 80)
        print("Rate Limit Status:")
        print(f"  Remaining requests: {crawler.rate_limit_remaining}")
        if crawler.rate_limit_reset > 0:
            reset_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(crawler.rate_limit_reset))
            print(f"  Reset time: {reset_time}")
        
    except requests.HTTPError as e:
        print(f"\n❌ HTTP Error: {e}")
        print(f"Response: {e.response.text if e.response else 'No response'}")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("Testing complete!")
    print("=" * 80)

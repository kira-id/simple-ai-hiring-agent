import time
from urllib.parse import urljoin

import requests
from hiringagent.config import GITHUB_API_KEY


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
        # GitHub's search API has limitations on complex OR queries.
        # We'll break down the search into smaller batches and combine results.
        all_results = []
        seen_repos = set()  # Track repositories to avoid duplicates
        
        # Process keywords in smaller batches to avoid API limitations
        batch_size = 3  # Maximum 3 keywords per query to avoid 422 errors
        for i in range(0, len(keywords), batch_size):
            batch_keywords = keywords[i:i + batch_size]
            
            # Build the query for this batch
            keyword_queries = []
            for kw in batch_keywords:
                # Escape special characters and format properly
                safe_kw = kw.replace('"', '\\"')
                keyword_queries.append(f'"{safe_kw}" in:name,description,topics')
            
            query = " OR ".join(keyword_queries)
            query += f" stars:<{max_stars} followers:>={min_followers}"
            
            params = {
                "q": query,
                "sort": "updated",
                "order": "desc",
                "per_page": per_page,  # Get more results to ensure we get enough unique repos
            }
            
            try:
                # Make the request for this batch
                batch_result = self._make_request("/search/repositories", params=params)
                batch_items = batch_result.get("items", [])
                
                # Add unique repositories to our results
                for item in batch_items:
                    repo_id = item.get("id")
                    if repo_id and repo_id not in seen_repos:
                        seen_repos.add(repo_id)
                        all_results.append(item)
                        
                        # Stop if we have enough results
                        if len(all_results) >= per_page:
                            break
                
                # Stop if we have enough results
                if len(all_results) >= per_page:
                    break
                    
            except Exception as e:
                # Continue with other batches if one fails
                continue
        
        # Sort results by updated date (descending) as requested
        all_results.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        
        # Return the combined result in the expected format
        return {
            "total_count": len(all_results),
            "incomplete_results": False,
            "items": all_results[:per_page]  # Limit to requested per_page
        }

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
        starred_repos = self._paginate(f"/users/{username}/starred", per_page=100, max_pages=3)
        followers = self._paginate(f"/users/{username}/followers", per_page=100, max_pages=1)
        following = self._paginate(f"/users/{username}/following", per_page=100, max_pages=1)

        basic_info = dict(user_basic)
        basic_info.update(
            {
                "repositories": repos,
                "organizations": orgs,
                "received_events": received_events,
                "starred_repos": starred_repos,
                "followers": followers,
                "following": following,
            }
        )

        # Get detailed commit data for excitement analysis
        commit_data = self._get_user_commit_data(username)

        return {
            "basic_info": basic_info,
            "languages": self._get_user_language_distribution(repos),
            "community_activity": {
                "pull_requests": self._get_user_pull_requests(username),
                "issues_created": self._get_user_issues(username),
                "code_reviews": self._get_user_reviews(username),
            },
            "project_metadata": self._analyze_repo_metadata(repos),
            "excitement_data": self._analyze_excitement_patterns(commit_data, repos),
            "interest_data": self._analyze_interest_patterns(repos, starred_repos, received_events),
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

    # -------------------------- Excitement and Interest Analysis --------------------------

    def _get_user_commit_data(self, username: str) -> list:
        """Get detailed commit data for excitement analysis"""
        commit_data = []
        
        try:
            # Get user's repositories
            repos = self._paginate(f"/users/{username}/repos", params={"type": "owner"}, per_page=100, max_pages=3)
            
            for repo in repos:
                repo_name = repo["full_name"]
                
                # Get commits for this repository
                commits = self._paginate(f"/repos/{repo_name}/commits", per_page=100, max_pages=2)
                
                for commit in commits:
                    commit_info = {
                        "sha": commit.get("sha"),
                        "message": commit.get("commit", {}).get("message", ""),
                        "timestamp": commit.get("commit", {}).get("author", {}).get("date"),
                        "repo": repo_name,
                        "url": commit.get("html_url")
                    }
                    commit_data.append(commit_info)
                    
        except Exception as e:
            print(f"Error getting commit data for {username}: {e}")
        
        return commit_data

    def _analyze_excitement_patterns(self, commit_data: list, repositories: list) -> dict:
        """Analyze excitement patterns from commit data"""
        try:
            if not commit_data:
                return self._get_empty_excitement_data()
            
            excitement_metrics = {
                "total_commits": len(commit_data),
                "weekend_commit_ratio": 0.0,
                "evening_commit_ratio": 0.0,
                "commit_frequency": 0.0,
                "most_active_hour": 0,
                "activity_consistency": 0.0,
                "repository_diversity": len(set([c["repo"] for c in commit_data])),
                "avg_commits_per_repo": len(commit_data) / len(set([c["repo"] for c in commit_data])),
                "pr_creation_rate": 0.0,
                "issue_resolution_rate": 0.0
            }
            
            # Analyze commit timestamps
            weekend_commits = 0
            evening_commits = 0
            hourly_activity = [0] * 24
            commit_dates = {}
            
            import datetime
            for commit in commit_data:
                timestamp = commit.get("timestamp")
                if timestamp:
                    try:
                        dt = datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                        weekday = dt.weekday()
                        hour = dt.hour
                        date_str = dt.strftime("%Y-%m-%d")
                        
                        # Weekend check (Saturday=5, Sunday=6)
                        if weekday >= 5:
                            weekend_commits += 1
                        
                        # Evening check (6 PM - 12 AM)
                        if hour >= 18:
                            evening_commits += 1
                        
                        hourly_activity[hour] += 1
                        commit_dates[date_str] = commit_dates.get(date_str, 0) + 1
                        
                    except Exception:
                        continue
            
            # Calculate ratios
            excitement_metrics["weekend_commit_ratio"] = weekend_commits / len(commit_data)
            excitement_metrics["evening_commit_ratio"] = evening_commits / len(commit_data)
            excitement_metrics["most_active_hour"] = hourly_activity.index(max(hourly_activity))
            
            # Calculate activity consistency
            if len(commit_dates) > 1:
                import statistics
                daily_counts = list(commit_dates.values())
                mean_commits = statistics.mean(daily_counts)
                stdev_commits = statistics.stdev(daily_counts)
                
                # Lower standard deviation = higher consistency
                cv = stdev_commits / mean_commits if mean_commits > 0 else 1
                excitement_metrics["activity_consistency"] = max(0, 100 - (cv * 100))
            
            # Analyze repository activity patterns
            repo_activity = {}
            for commit in commit_data:
                repo = commit["repo"]
                repo_activity[repo] = repo_activity.get(repo, 0) + 1
            
            # Calculate velocity (recent vs older activity)
            if len(commit_dates) >= 14:  # At least 2 weeks of data
                recent_date = max(commit_dates.keys())
                old_date = min(commit_dates.keys())
                
                # Get recent and old period averages
                recent_commits = sum(list(commit_dates.values())[-7:])  # Last 7 days
                old_commits = sum(list(commit_dates.values())[:7])    # First 7 days
                
                if old_commits > 0:
                    excitement_metrics["activity_velocity"] = ((recent_commits - old_commits) / old_commits) * 100
                else:
                    excitement_metrics["activity_velocity"] = 100 if recent_commits > 0 else 0
            
            return excitement_metrics
            
        except Exception as e:
            print(f"Error analyzing excitement patterns: {e}")
            return self._get_empty_excitement_data()

    def _analyze_interest_patterns(self, repositories: list, starred_repos: list, events: list) -> dict:
        """Analyze interest patterns from repositories, stars, and events"""
        try:
            interest_data = {
                "starred_repos": [],
                "forked_repos": [],
                "tech_interests": {},
                "learning_activity": [],
                "project_types": {},
                "recent_activity": []
            }
            
            # Analyze starred repositories
            for repo in starred_repos:
                repo_info = {
                    "name": repo.get("name", ""),
                    "description": repo.get("description", ""),
                    "stargazers_count": repo.get("stargazers_count", 0),
                    "language": repo.get("language", ""),
                    "topics": repo.get("topics", []),
                    "url": repo.get("html_url", "")
                }
                interest_data["starred_repos"].append(repo_info)
                
                # Extract technologies from description
                self._extract_tech_from_text(repo.get("description", ""), interest_data["tech_interests"])
            
            # Analyze owned repositories
            for repo in repositories:
                repo_info = {
                    "name": repo.get("name", ""),
                    "description": repo.get("description", ""),
                    "stargazers_count": repo.get("stargazers_count", 0),
                    "forks_count": repo.get("forks_count", 0),
                    "language": repo.get("language", ""),
                    "topics": repo.get("topics", []),
                    "url": repo.get("html_url", ""),
                    "is_fork": repo.get("fork", False)
                }
                
                if repo.get("fork", False):
                    interest_data["forked_repos"].append(repo_info)
                    
                    # Forks often indicate learning
                    self._extract_tech_from_text(repo.get("description", ""), interest_data["tech_interests"])
                    interest_data["learning_activity"].append({
                        "type": "fork",
                        "repo": repo_info["name"],
                        "description": repo.get("description", ""),
                        "timestamp": repo.get("updated_at", "")
                    })
                
                # Categorize project types
                self._categorize_project_type(repo, interest_data["project_types"])
                
                # Extract technologies
                self._extract_tech_from_text(repo.get("description", ""), interest_data["tech_interests"])
            
            # Analyze recent events for activity patterns
            recent_events = [event for event in events if event.get("type") in ["PushEvent", "PullRequestEvent", "IssuesEvent"]]
            for event in recent_events[:20]:  # Limit to most recent 20
                interest_data["recent_activity"].append({
                    "type": event.get("type", ""),
                    "repo": event.get("repo", {}).get("name", ""),
                    "timestamp": event.get("created_at", ""),
                    "actor": event.get("actor", {}).get("login", "")
                })
            
            # Score technology interests
            for tech, mentions in interest_data["tech_interests"].items():
                # Weight by different factors
                score = mentions["count"] * 10  # Base score
                if tech in interest_data["tech_interests"].get("recent", []):
                    score += 20  # Bonus for recent mentions
                if tech in interest_data["tech_interests"].get("high_star", []):
                    score += 15  # Bonus for high-star projects
                
                interest_data["tech_interests"][tech]["score"] = min(score, 100)
            
            return interest_data
            
        except Exception as e:
            print(f"Error analyzing interest patterns: {e}")
            return {
                "starred_repos": [],
                "forked_repos": [],
                "tech_interests": {},
                "learning_activity": [],
                "project_types": {},
                "recent_activity": []
            }

    def _extract_tech_from_text(self, text: str, tech_interests: dict):
        """Extract technologies from text and update interests"""
        if not text:
            return
        
        text_lower = text.lower()
        
        # Common technologies to look for
        technologies = [
            "python", "javascript", "java", "typescript", "react", "angular", "vue",
            "django", "flask", "spring", "nodejs", "express", "nextjs", "nuxt",
            "docker", "kubernetes", "terraform", "aws", "azure", "gcp",
            "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
            "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy"
        ]
        
        for tech in technologies:
            if tech in text_lower:
                if tech not in tech_interests:
                    tech_interests[tech] = {"count": 0, "sources": []}
                tech_interests[tech]["count"] += 1
                tech_interests[tech]["sources"].append("description")

    def _categorize_project_type(self, repo: dict, project_types: dict):
        """Categorize repository by project type"""
        description = repo.get("description", "") or ""
        name = repo.get("name", "") or ""
        description = description.lower()
        name = name.lower()
        
        categories = {
            "web": ["web", "frontend", "backend", "api", "http"],
            "mobile": ["mobile", "ios", "android", "react native", "flutter"],
            "data": ["data", "analytics", "machine learning", "ai", "ml"],
            "devops": ["devops", "ci", "cd", "docker", "kubernetes", "terraform"],
            "testing": ["test", "testing", "spec", "mock", "jest", "pytest"],
            "documentation": ["doc", "docs", "readme", "guide", "tutorial"]
        }
        
        for category, keywords in categories.items():
            if any(keyword in description or keyword in name for keyword in keywords):
                project_types[category] = project_types.get(category, 0) + 1
                break

    def _get_empty_excitement_data(self) -> dict:
        """Return empty excitement data structure"""
        return {
            "total_commits": 0,
            "weekend_commit_ratio": 0.0,
            "evening_commit_ratio": 0.0,
            "commit_frequency": 0.0,
            "most_active_hour": 0,
            "activity_consistency": 0.0,
            "repository_diversity": 0,
            "avg_commits_per_repo": 0.0,
            "pr_creation_rate": 0.0,
            "issue_resolution_rate": 0.0,
            "activity_velocity": 0.0
        }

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
    import time
    
    # Initialize the crawler
    crawler = GitHubCrawler()
    
    print("=" * 80)
    print("GitHub Crawler - Comprehensive Testing")
    print("=" * 80)
    
    try:
        # Test 1: Get trending repositories (daily)
        print("\n1. Testing get_trending_repositories (daily)...")
        print("-" * 50)
        trending_daily = crawler.get_trending_repositories(since="daily", min_stars=100, per_page=5)
        print(f"Found {trending_daily.get('total_count', 0)} trending repositories (showing top 5)")
        for i, repo in enumerate(trending_daily.get("items", [])[:5], 1):
            print(f"  {i}. {repo['full_name']}")
            print(f"     ⭐ Stars: {repo['stargazers_count']:,}")
            print(f"     🍴 Forks: {repo['forks_count']:,}")
            description = repo.get('description', 'No description')
            print(f"     📝 Description: {description[:80] if description else 'No description'}...")
            print(f"     🏷️  Language: {repo.get('language', 'N/A')}")
        
        # Test 2: Get trending repositories (weekly)
        print("\n2. Testing get_trending_repositories (weekly)...")
        print("-" * 50)
        trending_weekly = crawler.get_trending_repositories(since="weekly", min_stars=500, per_page=3)
        print(f"Found {trending_weekly.get('total_count', 0)} trending repositories this week")
        for repo in trending_weekly.get("items", [])[:3]:
            print(f"  • {repo['full_name']} (⭐ {repo['stargazers_count']:,} | Language: {repo.get('language', 'N/A')})")
        
        # Test 3: Get undervalued repositories with payment gateway focus
        print("\n3. Testing get_undervalued_repositories (Payment Gateway Focus)...")
        print("-" * 50)
        payment_keywords = ["stripe", "paypal", "payment", "checkout", "billing", "fintech"]
        undervalued = crawler.get_undervalued_repositories(payment_keywords, max_stars=50, min_followers=3, per_page=10)
        print(f"Found {undervalued.get('total_count', 0)} undervalued payment-related repositories")
        for i, repo in enumerate(undervalued.get("items", [])[:5], 1):
            print(f"  {i}. {repo['full_name']}")
            print(f"     ⭐ Stars: {repo['stargazers_count']} | 👀 Watchers: {repo['watchers_count']}")
            print(f"     🏷️  Language: {repo.get('language', 'N/A')}")
            description = repo.get('description', 'No description')
            print(f"     📝 Description: {description[:80] if description else 'No description'}...")
        
        # Test 4: Get undervalued repositories with fullstack focus
        print("\n4. Testing get_undervalued_repositories (Fullstack Focus)...")
        print("-" * 50)
        fullstack_keywords = ["react", "vue", "angular", "node", "express", "django", "flask", "nextjs"]
        undervalued_fullstack = crawler.get_undervalued_repositories(fullstack_keywords, max_stars=30, min_followers=5, per_page=8)
        print(f"Found {undervalued_fullstack.get('total_count', 0)} undervalued fullstack repositories")
        for repo in undervalued_fullstack.get("items", [])[:3]:
            print(f"  • {repo['full_name']} - {repo.get('language', 'N/A')} (⭐ {repo['stargazers_count']})")
        
        # Test 5: Get repository contributors
        print("\n5. Testing get_repository_contributors...")
        print("-" * 50)
        test_owner = "microsoft"
        test_repo = "vscode"
        print(f"Getting contributors for {test_owner}/{test_repo} (limited to prevent API abuse)...")
        contributors = crawler.get_repository_contributors(test_owner, test_repo, per_page=15, max_pages=1)
        print(f"Top {len(contributors)} contributors:")
        for i, contributor in enumerate(contributors[:8], 1):
            print(f"  {i:2d}. {contributor.get('login', 'Unknown'):20s} - {contributor.get('contributions', 0):4d} contributions")
        
        # Test 6: Get detailed user information
        print("\n6. Testing get_user_details (Comprehensive Analysis)...")
        print("-" * 50)
        test_username = "torvalds"  # Linus Torvalds
        print(f"Getting detailed information for user: {test_username}")
        print("⏳ This may take a moment as we fetch comprehensive data...")
        
        user_details = crawler.get_user_details(test_username)
        
        # Basic info
        basic = user_details["basic_info"]
        print(f"\n📊 Basic Information:")
        print(f"  Name: {basic.get('name', 'N/A')}")
        print(f"  Company: {basic.get('company', 'N/A')}")
        print(f"  Location: {basic.get('location', 'N/A')}")
        print(f"  Bio: {basic.get('bio', 'N/A')}")
        print(f"  Public Repos: {basic.get('public_repos', 0):,}")
        print(f"  Followers: {len(basic.get('followers', [])):,}")
        print(f"  Following: {len(basic.get('following', [])):,}")
        print(f"  Account Created: {basic.get('created_at', 'N/A')[:10]}")
        
        # Language distribution
        print(f"\n💻 Top Programming Languages:")
        languages = user_details["languages"]
        if languages:
            sorted_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:8]
            for lang, percentage in sorted_langs:
                bar = "█" * int(percentage / 5)  # Simple progress bar
                print(f"  {lang:15s} {percentage:5.1f}% {bar}")
        else:
            print("  No language data available")
        
        # Community activity
        print(f"\n🤝 Community Activity:")
        activity = user_details["community_activity"]
        print(f"  Total Merged PRs: {activity['pull_requests']['total_merged']:,}")
        print(f"  Total Issues Created: {activity['issues_created']['total_created']:,}")
        print(f"  Total Code Reviews: {activity['code_reviews']['total_reviews']:,}")
        
        # Project metadata analysis
        print(f"\n📁 Repository Quality Analysis:")
        metadata = user_details["project_metadata"]
        total = metadata["total_repos"]
        if total > 0:
            readme_pct = (metadata["has_readme"] / total) * 100
            tests_pct = (metadata["has_tests"] / total) * 100
            ci_pct = (metadata["has_ci"] / total) * 100
            print(f"  Total repositories analyzed: {total}")
            print(f"  📖 With README: {metadata['has_readme']:3d} ({readme_pct:5.1f}%)")
            print(f"  🧪 With Tests: {metadata['has_tests']:4d} ({tests_pct:5.1f}%)")
            print(f"  🔄 With CI/CD: {metadata['has_ci']:4d} ({ci_pct:5.1f}%)")
            
            if 'tech_debt' in metadata:
                print(f"  📊 Technical Debt Score: {metadata['tech_debt']:.2f}")
        
        # Excitement and interest analysis
        if 'excitement_data' in user_details:
            excitement = user_details['excitement_data']
            print(f"\n🚀 Developer Excitement Metrics:")
            print(f"  Total Commits: {excitement.get('total_commits', 0):,}")
            print(f"  Weekend Coding: {excitement.get('weekend_commit_ratio', 0) * 100:.1f}%")
            print(f"  Evening Coding: {excitement.get('evening_commit_ratio', 0) * 100:.1f}%")
            print(f"  Most Active Hour: {excitement.get('most_active_hour', 0):02d}:00")
            print(f"  Repository Diversity: {excitement.get('repository_diversity', 0)}")
        
        if 'interest_data' in user_details:
            interest = user_details['interest_data']
            print(f"\n🎯 Developer Interest Analysis:")
            print(f"  Starred Repositories: {len(interest.get('starred_repos', []))}")
            print(f"  Forked Repositories: {len(interest.get('forked_repos', []))}")
            
            # Show top technology interests
            tech_interests = interest.get('tech_interests', {})
            if tech_interests:
                print(f"  🔧 Technology Interests:")
                sorted_tech = sorted(tech_interests.items(), key=lambda x: x[1].get('count', 0), reverse=True)[:5]
                for tech, data in sorted_tech:
                    count = data.get('count', 0)
                    print(f"    • {tech.title():15s}: {count} mentions")
        
        # Test 7: Test with a different user profile
        print("\n7. Testing with GitHub Organization Account...")
        print("-" * 50)
        test_username2 = "octocat"  # GitHub's mascot account
        print(f"Getting basic information for user: {test_username2}")
        user_details2 = crawler.get_user_details(test_username2)
        basic2 = user_details2["basic_info"]
        print(f"  Name: {basic2.get('name', 'N/A')}")
        print(f"  Type: {basic2.get('type', 'N/A')}")
        print(f"  Public Repos: {basic2.get('public_repos', 0)}")
        print(f"  Organizations: {len(basic2.get('organizations', []))}")
        
        # Test 8: Multiple repository searches for different tech stacks
        print("\n8. Testing Multiple Technology Searches...")
        print("-" * 50)
        
        tech_searches = [
            (["machine learning", "tensorflow", "pytorch"], "AI/ML"),
            (["blockchain", "ethereum", "web3", "smart contract"], "Blockchain"),
            (["microservices", "kubernetes", "docker", "api gateway"], "Microservices"),
            (["mobile", "flutter", "react native", "swift"], "Mobile Development")
        ]
        
        for keywords, category in tech_searches:
            print(f"\n  📱 {category} Repositories:")
            tech_repos = crawler.get_undervalued_repositories(keywords, max_stars=40, min_followers=2, per_page=3)
            found_count = tech_repos.get('total_count', 0)
            print(f"    Found {found_count} repositories")
            
            for repo in tech_repos.get("items", [])[:2]:
                print(f"    • {repo['full_name']} (⭐ {repo['stargazers_count']})")
        
        # Rate limit status
        print("\n" + "=" * 80)
        print("📊 API Usage Summary:")
        print(f"  Remaining API requests: {crawler.rate_limit_remaining}")
        if crawler.rate_limit_reset > 0:
            reset_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(crawler.rate_limit_reset))
            print(f"  Rate limit resets at: {reset_time}")
        
    except requests.HTTPError as e:
        print(f"\n❌ HTTP Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response Code: {e.response.status_code}")
            print(f"Response: {e.response.text[:200]}...")
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ GitHub Crawler Testing Complete!")
    print("💡 Usage Tips:")
    print("   - Use get_trending_repositories() for discovering popular projects")
    print("   - Use get_undervalued_repositories() for finding hidden gems")
    print("   - Use get_user_details() for comprehensive developer analysis")
    print("   - Use get_repository_contributors() for team analysis")
    print("=" * 80)

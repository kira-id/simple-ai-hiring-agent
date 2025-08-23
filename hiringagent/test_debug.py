#!/usr/bin/env python3
"""
Debug script to test GitHub API query issues
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from crawlers.github_crawler import GitHubCrawler
import urllib.parse

def test_query_construction():
    """Test the query construction logic"""
    print("=== Testing Query Construction ===")
    
    # Test parameters from the error
    keywords = ["react", "vue", "angular", "node", "express", "django", "flask", "nextjs"]
    max_stars = 30
    min_followers = 5
    per_page = 8
    
    print(f"Input keywords: {keywords}")
    print(f"max_stars: {max_stars}, min_followers: {min_followers}, per_page: {per_page}")
    
    # Build the query with proper GitHub search syntax
    keyword_queries = []
    for kw in keywords:
        # Escape special characters and format properly
        safe_kw = kw.replace('"', '\\"')
        keyword_queries.append(f'"{safe_kw}" in:name,description,topics')
    
    query = " OR ".join(keyword_queries)
    query += f" stars:<{max_stars} followers:>={min_followers}"
    
    print(f"Constructed query: {query}")
    print(f"Query length: {len(query)} characters")
    
    # Build the full URL
    base_url = "https://api.github.com"
    endpoint = "/search/repositories"
    full_url = base_url + endpoint
    
    params = {
        "q": query,
        "sort": "updated",
        "order": "desc",
        "per_page": per_page,
    }
    
    encoded_params = urllib.parse.urlencode(params)
    full_request_url = f"{full_url}?{encoded_params}"
    
    print(f"Full request URL: {full_request_url}")
    print(f"URL length: {len(full_request_url)} characters")
    
    # Check if URL exceeds common limits
    if len(full_request_url) > 2048:
        print("❌ URL exceeds 2048 character limit!")
    elif len(full_request_url) > 1024:
        print("⚠️  URL exceeds 1024 character limit!")
    else:
        print("✅ URL length is acceptable")
    
    return full_request_url

def test_simple_query():
    """Test with a simple query"""
    print("\n=== Testing Simple Query ===")
    
    crawler = GitHubCrawler()
    
    try:
        # Test with just one keyword
        result = crawler.get_undervalued_repositories(['react'], max_stars=30, min_followers=5, per_page=8)
        print("✅ Simple query successful!")
        print(f"Found {result.get('total_count', 0)} repositories")
        return True
    except Exception as e:
        print(f"❌ Simple query failed: {e}")
        return False

if __name__ == "__main__":
    # Test query construction first
    test_query_construction()
    
    # Test simple query
    simple_success = test_simple_query()
    
    if not simple_success:
        print("\n❌ The issue persists even with simple queries")
        print("This suggests the problem is not with URL length but with:")
        print("1. API authentication")
        print("2. Rate limiting") 
        print("3. Invalid search syntax")
        print("4. API key issues")
    else:
        print("\n✅ Simple query works, the issue is with complex queries")
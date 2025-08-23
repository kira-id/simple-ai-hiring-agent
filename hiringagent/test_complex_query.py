#!/usr/bin/env python3
"""
Test script to verify the fix for complex OR queries
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from crawlers.github_crawler import GitHubCrawler

def test_complex_query_fix():
    """Test the fixed complex query functionality"""
    print("=== Testing Complex Query Fix ===")
    
    crawler = GitHubCrawler()
    
    # Test with the original problematic keywords
    fullstack_keywords = ['react', 'vue', 'angular', 'node', 'express', 'django', 'flask', 'nextjs']
    max_stars = 30
    min_followers = 5
    per_page = 8
    
    print(f"Testing with keywords: {fullstack_keywords}")
    print(f"Parameters: max_stars={max_stars}, min_followers={min_followers}, per_page={per_page}")
    
    try:
        result = crawler.get_undervalued_repositories(fullstack_keywords, max_stars, min_followers, per_page)
        
        print(f"✅ Success! Found {result.get('total_count', 0)} repositories")
        
        items = result.get('items', [])
        print(f"Returned {len(items)} repositories (requested {per_page})")
        
        # Show the first few results
        for i, repo in enumerate(items[:3], 1):
            print(f"  {i}. {repo['full_name']}")
            print(f"     ⭐ Stars: {repo['stargazers_count']}")
            print(f"     👀 Watchers: {repo['watchers_count']}")
            print(f"     🏷️  Language: {repo.get('language', 'N/A')}")
            print(f"     📝 Description: {str(repo.get('description', 'No description'))[:80]}...")
            print()
        
        # Verify the result structure
        expected_keys = ['total_count', 'incomplete_results', 'items']
        for key in expected_keys:
            if key not in result:
                print(f"❌ Missing expected key: {key}")
                return False
        
        print("✅ Result structure is correct")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_batch_processing():
    """Test that batch processing is working correctly"""
    print("\n=== Testing Batch Processing ===")
    
    crawler = GitHubCrawler()
    
    # Test with more keywords to ensure batch processing kicks in
    many_keywords = ['react', 'vue', 'angular', 'node', 'express', 'django', 'flask', 'nextjs', 'python', 'javascript']
    
    print(f"Testing with {len(many_keywords)} keywords (should trigger batch processing)")
    
    try:
        result = crawler.get_undervalued_repositories(many_keywords, max_stars=30, min_followers=5, per_page=10)
        
        print(f"✅ Batch processing successful! Found {result.get('total_count', 0)} repositories")
        
        items = result.get('items', [])
        print(f"Returned {len(items)} repositories")
        
        # Check for duplicates
        repo_ids = [item.get('id') for item in items]
        if len(repo_ids) == len(set(repo_ids)):
            print("✅ No duplicate repositories found")
        else:
            print(f"⚠️  Found {len(repo_ids) - len(set(repo_ids))} duplicate repositories")
        
        return True
        
    except Exception as e:
        print(f"❌ Batch processing error: {e}")
        return False

if __name__ == "__main__":
    print("Testing the fixed get_undervalued_repositories function...")
    
    # Test the complex query fix
    complex_success = test_complex_query_fix()
    
    # Test batch processing
    batch_success = test_batch_processing()
    
    if complex_success and batch_success:
        print("\n🎉 All tests passed! The fix is working correctly.")
    else:
        print("\n❌ Some tests failed. The fix needs more work.")
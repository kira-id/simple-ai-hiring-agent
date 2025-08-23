#!/usr/bin/env python3
import argparse
import json
import sys
from typing import List
from hiringagent.services.profile_search_service import ProfileSearchService


def main():
    parser = argparse.ArgumentParser(
        description="Google Profile Search Tool - Find comprehensive profile information for individuals",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic name search
  python profile_search_cli.py search "John Smith"
  
  # Advanced search with company and skills
  python profile_search_cli.py search "Sarah Johnson" --company "Google" --skills "Python,Machine Learning,TensorFlow"
  
  # Search with location
  python profile_search_cli.py search "Alex Chen" --location "San Francisco" --skills "React,Node.js"
  
  # View search history
  python profile_search_cli.py history
  
  # Get specific search result
  python profile_search_cli.py get 123
  
  # Analyze search patterns
  python profile_search_cli.py analyze
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Search command
    search_parser = subparsers.add_parser('search', help='Search for person profiles')
    search_parser.add_argument('name', help='Full name of the person to search for')
    search_parser.add_argument('--company', '-c', help='Company name (optional)')
    search_parser.add_argument('--skills', '-s', help='Comma-separated list of skills (optional)')
    search_parser.add_argument('--location', '-l', help='Location (optional)')
    search_parser.add_argument('--terms', '-t', help='Additional search terms (comma-separated)')
    search_parser.add_argument('--output', '-o', choices=['json', 'summary'], default='summary',
                             help='Output format (default: summary)')
    
    # History command
    history_parser = subparsers.add_parser('history', help='View search history')
    history_parser.add_argument('--name', '-n', help='Filter by name (optional)')
    history_parser.add_argument('--limit', '-l', type=int, default=10, help='Number of results (default: 10)')
    
    # Get specific result command
    get_parser = subparsers.add_parser('get', help='Get specific search result by ID')
    get_parser.add_argument('search_id', type=int, help='Search result ID')
    get_parser.add_argument('--output', '-o', choices=['json', 'summary'], default='summary',
                           help='Output format (default: summary)')
    
    # Analyze patterns command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze search patterns and statistics')
    
    # Similar profiles command
    similar_parser = subparsers.add_parser('similar', help='Find people with similar skills')
    similar_parser.add_argument('skills', help='Comma-separated list of skills')
    similar_parser.add_argument('--location', '-l', help='Location filter (optional)')
    similar_parser.add_argument('--limit', type=int, default=10, help='Number of results (default: 10)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    service = ProfileSearchService()
    
    try:
        if args.command == 'search':
            handle_search(service, args)
        elif args.command == 'history':
            handle_history(service, args)
        elif args.command == 'get':
            handle_get(service, args)
        elif args.command == 'analyze':
            handle_analyze(service)
        elif args.command == 'similar':
            handle_similar(service, args)
    
    finally:
        service.close()


def handle_search(service: ProfileSearchService, args):
    """Handle search command"""
    print(f"🔍 Searching for profiles: {args.name}")
    
    skills = args.skills.split(',') if args.skills else None
    additional_terms = args.terms.split(',') if args.terms else None
    
    if skills:
        print(f"   Skills: {', '.join(skills)}")
    if args.company:
        print(f"   Company: {args.company}")
    if args.location:
        print(f"   Location: {args.location}")
    
    print("   Please wait, this may take a moment...\n")
    
    result = service.search_and_store_profiles(
        name=args.name,
        company=args.company,
        skills=skills,
        location=args.location,
        additional_terms=additional_terms
    )
    
    if not result['success']:
        print(f"❌ Search failed: {result['error']}")
        return
    
    if args.output == 'json':
        print(json.dumps(result, indent=2, default=str))
    else:
        print_search_summary(result)


def handle_history(service: ProfileSearchService, args):
    """Handle history command"""
    print("📋 Search History")
    print("=" * 50)
    
    history = service.get_search_history(name=args.name, limit=args.limit)
    
    if not history:
        print("No search history found.")
        return
    
    for i, search in enumerate(history, 1):
        print(f"{i:2d}. ID: {search.id}")
        print(f"    Name: {search.target_name}")
        print(f"    Company: {search.target_company or 'N/A'}")
        print(f"    Skills: {', '.join(search.target_skills) if search.target_skills else 'N/A'}")
        print(f"    Location: {search.target_location or 'N/A'}")
        print(f"    Profiles Found: {search.total_profiles_found}")
        print(f"    Confidence: {search.confidence_score:.1f}" if search.confidence_score else "    Confidence: N/A")
        print(f"    Date: {search.search_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print()


def handle_get(service: ProfileSearchService, args):
    """Handle get specific result command"""
    search = service.get_search_by_id(args.search_id)
    
    if not search:
        print(f"❌ Search result with ID {args.search_id} not found.")
        return
    
    if args.output == 'json':
        # Convert to dict for JSON output
        result_dict = {
            'id': search.id,
            'target_name': search.target_name,
            'target_company': search.target_company,
            'target_skills': search.target_skills,
            'target_location': search.target_location,
            'total_profiles_found': search.total_profiles_found,
            'confidence_score': search.confidence_score,
            'github_profiles': search.github_profiles,
            'linkedin_profiles': search.linkedin_profiles,
            'twitter_profiles': search.twitter_profiles,
            'stackoverflow_profiles': search.stackoverflow_profiles,
            'most_likely_profiles': search.most_likely_profiles,
            'extracted_information': search.extracted_information,
            'search_timestamp': search.search_timestamp
        }
        print(json.dumps(result_dict, indent=2, default=str))
    else:
        print_detailed_result(search)


def handle_analyze(service: ProfileSearchService):
    """Handle analyze patterns command"""
    print("📊 Search Pattern Analysis")
    print("=" * 50)
    
    patterns = service.analyze_search_patterns()
    
    if 'message' in patterns:
        print(patterns['message'])
        return
    
    print(f"Total Searches: {patterns['total_searches']}")
    print(f"Average Profiles Found: {patterns['average_profiles_found']:.1f}")
    print(f"Average Confidence Score: {patterns['average_confidence']:.1f}")
    
    print("\n🔧 Most Searched Skills:")
    skills = sorted(patterns['most_searched_skills'].items(), key=lambda x: x[1], reverse=True)
    for skill, count in skills[:10]:
        print(f"  {skill}: {count} searches")
    
    print("\n🌍 Most Searched Locations:")
    locations = sorted(patterns['most_searched_locations'].items(), key=lambda x: x[1], reverse=True)
    for location, count in locations[:10]:
        print(f"  {location}: {count} searches")
    
    print("\n📈 Success Rate by Profile Type:")
    for profile_type, success_rate in patterns['success_rate_by_profile_type'].items():
        type_name = profile_type.replace('_profiles', '').title()
        print(f"  {type_name}: {success_rate:.1f}%")


def handle_similar(service: ProfileSearchService, args):
    """Handle similar profiles command"""
    skills = [s.strip() for s in args.skills.split(',')]
    
    print(f"🎯 Finding people with similar skills: {', '.join(skills)}")
    if args.location:
        print(f"   Location filter: {args.location}")
    print()
    
    similar = service.search_similar_profiles(skills, args.location, args.limit)
    
    if not similar:
        print("No similar profiles found.")
        return
    
    for i, search in enumerate(similar, 1):
        common_skills = set(skills).intersection(set(search.target_skills or []))
        print(f"{i:2d}. {search.target_name}")
        print(f"    Common Skills: {', '.join(common_skills)}")
        print(f"    All Skills: {', '.join(search.target_skills) if search.target_skills else 'N/A'}")
        print(f"    Company: {search.target_company or 'N/A'}")
        print(f"    Location: {search.target_location or 'N/A'}")
        print(f"    Profiles Found: {search.total_profiles_found}")
        print(f"    Confidence: {search.confidence_score:.1f}" if search.confidence_score else "    Confidence: N/A")
        print()


def print_search_summary(result):
    """Print a summary of search results"""
    print("✅ Search completed successfully!")
    print(f"   Search ID: {result['search_id']}")
    print(f"   Total Profiles Found: {result['total_profiles']}")
    print(f"   Overall Confidence Score: {result['confidence_score']:.1f}/100")
    print()
    
    results_data = result['results']
    summary = results_data['summary']
    
    print("📊 Profile Summary:")
    profile_types = summary.get('profile_types', {})
    for profile_type, count in profile_types.items():
        if count > 0:
            print(f"   {profile_type.title()}: {count} profiles")
    
    if summary.get('potential_names'):
        print(f"\n👤 Potential Names Found:")
        for name in summary['potential_names'][:5]:
            print(f"   • {name}")
    
    if summary.get('potential_skills'):
        print(f"\n🔧 Technologies/Skills Detected:")
        for skill in summary['potential_skills'][:10]:
            print(f"   • {skill}")
    
    print(f"\n💡 Use 'python profile_search_cli.py get {result['search_id']}' for detailed results")


def print_detailed_result(search):
    """Print detailed search result"""
    print(f"🔍 Detailed Search Result (ID: {search.id})")
    print("=" * 60)
    
    print(f"Target: {search.target_name}")
    print(f"Company: {search.target_company or 'N/A'}")
    print(f"Skills: {', '.join(search.target_skills) if search.target_skills else 'N/A'}")
    print(f"Location: {search.target_location or 'N/A'}")
    print(f"Search Date: {search.search_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total Profiles: {search.total_profiles_found}")
    print(f"Confidence Score: {search.confidence_score:.1f}/100" if search.confidence_score else "Confidence Score: N/A")
    
    if search.most_likely_profiles:
        print(f"\n🎯 Most Likely Profiles:")
        for i, profile in enumerate(search.most_likely_profiles, 1):
            print(f"  {i}. {profile.get('type', 'unknown').title()}: {profile.get('url', 'N/A')}")
            print(f"     Title: {profile.get('title', 'N/A')}")
            print(f"     Confidence: {profile.get('confidence_score', 0):.1f}/100")
            print()
    
    # Show profile counts by type
    profile_counts = {
        'GitHub': len(search.github_profiles or []),
        'LinkedIn': len(search.linkedin_profiles or []),
        'Twitter': len(search.twitter_profiles or []),
        'StackOverflow': len(search.stackoverflow_profiles or []),
        'Personal': len(search.personal_profiles or [])
    }
    
    print("📈 Profiles by Type:")
    for ptype, count in profile_counts.items():
        if count > 0:
            print(f"  {ptype}: {count}")
    
    if search.extracted_information:
        print(f"\n📋 Extracted Information Available: {len(search.extracted_information)} profiles")
        print("   Use JSON output format to see full details")


if __name__ == "__main__":
    main()
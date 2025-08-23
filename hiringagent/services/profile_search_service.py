from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from hiringagent.crawlers.google_crawler import GoogleProfileCrawler
from hiringagent.database.models import ProfileSearchResult, Developer, init_db
from hiringagent.config import DATABASE_URI


class ProfileSearchService:
    def __init__(self, db_session: Optional[Session] = None):
        self.crawler = GoogleProfileCrawler()
        self.db_session = db_session or init_db(DATABASE_URI)
    
    def search_and_store_profiles(self, name: str, company: str = None, skills: List[str] = None, 
                                location: str = None, additional_terms: List[str] = None) -> Dict:
        """
        Perform comprehensive Google search for person profiles and store results
        """
        try:
            # Perform the search
            search_results = self.crawler.search_person_profiles(
                name=name,
                company=company,
                skills=skills,
                location=location,
                additional_terms=additional_terms
            )
            
            # Extract detailed information from found profiles
            extracted_info = self.crawler.extract_profile_information(search_results)
            
            # Aggregate all data
            aggregated_data = self.crawler.aggregate_profile_data(extracted_info)
            
            # Store in database
            search_record = self._create_search_record(
                name, company, skills, location,
                search_results, extracted_info, aggregated_data
            )
            
            # Update or create developer record if GitHub profile found
            self._update_developer_record(name, search_results, extracted_info, aggregated_data)
            
            return {
                'success': True,
                'search_id': search_record.id,
                'results': aggregated_data,
                'total_profiles': aggregated_data['summary']['total_profiles'],
                'confidence_score': aggregated_data['summary']['avg_confidence']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'results': {}
            }
    
    def _create_search_record(self, name: str, company: str, skills: List[str], 
                            location: str, search_results: Dict, extracted_info: Dict, 
                            aggregated_data: Dict) -> ProfileSearchResult:
        """
        Create and store a profile search record in the database
        """
        record = ProfileSearchResult(
            target_name=name,
            target_company=company,
            target_skills=skills,
            target_location=location,
            total_profiles_found=aggregated_data['summary']['total_profiles'],
            confidence_score=aggregated_data['summary']['avg_confidence'],
            search_timestamp=datetime.now()
        )
        
        # Store profiles by type
        record.github_profiles = search_results.get('github', [])
        record.linkedin_profiles = search_results.get('linkedin', [])
        record.twitter_profiles = search_results.get('twitter', [])
        record.stackoverflow_profiles = search_results.get('stackoverflow', [])
        record.personal_profiles = search_results.get('personal', [])
        record.other_profiles = {
            'medium': search_results.get('medium', []),
            'dev_to': search_results.get('dev_to', []),
            'behance': search_results.get('behance', []),
            'dribbble': search_results.get('dribbble', [])
        }
        
        # Store most likely profiles (top 5 across all types)
        all_profiles = []
        for profile_type, profiles in search_results.items():
            for profile in profiles:
                profile['type'] = profile_type
                all_profiles.append(profile)
        
        # Sort by confidence score and take top 5
        all_profiles.sort(key=lambda x: x['confidence_score'], reverse=True)
        record.most_likely_profiles = all_profiles[:5]
        
        # Store extracted information
        record.extracted_information = extracted_info
        
        # Generate search query summary
        query_parts = [f'name:"{name}"']
        if company:
            query_parts.append(f'company:"{company}"')
        if skills:
            query_parts.append(f'skills:{",".join(skills[:3])}')
        if location:
            query_parts.append(f'location:"{location}"')
        
        record.search_query = ' '.join(query_parts)
        
        self.db_session.add(record)
        self.db_session.commit()
        
        return record
    
    def _update_developer_record(self, name: str, search_results: Dict, 
                               extracted_info: Dict, aggregated_data: Dict) -> Optional[Developer]:
        """
        Update or create developer record with Google search profile data
        """
        github_profiles = search_results.get('github', [])
        if not github_profiles:
            return None
        
        # Get the most confident GitHub profile
        top_github_profile = max(github_profiles, key=lambda x: x['confidence_score'])
        github_handle = self._extract_github_handle(top_github_profile['url'])
        
        if not github_handle:
            return None
        
        # Check if developer already exists
        developer = self.db_session.query(Developer).filter_by(github_handle=github_handle).first()
        
        if not developer:
            developer = Developer(github_handle=github_handle)
            self.db_session.add(developer)
        
        # Update with Google search data
        developer.google_search_profiles = search_results
        developer.profile_confidence_scores = {
            url: data['original_profile']['confidence_score'] 
            for url, data in extracted_info.items()
        }
        developer.aggregated_profile_data = aggregated_data
        developer.last_google_search = datetime.now()
        
        # Update LinkedIn URL if found
        linkedin_profiles = search_results.get('linkedin', [])
        if linkedin_profiles and not developer.linkedin_url:
            top_linkedin = max(linkedin_profiles, key=lambda x: x['confidence_score'])
            developer.linkedin_url = top_linkedin['url']
        
        # Update Twitter handle if found
        twitter_profiles = search_results.get('twitter', [])
        if twitter_profiles and not developer.twitter_handle:
            top_twitter = max(twitter_profiles, key=lambda x: x['confidence_score'])
            developer.twitter_handle = self._extract_twitter_handle(top_twitter['url'])
        
        # Update location if found and not set
        potential_locations = aggregated_data['summary'].get('potential_locations', [])
        if potential_locations and not developer.location:
            developer.location = potential_locations[0]
        
        self.db_session.commit()
        
        return developer
    
    def _extract_github_handle(self, github_url: str) -> Optional[str]:
        """Extract GitHub handle from URL"""
        try:
            if 'github.com/' in github_url:
                parts = github_url.split('github.com/')
                if len(parts) > 1:
                    handle = parts[1].strip('/').split('/')[0]
                    return handle if handle else None
        except:
            pass
        return None
    
    def _extract_twitter_handle(self, twitter_url: str) -> Optional[str]:
        """Extract Twitter handle from URL"""
        try:
            for domain in ['twitter.com/', 'x.com/']:
                if domain in twitter_url:
                    parts = twitter_url.split(domain)
                    if len(parts) > 1:
                        handle = parts[1].strip('/').split('/')[0]
                        return handle if handle and handle != 'home' else None
        except:
            pass
        return None
    
    def get_search_history(self, name: str = None, limit: int = 10) -> List[ProfileSearchResult]:
        """Get search history, optionally filtered by name"""
        query = self.db_session.query(ProfileSearchResult)
        
        if name:
            query = query.filter(ProfileSearchResult.target_name.ilike(f'%{name}%'))
        
        return query.order_by(ProfileSearchResult.search_timestamp.desc()).limit(limit).all()
    
    def get_search_by_id(self, search_id: int) -> Optional[ProfileSearchResult]:
        """Get a specific search result by ID"""
        return self.db_session.query(ProfileSearchResult).filter_by(id=search_id).first()
    
    def get_developer_with_google_data(self, github_handle: str) -> Optional[Developer]:
        """Get developer with their Google search profile data"""
        return self.db_session.query(Developer).filter_by(github_handle=github_handle).first()
    
    def search_similar_profiles(self, target_skills: List[str], location: str = None, 
                              limit: int = 10) -> List[ProfileSearchResult]:
        """Find search results for people with similar skills"""
        query = self.db_session.query(ProfileSearchResult)
        
        if location:
            query = query.filter(ProfileSearchResult.target_location.ilike(f'%{location}%'))
        
        # This is a simplified similarity search - in production you'd want more sophisticated matching
        results = []
        all_results = query.all()
        
        for result in all_results:
            if result.target_skills:
                common_skills = set(target_skills).intersection(set(result.target_skills))
                if len(common_skills) >= min(2, len(target_skills) // 2):
                    results.append(result)
        
        return sorted(results, key=lambda x: x.confidence_score or 0, reverse=True)[:limit]
    
    def analyze_search_patterns(self) -> Dict:
        """Analyze patterns in search results"""
        all_results = self.db_session.query(ProfileSearchResult).all()
        
        if not all_results:
            return {'message': 'No search data available'}
        
        analysis = {
            'total_searches': len(all_results),
            'average_profiles_found': sum(r.total_profiles_found for r in all_results) / len(all_results),
            'average_confidence': sum(r.confidence_score or 0 for r in all_results) / len(all_results),
            'most_searched_skills': {},
            'most_searched_locations': {},
            'success_rate_by_profile_type': {}
        }
        
        # Analyze skills
        for result in all_results:
            if result.target_skills:
                for skill in result.target_skills:
                    analysis['most_searched_skills'][skill] = analysis['most_searched_skills'].get(skill, 0) + 1
        
        # Analyze locations
        for result in all_results:
            if result.target_location:
                loc = result.target_location
                analysis['most_searched_locations'][loc] = analysis['most_searched_locations'].get(loc, 0) + 1
        
        # Analyze success rates by profile type
        profile_types = ['github_profiles', 'linkedin_profiles', 'twitter_profiles', 'stackoverflow_profiles']
        for profile_type in profile_types:
            successful = sum(1 for r in all_results if getattr(r, profile_type) and len(getattr(r, profile_type)) > 0)
            analysis['success_rate_by_profile_type'][profile_type] = (successful / len(all_results)) * 100
        
        return analysis
    
    def close(self):
        """Close the database session"""
        if self.db_session:
            self.db_session.close()


if __name__ == "__main__":
    # Test the service
    service = ProfileSearchService()
    
    print("Testing Profile Search Service...")
    
    # Test search
    result = service.search_and_store_profiles(
        name="Linus Torvalds",
        skills=["Linux", "C", "Git"],
        location="Finland"
    )
    
    print(f"Search completed: {result['success']}")
    if result['success']:
        print(f"Found {result['total_profiles']} profiles")
        print(f"Confidence score: {result['confidence_score']:.1f}")
        print(f"Search ID: {result['search_id']}")
        
        # Get the stored result
        stored_result = service.get_search_by_id(result['search_id'])
        print(f"Stored result: {stored_result}")
        
        # Analyze patterns
        patterns = service.analyze_search_patterns()
        print(f"Search patterns: {patterns}")
    
    service.close()
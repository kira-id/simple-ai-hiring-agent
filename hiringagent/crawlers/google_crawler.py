import time
import re
from typing import List, Dict, Optional, Set
from urllib.parse import urlparse, urljoin
import requests
from bs4 import BeautifulSoup
from hiringagent.config import GITHUB_API_KEY


class GoogleProfileCrawler:
    def __init__(self, delay: float = 2.0):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })
        self.delay = delay
        self.profile_types = {
            'github': {'domains': ['github.com'], 'patterns': [r'/[^/]+$']},
            'linkedin': {'domains': ['linkedin.com'], 'patterns': [r'/in/[^/]+/?$']},
            'twitter': {'domains': ['twitter.com', 'x.com'], 'patterns': [r'/[^/]+$']},
            'personal': {'domains': [], 'patterns': [r'.*']},
            'stackoverflow': {'domains': ['stackoverflow.com'], 'patterns': [r'/users/\d+/[^/]+']},
            'medium': {'domains': ['medium.com'], 'patterns': [r'/@[^/]+']},
            'dev_to': {'domains': ['dev.to'], 'patterns': [r'/[^/]+$']},
            'behance': {'domains': ['behance.net'], 'patterns': [r'/[^/]+$']},
            'dribbble': {'domains': ['dribbble.com'], 'patterns': [r'/[^/]+$']}
        }
        
    def search_person_profiles(self, name: str, company: str = None, skills: List[str] = None, 
                             location: str = None, additional_terms: List[str] = None) -> Dict:
        search_queries = self._generate_search_queries(name, company, skills, location, additional_terms)
        
        all_profiles = {}
        seen_urls = set()
        
        for query in search_queries:
            try:
                results = self._perform_google_search(query)
                profiles = self._extract_profile_urls(results, seen_urls)
                
                for profile_type, urls in profiles.items():
                    if profile_type not in all_profiles:
                        all_profiles[profile_type] = []
                    all_profiles[profile_type].extend(urls)
                
                time.sleep(self.delay)
                
            except Exception as e:
                print(f"Error searching for query '{query}': {e}")
                continue
        
        return self._deduplicate_and_validate_profiles(all_profiles)
    
    def _generate_search_queries(self, name: str, company: str = None, skills: List[str] = None, 
                                location: str = None, additional_terms: List[str] = None) -> List[str]:
        queries = []
        base_name_variations = self._generate_name_variations(name)
        
        # Core profile searches
        for name_var in base_name_variations:
            # GitHub focused searches
            queries.extend([
                f'"{name_var}" site:github.com',
                f'"{name_var}" github profile developer',
                f'"{name_var}" github repositories'
            ])
            
            # LinkedIn focused searches  
            queries.extend([
                f'"{name_var}" site:linkedin.com/in',
                f'"{name_var}" linkedin profile',
                f'"{name_var}" linkedin software developer'
            ])
            
            # General professional searches
            queries.extend([
                f'"{name_var}" developer profile',
                f'"{name_var}" software engineer',
                f'"{name_var}" programmer portfolio'
            ])
        
        # Company-specific searches
        if company:
            for name_var in base_name_variations:
                queries.extend([
                    f'"{name_var}" "{company}" developer',
                    f'"{name_var}" "{company}" engineer',
                    f'"{name_var}" "{company}" github',
                    f'"{name_var}" "{company}" linkedin'
                ])
        
        # Skill-based searches
        if skills:
            for skill in skills[:3]:  # Limit to top 3 skills
                for name_var in base_name_variations[:2]:  # Limit name variations
                    queries.extend([
                        f'"{name_var}" {skill} developer',
                        f'"{name_var}" {skill} github',
                        f'"{name_var}" {skill} portfolio'
                    ])
        
        # Location-based searches
        if location:
            for name_var in base_name_variations[:2]:
                queries.extend([
                    f'"{name_var}" developer {location}',
                    f'"{name_var}" software engineer {location}'
                ])
        
        # Additional term searches
        if additional_terms:
            for term in additional_terms:
                for name_var in base_name_variations[:2]:
                    queries.append(f'"{name_var}" {term}')
        
        return queries[:25]  # Limit total queries to prevent rate limiting
    
    def _generate_name_variations(self, name: str) -> List[str]:
        variations = [name.strip()]
        
        # Handle common name formats
        name_parts = name.strip().split()
        if len(name_parts) >= 2:
            # Full name variations
            variations.extend([
                ' '.join(name_parts),
                f"{name_parts[0]} {name_parts[-1]}",  # First and last
                f"{name_parts[0][0]}. {name_parts[-1]}",  # Initial and last
                f"{name_parts[0]} {name_parts[-1][0]}.",  # First and last initial
            ])
            
            # Username variations
            variations.extend([
                ''.join(name_parts).lower(),
                f"{name_parts[0].lower()}{name_parts[-1].lower()}",
                f"{name_parts[0].lower()}.{name_parts[-1].lower()}",
                f"{name_parts[0][0].lower()}{name_parts[-1].lower()}"
            ])
        
        return list(set(variations))
    
    def _perform_google_search(self, query: str, num_results: int = 20) -> List[Dict]:
        search_url = f"https://www.google.com/search?q={query}&num={num_results}"
        
        try:
            response = self.session.get(search_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # Extract search results
            for result in soup.find_all('div', class_='g'):
                link_elem = result.find('a')
                title_elem = result.find('h3')
                snippet_elem = result.find('span', class_='aCOpRe')
                
                if link_elem and title_elem:
                    url = link_elem.get('href', '')
                    if url.startswith('/url?q='):
                        url = url.split('/url?q=')[1].split('&')[0]
                    
                    results.append({
                        'url': url,
                        'title': title_elem.get_text(strip=True),
                        'snippet': snippet_elem.get_text(strip=True) if snippet_elem else '',
                        'query': query
                    })
            
            return results
            
        except Exception as e:
            print(f"Error performing Google search for '{query}': {e}")
            return []
    
    def _extract_profile_urls(self, search_results: List[Dict], seen_urls: Set[str]) -> Dict[str, List[Dict]]:
        profiles = {profile_type: [] for profile_type in self.profile_types.keys()}
        
        for result in search_results:
            url = result['url']
            if url in seen_urls:
                continue
                
            seen_urls.add(url)
            parsed_url = urlparse(url)
            domain = parsed_url.netloc.lower()
            
            # Check each profile type
            for profile_type, config in self.profile_types.items():
                if self._matches_profile_type(url, domain, config):
                    profile_data = {
                        'url': url,
                        'title': result['title'],
                        'snippet': result['snippet'],
                        'query': result['query'],
                        'domain': domain,
                        'type': profile_type
                    }
                    profiles[profile_type].append(profile_data)
                    break
        
        return profiles
    
    def _matches_profile_type(self, url: str, domain: str, config: Dict) -> bool:
        # Check domain match
        if config['domains']:
            domain_match = any(d in domain for d in config['domains'])
            if not domain_match:
                return False
        
        # Check pattern match
        for pattern in config['patterns']:
            if re.search(pattern, url):
                return True
        
        return False
    
    def _deduplicate_and_validate_profiles(self, profiles: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        validated_profiles = {}
        
        for profile_type, profile_list in profiles.items():
            # Remove duplicates based on URL
            unique_profiles = {}
            for profile in profile_list:
                url = profile['url']
                if url not in unique_profiles:
                    unique_profiles[url] = profile
            
            # Validate and score profiles
            validated = []
            for profile in unique_profiles.values():
                if self._validate_profile(profile):
                    profile['confidence_score'] = self._calculate_confidence_score(profile)
                    validated.append(profile)
            
            # Sort by confidence score
            validated.sort(key=lambda x: x['confidence_score'], reverse=True)
            validated_profiles[profile_type] = validated
        
        return validated_profiles
    
    def _validate_profile(self, profile: Dict) -> bool:
        url = profile['url']
        
        # Basic URL validation
        if not url or not url.startswith('http'):
            return False
        
        # Check for suspicious patterns
        suspicious_patterns = [
            r'\.pdf$',
            r'\.doc$',
            r'\.jpg$',
            r'\.png$',
            r'/search/',
            r'/images/',
            r'google\.com'
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, url.lower()):
                return False
        
        return True
    
    def _calculate_confidence_score(self, profile: Dict) -> float:
        score = 50.0
        
        title = profile['title'].lower()
        snippet = profile['snippet'].lower()
        url = profile['url'].lower()
        profile_type = profile['type']
        
        # Title scoring
        positive_title_terms = ['developer', 'engineer', 'programmer', 'coder', 'architect', 'tech']
        for term in positive_title_terms:
            if term in title:
                score += 10
        
        # Snippet scoring
        positive_snippet_terms = ['software', 'code', 'programming', 'development', 'github', 'projects']
        for term in positive_snippet_terms:
            if term in snippet:
                score += 5
        
        # Profile type specific scoring
        type_bonuses = {
            'github': 15,
            'linkedin': 12,
            'stackoverflow': 10,
            'personal': 8,
            'medium': 6,
            'dev_to': 6
        }
        score += type_bonuses.get(profile_type, 0)
        
        # URL quality scoring
        if '/in/' in url and 'linkedin' in url:
            score += 15
        if 'github.com' in url and url.count('/') == 3:
            score += 15
        
        return min(score, 100.0)
    
    def extract_profile_information(self, profile_urls: Dict[str, List[Dict]]) -> Dict[str, Dict]:
        extracted_info = {}
        
        for profile_type, profiles in profile_urls.items():
            for profile in profiles[:3]:  # Limit to top 3 profiles per type
                try:
                    url = profile['url']
                    info = self._extract_info_from_url(url, profile_type)
                    if info:
                        extracted_info[url] = {
                            'type': profile_type,
                            'original_profile': profile,
                            'extracted_data': info
                        }
                    
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting info from {profile['url']}: {e}")
                    continue
        
        return extracted_info
    
    def _extract_info_from_url(self, url: str, profile_type: str) -> Dict:
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract based on profile type
            if profile_type == 'github':
                return self._extract_github_info(soup, url)
            elif profile_type == 'linkedin':
                return self._extract_linkedin_info(soup, url)
            elif profile_type == 'stackoverflow':
                return self._extract_stackoverflow_info(soup, url)
            else:
                return self._extract_generic_info(soup, url)
                
        except Exception as e:
            print(f"Error extracting from {url}: {e}")
            return {}
    
    def _extract_github_info(self, soup: BeautifulSoup, url: str) -> Dict:
        info = {'source': 'github', 'url': url}
        
        # Extract basic profile info
        name_elem = soup.find('span', {'class': 'p-name'})
        if name_elem:
            info['name'] = name_elem.get_text(strip=True)
        
        bio_elem = soup.find('div', {'class': 'p-note'})
        if bio_elem:
            info['bio'] = bio_elem.get_text(strip=True)
        
        # Extract stats
        stats = {}
        stat_elements = soup.find_all('span', {'class': 'Counter'})
        for elem in stat_elements:
            text = elem.get_text(strip=True)
            if text.isdigit():
                stats[elem.parent.get_text(strip=True)] = int(text)
        
        info['stats'] = stats
        
        # Extract repositories
        repo_links = soup.find_all('a', href=re.compile(r'/[^/]+/[^/]+$'))
        repos = []
        for link in repo_links[:10]:  # Limit to 10 repos
            repo_name = link.get_text(strip=True)
            if repo_name and '/' in repo_name:
                repos.append(repo_name)
        
        info['repositories'] = repos
        
        return info
    
    def _extract_linkedin_info(self, soup: BeautifulSoup, url: str) -> Dict:
        info = {'source': 'linkedin', 'url': url}
        
        # LinkedIn has anti-scraping measures, so we extract limited public info
        title_elem = soup.find('title')
        if title_elem:
            title = title_elem.get_text(strip=True)
            info['page_title'] = title
            
            # Extract name and title from page title
            if ' | LinkedIn' in title:
                profile_part = title.replace(' | LinkedIn', '')
                if ' - ' in profile_part:
                    name, job_title = profile_part.split(' - ', 1)
                    info['name'] = name.strip()
                    info['job_title'] = job_title.strip()
        
        # Extract any visible text content
        content_divs = soup.find_all('div', class_=re.compile(r'text-body-medium'))
        visible_content = []
        for div in content_divs:
            text = div.get_text(strip=True)
            if text and len(text) > 10:
                visible_content.append(text)
        
        info['visible_content'] = visible_content[:5]  # Limit content
        
        return info
    
    def _extract_stackoverflow_info(self, soup: BeautifulSoup, url: str) -> Dict:
        info = {'source': 'stackoverflow', 'url': url}
        
        # Extract user stats
        stats_elem = soup.find('div', {'class': 'grid--cell'})
        if stats_elem:
            reputation = stats_elem.find('div', string=re.compile(r'reputation'))
            if reputation:
                info['reputation'] = reputation.get_text(strip=True)
        
        # Extract badges
        badge_elements = soup.find_all('span', {'class': 'badge'})
        badges = [elem.get_text(strip=True) for elem in badge_elements[:10]]
        info['badges'] = badges
        
        # Extract top tags
        tag_elements = soup.find_all('a', {'class': 'post-tag'})
        tags = [elem.get_text(strip=True) for elem in tag_elements[:15]]
        info['top_tags'] = tags
        
        return info
    
    def _extract_generic_info(self, soup: BeautifulSoup, url: str) -> Dict:
        info = {'source': 'generic', 'url': url}
        
        # Extract basic page info
        title_elem = soup.find('title')
        if title_elem:
            info['title'] = title_elem.get_text(strip=True)
        
        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            info['description'] = meta_desc.get('content', '')
        
        # Extract visible text content (first few paragraphs)
        paragraphs = soup.find_all('p')
        content = []
        for p in paragraphs[:5]:
            text = p.get_text(strip=True)
            if text and len(text) > 20:
                content.append(text)
        
        info['content'] = content
        
        # Look for contact information
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        page_text = soup.get_text()
        emails = re.findall(email_pattern, page_text)
        if emails:
            info['emails'] = list(set(emails))[:3]  # Limit and deduplicate
        
        return info
    
    def aggregate_profile_data(self, extracted_profiles: Dict[str, Dict]) -> Dict:
        aggregated = {
            'profiles': extracted_profiles,
            'summary': {
                'total_profiles': len(extracted_profiles),
                'profile_types': {},
                'confidence_scores': [],
                'potential_names': set(),
                'potential_skills': set(),
                'contact_info': {}
            }
        }
        
        # Aggregate data across profiles
        for url, profile_data in extracted_profiles.items():
            profile_type = profile_data['type']
            extracted = profile_data['extracted_data']
            confidence = profile_data['original_profile']['confidence_score']
            
            # Count profile types
            aggregated['summary']['profile_types'][profile_type] = aggregated['summary']['profile_types'].get(profile_type, 0) + 1
            
            # Collect confidence scores
            aggregated['summary']['confidence_scores'].append(confidence)
            
            # Extract names
            if 'name' in extracted:
                aggregated['summary']['potential_names'].add(extracted['name'])
            
            # Extract skills from various sources
            if profile_type == 'github' and 'repositories' in extracted:
                for repo in extracted['repositories']:
                    # Simple skill extraction from repo names
                    repo_lower = repo.lower()
                    for tech in ['python', 'javascript', 'react', 'node', 'django', 'flask']:
                        if tech in repo_lower:
                            aggregated['summary']['potential_skills'].add(tech)
            
            if profile_type == 'stackoverflow' and 'top_tags' in extracted:
                aggregated['summary']['potential_skills'].update(extracted['top_tags'][:10])
            
            # Extract contact info
            if 'emails' in extracted:
                aggregated['summary']['contact_info']['emails'] = extracted['emails']
        
        # Convert sets to lists for JSON serialization
        aggregated['summary']['potential_names'] = list(aggregated['summary']['potential_names'])
        aggregated['summary']['potential_skills'] = list(aggregated['summary']['potential_skills'])
        
        # Calculate average confidence
        if aggregated['summary']['confidence_scores']:
            aggregated['summary']['avg_confidence'] = sum(aggregated['summary']['confidence_scores']) / len(aggregated['summary']['confidence_scores'])
        else:
            aggregated['summary']['avg_confidence'] = 0
        
        return aggregated


if __name__ == "__main__":
    crawler = GoogleProfileCrawler()
    
    # Test search
    print("Testing Google Profile Crawler...")
    results = crawler.search_person_profiles(
        name="John Smith",
        company="Google",
        skills=["Python", "Machine Learning"],
        location="San Francisco"
    )
    
    print(f"\nFound profiles:")
    for profile_type, profiles in results.items():
        print(f"{profile_type}: {len(profiles)} profiles")
        for profile in profiles[:2]:  # Show top 2
            print(f"  - {profile['url']} (confidence: {profile['confidence_score']:.1f})")
    
    # Test information extraction
    print("\nExtracting profile information...")
    extracted = crawler.extract_profile_information(results)
    
    print(f"Extracted information from {len(extracted)} profiles")
    
    # Test aggregation
    aggregated = crawler.aggregate_profile_data(extracted)
    print(f"\nAggregated summary:")
    print(f"Total profiles: {aggregated['summary']['total_profiles']}")
    print(f"Profile types: {aggregated['summary']['profile_types']}")
    print(f"Average confidence: {aggregated['summary']['avg_confidence']:.1f}")
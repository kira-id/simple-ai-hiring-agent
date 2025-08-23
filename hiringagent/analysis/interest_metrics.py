import re
import os
from typing import Dict, List, Optional, Set, Tuple
from collections import Counter
import json

class InterestMetricsCalculator:
    """
    Calculate interest metrics based on developer content and activities across platforms.
    Measures both technical and non-technical interests, learning patterns, and domain expertise.
    """
    
    def __init__(self):
        # Define technology categories and keywords
        self.tech_categories = {
            'programming_languages': [
                'python', 'javascript', 'java', 'typescript', 'c++', 'c#', 'ruby', 'go', 'rust',
                'php', 'swift', 'kotlin', 'scala', 'haskell', 'clojure', 'perl', 'lua', 'r',
                'sql', 'bash', 'powershell', 'html', 'css', 'sass', 'less'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'spring', 'laravel', 'rails',
                'express', 'nextjs', 'nuxt', 'gatsby', 'svelte', 'fastapi', 'nodejs',
                'asp.net', 'blazor', 'flutter', 'xamarin', 'ionic'
            ],
            'databases': [
                'postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch', 'sqlite',
                'cassandra', 'dynamodb', 'firebase', 'supabase', 'prisma', 'typeorm'
            ],
            'cloud_platforms': [
                'aws', 'azure', 'gcp', 'heroku', 'digitalocean', 'vercel', 'netlify',
                'lambda', 'ec2', 's3', 'azure functions', 'google cloud functions'
            ],
            'devops_tools': [
                'docker', 'kubernetes', 'terraform', 'ansible', 'jenkins', 'gitlab',
                'github actions', 'circleci', 'travis ci', 'aws codepipeline', 'argocd'
            ],
            'testing': [
                'jest', 'cypress', 'pytest', 'unittest', 'mocha', 'jasmine', 'selenium',
                'cucumber', 'testing library', 'mockito', 'junit'
            ],
            'mobile': [
                'react native', 'flutter', 'ios', 'android', 'swift', 'kotlin',
                'xamarin', 'ionic', 'cordova', 'expo', 'capacitor'
            ],
            'data_science': [
                'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch', 'keras',
                'jupyter', 'matplotlib', 'seaborn', 'plotly', 'spacy', 'nltk'
            ],
            'web_development': [
                'html5', 'css3', 'sass', 'webpack', 'vite', 'parcel', 'babel',
                'typescript', 'graphql', 'rest api', 'soap', 'grpc'
            ],
            'machine_learning': [
                'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'xgboost',
                'lightgbm', 'catboost', 'huggingface', 'transformers', 'bert'
            ]
        }
        
        # Load non-technical interest categories from markdown file
        self.non_tech_categories = self._load_non_tech_categories()
    
    def _load_non_tech_categories(self) -> Dict[str, List[str]]:
        """Load non-technical interest categories from markdown file"""
        categories = {}
        try:
            # Path to the non-technical categories markdown file
            file_path = os.path.join(os.path.dirname(__file__), '..', '..', 'docs', 'NON_TECHNICAL_INTEREST_CATEGORIES.md')
            with open(file_path, 'r') as f:
                lines = f.readlines()
            
            current_category = None
            for line in lines:
                # Skip empty lines and comments
                if not line.strip() or line.startswith('#'):
                    continue
                
                # Category headers
                if line.startswith('## '):
                    current_category = line[3:].strip().lower().replace(' ', '_').replace('&', 'and')
                    categories[current_category] = []
                # List items
                elif line.startswith('- ') and current_category:
                    items = line[2:].strip().split(',')
                    for item in items:
                        categories[current_category].append(item.strip().lower())
        except Exception as e:
            print(f"Error loading non-technical categories: {e}")
            # Fallback to default categories
            categories = {
                'content_creation': [
                    'video editing', 'blogging', 'podcasting', 'technical writing',
                    'social media content', 'photography', 'graphic design'
                ],
                'community_leadership': [
                    'open source advocacy', 'mentoring', 'public speaking',
                    'community building', 'event organization', 'teaching'
                ],
                'business_entrepreneurship': [
                    'startup founding', 'product management', 'marketing',
                    'sales', 'business strategy', 'finance'
                ],
                'creative_arts': [
                    'music production', 'digital art', 'game development',
                    'creative writing', '3d modeling', 'animation'
                ],
                'other_interests': [
                    'politics', 'sports', 'gaming', 'travel',
                    'cooking', 'language learning', 'environmental activism'
                ]
            }
        return categories
        
        # Passion indicators in text
        self.passion_keywords = [
            'passionate', 'enthusiastic', 'excited', 'love', 'enjoy', 'fascinated',
            'obsessed', 'dedicated', 'committed', 'driven', 'motivated', 'inspired',
            'thrilled', 'eager', 'keen', 'avid', 'enthusiast', 'advocate', 'evangelist'
        ]
        
        # Learning indicators
        self.learning_keywords = [
            'learning', 'studying', 'exploring', 'experimenting', 'practicing',
            'building', 'creating', 'developing', 'hacking', 'mastering',
            'tutorial', 'course', 'certification', 'workshop', 'bootcamp'
        ]
    
    def calculate_interest_scores(self, developer: Dict) -> Dict:
        """
        Calculate comprehensive interest scores for a developer
        
        Args:
            developer: Developer data with GitHub, Twitter, and LinkedIn information
            
        Returns:
            Dictionary with interest scores and analysis
        """
        try:
            # Extract data from different platforms
            github_data = developer.get('github_data', {})
            twitter_data = developer.get('twitter_data', {})
            linkedin_data = developer.get('linkedin_data', {})
            
            # Analyze interests from each platform
            github_interests = self._extract_github_interests(github_data)
            twitter_interests = self._extract_twitter_interests(twitter_data)
            linkedin_interests = self._extract_linkedin_interests(linkedin_data)
            
            # Combine and normalize interests
            combined_interests = self._combine_interests(github_interests, twitter_interests, linkedin_interests)
            
            # Calculate domain scores for both technical and non-technical
            tech_domains = self._calculate_domain_scores(combined_interests, self.tech_categories)
            non_tech_domains = self._calculate_domain_scores(combined_interests, self.non_tech_categories)
            
            # Identify primary interests
            primary_interests = self._identify_primary_interests(combined_interests)
            
            # Calculate interest diversity
            diversity_score, non_tech_diversity = self._calculate_interest_diversity(combined_interests)
            
            # Analyze learning patterns
            learning_patterns = self._analyze_learning_patterns(github_data, twitter_data, linkedin_data)
            
            # Extract passion indicators
            passion_indicators = self._extract_passion_indicators(developer)
            
            return {
                'interests': combined_interests,
                'tech_domains': tech_domains,
                'non_tech_domains': non_tech_domains,
                'learning_patterns': learning_patterns,
                'passion_indicators': passion_indicators,
                'primary_interests': primary_interests,
                'interest_diversity': diversity_score,
                'non_tech_diversity': non_tech_diversity
            }
            
        except Exception as e:
            print(f"Error calculating interest scores: {e}")
            return {
                'interests': {},
                'tech_domains': {},
                'non_tech_domains': {},
                'learning_patterns': {},
                'passion_indicators': {},
                'primary_interests': [],
                'interest_diversity': 0.0,
                'non_tech_diversity': 0.0
            }
    
    def _extract_github_interests(self, github_data: Dict) -> Dict:
        """Extract interests from GitHub data including non-technical"""
        interests = {}
        
        try:
            # Analyze repository languages
            languages = github_data.get('language_distribution', {})
            for lang, percentage in languages.items():
                interests[lang.lower()] = {
                    'score': percentage,
                    'sources': ['github'],
                    'type': 'language',
                    'references': [f"Language distribution: {percentage}%"]
                }
            
            # Analyze bio and profile
            bio = github_data.get('bio', '')
            if bio:
                # Check for non-technical interests in bio
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in bio.lower():
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 15
                            interests[keyword]['sources'].append('github_bio')
                            interests[keyword]['references'].append(f"Bio: {bio}")
            
            # Analyze starred repositories
            starred_repos = github_data.get('starred_repos', [])
            for repo in starred_repos:
                repo_name = repo.get('name', '').lower()
                description = repo.get('description', '').lower()
                context = f"Starred repo: {repo_name} - {description}"
                
                # Extract technical interests
                for category, keywords in self.tech_categories.items():
                    for keyword in keywords:
                        if keyword in repo_name or keyword in description:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': 'technology',
                                'references': []
                            })
                            interests[keyword]['score'] += 10
                            interests[keyword]['sources'].append('github_stars')
                            interests[keyword]['references'].append(context)
                
                # Extract non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in repo_name or keyword in description:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 8
                            interests[keyword]['sources'].append('github_stars')
                            interests[keyword]['references'].append(context)
            
            # Analyze forked repositories (learning indicators)
            forked_repos = github_data.get('forked_repos', [])
            for repo in forked_repos:
                repo_name = repo.get('name', '').lower()
                description = repo.get('description', '').lower()
                context = f"Forked repo: {repo_name} - {description}"
                
                for category, keywords in self.tech_categories.items():
                    for keyword in keywords:
                        if keyword in repo_name or keyword in description:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': 'technology',
                                'references': []
                            })
                            interests[keyword]['score'] += 15
                            interests[keyword]['sources'].append('github_forks')
                            interests[keyword]['references'].append(context)
                
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in repo_name or keyword in description:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 12
                            interests[keyword]['sources'].append('github_forks')
                            interests[keyword]['references'].append(context)
            
        except Exception as e:
            print(f"Error extracting GitHub interests: {e}")
        
        return interests
    
    def _extract_twitter_interests(self, twitter_data: Dict) -> Dict:
        """Extract interests from Twitter data including non-technical"""
        interests = {}
        
        try:
            # Analyze tweets and hashtags
            tweets = twitter_data.get('tweets', [])
            hashtags = twitter_data.get('hashtags', [])
            
            # Extract interests from tweets
            for tweet in tweets:
                text = tweet.get('text', '').lower()
                context = f"Tweet: {text}"
                
                # Technical interests
                for category, keywords in self.tech_categories.items():
                    for keyword in keywords:
                        if keyword in text:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': 'technology',
                                'references': []
                            })
                            interests[keyword]['score'] += 5
                            interests[keyword]['sources'].append('twitter_tweets')
                            interests[keyword]['references'].append(context)
                
                # Non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in text:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 5
                            interests[keyword]['sources'].append('twitter_tweets')
                            interests[keyword]['references'].append(context)
            
            # Analyze hashtags
            for hashtag in hashtags:
                tag = hashtag.lower().replace('#', '')
                context = f"Hashtag: #{tag}"
                
                # Technical interests
                for category, keywords in self.tech_categories.items():
                    if tag in keywords:
                        interests[tag] = interests.get(tag, {
                            'score': 0,
                            'sources': [],
                            'type': 'technology',
                            'references': []
                        })
                        interests[tag]['score'] += 8
                        interests[tag]['sources'].append('twitter_hashtags')
                        interests[tag]['references'].append(context)
                
                # Non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    if tag in keywords:
                        interests[tag] = interests.get(tag, {
                            'score': 0,
                            'sources': [],
                            'type': category,
                            'references': []
                        })
                        interests[tag]['score'] += 8
                        interests[tag]['sources'].append('twitter_hashtags')
                        interests[tag]['references'].append(context)
            
        except Exception as e:
            print(f"Error extracting Twitter interests: {e}")
        
        return interests
    
    def _extract_linkedin_interests(self, linkedin_data: Dict) -> Dict:
        """Extract interests from LinkedIn data including non-technical"""
        interests = {}
        
        try:
            # Analyze skills
            skills = linkedin_data.get('skills', [])
            endorsements = linkedin_data.get('endorsements', {})
            
            for skill in skills:
                skill_lower = skill.lower()
                endorsements_count = endorsements.get(skill, 0)
                
                # Check if skill is technical or non-technical
                interest_type = 'skill'
                for category, keywords in self.non_tech_categories.items():
                    if skill_lower in keywords:
                        interest_type = category
                        break
                
                interests[skill_lower] = {
                    'score': min(endorsements_count * 2, 100),  # Cap at 100
                    'sources': ['linkedin_skills'],
                    'type': interest_type,
                    'endorsements': endorsements_count,
                    'references': [f"Skill: {skill} with {endorsements_count} endorsements"]
                }
            
            # Analyze experience descriptions
            experience = linkedin_data.get('experience', [])
            for job in experience:
                description = job.get('description', '').lower()
                title = job.get('title', '').lower()
                context = f"Experience: {title} - {description}"
                
                # Technical interests
                for category, keywords in self.tech_categories.items():
                    for keyword in keywords:
                        if keyword in description or keyword in title:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': 'technology',
                                'references': []
                            })
                            interests[keyword]['score'] += 12
                            interests[keyword]['sources'].append('linkedin_experience')
                            interests[keyword]['references'].append(context)
                
                # Non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in description or keyword in title:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 12
                            interests[keyword]['sources'].append('linkedin_experience')
                            interests[keyword]['references'].append(context)
            
            # Analyze education
            education = linkedin_data.get('education', [])
            for edu in education:
                field = edu.get('field_of_study', '').lower()
                degree = edu.get('degree', '').lower()
                context = f"Education: {degree} in {field}"
                
                # Technical interests
                for category, keywords in self.tech_categories.items():
                    for keyword in keywords:
                        if keyword in field or keyword in degree:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': 'technology',
                                'references': []
                            })
                            interests[keyword]['score'] += 8
                            interests[keyword]['sources'].append('linkedin_education')
                            interests[keyword]['references'].append(context)
                
                # Non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in field or keyword in degree:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 8
                            interests[keyword]['sources'].append('linkedin_education')
                            interests[keyword]['references'].append(context)
            
            # Analyze summary and about sections
            summary = linkedin_data.get('summary', '').lower()
            if summary:
                # Non-technical interests
                for category, keywords in self.non_tech_categories.items():
                    for keyword in keywords:
                        if keyword in summary:
                            interests[keyword] = interests.get(keyword, {
                                'score': 0,
                                'sources': [],
                                'type': category,
                                'references': []
                            })
                            interests[keyword]['score'] += 15
                            interests[keyword]['sources'].append('linkedin_summary')
                            interests[keyword]['references'].append(f"Summary: {summary}")
            
        except Exception as e:
            print(f"Error extracting LinkedIn interests: {e}")
        
        return interests
    
    def _combine_interests(self, github_interests: Dict, twitter_interests: Dict, linkedin_interests: Dict) -> Dict:
        """Combine interests from all platforms and normalize scores"""
        combined = {}
        
        # Start with GitHub interests (highest weight)
        for interest, data in github_interests.items():
            combined[interest] = data.copy()
        
        # Add Twitter interests
        for interest, data in twitter_interests.items():
            if interest in combined:
                # Combine scores, Twitter gets 30% weight
                combined[interest]['score'] = combined[interest]['score'] * 0.7 + data['score'] * 0.3
                # Merge sources
                combined[interest]['sources'].extend(data['sources'])
                combined[interest]['sources'] = list(set(combined[interest]['sources']))
                # Merge references
                combined[interest]['references'].extend(data.get('references', []))
            else:
                combined[interest] = data.copy()
        
        # Add LinkedIn interests
        for interest, data in linkedin_interests.items():
            if interest in combined:
                # Combine scores, LinkedIn gets 30% weight
                combined[interest]['score'] = combined[interest]['score'] * 0.7 + data['score'] * 0.3
                # Merge sources
                combined[interest]['sources'].extend(data['sources'])
                combined[interest]['sources'] = list(set(combined[interest]['sources']))
                # Merge references
                combined[interest]['references'].extend(data.get('references', []))
            else:
                combined[interest] = data.copy()
        
        # Normalize scores to 0-100 range
        max_score = max([data['score'] for data in combined.values()], default=1)
        if max_score > 0:
            for interest in combined:
                combined[interest]['score'] = (combined[interest]['score'] / max_score) * 100
        
        return combined
    
    def _calculate_domain_scores(self, interests: Dict, categories: Dict) -> Dict:
        """Calculate scores for domains (technical or non-technical)"""
        domain_scores = {}
        
        for domain, keywords in categories.items():
            domain_score = 0
            domain_sources = []
            domain_references = []
            
            for keyword in keywords:
                if keyword in interests:
                    domain_score += interests[keyword]['score']
                    domain_sources.extend(interests[keyword]['sources'])
                    domain_references.extend(interests[keyword].get('references', []))
            
            if domain_score > 0:
                domain_scores[domain] = {
                    'score': min(domain_score, 100),
                    'sources': list(set(domain_sources)),
                    'references': domain_references[:5]  # Keep top 5 references
                }
        
        return domain_scores
    
    def _identify_primary_interests(self, interests: Dict, top_n: int = 5) -> List[Dict]:
        """Identify top primary interests with references"""
        sorted_interests = sorted(interests.items(), key=lambda x: x[1]['score'], reverse=True)
        primary = []
        for interest, data in sorted_interests[:top_n]:
            primary.append({
                'interest': interest,
                'score': data['score'],
                'type': data['type'],
                'references': data.get('references', [])[:3]  # Top 3 references
            })
        return primary
    
    def _calculate_interest_diversity(self, interests: Dict) -> Tuple[float, float]:
        """
        Calculate diversity of interests (0-100) and non-technical diversity
        Returns: (overall_diversity, non_tech_diversity)
        """
        if not interests:
            return 0.0, 0.0
        
        # Calculate entropy-based diversity for all interests
        scores = [data['score'] for data in interests.values()]
        total_score = sum(scores)
        
        if total_score == 0:
            overall_diversity = 0.0
        else:
            entropy = 0
            for score in scores:
                if score > 0:
                    probability = score / total_score
                    entropy -= probability * (probability ** 0.5)  # Modified for better scaling
            overall_diversity = min(entropy * 100, 100)
        
        # Calculate non-technical diversity
        non_tech_scores = [data['score'] for data in interests.values()
                          if data['type'] in self.non_tech_categories]
        non_tech_total = sum(non_tech_scores)
        
        if non_tech_total == 0:
            non_tech_diversity = 0.0
        else:
            entropy = 0
            for score in non_tech_scores:
                if score > 0:
                    probability = score / non_tech_total
                    entropy -= probability * (probability ** 0.5)
            non_tech_diversity = min(entropy * 100, 100)
        
        return round(overall_diversity, 2), round(non_tech_diversity, 2)
    
    def _analyze_learning_patterns(self, github_data: Dict, twitter_data: Dict, linkedin_data: Dict) -> Dict:
        """Analyze learning patterns and growth indicators"""
        patterns = {
            'recent_learning': [],
            'learning_frequency': 0,
            'skill_growth_trend': 'stable',
            'learning_sources': []
        }
        
        try:
            # GitHub learning indicators
            forked_repos = github_data.get('forked_repos', [])
            recent_forks = [repo for repo in forked_repos if repo.get('recent', False)]
            patterns['recent_learning'].extend([repo.get('name', '') for repo in recent_forks])
            patterns['learning_sources'].append('github_forks')
            
            # Twitter learning indicators
            learning_tweets = [tweet for tweet in twitter_data.get('tweets', []) 
                             if any(keyword in tweet.get('text', '').lower() 
                                   for keyword in self.learning_keywords)]
            patterns['recent_learning'].extend([tweet.get('text', '')[:50] for tweet in learning_tweets])
            patterns['learning_sources'].append('twitter_learning')
            
            # LinkedIn learning indicators
            certifications = linkedin_data.get('certifications', [])
            courses = linkedin_data.get('courses', [])
            patterns['recent_learning'].extend([cert.get('name', '') for cert in certifications])
            patterns['recent_learning'].extend([course.get('name', '') for course in courses])
            patterns['learning_sources'].extend(['linkedin_certifications', 'linkedin_courses'])
            
            # Calculate learning frequency
            total_learning_events = len(forked_repos) + len(learning_tweets) + len(certifications) + len(courses)
            patterns['learning_frequency'] = min(total_learning_events / 10 * 100, 100)  # Normalize
            
        except Exception as e:
            print(f"Error analyzing learning patterns: {e}")
        
        return patterns
    
    def _extract_passion_indicators(self, developer: Dict) -> Dict:
        """Extract specific indicators of passion"""
        indicators = {
            'passionate_language': False,
            'weekend_activity': False,
            'open_source_contributions': 0,
            'tech_blogging': False,
            'meetups_attended': 0,
            'passion_keywords_found': []
        }
        
        try:
            # Check for passionate language in profiles
            github_bio = developer.get('github_data', {}).get('bio', '')
            linkedin_summary = developer.get('linkedin_data', {}).get('summary', '')
            twitter_bio = developer.get('twitter_data', {}).get('bio', '')
            
            # Combine all text, ensuring we don't have None values
            all_text = f"{github_bio} {linkedin_summary} {twitter_bio}".strip()
            
            # Convert to lowercase only if we have text
            text_lower = all_text.lower() if all_text else ""
            for keyword in self.passion_keywords:
                if keyword in text_lower:
                    indicators['passion_keywords_found'].append(keyword)
            
            indicators['passionate_language'] = len(indicators['passion_keywords_found']) > 0
            
            # GitHub activity indicators
            github_activity = developer.get('github_data', {}).get('activity_metrics', {})
            indicators['weekend_activity'] = github_activity.get('weekend_commit_ratio', 0) > 0.2
            indicators['open_source_contributions'] = github_activity.get('prs_merged', 0)
            
            # Twitter activity indicators
            twitter_data = developer.get('twitter_data', {})
            indicators['tech_blogging'] = len(twitter_data.get('tweets', [])) > 50
            
            # LinkedIn activity indicators
            linkedin_data = developer.get('linkedin_data', {})
            indicators['meetups_attended'] = linkedin_data.get('meetups_attended', 0)
            
        except Exception as e:
            print(f"Error extracting passion indicators: {e}")
        
        return indicators
"""
LinkedIn Network Crawler using Playwright
Extracts connections, mutual connections, and network analysis data
"""

import asyncio
import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse, parse_qs, urlencode

from playwright.async_api import Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .linkedin_authenticator import LinkedInAuthenticator


class LinkedInNetworkCrawler:
    def __init__(self, authenticator: LinkedInAuthenticator):
        self.auth = authenticator
        self.logger = logging.getLogger(__name__)
        
    async def extract_connections(self, max_connections: int = 500) -> Dict[str, Any]:
        """Extract user's connections"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to connections page
            connections_url = "https://www.linkedin.com/mynetwork/invite-connect/connections/"
            if not await self.auth.navigate_to_url(connections_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            connections_data = {
                'total_connections': 0,
                'connections': [],
                'connection_analysis': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract connection count
            total_count = await self._extract_total_connection_count(page)
            connections_data['total_connections'] = total_count
            
            # Scroll and extract connections
            connections = await self._scroll_and_extract_connections(page, max_connections)
            connections_data['connections'] = connections
            
            # Analyze connections
            connections_data['connection_analysis'] = await self._analyze_connections(connections)
            
            return connections_data
            
        except Exception as e:
            self.logger.error(f"Error extracting connections: {e}")
            return {}
    
    async def extract_mutual_connections(self, profile_url: str) -> Dict[str, Any]:
        """Extract mutual connections with a specific profile"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to profile
            if not await self.auth.navigate_to_url(profile_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            # Look for mutual connections section
            mutual_data = {
                'profile_url': profile_url,
                'mutual_connections': [],
                'mutual_connection_count': 0,
                'scraped_at': datetime.now().isoformat()
            }
            
            # Try to find and click mutual connections link
            mutual_selectors = [
                'a:has-text("mutual connections")',
                'a[data-test-id="mutual-connections"]',
                '.pv-top-card-v2-ctas__mutual-connections a',
                'span:has-text("mutual connections")'
            ]
            
            mutual_link = None
            for selector in mutual_selectors:
                try:
                    element = page.locator(selector)
                    if await element.is_visible(timeout=3000):
                        # Extract count from text
                        text = await element.inner_text()
                        count = self._extract_number_from_text(text)
                        mutual_data['mutual_connection_count'] = count
                        
                        # Click if it's a link
                        if selector.startswith('a:'):
                            await element.click()
                            await self.auth.human_delay(2, 3)
                            mutual_link = element
                            break
                except:
                    continue
            
            if mutual_link:
                # Extract mutual connections from the opened view
                mutual_connections = await self._extract_mutual_connections_list(page)
                mutual_data['mutual_connections'] = mutual_connections
            
            return mutual_data
            
        except Exception as e:
            self.logger.error(f"Error extracting mutual connections for {profile_url}: {e}")
            return {}
    
    async def extract_network_insights(self) -> Dict[str, Any]:
        """Extract network insights and analytics"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to network page
            network_url = "https://www.linkedin.com/mynetwork/"
            if not await self.auth.navigate_to_url(network_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            network_insights = {
                'network_statistics': {},
                'people_you_may_know': [],
                'industry_connections': {},
                'location_connections': {},
                'company_connections': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract network statistics
            await self._extract_network_statistics(page, network_insights)
            
            # Extract "People you may know" suggestions
            await self._extract_people_you_may_know(page, network_insights)
            
            # Navigate to connections to analyze demographics
            connections_data = await self.extract_connections(max_connections=100)
            if connections_data.get('connections'):
                network_insights.update(
                    self._analyze_connection_demographics(connections_data['connections'])
                )
            
            return network_insights
            
        except Exception as e:
            self.logger.error(f"Error extracting network insights: {e}")
            return {}
    
    async def extract_following_list(self, max_following: int = 200) -> Dict[str, Any]:
        """Extract list of people/companies the user is following"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to following page
            following_url = "https://www.linkedin.com/mynetwork/network-manager/people-follow/"
            if not await self.auth.navigate_to_url(following_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            following_data = {
                'total_following': 0,
                'following_list': [],
                'following_analysis': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract following count
            count_selectors = [
                '.network-manager-header__title',
                'h2:has-text("Following")',
                '[data-test-id="following-count"]'
            ]
            
            count_text = await self._get_text_by_selectors(page, count_selectors)
            following_data['total_following'] = self._extract_number_from_text(count_text)
            
            # Extract following list
            following_list = await self._scroll_and_extract_following(page, max_following)
            following_data['following_list'] = following_list
            
            # Analyze following
            following_data['following_analysis'] = self._analyze_following_list(following_list)
            
            return following_data
            
        except Exception as e:
            self.logger.error(f"Error extracting following list: {e}")
            return {}
    
    async def _extract_total_connection_count(self, page: Page) -> int:
        """Extract total connection count"""
        try:
            count_selectors = [
                '.mn-connections__header',
                'h2:has-text("connections")',
                '[data-test-id="connections-count"]',
                '.artdeco-pagination__pages-count'
            ]
            
            count_text = await self._get_text_by_selectors(page, count_selectors)
            return self._extract_number_from_text(count_text)
            
        except Exception as e:
            self.logger.warning(f"Error extracting connection count: {e}")
            return 0
    
    async def _scroll_and_extract_connections(self, page: Page, max_connections: int) -> List[Dict]:
        """Scroll and extract connection profiles"""
        connections = []
        seen_profiles = set()
        
        try:
            # Initial wait for connections to load
            await page.wait_for_selector('[data-test-id="connection-card"], .mn-connection-card', timeout=10000)
            
            scroll_attempts = 0
            max_scroll_attempts = max_connections // 10  # Assuming ~10 connections per scroll
            
            while len(connections) < max_connections and scroll_attempts < max_scroll_attempts:
                # Extract currently visible connections
                connection_cards = page.locator('[data-test-id="connection-card"], .mn-connection-card, .search-result__wrapper')
                
                count = await connection_cards.count()
                for i in range(count):
                    try:
                        card = connection_cards.nth(i)
                        
                        # Extract profile URL to avoid duplicates
                        profile_link_selectors = [
                            'a[data-test-id="connection-name"]',
                            '.mn-connection-card__link',
                            '.actor-name-with-distance a',
                            'a[href*="/in/"]'
                        ]
                        
                        profile_url = await self._get_attribute_from_element(card, profile_link_selectors, 'href')
                        if not profile_url or profile_url in seen_profiles:
                            continue
                        
                        seen_profiles.add(profile_url)
                        
                        # Extract connection data
                        connection_data = await self._extract_connection_card_data(card)
                        if connection_data:
                            connection_data['profile_url'] = profile_url
                            connections.append(connection_data)
                            
                        if len(connections) >= max_connections:
                            break
                            
                    except Exception as e:
                        self.logger.warning(f"Error extracting connection card {i}: {e}")
                        continue
                
                # Scroll to load more connections
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await self.auth.human_delay(2, 4)
                
                scroll_attempts += 1
                
                # Check if new content loaded
                new_count = await connection_cards.count()
                if new_count == count:
                    # No new content, try a few more scrolls
                    if scroll_attempts > 3:
                        break
                
            return connections[:max_connections]
            
        except Exception as e:
            self.logger.error(f"Error scrolling and extracting connections: {e}")
            return connections
    
    async def _extract_connection_card_data(self, card) -> Optional[Dict]:
        """Extract data from a connection card"""
        try:
            # Name
            name_selectors = [
                '[data-test-id="connection-name"]',
                '.mn-connection-card__name',
                '.actor-name-with-distance a',
                '.member-name'
            ]
            name = await self._get_text_from_element(card, name_selectors)
            
            # Title/Headline
            title_selectors = [
                '[data-test-id="connection-occupation"]',
                '.mn-connection-card__occupation',
                '.subline-level-1',
                '.member-headline'
            ]
            title = await self._get_text_from_element(card, title_selectors)
            
            # Company
            company_selectors = [
                '.mn-connection-card__company',
                '.subline-level-2',
                '.member-company'
            ]
            company = await self._get_text_from_element(card, company_selectors)
            
            # Location
            location_selectors = [
                '.mn-connection-card__location',
                '.member-location',
                '.subline-level-3'
            ]
            location = await self._get_text_from_element(card, location_selectors)
            
            # Profile image
            image_selectors = [
                '.mn-connection-card__avatar img',
                '.presence-entity__image',
                '.member-avatar img'
            ]
            image_url = await self._get_attribute_from_element(card, image_selectors, 'src')
            
            # Connection degree
            degree_selectors = [
                '.member-distance-badge',
                '.distance-badge',
                '[data-test-id="connection-degree"]'
            ]
            degree = await self._get_text_from_element(card, degree_selectors)
            
            # Mutual connections count
            mutual_selectors = [
                '.mn-connection-card__mutual-connections',
                'span:has-text("mutual")',
                '[data-test-id="mutual-connections-count"]'
            ]
            mutual_text = await self._get_text_from_element(card, mutual_selectors)
            mutual_connections = self._extract_number_from_text(mutual_text)
            
            if name:
                return {
                    'name': name,
                    'title': title,
                    'company': company,
                    'location': location,
                    'image_url': image_url,
                    'connection_degree': degree,
                    'mutual_connections': mutual_connections,
                    'extracted_at': datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting connection card data: {e}")
            return None
    
    async def _extract_mutual_connections_list(self, page: Page) -> List[Dict]:
        """Extract list of mutual connections"""
        mutual_connections = []
        
        try:
            # Wait for mutual connections to load
            await page.wait_for_selector('[data-test-id="mutual-connection"], .mutual-connection-card', timeout=5000)
            
            mutual_cards = page.locator('[data-test-id="mutual-connection"], .mutual-connection-card, .search-result__wrapper')
            
            count = await mutual_cards.count()
            for i in range(min(count, 50)):  # Limit to 50 mutual connections
                try:
                    card = mutual_cards.nth(i)
                    
                    # Extract mutual connection data (similar to connection card)
                    mutual_data = await self._extract_connection_card_data(card)
                    if mutual_data:
                        mutual_connections.append(mutual_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting mutual connection {i}: {e}")
                    continue
            
            return mutual_connections
            
        except PlaywrightTimeoutError:
            self.logger.info("No mutual connections found or timeout")
            return []
        except Exception as e:
            self.logger.error(f"Error extracting mutual connections list: {e}")
            return []
    
    async def _extract_network_statistics(self, page: Page, network_insights: Dict):
        """Extract network statistics from the network page"""
        try:
            # Look for network statistics
            stats_selectors = [
                '.mn-cohort-insight',
                '.network-insights',
                '[data-test-id="network-stats"]'
            ]
            
            stats = {}
            
            # Profile views
            views_selectors = [
                'span:has-text("profile views")',
                '.mn-cohort-insight:has-text("views")',
                '[data-test-id="profile-views"]'
            ]
            views_text = await self._get_text_by_selectors(page, views_selectors)
            stats['profile_views'] = self._extract_number_from_text(views_text)
            
            # Search appearances
            search_selectors = [
                'span:has-text("search results")',
                '.mn-cohort-insight:has-text("search")',
                '[data-test-id="search-appearances"]'
            ]
            search_text = await self._get_text_by_selectors(page, search_selectors)
            stats['search_appearances'] = self._extract_number_from_text(search_text)
            
            # Network growth
            growth_selectors = [
                '.network-growth',
                'span:has-text("new connections")',
                '[data-test-id="network-growth"]'
            ]
            growth_text = await self._get_text_by_selectors(page, growth_selectors)
            stats['recent_connections'] = self._extract_number_from_text(growth_text)
            
            network_insights['network_statistics'] = stats
            
        except Exception as e:
            self.logger.error(f"Error extracting network statistics: {e}")
    
    async def _extract_people_you_may_know(self, page: Page, network_insights: Dict):
        """Extract people you may know suggestions"""
        try:
            suggestions = []
            
            # Look for suggestion cards
            suggestion_cards = page.locator('[data-test-id="pymk-card"], .pymk-recommendation-card, .discover-cohort-card')
            
            count = await suggestion_cards.count()
            for i in range(min(count, 20)):  # Limit to 20 suggestions
                try:
                    card = suggestion_cards.nth(i)
                    
                    # Extract suggestion data
                    suggestion_data = await self._extract_connection_card_data(card)
                    if suggestion_data:
                        # Add reason for suggestion
                        reason_selectors = [
                            '.pymk-reason',
                            '.recommendation-reason',
                            '[data-test-id="suggestion-reason"]'
                        ]
                        reason = await self._get_text_from_element(card, reason_selectors)
                        suggestion_data['suggestion_reason'] = reason
                        
                        suggestions.append(suggestion_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting suggestion {i}: {e}")
                    continue
            
            network_insights['people_you_may_know'] = suggestions
            
        except Exception as e:
            self.logger.error(f"Error extracting people you may know: {e}")
    
    async def _scroll_and_extract_following(self, page: Page, max_following: int) -> List[Dict]:
        """Scroll and extract following list"""
        following_list = []
        seen_profiles = set()
        
        try:
            # Wait for following cards to load
            await page.wait_for_selector('[data-test-id="following-card"], .following-card', timeout=10000)
            
            scroll_attempts = 0
            max_scroll_attempts = max_following // 10
            
            while len(following_list) < max_following and scroll_attempts < max_scroll_attempts:
                following_cards = page.locator('[data-test-id="following-card"], .following-card')
                
                count = await following_cards.count()
                for i in range(count):
                    try:
                        card = following_cards.nth(i)
                        
                        # Extract profile URL to avoid duplicates
                        profile_url = await self._get_attribute_from_element(
                            card, 
                            ['a[href*="/in/"], a[href*="/company/"]'], 
                            'href'
                        )
                        
                        if not profile_url or profile_url in seen_profiles:
                            continue
                        
                        seen_profiles.add(profile_url)
                        
                        # Extract following data
                        following_data = await self._extract_following_card_data(card)
                        if following_data:
                            following_data['profile_url'] = profile_url
                            following_list.append(following_data)
                            
                        if len(following_list) >= max_following:
                            break
                            
                    except Exception as e:
                        self.logger.warning(f"Error extracting following card {i}: {e}")
                        continue
                
                # Scroll to load more
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await self.auth.human_delay(2, 4)
                
                scroll_attempts += 1
                
                # Check if new content loaded
                new_count = await following_cards.count()
                if new_count == count and scroll_attempts > 3:
                    break
            
            return following_list[:max_following]
            
        except Exception as e:
            self.logger.error(f"Error scrolling and extracting following: {e}")
            return following_list
    
    async def _extract_following_card_data(self, card) -> Optional[Dict]:
        """Extract data from a following card"""
        try:
            # Name or company name
            name_selectors = [
                '[data-test-id="following-name"]',
                '.following-card__name',
                '.entity-name a'
            ]
            name = await self._get_text_from_element(card, name_selectors)
            
            # Type (person or company)
            type_selectors = [
                '[data-test-id="following-type"]',
                '.following-card__type',
                '.entity-type'
            ]
            entity_type = await self._get_text_from_element(card, type_selectors)
            
            # Description/headline
            desc_selectors = [
                '.following-card__description',
                '.entity-description',
                '.following-headline'
            ]
            description = await self._get_text_from_element(card, desc_selectors)
            
            # Follower count
            follower_selectors = [
                '.following-card__followers',
                'span:has-text("followers")',
                '[data-test-id="follower-count"]'
            ]
            follower_text = await self._get_text_from_element(card, follower_selectors)
            followers = self._extract_number_from_text(follower_text)
            
            # Image
            image_selectors = [
                '.following-card__avatar img',
                '.entity-image img'
            ]
            image_url = await self._get_attribute_from_element(card, image_selectors, 'src')
            
            if name:
                return {
                    'name': name,
                    'type': entity_type,
                    'description': description,
                    'followers': followers,
                    'image_url': image_url,
                    'followed_at': datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting following card data: {e}")
            return None
    
    async def _analyze_connections(self, connections: List[Dict]) -> Dict[str, Any]:
        """Analyze connections for insights"""
        try:
            analysis = {
                'total_analyzed': len(connections),
                'companies': {},
                'locations': {},
                'titles': {},
                'connection_strength': {},
                'industry_distribution': {},
                'seniority_levels': {}
            }
            
            # Analyze companies
            for conn in connections:
                company = conn.get('company', '').strip()
                if company:
                    analysis['companies'][company] = analysis['companies'].get(company, 0) + 1
            
            # Analyze locations
            for conn in connections:
                location = conn.get('location', '').strip()
                if location:
                    analysis['locations'][location] = analysis['locations'].get(location, 0) + 1
            
            # Analyze titles/roles
            for conn in connections:
                title = conn.get('title', '').strip().lower()
                if title:
                    # Categorize by seniority
                    if any(word in title for word in ['ceo', 'cto', 'cfo', 'founder', 'president']):
                        level = 'C-Level/Founder'
                    elif any(word in title for word in ['director', 'vp', 'vice president']):
                        level = 'Director/VP'
                    elif any(word in title for word in ['manager', 'lead', 'head']):
                        level = 'Manager/Lead'
                    elif any(word in title for word in ['senior', 'sr', 'principal']):
                        level = 'Senior'
                    else:
                        level = 'Individual Contributor'
                    
                    analysis['seniority_levels'][level] = analysis['seniority_levels'].get(level, 0) + 1
                    analysis['titles'][title] = analysis['titles'].get(title, 0) + 1
            
            # Connection strength analysis
            for conn in connections:
                mutual = conn.get('mutual_connections', 0)
                if mutual >= 10:
                    strength = 'Strong'
                elif mutual >= 3:
                    strength = 'Medium'
                else:
                    strength = 'Weak'
                
                analysis['connection_strength'][strength] = analysis['connection_strength'].get(strength, 0) + 1
            
            # Get top categories
            analysis['top_companies'] = sorted(analysis['companies'].items(), key=lambda x: x[1], reverse=True)[:10]
            analysis['top_locations'] = sorted(analysis['locations'].items(), key=lambda x: x[1], reverse=True)[:10]
            analysis['top_titles'] = sorted(analysis['titles'].items(), key=lambda x: x[1], reverse=True)[:10]
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing connections: {e}")
            return {}
    
    def _analyze_connection_demographics(self, connections: List[Dict]) -> Dict[str, Any]:
        """Analyze connection demographics"""
        try:
            demographics = {
                'geographic_distribution': {},
                'industry_clusters': {},
                'company_networks': {},
                'professional_levels': {}
            }
            
            # Geographic distribution
            locations = {}
            for conn in connections:
                location = conn.get('location', '').strip()
                if location:
                    # Extract city/country
                    parts = location.split(',')
                    if len(parts) >= 2:
                        country = parts[-1].strip()
                        city = parts[0].strip()
                        locations[country] = locations.get(country, 0) + 1
                        demographics['geographic_distribution'][f"{city}, {country}"] = \
                            demographics['geographic_distribution'].get(f"{city}, {country}", 0) + 1
            
            # Company network strength
            companies = {}
            for conn in connections:
                company = conn.get('company', '').strip()
                if company:
                    companies[company] = companies.get(company, 0) + 1
            
            # Identify company clusters (companies with multiple connections)
            for company, count in companies.items():
                if count >= 2:  # At least 2 connections from same company
                    demographics['company_networks'][company] = count
            
            return demographics
            
        except Exception as e:
            self.logger.error(f"Error analyzing connection demographics: {e}")
            return {}
    
    def _analyze_following_list(self, following_list: List[Dict]) -> Dict[str, Any]:
        """Analyze following list for insights"""
        try:
            analysis = {
                'total_following': len(following_list),
                'people_vs_companies': {'people': 0, 'companies': 0},
                'top_followed_types': {},
                'follower_ranges': {'small': 0, 'medium': 0, 'large': 0, 'mega': 0},
                'industries_followed': {}
            }
            
            for item in following_list:
                entity_type = item.get('type', '').lower()
                
                # Count people vs companies
                if 'company' in entity_type or 'organization' in entity_type:
                    analysis['people_vs_companies']['companies'] += 1
                else:
                    analysis['people_vs_companies']['people'] += 1
                
                # Analyze follower ranges
                followers = item.get('followers', 0)
                if followers < 1000:
                    analysis['follower_ranges']['small'] += 1
                elif followers < 10000:
                    analysis['follower_ranges']['medium'] += 1
                elif followers < 100000:
                    analysis['follower_ranges']['large'] += 1
                else:
                    analysis['follower_ranges']['mega'] += 1
                
                # Track types
                if entity_type:
                    analysis['top_followed_types'][entity_type] = \
                        analysis['top_followed_types'].get(entity_type, 0) + 1
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing following list: {e}")
            return {}
    
    # Helper methods
    async def _get_text_by_selectors(self, page: Page, selectors: List[str]) -> str:
        """Get text by trying multiple selectors"""
        for selector in selectors:
            try:
                element = page.locator(selector)
                if await element.is_visible(timeout=2000):
                    text = await element.inner_text()
                    if text and text.strip():
                        return text.strip()
            except:
                continue
        return ""
    
    async def _get_attribute_by_selectors(self, page: Page, selectors: List[str], attribute: str) -> str:
        """Get attribute by trying multiple selectors"""
        for selector in selectors:
            try:
                element = page.locator(selector)
                if await element.is_visible(timeout=2000):
                    attr = await element.get_attribute(attribute)
                    if attr:
                        return attr
            except:
                continue
        return ""
    
    async def _get_text_from_element(self, element, selectors: List[str]) -> str:
        """Get text from element using selectors"""
        for selector in selectors:
            try:
                child = element.locator(selector)
                if await child.is_visible(timeout=1000):
                    text = await child.inner_text()
                    if text and text.strip():
                        return text.strip()
            except:
                continue
        return ""
    
    async def _get_attribute_from_element(self, element, selectors: List[str], attribute: str) -> str:
        """Get attribute from element using selectors"""
        for selector in selectors:
            try:
                child = element.locator(selector)
                if await child.is_visible(timeout=1000):
                    attr = await child.get_attribute(attribute)
                    if attr:
                        return attr
            except:
                continue
        return ""
    
    def _extract_number_from_text(self, text: str) -> int:
        """Extract number from text"""
        if not text:
            return 0
        
        # Handle LinkedIn's number formatting (1.2K, 5M, etc.)
        text = text.lower().replace(',', '').strip()
        
        # Extract numeric part
        numbers = re.findall(r'[\d.]+', text)
        if not numbers:
            return 0
        
        num = float(numbers[0])
        
        # Handle multipliers
        if 'k' in text:
            num *= 1000
        elif 'm' in text:
            num *= 1000000
        
        return int(num)
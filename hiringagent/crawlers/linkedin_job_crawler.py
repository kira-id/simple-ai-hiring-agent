"""
LinkedIn Job and Company Crawler using Playwright
Extracts job postings, company data, and hiring insights
"""

import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse, parse_qs, urlencode

from playwright.async_api import Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .linkedin_authenticator import LinkedInAuthenticator


class LinkedInJobCrawler:
    def __init__(self, authenticator: LinkedInAuthenticator):
        self.auth = authenticator
        self.logger = logging.getLogger(__name__)
        
    async def search_jobs(self, keywords: str, location: str = "", 
                         job_type: str = "", experience_level: str = "",
                         max_jobs: int = 100) -> Dict[str, Any]:
        """Search for jobs with specified criteria"""
        try:
            page = await self.auth.get_page()
            
            # Build search URL
            base_url = "https://www.linkedin.com/jobs/search/"
            params = {
                'keywords': keywords,
                'location': location,
                'f_TP': self._map_job_type(job_type),
                'f_E': self._map_experience_level(experience_level),
                'sortBy': 'DD'  # Sort by date
            }
            
            # Remove empty params
            params = {k: v for k, v in params.items() if v}
            
            search_url = f"{base_url}?{urlencode(params)}"
            
            if not await self.auth.navigate_to_url(search_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            job_search_data = {
                'search_criteria': {
                    'keywords': keywords,
                    'location': location,
                    'job_type': job_type,
                    'experience_level': experience_level
                },
                'total_jobs': 0,
                'jobs': [],
                'companies_hiring': {},
                'location_distribution': {},
                'salary_insights': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract total job count
            total_count = await self._extract_total_job_count(page)
            job_search_data['total_jobs'] = total_count
            
            # Extract job listings
            jobs = await self._scroll_and_extract_jobs(page, max_jobs)
            job_search_data['jobs'] = jobs
            
            # Analyze job data
            job_search_data.update(self._analyze_job_search_results(jobs))
            
            return job_search_data
            
        except Exception as e:
            self.logger.error(f"Error searching jobs: {e}")
            return {}
    
    async def extract_job_details(self, job_url: str) -> Dict[str, Any]:
        """Extract detailed information from a job posting"""
        try:
            page = await self.auth.get_page()
            
            if not await self.auth.navigate_to_url(job_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            job_details = {
                'url': job_url,
                'job_info': {},
                'company_info': {},
                'requirements': {},
                'application_info': {},
                'similar_jobs': [],
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract job information
            await self._extract_job_header(page, job_details)
            await self._extract_job_description(page, job_details)
            await self._extract_job_requirements(page, job_details)
            await self._extract_company_details(page, job_details)
            await self._extract_application_info(page, job_details)
            await self._extract_similar_jobs(page, job_details)
            
            return job_details
            
        except Exception as e:
            self.logger.error(f"Error extracting job details from {job_url}: {e}")
            return {}
    
    async def extract_company_profile(self, company_url: str) -> Dict[str, Any]:
        """Extract comprehensive company profile data"""
        try:
            page = await self.auth.get_page()
            
            if not await self.auth.navigate_to_url(company_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            company_data = {
                'url': company_url,
                'basic_info': {},
                'employee_insights': {},
                'recent_updates': [],
                'open_positions': [],
                'company_metrics': {},
                'leadership_team': [],
                'company_culture': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract company information
            await self._extract_company_basic_info(page, company_data)
            await self._extract_employee_insights(page, company_data)
            await self._extract_company_updates(page, company_data)
            await self._extract_open_positions(page, company_data)
            await self._extract_company_metrics(page, company_data)
            
            return company_data
            
        except Exception as e:
            self.logger.error(f"Error extracting company profile from {company_url}: {e}")
            return {}
    
    async def extract_hiring_insights(self, company_name: str) -> Dict[str, Any]:
        """Extract hiring patterns and insights for a company"""
        try:
            insights_data = {
                'company_name': company_name,
                'hiring_trends': {},
                'job_categories': {},
                'hiring_velocity': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Search for recent job postings
            recent_jobs = await self.search_jobs(f'"{company_name}"', max_jobs=50)
            
            if recent_jobs.get('jobs'):
                insights_data['hiring_trends'] = self._analyze_hiring_trends(
                    recent_jobs['jobs'], company_name
                )
            
            return insights_data
            
        except Exception as e:
            self.logger.error(f"Error extracting hiring insights for {company_name}: {e}")
            return {}
    
    async def _extract_total_job_count(self, page: Page) -> int:
        """Extract total job count from search results"""
        try:
            count_selectors = [
                '.jobs-search-results-list__subtitle',
                'h1.jobs-search__results-list-header-subtitle',
                '[data-test-id="job-search-count"]',
                '.jobs-search__results-total'
            ]
            
            count_text = await self._get_text_by_selectors(page, count_selectors)
            return self._extract_number_from_text(count_text)
            
        except Exception as e:
            self.logger.warning(f"Error extracting job count: {e}")
            return 0
    
    async def _scroll_and_extract_jobs(self, page: Page, max_jobs: int) -> List[Dict]:
        """Scroll and extract job listings"""
        jobs = []
        seen_job_ids = set()
        
        try:
            # Wait for job cards to load
            await page.wait_for_selector('.jobs-search-results__list-item, .job-card-container', timeout=10000)
            
            scroll_attempts = 0
            max_scroll_attempts = max_jobs // 10
            
            while len(jobs) < max_jobs and scroll_attempts < max_scroll_attempts:
                job_cards = page.locator('.jobs-search-results__list-item, .job-card-container, .jobs-search-result')
                
                count = await job_cards.count()
                for i in range(count):
                    try:
                        card = job_cards.nth(i)
                        
                        # Extract job ID to avoid duplicates
                        job_link = await self._get_attribute_from_element(
                            card, 
                            ['a[data-test-id="job-card-link"], .job-card-container__link, a[href*="/jobs/view/"]'],
                            'href'
                        )
                        
                        if not job_link:
                            continue
                        
                        job_id = self._extract_job_id_from_url(job_link)
                        if not job_id or job_id in seen_job_ids:
                            continue
                        
                        seen_job_ids.add(job_id)
                        
                        # Extract job card data
                        job_data = await self._extract_job_card_data(card)
                        if job_data:
                            job_data['job_id'] = job_id
                            job_data['job_url'] = job_link
                            jobs.append(job_data)
                            
                        if len(jobs) >= max_jobs:
                            break
                            
                    except Exception as e:
                        self.logger.warning(f"Error extracting job card {i}: {e}")
                        continue
                
                # Scroll to load more jobs
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await self.auth.human_delay(2, 4)
                
                scroll_attempts += 1
                
                # Check if new content loaded
                new_count = await job_cards.count()
                if new_count == count and scroll_attempts > 3:
                    break
            
            return jobs[:max_jobs]
            
        except Exception as e:
            self.logger.error(f"Error scrolling and extracting jobs: {e}")
            return jobs
    
    async def _extract_job_card_data(self, card) -> Optional[Dict]:
        """Extract data from a job card"""
        try:
            # Job title
            title_selectors = [
                '[data-test-id="job-card-title"]',
                '.job-card-container__title',
                '.jobs-unified-top-card__job-title h1',
                'h3.job-card__title'
            ]
            title = await self._get_text_from_element(card, title_selectors)
            
            # Company name
            company_selectors = [
                '[data-test-id="job-card-company-name"]',
                '.job-card-container__company-name',
                '.jobs-unified-top-card__company-name a',
                '.job-card__company-name'
            ]
            company = await self._get_text_from_element(card, company_selectors)
            
            # Location
            location_selectors = [
                '[data-test-id="job-card-location"]',
                '.job-card-container__metadata-item',
                '.jobs-unified-top-card__bullet',
                '.job-card__location'
            ]
            location = await self._get_text_from_element(card, location_selectors)
            
            # Salary (if available)
            salary_selectors = [
                '.job-card__salary',
                '.jobs-unified-top-card__job-salary',
                '[data-test-id="job-card-salary"]'
            ]
            salary = await self._get_text_from_element(card, salary_selectors)
            
            # Post date
            date_selectors = [
                '.job-card__date',
                '.jobs-unified-top-card__posted-date',
                '[data-test-id="job-card-date"]'
            ]
            posted_date = await self._get_text_from_element(card, date_selectors)
            
            # Application count (if visible)
            applicants_selectors = [
                '.job-card__applicant-count',
                '.jobs-unified-top-card__applicant-count',
                'span:has-text("applicants")'
            ]
            applicants = await self._get_text_from_element(card, applicants_selectors)
            
            # Job type/level
            job_type_selectors = [
                '.job-card__job-type',
                '.jobs-unified-top-card__job-insight',
                '[data-test-id="job-card-type"]'
            ]
            job_type = await self._get_text_from_element(card, job_type_selectors)
            
            # Easy Apply indicator
            easy_apply_selectors = [
                '.jobs-apply-button--top-card',
                '.job-card__easy-apply-button',
                'button:has-text("Easy Apply")'
            ]
            has_easy_apply = await self._element_exists(card, easy_apply_selectors)
            
            # Promotion indicator
            promoted_selectors = [
                '.job-card__promoted',
                '.jobs-unified-top-card__promoted',
                'span:has-text("Promoted")'
            ]
            is_promoted = await self._element_exists(card, promoted_selectors)
            
            if title and company:
                return {
                    'title': title,
                    'company': company,
                    'location': location,
                    'salary': salary,
                    'posted_date': posted_date,
                    'applicant_count': self._extract_number_from_text(applicants),
                    'job_type': job_type,
                    'has_easy_apply': has_easy_apply,
                    'is_promoted': is_promoted,
                    'extracted_at': datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting job card data: {e}")
            return None
    
    async def _extract_job_header(self, page: Page, job_details: Dict):
        """Extract job header information"""
        try:
            job_info = {}
            
            # Job title
            title_selectors = [
                '.jobs-unified-top-card__job-title h1',
                '.job-details-jobs-unified-top-card__job-title h1',
                'h1[data-test-id="job-title"]'
            ]
            job_info['title'] = await self._get_text_by_selectors(page, title_selectors)
            
            # Company name
            company_selectors = [
                '.jobs-unified-top-card__company-name a',
                '.job-details-jobs-unified-top-card__company-name a',
                '[data-test-id="company-name"] a'
            ]
            job_info['company'] = await self._get_text_by_selectors(page, company_selectors)
            
            # Company URL
            company_url_selectors = [
                '.jobs-unified-top-card__company-name a',
                '[data-test-id="company-name"] a'
            ]
            job_info['company_url'] = await self._get_attribute_by_selectors(page, company_url_selectors, 'href')
            
            # Location
            location_selectors = [
                '.jobs-unified-top-card__bullet',
                '.job-details-jobs-unified-top-card__primary-description-container span',
                '[data-test-id="job-location"]'
            ]
            job_info['location'] = await self._get_text_by_selectors(page, location_selectors)
            
            # Salary
            salary_selectors = [
                '.jobs-unified-top-card__job-salary',
                '[data-test-id="job-salary"]'
            ]
            job_info['salary'] = await self._get_text_by_selectors(page, salary_selectors)
            
            # Posted date
            date_selectors = [
                '.jobs-unified-top-card__posted-date',
                '[data-test-id="job-posted-date"]'
            ]
            job_info['posted_date'] = await self._get_text_by_selectors(page, date_selectors)
            
            # Application deadline
            deadline_selectors = [
                '.jobs-unified-top-card__apply-deadline',
                '[data-test-id="application-deadline"]'
            ]
            job_info['application_deadline'] = await self._get_text_by_selectors(page, deadline_selectors)
            
            # Applicant count
            applicant_selectors = [
                '.jobs-unified-top-card__applicant-count',
                'span:has-text("applicants")'
            ]
            applicant_text = await self._get_text_by_selectors(page, applicant_selectors)
            job_info['applicant_count'] = self._extract_number_from_text(applicant_text)
            
            job_details['job_info'] = job_info
            
        except Exception as e:
            self.logger.error(f"Error extracting job header: {e}")
    
    async def _extract_job_description(self, page: Page, job_details: Dict):
        """Extract job description and details"""
        try:
            # Job description
            desc_selectors = [
                '.jobs-description-content__text',
                '[data-test-id="job-description"]',
                '.jobs-box__html-content'
            ]
            description = await self._get_text_by_selectors(page, desc_selectors)
            
            job_details['job_info']['description'] = description
            
            # Try to expand "Show more" if present
            try:
                show_more_button = page.locator('button:has-text("Show more"), button:has-text("See more")')
                if await show_more_button.is_visible(timeout=2000):
                    await show_more_button.click()
                    await self.auth.human_delay(1, 2)
                    # Re-extract full description
                    full_description = await self._get_text_by_selectors(page, desc_selectors)
                    if len(full_description) > len(description):
                        job_details['job_info']['description'] = full_description
            except:
                pass
            
        except Exception as e:
            self.logger.error(f"Error extracting job description: {e}")
    
    async def _extract_job_requirements(self, page: Page, job_details: Dict):
        """Extract job requirements and qualifications"""
        try:
            requirements = {}
            
            # Experience level
            exp_selectors = [
                '.jobs-unified-top-card__job-insight:has-text("level")',
                '[data-test-id="job-experience-level"]'
            ]
            requirements['experience_level'] = await self._get_text_by_selectors(page, exp_selectors)
            
            # Job type
            type_selectors = [
                '.jobs-unified-top-card__job-insight:has-text("time")',
                '[data-test-id="job-type"]'
            ]
            requirements['job_type'] = await self._get_text_by_selectors(page, type_selectors)
            
            # Job function
            function_selectors = [
                '.jobs-unified-top-card__job-insight:has-text("function")',
                '[data-test-id="job-function"]'
            ]
            requirements['job_function'] = await self._get_text_by_selectors(page, function_selectors)
            
            # Industries
            industry_selectors = [
                '.jobs-unified-top-card__job-insight:has-text("Industries")',
                '[data-test-id="job-industries"]'
            ]
            requirements['industries'] = await self._get_text_by_selectors(page, industry_selectors)
            
            # Skills (extracted from description)
            description = job_details.get('job_info', {}).get('description', '')
            requirements['extracted_skills'] = self._extract_skills_from_description(description)
            
            job_details['requirements'] = requirements
            
        except Exception as e:
            self.logger.error(f"Error extracting job requirements: {e}")
    
    async def _extract_company_details(self, page: Page, job_details: Dict):
        """Extract company details from job page"""
        try:
            company_info = {}
            
            # Company size
            size_selectors = [
                '.jobs-company-card__company-size',
                '[data-test-id="company-size"]'
            ]
            company_info['size'] = await self._get_text_by_selectors(page, size_selectors)
            
            # Company industry
            industry_selectors = [
                '.jobs-company-card__industry',
                '[data-test-id="company-industry"]'
            ]
            company_info['industry'] = await self._get_text_by_selectors(page, industry_selectors)
            
            # Company headquarters
            hq_selectors = [
                '.jobs-company-card__headquarters',
                '[data-test-id="company-headquarters"]'
            ]
            company_info['headquarters'] = await self._get_text_by_selectors(page, hq_selectors)
            
            # Company logo
            logo_selectors = [
                '.jobs-company-card__logo img',
                '.jobs-unified-top-card__company-logo img'
            ]
            company_info['logo_url'] = await self._get_attribute_by_selectors(page, logo_selectors, 'src')
            
            # Followers count
            followers_selectors = [
                '.jobs-company-card__followers-count',
                'span:has-text("followers")'
            ]
            followers_text = await self._get_text_by_selectors(page, followers_selectors)
            company_info['followers'] = self._extract_number_from_text(followers_text)
            
            job_details['company_info'] = company_info
            
        except Exception as e:
            self.logger.error(f"Error extracting company details: {e}")
    
    async def _extract_application_info(self, page: Page, job_details: Dict):
        """Extract application information"""
        try:
            app_info = {}
            
            # Easy Apply availability
            easy_apply_selectors = [
                '.jobs-apply-button--top-card',
                'button:has-text("Easy Apply")'
            ]
            app_info['has_easy_apply'] = await self._element_exists_by_selectors(page, easy_apply_selectors)
            
            # External application URL
            external_selectors = [
                '.jobs-apply-button:not(.jobs-apply-button--top-card)',
                'a[data-test-id="external-apply-link"]'
            ]
            app_info['external_apply_url'] = await self._get_attribute_by_selectors(page, external_selectors, 'href')
            
            # Application method
            if app_info['has_easy_apply']:
                app_info['application_method'] = 'LinkedIn Easy Apply'
            elif app_info['external_apply_url']:
                app_info['application_method'] = 'External Website'
            else:
                app_info['application_method'] = 'Unknown'
            
            job_details['application_info'] = app_info
            
        except Exception as e:
            self.logger.error(f"Error extracting application info: {e}")
    
    async def _extract_similar_jobs(self, page: Page, job_details: Dict):
        """Extract similar job suggestions"""
        try:
            similar_jobs = []
            
            # Look for similar jobs section
            similar_cards = page.locator('.jobs-similar-jobs__card, .job-card-container')
            
            count = await similar_cards.count()
            for i in range(min(count, 5)):  # Limit to 5 similar jobs
                try:
                    card = similar_cards.nth(i)
                    similar_job = await self._extract_job_card_data(card)
                    if similar_job:
                        similar_jobs.append(similar_job)
                except:
                    continue
            
            job_details['similar_jobs'] = similar_jobs
            
        except Exception as e:
            self.logger.error(f"Error extracting similar jobs: {e}")
    
    async def _extract_company_basic_info(self, page: Page, company_data: Dict):
        """Extract basic company information"""
        try:
            basic_info = {}
            
            # Company name
            name_selectors = [
                '.org-top-card-summary__title',
                'h1[data-test-id="company-name"]'
            ]
            basic_info['name'] = await self._get_text_by_selectors(page, name_selectors)
            
            # Tagline
            tagline_selectors = [
                '.org-top-card-summary__tagline',
                '[data-test-id="company-tagline"]'
            ]
            basic_info['tagline'] = await self._get_text_by_selectors(page, tagline_selectors)
            
            # Industry
            industry_selectors = [
                '.org-top-card-summary__industry',
                '[data-test-id="company-industry"]'
            ]
            basic_info['industry'] = await self._get_text_by_selectors(page, industry_selectors)
            
            # Company size
            size_selectors = [
                '.org-top-card-summary__info-item:has-text("employees")',
                '[data-test-id="company-size"]'
            ]
            basic_info['size'] = await self._get_text_by_selectors(page, size_selectors)
            
            # Headquarters
            hq_selectors = [
                '.org-top-card-summary__info-item:has-text("headquarters")',
                '[data-test-id="company-headquarters"]'
            ]
            basic_info['headquarters'] = await self._get_text_by_selectors(page, hq_selectors)
            
            # Founded year
            founded_selectors = [
                '.org-top-card-summary__info-item:has-text("Founded")',
                '[data-test-id="company-founded"]'
            ]
            basic_info['founded'] = await self._get_text_by_selectors(page, founded_selectors)
            
            # Followers
            followers_selectors = [
                '.org-top-card-summary__follower-count',
                'span:has-text("followers")'
            ]
            followers_text = await self._get_text_by_selectors(page, followers_selectors)
            basic_info['followers'] = self._extract_number_from_text(followers_text)
            
            # Website
            website_selectors = [
                '.org-top-card-summary__website a',
                '[data-test-id="company-website"] a'
            ]
            basic_info['website'] = await self._get_attribute_by_selectors(page, website_selectors, 'href')
            
            company_data['basic_info'] = basic_info
            
        except Exception as e:
            self.logger.error(f"Error extracting company basic info: {e}")
    
    async def _extract_employee_insights(self, page: Page, company_data: Dict):
        """Extract employee insights"""
        try:
            # Try to navigate to About tab
            try:
                about_tab = page.locator('a:has-text("About"), button:has-text("About")')
                if await about_tab.is_visible(timeout=3000):
                    await about_tab.click()
                    await self.auth.human_delay(2, 3)
            except:
                pass
            
            employee_insights = {}
            
            # Employee count by location
            location_insights = {}
            location_cards = page.locator('.org-locations-module__location-card')
            count = await location_cards.count()
            for i in range(min(count, 10)):
                try:
                    card = location_cards.nth(i)
                    location = await self._get_text_from_element(card, ['.org-locations-module__location-name'])
                    employee_count_text = await self._get_text_from_element(card, ['.org-locations-module__employee-count'])
                    employee_count = self._extract_number_from_text(employee_count_text)
                    if location:
                        location_insights[location] = employee_count
                except:
                    continue
            
            employee_insights['location_distribution'] = location_insights
            
            # Employee growth
            growth_selectors = [
                '.org-growth-module__growth-stat',
                '[data-test-id="employee-growth"]'
            ]
            employee_insights['growth_rate'] = await self._get_text_by_selectors(page, growth_selectors)
            
            company_data['employee_insights'] = employee_insights
            
        except Exception as e:
            self.logger.error(f"Error extracting employee insights: {e}")
    
    async def _extract_company_updates(self, page: Page, company_data: Dict):
        """Extract recent company updates"""
        try:
            updates = []
            
            # Try to navigate to Posts/Updates tab
            try:
                posts_tab = page.locator('a:has-text("Posts"), button:has-text("Posts")')
                if await posts_tab.is_visible(timeout=3000):
                    await posts_tab.click()
                    await self.auth.human_delay(2, 3)
            except:
                pass
            
            # Extract recent posts
            post_cards = page.locator('.org-page-navigation__item-card, .feed-shared-update-v2')
            count = await post_cards.count()
            for i in range(min(count, 5)):
                try:
                    card = post_cards.nth(i)
                    
                    # Post content
                    content_selectors = [
                        '.feed-shared-text__text-view',
                        '.org-page-navigation__item-content'
                    ]
                    content = await self._get_text_from_element(card, content_selectors)
                    
                    # Post date
                    date_selectors = [
                        '.feed-shared-actor__sub-description',
                        '.org-page-navigation__item-date'
                    ]
                    post_date = await self._get_text_from_element(card, date_selectors)
                    
                    # Engagement metrics
                    likes_selectors = [
                        '.social-counts-reactions__count',
                        'span:has-text("reactions")'
                    ]
                    likes_text = await self._get_text_from_element(card, likes_selectors)
                    likes = self._extract_number_from_text(likes_text)
                    
                    if content:
                        updates.append({
                            'content': content[:200] + '...' if len(content) > 200 else content,
                            'date': post_date,
                            'likes': likes,
                            'type': 'post'
                        })
                        
                except:
                    continue
            
            company_data['recent_updates'] = updates
            
        except Exception as e:
            self.logger.error(f"Error extracting company updates: {e}")
    
    async def _extract_open_positions(self, page: Page, company_data: Dict):
        """Extract open positions"""
        try:
            positions = []
            
            # Try to navigate to Jobs tab
            try:
                jobs_tab = page.locator('a:has-text("Jobs"), button:has-text("Jobs")')
                if await jobs_tab.is_visible(timeout=3000):
                    await jobs_tab.click()
                    await self.auth.human_delay(2, 3)
                    
                    # Extract job listings
                    job_cards = page.locator('.job-card-container, .jobs-search-result')
                    count = await job_cards.count()
                    for i in range(min(count, 10)):
                        try:
                            card = job_cards.nth(i)
                            job_data = await self._extract_job_card_data(card)
                            if job_data:
                                positions.append(job_data)
                        except:
                            continue
            except:
                pass
            
            company_data['open_positions'] = positions
            
        except Exception as e:
            self.logger.error(f"Error extracting open positions: {e}")
    
    async def _extract_company_metrics(self, page: Page, company_data: Dict):
        """Extract company metrics and performance indicators"""
        try:
            metrics = {}
            
            # Extract various metrics from the page
            # This would include things like:
            # - Employee satisfaction ratings
            # - Company growth metrics
            # - Awards and recognitions
            # - Financial performance indicators (if available)
            
            # For now, we'll extract basic metrics
            metrics['total_employees'] = self._extract_number_from_text(
                company_data.get('basic_info', {}).get('size', '0')
            )
            
            metrics['total_followers'] = company_data.get('basic_info', {}).get('followers', 0)
            
            # Calculate hiring activity
            open_positions = company_data.get('open_positions', [])
            metrics['active_job_postings'] = len(open_positions)
            
            # Recent update frequency
            recent_updates = company_data.get('recent_updates', [])
            metrics['recent_posts_count'] = len(recent_updates)
            
            company_data['company_metrics'] = metrics
            
        except Exception as e:
            self.logger.error(f"Error extracting company metrics: {e}")
    
    def _analyze_job_search_results(self, jobs: List[Dict]) -> Dict[str, Any]:
        """Analyze job search results for insights"""
        try:
            analysis = {
                'companies_hiring': {},
                'location_distribution': {},
                'salary_insights': {},
                'posting_trends': {},
                'application_methods': {}
            }
            
            # Company analysis
            for job in jobs:
                company = job.get('company', '').strip()
                if company:
                    analysis['companies_hiring'][company] = analysis['companies_hiring'].get(company, 0) + 1
            
            # Location analysis
            for job in jobs:
                location = job.get('location', '').strip()
                if location:
                    analysis['location_distribution'][location] = analysis['location_distribution'].get(location, 0) + 1
            
            # Salary analysis
            salary_data = []
            for job in jobs:
                salary = job.get('salary', '')
                if salary and any(char.isdigit() for char in salary):
                    salary_data.append(salary)
            
            analysis['salary_insights'] = {
                'jobs_with_salary': len(salary_data),
                'total_jobs_analyzed': len(jobs),
                'salary_transparency_rate': (len(salary_data) / len(jobs)) * 100 if jobs else 0
            }
            
            # Application method analysis
            easy_apply_count = sum(1 for job in jobs if job.get('has_easy_apply', False))
            analysis['application_methods'] = {
                'easy_apply_jobs': easy_apply_count,
                'external_apply_jobs': len(jobs) - easy_apply_count,
                'easy_apply_rate': (easy_apply_count / len(jobs)) * 100 if jobs else 0
            }
            
            # Top companies and locations
            analysis['top_companies'] = sorted(
                analysis['companies_hiring'].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            analysis['top_locations'] = sorted(
                analysis['location_distribution'].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing job search results: {e}")
            return {}
    
    def _analyze_hiring_trends(self, jobs: List[Dict], company_name: str) -> Dict[str, Any]:
        """Analyze hiring trends for a specific company"""
        try:
            company_jobs = [job for job in jobs if company_name.lower() in job.get('company', '').lower()]
            
            trends = {
                'total_openings': len(company_jobs),
                'job_categories': {},
                'locations': {},
                'posting_frequency': {},
                'hiring_urgency_indicators': []
            }
            
            # Categorize jobs
            for job in company_jobs:
                title = job.get('title', '').lower()
                
                # Simple job categorization
                if any(word in title for word in ['engineer', 'developer', 'technical', 'software']):
                    category = 'Engineering'
                elif any(word in title for word in ['sales', 'account', 'business development']):
                    category = 'Sales'
                elif any(word in title for word in ['marketing', 'brand', 'content', 'social']):
                    category = 'Marketing'
                elif any(word in title for word in ['manager', 'director', 'lead', 'head']):
                    category = 'Management'
                elif any(word in title for word in ['hr', 'people', 'talent', 'recruiter']):
                    category = 'Human Resources'
                else:
                    category = 'Other'
                
                trends['job_categories'][category] = trends['job_categories'].get(category, 0) + 1
                
                # Location distribution
                location = job.get('location', '')
                if location:
                    trends['locations'][location] = trends['locations'].get(location, 0) + 1
                
                # Urgency indicators
                posted_date = job.get('posted_date', '').lower()
                if 'hour' in posted_date or 'today' in posted_date:
                    trends['hiring_urgency_indicators'].append('Recent posting activity')
                
                applicant_count = job.get('applicant_count', 0)
                if applicant_count > 100:
                    trends['hiring_urgency_indicators'].append('High applicant interest')
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing hiring trends: {e}")
            return {}
    
    def _extract_skills_from_description(self, description: str) -> List[str]:
        """Extract skills from job description"""
        if not description:
            return []
        
        # Common technical skills to look for
        skills_keywords = [
            'python', 'java', 'javascript', 'react', 'angular', 'vue', 'node.js',
            'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
            'machine learning', 'ai', 'data science', 'analytics', 'tableau',
            'git', 'ci/cd', 'agile', 'scrum', 'devops', 'linux', 'unix'
        ]
        
        found_skills = []
        description_lower = description.lower()
        
        for skill in skills_keywords:
            if skill in description_lower:
                found_skills.append(skill)
        
        return found_skills
    
    def _map_job_type(self, job_type: str) -> str:
        """Map job type to LinkedIn filter value"""
        mapping = {
            'full-time': '1',
            'part-time': '2',
            'contract': '3',
            'temporary': '4',
            'volunteer': '5',
            'internship': '6'
        }
        return mapping.get(job_type.lower(), '')
    
    def _map_experience_level(self, level: str) -> str:
        """Map experience level to LinkedIn filter value"""
        mapping = {
            'internship': '1',
            'entry level': '2',
            'associate': '3',
            'mid-senior level': '4',
            'director': '5',
            'executive': '6'
        }
        return mapping.get(level.lower(), '')
    
    def _extract_job_id_from_url(self, url: str) -> Optional[str]:
        """Extract job ID from LinkedIn job URL"""
        try:
            # LinkedIn job URLs typically contain /jobs/view/{job_id}
            match = re.search(r'/jobs/view/(\d+)', url)
            return match.group(1) if match else None
        except:
            return None
    
    # Helper methods (similar to other crawlers)
    async def _get_text_by_selectors(self, page: Page, selectors: List[str]) -> str:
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
    
    async def _element_exists(self, element, selectors: List[str]) -> bool:
        for selector in selectors:
            try:
                child = element.locator(selector)
                if await child.is_visible(timeout=1000):
                    return True
            except:
                continue
        return False
    
    async def _element_exists_by_selectors(self, page: Page, selectors: List[str]) -> bool:
        for selector in selectors:
            try:
                element = page.locator(selector)
                if await element.is_visible(timeout=2000):
                    return True
            except:
                continue
        return False
    
    def _extract_number_from_text(self, text: str) -> int:
        if not text:
            return 0
        
        text = text.lower().replace(',', '').strip()
        numbers = re.findall(r'[\d.]+', text)
        if not numbers:
            return 0
        
        num = float(numbers[0])
        
        if 'k' in text:
            num *= 1000
        elif 'm' in text:
            num *= 1000000
        
        return int(num)
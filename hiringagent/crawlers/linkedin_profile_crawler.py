"""
LinkedIn Profile Crawler using Playwright
Extracts comprehensive profile data from authenticated LinkedIn sessions
"""

import asyncio
import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse, parse_qs

from playwright.async_api import Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .linkedin_authenticator import LinkedInAuthenticator


class LinkedInProfileCrawler:
    def __init__(self, authenticator: LinkedInAuthenticator):
        self.auth = authenticator
        self.logger = logging.getLogger(__name__)
        
    async def extract_profile(self, profile_url: str) -> Dict[str, Any]:
        """Extract comprehensive profile data from LinkedIn profile"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to profile
            if not await self.auth.navigate_to_url(profile_url):
                return {}
            
            # Wait for profile to load
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            profile_data = {
                'url': profile_url,
                'scraped_at': datetime.now().isoformat(),
                'basic_info': {},
                'experience': [],
                'education': [],
                'skills': [],
                'endorsements': {},
                'recommendations': [],
                'certifications': [],
                'licenses': [],
                'volunteer_experience': [],
                'projects': [],
                'publications': [],
                'patents': [],
                'courses': [],
                'test_scores': [],
                'languages': [],
                'honors_awards': [],
                'organizations': [],
                'interests': [],
                'contact_info': {},
                'activity_metrics': {},
                'profile_metrics': {},
                'passion_indicators': {},
                'network_info': {}
            }
            
            # Extract basic profile information
            await self._extract_basic_info(page, profile_data)
            
            # Extract professional sections
            await self._extract_experience(page, profile_data)
            await self._extract_education(page, profile_data)
            await self._extract_skills_endorsements(page, profile_data)
            
            # Extract additional sections
            await self._extract_recommendations(page, profile_data)
            await self._extract_certifications(page, profile_data)
            await self._extract_volunteer_experience(page, profile_data)
            await self._extract_projects(page, profile_data)
            await self._extract_publications(page, profile_data)
            await self._extract_courses(page, profile_data)
            await self._extract_languages(page, profile_data)
            await self._extract_honors_awards(page, profile_data)
            
            # Extract contact information
            await self._extract_contact_info(page, profile_data)
            
            # Calculate derived metrics
            await self._calculate_profile_metrics(page, profile_data)
            await self._analyze_passion_indicators(profile_data)
            
            return profile_data
            
        except Exception as e:
            self.logger.error(f"Error extracting profile {profile_url}: {e}")
            return {}
    
    async def _extract_basic_info(self, page: Page, profile_data: Dict):
        """Extract basic profile information"""
        try:
            # Profile name
            name_selectors = [
                'h1.text-heading-xlarge',
                '.pv-text-details__left-panel h1',
                '.top-card-layout__title',
                'h1[data-test-id="profile-title"]'
            ]
            name = await self._get_text_by_selectors(page, name_selectors)
            
            # Headline
            headline_selectors = [
                '.text-body-medium.break-words',
                '.pv-text-details__left-panel .text-body-medium',
                '.top-card-layout__headline',
                '[data-test-id="profile-headline"]'
            ]
            headline = await self._get_text_by_selectors(page, headline_selectors)
            
            # Location
            location_selectors = [
                '.text-body-small.inline.t-black--light.break-words',
                '.pv-text-details__left-panel .text-body-small',
                '.top-card__subline-item',
                '[data-test-id="profile-location"]'
            ]
            location = await self._get_text_by_selectors(page, location_selectors)
            
            # About section
            about_selectors = [
                '[data-test-id="about-section"] .inline-show-more-text span[aria-hidden="true"]',
                '.pv-about-section .inline-show-more-text__text',
                '.summary .pv-about__text',
                '[data-test-id="summary-text"]'
            ]
            about = await self._get_text_by_selectors(page, about_selectors)
            
            # Profile photo
            photo_selectors = [
                '.pv-top-card-profile-picture__image',
                'img.profile-photo-edit__preview',
                '.presence-entity__image'
            ]
            photo_url = await self._get_attribute_by_selectors(page, photo_selectors, 'src')
            
            # Follower count
            followers = await self._extract_follower_count(page)
            
            # Connection count  
            connections = await self._extract_connection_count(page)
            
            profile_data['basic_info'] = {
                'name': name,
                'headline': headline,
                'location': location,
                'about': about,
                'photo_url': photo_url,
                'followers': followers,
                'connections': connections,
                'profile_views': await self._extract_profile_views(page),
                'current_company': await self._extract_current_company(page),
                'industry': await self._extract_industry(page)
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting basic info: {e}")
    
    async def _extract_experience(self, page: Page, profile_data: Dict):
        """Extract work experience"""
        try:
            # Look for experience section
            experience_selectors = [
                '[data-test-id="experience-section"]',
                '#experience-section',
                '.pv-experience-section'
            ]
            
            experience_section = None
            for selector in experience_selectors:
                try:
                    experience_section = page.locator(selector)
                    if await experience_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not experience_section or not await experience_section.is_visible():
                return
            
            # Extract individual experience items
            experience_items = experience_section.locator('[data-test-id="experience-item"], .pv-entity__position-group, .experience-item')
            
            count = await experience_items.count()
            for i in range(count):
                try:
                    item = experience_items.nth(i)
                    
                    # Position title
                    title_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-entity__summary-info h3',
                        '.experience-item__title'
                    ]
                    title = await self._get_text_from_element(item, title_selectors)
                    
                    # Company name
                    company_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-entity__secondary-title',
                        '.experience-item__subtitle'
                    ]
                    company = await self._get_text_from_element(item, company_selectors)
                    
                    # Duration
                    duration_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-entity__bullet-item-v2',
                        '.experience-item__duration'
                    ]
                    duration = await self._get_text_from_element(item, duration_selectors)
                    
                    # Location
                    location_selectors = [
                        '.t-black--light.t-normal span[aria-hidden="true"]',
                        '.pv-entity__location span',
                        '.experience-item__location'
                    ]
                    location = await self._get_text_from_element(item, location_selectors)
                    
                    # Description
                    description_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-entity__description',
                        '.experience-item__description'
                    ]
                    description = await self._get_text_from_element(item, description_selectors)
                    
                    # Company logo
                    logo_selectors = [
                        'img.ivm-view-attr__img--centered',
                        '.company-logo img',
                        '.experience-logo img'
                    ]
                    logo_url = await self._get_attribute_from_element(item, logo_selectors, 'src')
                    
                    if title or company:
                        experience_item = {
                            'title': title,
                            'company': company,
                            'duration': duration,
                            'location': location,
                            'description': description,
                            'logo_url': logo_url,
                            'start_date': self._parse_start_date(duration),
                            'end_date': self._parse_end_date(duration),
                            'is_current': 'Present' in duration if duration else False
                        }
                        profile_data['experience'].append(experience_item)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting experience item {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting experience: {e}")
    
    async def _extract_education(self, page: Page, profile_data: Dict):
        """Extract education information"""
        try:
            education_selectors = [
                '[data-test-id="education-section"]',
                '#education-section',
                '.pv-education-section'
            ]
            
            education_section = None
            for selector in education_selectors:
                try:
                    education_section = page.locator(selector)
                    if await education_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not education_section or not await education_section.is_visible():
                return
            
            education_items = education_section.locator('[data-test-id="education-item"], .pv-education-entity, .education-item')
            
            count = await education_items.count()
            for i in range(count):
                try:
                    item = education_items.nth(i)
                    
                    # School name
                    school_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-entity__school-name',
                        '.education-item__school'
                    ]
                    school = await self._get_text_from_element(item, school_selectors)
                    
                    # Degree
                    degree_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-entity__degree-name',
                        '.education-item__degree'
                    ]
                    degree = await self._get_text_from_element(item, degree_selectors)
                    
                    # Field of study
                    field_selectors = [
                        '.t-normal.t-black--light span[aria-hidden="true"]',
                        '.pv-entity__fos',
                        '.education-item__field'
                    ]
                    field = await self._get_text_from_element(item, field_selectors)
                    
                    # Duration
                    duration_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-entity__dates',
                        '.education-item__dates'
                    ]
                    duration = await self._get_text_from_element(item, duration_selectors)
                    
                    # GPA or additional info
                    additional_selectors = [
                        '.pv-entity__extra-details',
                        '.education-item__details'
                    ]
                    additional_info = await self._get_text_from_element(item, additional_selectors)
                    
                    if school:
                        education_item = {
                            'school': school,
                            'degree': degree,
                            'field_of_study': field,
                            'duration': duration,
                            'additional_info': additional_info,
                            'start_year': self._parse_education_year(duration, 'start'),
                            'end_year': self._parse_education_year(duration, 'end')
                        }
                        profile_data['education'].append(education_item)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting education item {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting education: {e}")
    
    async def _extract_skills_endorsements(self, page: Page, profile_data: Dict):
        """Extract skills and endorsements"""
        try:
            # Click "Show all skills" if available
            try:
                show_all_button = page.locator('button[data-test-id="skills-show-more"]')
                if await show_all_button.is_visible(timeout=2000):
                    await show_all_button.click()
                    await self.auth.human_delay(1, 2)
            except:
                pass
            
            skills_selectors = [
                '[data-test-id="skills-section"]',
                '#skills-section',
                '.pv-skills-section'
            ]
            
            skills_section = None
            for selector in skills_selectors:
                try:
                    skills_section = page.locator(selector)
                    if await skills_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not skills_section or not await skills_section.is_visible():
                return
            
            skill_items = skills_section.locator('[data-test-id="skill-item"], .pv-skill-entity, .skill-item')
            
            count = await skill_items.count()
            for i in range(count):
                try:
                    item = skill_items.nth(i)
                    
                    # Skill name
                    skill_name_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-skill-entity__skill-name',
                        '.skill-item__name'
                    ]
                    skill_name = await self._get_text_from_element(item, skill_name_selectors)
                    
                    # Endorsement count
                    endorsement_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-skill-entity__endorsement-count',
                        '.skill-item__endorsements'
                    ]
                    endorsement_text = await self._get_text_from_element(item, endorsement_selectors)
                    endorsement_count = self._extract_number_from_text(endorsement_text)
                    
                    if skill_name:
                        profile_data['skills'].append(skill_name)
                        if endorsement_count > 0:
                            profile_data['endorsements'][skill_name] = endorsement_count
                            
                except Exception as e:
                    self.logger.warning(f"Error extracting skill item {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting skills: {e}")
    
    async def _extract_recommendations(self, page: Page, profile_data: Dict):
        """Extract recommendations"""
        try:
            recommendations_selectors = [
                '[data-test-id="recommendations-section"]',
                '#recommendations-section',
                '.pv-recommendations-section'
            ]
            
            recommendations_section = None
            for selector in recommendations_selectors:
                try:
                    recommendations_section = page.locator(selector)
                    if await recommendations_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not recommendations_section or not await recommendations_section.is_visible():
                return
            
            rec_items = recommendations_section.locator('.recommendation, .pv-recommendation-entity')
            
            count = await rec_items.count()
            for i in range(count):
                try:
                    item = rec_items.nth(i)
                    
                    # Recommender name
                    name_selectors = [
                        '.t-bold a span[aria-hidden="true"]',
                        '.pv-recommendation-entity__member',
                        '.recommendation__name'
                    ]
                    name = await self._get_text_from_element(item, name_selectors)
                    
                    # Recommendation text
                    text_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-recommendation-entity__text',
                        '.recommendation__text'
                    ]
                    text = await self._get_text_from_element(item, text_selectors)
                    
                    # Recommender title/position
                    title_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-recommendation-entity__detail',
                        '.recommendation__title'
                    ]
                    title = await self._get_text_from_element(item, title_selectors)
                    
                    if name and text:
                        recommendation = {
                            'recommender_name': name,
                            'recommender_title': title,
                            'text': text,
                            'type': 'received'  # Could be 'given' or 'received'
                        }
                        profile_data['recommendations'].append(recommendation)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting recommendation {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting recommendations: {e}")
    
    async def _extract_certifications(self, page: Page, profile_data: Dict):
        """Extract certifications and licenses"""
        try:
            cert_selectors = [
                '[data-test-id="certifications-section"]',
                '#certifications-section', 
                '.pv-certifications-section'
            ]
            
            cert_section = None
            for selector in cert_selectors:
                try:
                    cert_section = page.locator(selector)
                    if await cert_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not cert_section or not await cert_section.is_visible():
                return
            
            cert_items = cert_section.locator('.certification, .pv-certification-entity')
            
            count = await cert_items.count()
            for i in range(count):
                try:
                    item = cert_items.nth(i)
                    
                    # Certificate name
                    name_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-certification-entity__name',
                        '.certification__name'
                    ]
                    name = await self._get_text_from_element(item, name_selectors)
                    
                    # Issuing organization
                    org_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-certification-entity__company',
                        '.certification__company'
                    ]
                    organization = await self._get_text_from_element(item, org_selectors)
                    
                    # Issue date
                    date_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-certification-entity__date',
                        '.certification__date'
                    ]
                    issue_date = await self._get_text_from_element(item, date_selectors)
                    
                    # Credential ID
                    cred_selectors = [
                        '.credential-id',
                        '.pv-certification-entity__credential'
                    ]
                    credential_id = await self._get_text_from_element(item, cred_selectors)
                    
                    # Credential URL
                    url_selectors = [
                        'a[data-test-id="certification-url"]',
                        '.pv-certification-entity__url a'
                    ]
                    credential_url = await self._get_attribute_from_element(item, url_selectors, 'href')
                    
                    if name:
                        certification = {
                            'name': name,
                            'organization': organization,
                            'issue_date': issue_date,
                            'credential_id': credential_id,
                            'credential_url': credential_url
                        }
                        profile_data['certifications'].append(certification)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting certification {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting certifications: {e}")
    
    async def _extract_volunteer_experience(self, page: Page, profile_data: Dict):
        """Extract volunteer experience"""
        try:
            volunteer_selectors = [
                '[data-test-id="volunteer-section"]',
                '#volunteer-section',
                '.pv-volunteer-section'
            ]
            
            volunteer_section = None
            for selector in volunteer_selectors:
                try:
                    volunteer_section = page.locator(selector)
                    if await volunteer_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not volunteer_section or not await volunteer_section.is_visible():
                return
            
            volunteer_items = volunteer_section.locator('.volunteer-experience, .pv-volunteer-entity')
            
            count = await volunteer_items.count()
            for i in range(count):
                try:
                    item = volunteer_items.nth(i)
                    
                    # Role
                    role_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-volunteer-entity__role'
                    ]
                    role = await self._get_text_from_element(item, role_selectors)
                    
                    # Organization
                    org_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-volunteer-entity__company'
                    ]
                    organization = await self._get_text_from_element(item, org_selectors)
                    
                    # Duration
                    duration_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-volunteer-entity__date'
                    ]
                    duration = await self._get_text_from_element(item, duration_selectors)
                    
                    # Description
                    desc_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-volunteer-entity__description'
                    ]
                    description = await self._get_text_from_element(item, desc_selectors)
                    
                    if role or organization:
                        volunteer = {
                            'role': role,
                            'organization': organization,
                            'duration': duration,
                            'description': description
                        }
                        profile_data['volunteer_experience'].append(volunteer)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting volunteer experience {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting volunteer experience: {e}")
    
    async def _extract_projects(self, page: Page, profile_data: Dict):
        """Extract projects"""
        try:
            projects_selectors = [
                '[data-test-id="projects-section"]',
                '#projects-section',
                '.pv-projects-section'
            ]
            
            projects_section = None
            for selector in projects_selectors:
                try:
                    projects_section = page.locator(selector)
                    if await projects_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not projects_section or not await projects_section.is_visible():
                return
            
            project_items = projects_section.locator('.project, .pv-project-entity')
            
            count = await project_items.count()
            for i in range(count):
                try:
                    item = project_items.nth(i)
                    
                    # Project name
                    name_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-project-entity__name'
                    ]
                    name = await self._get_text_from_element(item, name_selectors)
                    
                    # Description
                    desc_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-project-entity__description'
                    ]
                    description = await self._get_text_from_element(item, desc_selectors)
                    
                    # Duration
                    duration_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-project-entity__date'
                    ]
                    duration = await self._get_text_from_element(item, duration_selectors)
                    
                    # URL
                    url_selectors = [
                        'a[data-test-id="project-url"]',
                        '.pv-project-entity__url a'
                    ]
                    project_url = await self._get_attribute_from_element(item, url_selectors, 'href')
                    
                    if name:
                        project = {
                            'name': name,
                            'description': description,
                            'duration': duration,
                            'url': project_url
                        }
                        profile_data['projects'].append(project)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting project {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting projects: {e}")
    
    async def _extract_publications(self, page: Page, profile_data: Dict):
        """Extract publications"""
        try:
            pub_selectors = [
                '[data-test-id="publications-section"]',
                '#publications-section',
                '.pv-publications-section'
            ]
            
            pub_section = None
            for selector in pub_selectors:
                try:
                    pub_section = page.locator(selector)
                    if await pub_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not pub_section or not await pub_section.is_visible():
                return
            
            pub_items = pub_section.locator('.publication, .pv-publication-entity')
            
            count = await pub_items.count()
            for i in range(count):
                try:
                    item = pub_items.nth(i)
                    
                    # Title
                    title_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-publication-entity__name'
                    ]
                    title = await self._get_text_from_element(item, title_selectors)
                    
                    # Publisher
                    publisher_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-publication-entity__publisher'
                    ]
                    publisher = await self._get_text_from_element(item, publisher_selectors)
                    
                    # Date
                    date_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-publication-entity__date'
                    ]
                    date = await self._get_text_from_element(item, date_selectors)
                    
                    # Description
                    desc_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-publication-entity__description'
                    ]
                    description = await self._get_text_from_element(item, desc_selectors)
                    
                    if title:
                        publication = {
                            'title': title,
                            'publisher': publisher,
                            'date': date,
                            'description': description
                        }
                        profile_data['publications'].append(publication)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting publication {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting publications: {e}")
    
    async def _extract_courses(self, page: Page, profile_data: Dict):
        """Extract courses"""
        try:
            courses_selectors = [
                '[data-test-id="courses-section"]',
                '#courses-section',
                '.pv-courses-section'
            ]
            
            courses_section = None
            for selector in courses_selectors:
                try:
                    courses_section = page.locator(selector)
                    if await courses_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not courses_section or not await courses_section.is_visible():
                return
            
            course_items = courses_section.locator('.course, .pv-course-entity')
            
            count = await course_items.count()
            for i in range(count):
                try:
                    item = course_items.nth(i)
                    
                    # Course name
                    name_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-course-entity__name'
                    ]
                    name = await self._get_text_from_element(item, name_selectors)
                    
                    # Associated education
                    edu_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-course-entity__school'
                    ]
                    associated_education = await self._get_text_from_element(item, edu_selectors)
                    
                    if name:
                        course = {
                            'name': name,
                            'associated_education': associated_education
                        }
                        profile_data['courses'].append(course)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting course {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting courses: {e}")
    
    async def _extract_languages(self, page: Page, profile_data: Dict):
        """Extract languages"""
        try:
            lang_selectors = [
                '[data-test-id="languages-section"]',
                '#languages-section',
                '.pv-languages-section'
            ]
            
            lang_section = None
            for selector in lang_selectors:
                try:
                    lang_section = page.locator(selector)
                    if await lang_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not lang_section or not await lang_section.is_visible():
                return
            
            lang_items = lang_section.locator('.language, .pv-language-entity')
            
            count = await lang_items.count()
            for i in range(count):
                try:
                    item = lang_items.nth(i)
                    
                    # Language name
                    name_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-language-entity__name'
                    ]
                    name = await self._get_text_from_element(item, name_selectors)
                    
                    # Proficiency
                    prof_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-language-entity__proficiency'
                    ]
                    proficiency = await self._get_text_from_element(item, prof_selectors)
                    
                    if name:
                        language = {
                            'language': name,
                            'proficiency': proficiency
                        }
                        profile_data['languages'].append(language)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting language {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting languages: {e}")
    
    async def _extract_honors_awards(self, page: Page, profile_data: Dict):
        """Extract honors and awards"""
        try:
            honors_selectors = [
                '[data-test-id="honors-section"]',
                '#honors-section',
                '.pv-honors-section'
            ]
            
            honors_section = None
            for selector in honors_selectors:
                try:
                    honors_section = page.locator(selector)
                    if await honors_section.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not honors_section or not await honors_section.is_visible():
                return
            
            honor_items = honors_section.locator('.honor, .pv-honor-entity')
            
            count = await honor_items.count()
            for i in range(count):
                try:
                    item = honor_items.nth(i)
                    
                    # Award title
                    title_selectors = [
                        '.t-bold span[aria-hidden="true"]',
                        '.pv-honor-entity__title'
                    ]
                    title = await self._get_text_from_element(item, title_selectors)
                    
                    # Issuer
                    issuer_selectors = [
                        '.t-normal span[aria-hidden="true"]',
                        '.pv-honor-entity__issuer'
                    ]
                    issuer = await self._get_text_from_element(item, issuer_selectors)
                    
                    # Date
                    date_selectors = [
                        '.t-black--light span[aria-hidden="true"]',
                        '.pv-honor-entity__date'
                    ]
                    date = await self._get_text_from_element(item, date_selectors)
                    
                    # Description
                    desc_selectors = [
                        '.inline-show-more-text span[aria-hidden="true"]',
                        '.pv-honor-entity__description'
                    ]
                    description = await self._get_text_from_element(item, desc_selectors)
                    
                    if title:
                        honor = {
                            'title': title,
                            'issuer': issuer,
                            'date': date,
                            'description': description
                        }
                        profile_data['honors_awards'].append(honor)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting honor/award {i}: {e}")
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error extracting honors/awards: {e}")
    
    async def _extract_contact_info(self, page: Page, profile_data: Dict):
        """Extract contact information"""
        try:
            # Try to open contact info modal
            contact_button_selectors = [
                'button[data-test-id="contact-info"]',
                '.pv-s-profile-actions__contact',
                'a[data-test-id="contact-info"]'
            ]
            
            for selector in contact_button_selectors:
                try:
                    button = page.locator(selector)
                    if await button.is_visible(timeout=2000):
                        await button.click()
                        await self.auth.human_delay(1, 2)
                        break
                except:
                    continue
            
            # Extract contact info from modal
            contact_info = {}
            
            # Email
            email_selectors = [
                '[data-test-id="email"] a',
                '.ci-email a',
                'a[href^="mailto:"]'
            ]
            email = await self._get_text_by_selectors(page, email_selectors)
            if email:
                contact_info['email'] = email
            
            # Phone
            phone_selectors = [
                '[data-test-id="phone"]',
                '.ci-phone',
                'span[data-test-id="phone-number"]'
            ]
            phone = await self._get_text_by_selectors(page, phone_selectors)
            if phone:
                contact_info['phone'] = phone
            
            # Website
            website_selectors = [
                '[data-test-id="website"] a',
                '.ci-websites a',
                'a[data-test-id="personal-website"]'
            ]
            website = await self._get_attribute_by_selectors(page, website_selectors, 'href')
            if website:
                contact_info['website'] = website
            
            # Social media profiles
            social_links = []
            social_selectors = [
                '.ci-connected-accounts a',
                '[data-test-id="social-links"] a'
            ]
            
            for selector in social_selectors:
                try:
                    links = page.locator(selector)
                    count = await links.count()
                    for i in range(count):
                        href = await links.nth(i).get_attribute('href')
                        text = await links.nth(i).inner_text()
                        if href:
                            social_links.append({
                                'platform': text.strip(),
                                'url': href
                            })
                except:
                    continue
            
            if social_links:
                contact_info['social_media'] = social_links
            
            profile_data['contact_info'] = contact_info
            
            # Close modal
            try:
                close_button = page.locator('button[data-test-id="modal-close"], .modal-close, .artdeco-modal__dismiss')
                if await close_button.is_visible(timeout=2000):
                    await close_button.click()
                    await self.auth.human_delay(0.5, 1)
            except:
                pass
                
        except Exception as e:
            self.logger.error(f"Error extracting contact info: {e}")
    
    async def _extract_follower_count(self, page: Page) -> int:
        """Extract follower count"""
        try:
            follower_selectors = [
                'span:has-text("followers")',
                '.pv-recent-activity-top-card__follower-count',
                '[data-test-id="follower-count"]'
            ]
            
            follower_text = await self._get_text_by_selectors(page, follower_selectors)
            return self._extract_number_from_text(follower_text)
            
        except Exception as e:
            self.logger.warning(f"Error extracting follower count: {e}")
            return 0
    
    async def _extract_connection_count(self, page: Page) -> int:
        """Extract connection count"""
        try:
            connection_selectors = [
                'span:has-text("connections")',
                '.pv-top-card-v2-ctas__connections',
                '[data-test-id="connection-count"]'
            ]
            
            connection_text = await self._get_text_by_selectors(page, connection_selectors)
            return self._extract_number_from_text(connection_text)
            
        except Exception as e:
            self.logger.warning(f"Error extracting connection count: {e}")
            return 0
    
    async def _extract_profile_views(self, page: Page) -> int:
        """Extract profile view count"""
        try:
            views_selectors = [
                '.pv-recent-activity-top-card__profile-views',
                'span:has-text("profile views")',
                '[data-test-id="profile-views"]'
            ]
            
            views_text = await self._get_text_by_selectors(page, views_selectors)
            return self._extract_number_from_text(views_text)
            
        except Exception as e:
            self.logger.warning(f"Error extracting profile views: {e}")
            return 0
    
    async def _extract_current_company(self, page: Page) -> str:
        """Extract current company from experience"""
        try:
            # Look for current position indicator
            current_selectors = [
                '[data-test-id="experience-item"]:has-text("Present") .t-normal span[aria-hidden="true"]',
                '.pv-entity__position-group:has-text("Present") .pv-entity__secondary-title'
            ]
            
            return await self._get_text_by_selectors(page, current_selectors)
            
        except Exception as e:
            self.logger.warning(f"Error extracting current company: {e}")
            return ""
    
    async def _extract_industry(self, page: Page) -> str:
        """Extract industry information"""
        try:
            industry_selectors = [
                '.pv-text-details__left-panel .text-body-small:nth-child(2)',
                '.top-card__subline-item:nth-child(2)',
                '[data-test-id="profile-industry"]'
            ]
            
            return await self._get_text_by_selectors(page, industry_selectors)
            
        except Exception as e:
            self.logger.warning(f"Error extracting industry: {e}")
            return ""
    
    async def _calculate_profile_metrics(self, page: Page, profile_data: Dict):
        """Calculate derived profile metrics"""
        try:
            # Profile completeness score
            completeness_score = 0
            completeness_factors = {
                'basic_info': 20,
                'experience': 20,
                'education': 15,
                'skills': 15,
                'about': 10,
                'certifications': 10,
                'recommendations': 5,
                'projects': 5
            }
            
            if profile_data['basic_info'].get('name'):
                completeness_score += completeness_factors['basic_info']
            if profile_data['experience']:
                completeness_score += completeness_factors['experience']
            if profile_data['education']:
                completeness_score += completeness_factors['education']
            if profile_data['skills']:
                completeness_score += completeness_factors['skills']
            if profile_data['basic_info'].get('about'):
                completeness_score += completeness_factors['about']
            if profile_data['certifications']:
                completeness_score += completeness_factors['certifications']
            if profile_data['recommendations']:
                completeness_score += completeness_factors['recommendations']
            if profile_data['projects']:
                completeness_score += completeness_factors['projects']
            
            # Professional experience metrics
            total_experience_years = 0
            for exp in profile_data['experience']:
                years = self._calculate_experience_years(exp.get('duration', ''))
                total_experience_years += years
            
            # Skill metrics
            total_endorsements = sum(profile_data['endorsements'].values())
            avg_endorsements_per_skill = total_endorsements / len(profile_data['skills']) if profile_data['skills'] else 0
            
            profile_data['profile_metrics'] = {
                'completeness_score': completeness_score,
                'total_experience_years': total_experience_years,
                'total_skills': len(profile_data['skills']),
                'total_endorsements': total_endorsements,
                'avg_endorsements_per_skill': avg_endorsements_per_skill,
                'certifications_count': len(profile_data['certifications']),
                'education_count': len(profile_data['education']),
                'recommendations_count': len(profile_data['recommendations']),
                'projects_count': len(profile_data['projects']),
                'volunteer_count': len(profile_data['volunteer_experience']),
                'languages_count': len(profile_data['languages']),
                'publications_count': len(profile_data['publications'])
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating profile metrics: {e}")
    
    async def _analyze_passion_indicators(self, profile_data: Dict):
        """Analyze passion indicators from profile data"""
        try:
            passion_indicators = {
                'passionate_language_count': 0,
                'enthusiasm_keywords': [],
                'learning_indicators': [],
                'achievement_indicators': [],
                'dedication_score': 0,
                'growth_mindset_score': 0,
                'passion_score': 0
            }
            
            # Collect all text content
            all_text = ""
            all_text += profile_data['basic_info'].get('about', '') + " "
            all_text += profile_data['basic_info'].get('headline', '') + " "
            
            for exp in profile_data['experience']:
                all_text += exp.get('description', '') + " "
            
            for proj in profile_data['projects']:
                all_text += proj.get('description', '') + " "
            
            for rec in profile_data['recommendations']:
                all_text += rec.get('text', '') + " "
            
            all_text = all_text.lower()
            
            # Passion keywords
            passion_keywords = [
                'passionate', 'passion', 'love', 'enthusiastic', 'excited', 
                'driven', 'motivated', 'dedicated', 'committed', 'devoted',
                'obsessed', 'fascinated', 'inspired', 'thrilled'
            ]
            
            # Learning keywords
            learning_keywords = [
                'learn', 'learning', 'study', 'research', 'explore',
                'discover', 'grow', 'develop', 'improve', 'enhance',
                'master', 'advance', 'evolve', 'innovate'
            ]
            
            # Achievement keywords
            achievement_keywords = [
                'achieved', 'accomplished', 'delivered', 'led', 'managed',
                'created', 'built', 'developed', 'implemented', 'launched',
                'successful', 'award', 'recognition', 'promoted'
            ]
            
            # Count passion indicators
            for keyword in passion_keywords:
                if keyword in all_text:
                    passion_indicators['passionate_language_count'] += all_text.count(keyword)
                    passion_indicators['enthusiasm_keywords'].append(keyword)
            
            for keyword in learning_keywords:
                if keyword in all_text:
                    passion_indicators['learning_indicators'].append(keyword)
            
            for keyword in achievement_keywords:
                if keyword in all_text:
                    passion_indicators['achievement_indicators'].append(keyword)
            
            # Calculate scores
            # Dedication score based on tenure and certifications
            long_tenure_count = 0
            for exp in profile_data['experience']:
                years = self._calculate_experience_years(exp.get('duration', ''))
                if years >= 3:
                    long_tenure_count += 1
            
            passion_indicators['dedication_score'] = min(100, (
                long_tenure_count * 20 +
                len(profile_data['certifications']) * 15 +
                len(profile_data['volunteer_experience']) * 10
            ))
            
            # Growth mindset score
            passion_indicators['growth_mindset_score'] = min(100, (
                len(passion_indicators['learning_indicators']) * 10 +
                len(profile_data['certifications']) * 5 +
                len(profile_data['courses']) * 5 +
                len(profile_data['projects']) * 3
            ))
            
            # Overall passion score
            passion_indicators['passion_score'] = min(100, (
                passion_indicators['passionate_language_count'] * 5 +
                len(passion_indicators['enthusiasm_keywords']) * 8 +
                passion_indicators['dedication_score'] * 0.3 +
                passion_indicators['growth_mindset_score'] * 0.4
            ))
            
            profile_data['passion_indicators'] = passion_indicators
            
        except Exception as e:
            self.logger.error(f"Error analyzing passion indicators: {e}")
    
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
    
    def _parse_start_date(self, duration: str) -> Optional[str]:
        """Parse start date from duration string"""
        if not duration:
            return None
        
        # Look for date patterns
        date_patterns = [
            r'(\w+\s+\d{4})',  # "Jan 2020"
            r'(\d{4})',        # "2020"
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, duration)
            if matches:
                return matches[0]
        
        return None
    
    def _parse_end_date(self, duration: str) -> Optional[str]:
        """Parse end date from duration string"""
        if not duration:
            return None
        
        if 'Present' in duration or 'present' in duration:
            return 'Present'
        
        # Look for end date after dash or hyphen
        if '–' in duration or '-' in duration:
            parts = duration.replace('–', '-').split('-')
            if len(parts) > 1:
                end_part = parts[-1].strip()
                # Look for date in end part
                date_patterns = [
                    r'(\w+\s+\d{4})',  # "Jan 2020"
                    r'(\d{4})',        # "2020"
                ]
                
                for pattern in date_patterns:
                    matches = re.findall(pattern, end_part)
                    if matches:
                        return matches[0]
        
        return None
    
    def _parse_education_year(self, duration: str, start_or_end: str) -> Optional[int]:
        """Parse education year"""
        if not duration:
            return None
        
        years = re.findall(r'\d{4}', duration)
        if not years:
            return None
        
        if start_or_end == 'start':
            return int(years[0])
        elif start_or_end == 'end' and len(years) > 1:
            return int(years[-1])
        elif start_or_end == 'end' and len(years) == 1:
            return int(years[0])
        
        return None
    
    def _calculate_experience_years(self, duration: str) -> float:
        """Calculate years of experience from duration string"""
        if not duration:
            return 0
        
        # Extract years and months
        years = 0
        months = 0
        
        year_match = re.search(r'(\d+)\s*yr', duration.lower())
        if year_match:
            years = int(year_match.group(1))
        
        month_match = re.search(r'(\d+)\s*mo', duration.lower())
        if month_match:
            months = int(month_match.group(1))
        
        return years + (months / 12.0)
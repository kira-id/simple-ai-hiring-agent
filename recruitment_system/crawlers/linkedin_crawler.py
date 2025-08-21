import requests
from config import LINKEDIN_API_KEY
from bs4 import BeautifulSoup
import time
import random

class LinkedInCrawler:
    def __init__(self):
        self.base_url = "https://api.linkedin.com/v2"
        self.headers = {
            "Authorization": f"Bearer {LINKEDIN_API_KEY}",
            "Content-Type": "application/json"
        }
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

    def get_profile(self, public_id):
        """Get LinkedIn profile by public ID"""
        try:
            # Try official API first
            return self._api_get_profile(public_id)
        except Exception as e:
            print(f"API request failed: {e}. Falling back to scraping")
            return self._scrape_profile(public_id)

    def _api_get_profile(self, public_id):
        """Get profile using official API"""
        url = f"{self.base_url}/people/(id:{public_id})"
        params = {
            "projection": "(id,firstName,lastName,headline,location,experience,education,skills)"
        }
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    def _scrape_profile(self, public_id):
        """Scrape public LinkedIn profile (fallback method)"""
        profile_url = f"https://www.linkedin.com/in/{public_id}"
        response = self.session.get(profile_url)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract basic information
        profile = {
            "name": self._extract_text(soup, "h1.top-card-layout__title"),
            "headline": self._extract_text(soup, "h2.top-card-layout__headline"),
            "location": self._extract_text(soup, "span.top-card__subline-item"),
            "about": self._extract_text(soup, "section.summary div.core-section-container__content p"),
           "experience": [],
           "education": [],
           "skills": [],
           "recommendations": 0,
           "endorsements": {},
           "years_experience": 0
        }
        
        # Extract experience
        experience_section = soup.select("section.experience-section ul.experience__list li")
        for item in experience_section:
            position = self._extract_text(item, "h3.profile-section-card__title")
            company = self._extract_text(item, "h4.profile-section-card__subtitle")
            duration = self._extract_text(item, "span.date-range span.date-range__duration")
            description = self._extract_text(item, "p.experience-item__description")
            
            profile["experience"].append({
                "position": position,
                "company": company,
                "duration": duration,
                "description": description
            })
        
        # Extract skills and endorsements
        skill_section = soup.select("section.skills-section ol.skills-list li")
        for item in skill_section:
            skill_name = self._extract_text(item, "span.accent-text")
            endorsement_count = self._extract_number(item, "span.tvm__text")
            profile["skills"].append(skill_name)
            profile["endorsements"][skill_name] = endorsement_count

        # Extract recommendations
        recommendation_section = soup.select("section.recommendations-section li.recommendation")
        profile["recommendations"] = len(recommendation_section)

        # Calculate total years of experience
        total_months = 0
        for exp in profile["experience"]:
            duration = exp.get("duration", "")
            if duration:
                total_months += self._parse_duration_to_months(duration)
        profile["years_experience"] = round(total_months / 12, 1)

        # Extract education
        education_section = soup.select("section.education-section li.education__list-item")
        for item in education_section:
            school = self._extract_text(item, "h3.profile-section-card__title")
            degree = self._extract_text(item, "h4.profile-section-card__subtitle")
            field = self._extract_text(item, "span.education__item--details")
            
            profile["education"].append({
                "school": school,
                "degree": degree,
                "field_of_study": field
            })
        
        return profile

    def _extract_text(self, element, selector):
        """Helper to extract text from selector"""
        selected = element.select_one(selector)
        return selected.get_text(strip=True) if selected else ""

    def _extract_number(self, element, selector):
        """Helper to extract numbers from text"""
        text = self._extract_text(element, selector)
        if text:
            # Remove non-numeric characters and convert to int
            return int(''.join(filter(str.isdigit, text))) if any(c.isdigit() for c in text) else 0
        return 0

    def _parse_duration_to_months(self, duration_str):
        """Convert LinkedIn duration string to total months"""
        months = 0
        if 'yr' in duration_str:
            years = int(''.join(filter(str.isdigit, duration_str.split('yr')[0])))
            months += years * 12
        if 'mo' in duration_str:
            mos = int(''.join(filter(str.isdigit, duration_str.split('mo')[0].split()[-1])))
            months += mos
        return months

    def _random_delay(self):
        """Add random delay to avoid rate limiting"""
        time.sleep(random.uniform(1.0, 3.0))

# Example usage:
# crawler = LinkedInCrawler()
# profile = crawler.get_profile("john-doe")
# print(profile)
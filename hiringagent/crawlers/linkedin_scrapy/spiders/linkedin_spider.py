import scrapy
from hiringagent.crawlers.linkedin_scrapy.items import LinkedInProfileItem

class LinkedInSpider(scrapy.Spider):
    name = "linkedin"
    allowed_domains = ["linkedin.com"]
    
    def start_requests(self):
        # Profile URLs will be passed from main application
        for profile_url in self.start_urls:
            yield scrapy.Request(url=profile_url, callback=self.parse_profile)
    
    def parse_profile(self, response):
        item = LinkedInProfileItem()
        
        # Extract profile information
        item['name'] = response.css('h1.top-card-layout__title::text').get(default='').strip()
        item['headline'] = response.css('h2.top-card-layout__headline::text').get(default='').strip()
        item['location'] = response.css('span.top-card__subline-item::text').get(default='').strip()
        item['about'] = response.css('section.summary div.core-section-container__content p::text').get(default='').strip()
        
        # Extract experience
        item['experience'] = []
        for exp in response.css('section.experience-section ul.experience__list li'):
            experience = {
                'position': exp.css('h3.profile-section-card__title::text').get(default='').strip(),
                'company': exp.css('h4.profile-section-card__subtitle a::text').get(default='').strip(),
                'duration': exp.css('span.date-range span.date-range__duration::text').get(default='').strip(),
                'description': exp.css('p.experience-item__description::text').get(default='').strip()
            }
            item['experience'].append(experience)
        
        # Extract education
        item['education'] = []
        for edu in response.css('section.education-section li.education__list-item'):
            education = {
                'school': edu.css('h3.profile-section-card__title::text').get(default='').strip(),
                'degree': edu.css('h4.profile-section-card__subtitle span::text').get(default='').strip(),
                'field_of_study': edu.css('span.education__item--details::text').get(default='').strip()
            }
            item['education'].append(education)
        
        yield item
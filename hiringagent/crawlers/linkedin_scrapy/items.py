import scrapy

class LinkedInProfileItem(scrapy.Item):
    name = scrapy.Field()
    headline = scrapy.Field()
    location = scrapy.Field()
    about = scrapy.Field()
    experience = scrapy.Field()
    education = scrapy.Field()

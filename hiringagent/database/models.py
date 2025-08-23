from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, Numeric, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Developer(Base):
    __tablename__ = 'developers'
    
    id = Column(Integer, primary_key=True)
    github_handle = Column(String(255), unique=True)
    linkedin_url = Column(String(255))
    twitter_handle = Column(String(100))
    languages = Column(JSON)
    code_quality_score = Column(Float)
    technical_debt_ratio = Column(Float)  # Calculated debt percentage (0-100)
    documentation_coverage = Column(Float)  # Documentation coverage percentage
    activity_metrics = Column(JSON)
    community_metrics = Column(JSON)
    project_metrics = Column(JSON)
    language_distribution = Column(JSON)
    twitter_metrics = Column(JSON)  # Format: {"coding_engagement_score": 85, "tech_discussions": 120, "coding_tweets_count": 45, "followers_count": 1500}
    experience = Column(Integer)  # Years of experience
    location = Column(String(100))
    predicted_salary = Column(Numeric(10, 2))
    undervalued_score = Column(Float)
    cost_of_living_adjustment = Column(Float)
    
    # Excitement Metrics (Passion/Enthusiasm)
    excitement_score = Column(Float)  # Overall excitement score (0-100)
    excitement_consistency = Column(Float)  # Activity consistency score (0-100)
    excitement_intensity = Column(Float)  # Intensity of activity (0-100)
    weekend_activity_ratio = Column(Float)  # Weekend vs weekday activity (0-1)
    evening_activity_ratio = Column(Float)  # Evening vs daytime activity (0-1)
    activity_velocity = Column(Float)  # Rate of activity increase/decrease
    
    # Interest Metrics
    interests = Column(JSON)  # All interests with scores and references
    tech_domains = Column(JSON)  # Technical domains and expertise levels
    non_tech_domains = Column(JSON)  # Non-technical domains and levels
    learning_patterns = Column(JSON)  # Learning and growth patterns
    passion_indicators = Column(JSON)  # Specific indicators of passion
    primary_interests = Column(JSON)  # Top interests with references
    interest_diversity = Column(Float)  # Overall diversity (0-100)
    non_tech_diversity = Column(Float)  # Non-technical diversity (0-100)
    
    # Google Search Profile Data
    google_search_profiles = Column(JSON)  # All discovered profiles from Google search
    profile_confidence_scores = Column(JSON)  # Confidence scores for each discovered profile
    aggregated_profile_data = Column(JSON)  # Aggregated data across all profiles
    last_google_search = Column(DateTime)  # Timestamp of last Google search
    
    def __repr__(self):
        return f"<Developer(github='{self.github_handle}', score={self.undervalued_score})>"


class ProfileSearchResult(Base):
    __tablename__ = 'profile_search_results'
    
    id = Column(Integer, primary_key=True)
    search_query = Column(String(500))
    target_name = Column(String(255))
    target_company = Column(String(255))
    target_skills = Column(JSON)
    target_location = Column(String(255))
    
    # Search results
    total_profiles_found = Column(Integer, default=0)
    github_profiles = Column(JSON)
    linkedin_profiles = Column(JSON)
    twitter_profiles = Column(JSON)
    stackoverflow_profiles = Column(JSON)
    personal_profiles = Column(JSON)
    other_profiles = Column(JSON)
    
    # Aggregated insights
    confidence_score = Column(Float)  # Overall confidence in the search results
    most_likely_profiles = Column(JSON)  # Top 3-5 most likely profiles
    extracted_information = Column(JSON)  # All extracted profile information
    search_timestamp = Column(DateTime)
    
    def __repr__(self):
        return f"<ProfileSearchResult(name='{self.target_name}', profiles={self.total_profiles_found})>"

# Database connection setup
def init_db(connection_string):
    engine = create_engine(connection_string)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()
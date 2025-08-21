from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, Numeric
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
    
    def __repr__(self):
        return f"<Developer(github='{self.github_handle}', score={self.undervalued_score})>"

# Database connection setup
def init_db(connection_string):
    engine = create_engine(connection_string)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()
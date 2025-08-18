from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, Numeric
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Developer(Base):
    __tablename__ = 'developers'
    
    id = Column(Integer, primary_key=True)
    github_handle = Column(String(255), unique=True)
    linkedin_url = Column(String(255))
    stack_overflow_id = Column(String(100))
    languages = Column(JSON)  # Format: {"Python": 85, "JavaScript": 15}
    code_quality_score = Column(Float)
    activity_metrics = Column(JSON)  # Format: {"prs": 42, "issues": 12, "commits": 120}
    stack_overflow_metrics = Column(JSON)  # Format: {"reputation": 2500, "answers": 150}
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
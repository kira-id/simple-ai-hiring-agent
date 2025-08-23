from flask import Flask, render_template, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from hiringagent.database.models import Developer
from hiringagent.config import DATABASE_URI

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Database setup
engine = create_engine(DATABASE_URI)
Session = sessionmaker(bind=engine)

@app.route('/')
def index():
    session = Session()
    try:
        # Get filter parameters
        location = request.args.get('location')
        min_score = request.args.get('min_score')
        skills = request.args.getlist('skills')
        sort_by = request.args.get('sort_by', 'undervalued_score')

        # Build query
        query = session.query(Developer)
        
        if location:
            query = query.filter(Developer.location.ilike(f"%{location}%"))
        if min_score:
            query = query.filter(Developer.undervalued_score >= float(min_score))
        # New filter: minimum excitement score
        min_excitement = request.args.get('min_excitement')
        if min_excitement:
            query = query.filter(Developer.excitement_score >= float(min_excitement))
        if skills:
            query = query.filter(Developer.skills.has_any(skills))
        
        # Sorting
        if sort_by == 'experience':
            query = query.order_by(Developer.years_experience.desc())
        elif sort_by == 'salary':
            query = query.order_by(Developer.predicted_salary.asc())
        elif sort_by == 'excitement':
            query = query.order_by(Developer.excitement_score.desc())
        else:
            query = query.order_by(Developer.undervalued_score.desc())

        developers = query.limit(100).all()
        return render_template('index.html', developers=developers)
    finally:
        session.close()

@app.route('/developer/<int:developer_id>')
def developer_detail(developer_id):
    session = Session()
    try:
        developer = session.query(Developer).get(developer_id)
        return render_template('detail.html', developer=developer)
    finally:
        session.close()

if __name__ == '__main__':
    app.run(debug=True)
from hiringagent.config import SKILL_PERCENTILE_THRESHOLD, SALARY_PERCENTILE_THRESHOLD, MIN_EXPERIENCE, COST_OF_LIVING_ADJUSTMENTS
from hiringagent.analysis.excitement_metrics import ExcitementMetricsCalculator
from hiringagent.analysis.interest_metrics import InterestMetricsCalculator

class MetricsCalculator:
    def __init__(self):
        self.skill_threshold = SKILL_PERCENTILE_THRESHOLD
        self.salary_threshold = SALARY_PERCENTILE_THRESHOLD
        self.min_experience = MIN_EXPERIENCE
        self.excitement_calculator = ExcitementMetricsCalculator()
        self.interest_calculator = InterestMetricsCalculator()

    def calculate_skill_percentile(self, developer, all_developers):
        """
        Calculate skill percentile based on code quality, activity, and Twitter engagement metrics
        """
        # Calculate composite skill score
        # Calculate technical debt penalty (0-1, lower is better)
        tech_debt_penalty = 1 - min(1, max(0, developer.technical_debt_ratio or 0))
        
        # Calculate documentation score (0-1)
        doc_score = min(1, max(0, (developer.documentation_coverage or 0) / 100))
        
        skill_score = (
            0.3 * developer.code_quality_score +
            0.2 * tech_debt_penalty +
            0.2 * doc_score +
            0.15 * self._normalize(developer.activity_metrics.get('prs', 0), 0, 100) +
            0.1 * self._normalize(developer.community_metrics.get('code_reviews', 0), 0, 50) +
            0.05 * self._normalize(developer.project_metrics.get('repos_with_tests', 0), 0, 20)
        )
        
        # Calculate percentile
        scores = [self._calculate_skill_score(d) for d in all_developers]
        scores.sort()
        position = scores.index(skill_score)
        percentile = (position / len(scores)) * 100
        return percentile

    def calculate_undervalued_score(self, developer, all_developers):
        """
        Calculate how undervalued a developer is based on skill percentile vs salary percentile
        """
        skill_percentile = self.calculate_skill_percentile(developer, all_developers)
        salary_percentile = self._calculate_salary_percentile(developer, all_developers)
        
        # Apply experience requirement
        if developer.experience < self.min_experience:
            return 0  # Not considered undervalued without minimum experience
            
        # Calculate undervalued score (0-100)
        if skill_percentile > self.skill_threshold and salary_percentile < self.salary_threshold:
            # Factor in technical debt and documentation quality
            tech_debt_factor = 1 - min(1, max(0, (developer.technical_debt_ratio or 0) / 100))
            doc_factor = min(1, max(0, (developer.documentation_coverage or 0) / 100))
            
            undervalued_score = (self.skill_threshold - salary_percentile) * (skill_percentile / self.skill_threshold)
            adjusted_score = undervalued_score * tech_debt_factor * doc_factor
            return min(adjusted_score, 100)
        return 0

    def predict_salary(self, developer):
        """
        Predict salary based on experience and location using a simple regression model
        """
        # Existing implementation ...

    def calculate_excitement_metrics(self, developer):
        """
        Compute excitement metrics for a developer using activity data.
        """
        try:
            # Gather activity data from the developer record
            activity_data = {
                'github_data': getattr(developer, 'activity_metrics', {}),
                'twitter_data': getattr(developer, 'twitter_metrics', {}),
                'linkedin_data': getattr(developer, 'linkedin_data', {})
            }
            # Use the ExcitementMetricsCalculator to compute the score
            excitement_score = self.excitement_calculator.calculate_excitement_score(activity_data)
            # Store the result back on the developer object (optional)
            developer.excitement_score = excitement_score
            return excitement_score
        except Exception as e:
            print(f"Error calculating excitement metrics: {e}")
            return 0.0

    def calculate_interest_metrics(self, developer):
        """
        Compute interest metrics for a developer using content analysis.
        """
        try:
            # Gather content data from the developer record
            content_data = {
                'github_data': getattr(developer, 'github_data', {}),
                'twitter_data': getattr(developer, 'twitter_data', {}),
                'linkedin_data': getattr(developer, 'linkedin_data', {})
            }
            # Use the InterestMetricsCalculator to compute the interest scores
            interest_result = self.interest_calculator.calculate_interest_scores(content_data)
            # Store the result back on the developer object (optional)
            developer.interests = interest_result.get('interests', {})
            developer.tech_domains = interest_result.get('tech_domains', {})
            developer.learning_patterns = interest_result.get('learning_patterns', {})
            developer.passion_indicators = interest_result.get('passion_indicators', {})
            developer.primary_interests = interest_result.get('primary_interests', [])
            developer.interest_diversity = interest_result.get('interest_diversity', 0.0)
            return interest_result
        except Exception as e:
            print(f"Error calculating interest metrics: {e}")
            return {}
        base_salary = 50000  # Base salary for entry-level in USD
        experience_factor = developer.years_experience * 7500
        location_factor = COST_OF_LIVING_ADJUSTMENTS.get(developer.location.lower(), 1.0)
        skill_premium = sum(developer.endorsements.values()) * 100
        
        # Simple linear regression model
        predicted = (base_salary + experience_factor + skill_premium) * location_factor
        developer.predicted_salary = max(predicted, 25000)  # Ensure minimum salary
        return developer

    def _calculate_salary_percentile(self, developer, all_developers):
        """Calculate salary percentile among all developers"""
        salaries = [d.predicted_salary for d in all_developers]
        salaries.sort()
        position = salaries.index(developer.predicted_salary)
        return (position / len(salaries)) * 100

    def _calculate_skill_score(self, developer):
        """Internal method to calculate skill score for a developer"""
        # Calculate technical debt penalty (0-1, lower is better)
        tech_debt_penalty = 1 - min(1, max(0, developer.technical_debt_ratio or 0))
        
        # Calculate documentation score (0-1)
        doc_score = min(1, max(0, (developer.documentation_coverage or 0) / 100))
        
        return (
            0.25 * self._normalize(developer.activity_metrics.get('commits', 0), 0, 1000) +
            0.2 * developer.code_quality_score +
            0.15 * tech_debt_penalty +
            0.15 * doc_score +
            0.1 * self._normalize(developer.community_metrics.get('code_reviews', 0), 0, 50) +
            0.1 * self._normalize(developer.project_metrics.get('repos_with_tests', 0), 0, 20) +
            0.05 * self._normalize(developer.community_metrics.get('prs_merged', 0), 0, 100)
        )

    def _normalize(self, value, min_val, max_val):
        """Normalize value to 0-1 range based on expected min/max"""
        return max(0, min(1, (value - min_val) / (max_val - min_val)))

# Example usage:
# calculator = MetricsCalculator()
# developer = Developer(...)
# all_developers = [dev1, dev2, ...]
# undervalued_score = calculator.calculate_undervalued_score(developer, all_developers)
# adjusted_developer = calculator.apply_cost_of_living_adjustment(developer)
from config import SKILL_PERCENTILE_THRESHOLD, SALARY_PERCENTILE_THRESHOLD, MIN_EXPERIENCE, COST_OF_LIVING_ADJUSTMENTS

class MetricsCalculator:
    def __init__(self):
        self.skill_threshold = SKILL_PERCENTILE_THRESHOLD
        self.salary_threshold = SALARY_PERCENTILE_THRESHOLD
        self.min_experience = MIN_EXPERIENCE

    def calculate_skill_percentile(self, developer, all_developers):
        """
        Calculate skill percentile based on code quality, activity, and Stack Overflow metrics
        """
        # Calculate composite skill score
        skill_score = (
            0.4 * developer.code_quality_score +
            0.3 * self._normalize(developer.activity_metrics.get('prs', 0), 0, 100) +
            0.2 * self._normalize(developer.stack_overflow_metrics.get('reputation', 0), 0, 10000) +
            0.1 * self._normalize(developer.stack_overflow_metrics.get('answers', 0), 0, 500)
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
            undervalued_score = (self.skill_threshold - salary_percentile) * (skill_percentile / self.skill_threshold)
            return min(undervalued_score, 100)
        return 0

    def apply_cost_of_living_adjustment(self, developer):
        """
        Adjust predicted salary based on cost of living in developer's location
        """
        location = developer.location.lower()
        adjustment_factor = COST_OF_LIVING_ADJUSTMENTS.get(location, 1.0)
        
        # Apply adjustment only if we have a factor for this location
        if adjustment_factor != 1.0:
            developer.predicted_salary = developer.predicted_salary * adjustment_factor
            developer.cost_of_living_adjustment = adjustment_factor
        return developer

    def _calculate_salary_percentile(self, developer, all_developers):
        """Calculate salary percentile among all developers"""
        salaries = [d.predicted_salary for d in all_developers]
        salaries.sort()
        position = salaries.index(developer.predicted_salary)
        return (position / len(salaries)) * 100

    def _calculate_skill_score(self, developer):
        """Internal method to calculate skill score for a developer"""
        return (
            0.4 * developer.code_quality_score +
            0.3 * self._normalize(developer.activity_metrics.get('prs', 0), 0, 100) +
            0.2 * self._normalize(developer.stack_overflow_metrics.get('reputation', 0), 0, 10000) +
            0.1 * self._normalize(developer.stack_overflow_metrics.get('answers', 0), 0, 500)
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
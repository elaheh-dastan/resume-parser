from typing import List, Dict


class MatchingService:
    """Service for matching resumes against job postings."""
    
    @staticmethod
    def calculate_match_score(resume_skills: List[Dict], job_requirements: List[str]) -> float:
        """Calculate match score between resume skills and job requirements."""
        if not job_requirements:
            return 0.0
        
        # Get resume skill names (normalized to lowercase)
        resume_skill_names = [skill["name"].lower() for skill in resume_skills]
        
        # Count matching skills
        matches = 0
        for req in job_requirements:
            # Check for exact match or partial match
            for skill in resume_skill_names:
                if req in skill or skill in req:
                    matches += 1
                    break
        
        # Calculate score as ratio of matched requirements
        score = matches / len(job_requirements)
        return min(score, 1.0)  # Cap at 1.0
    
    @staticmethod
    def get_missing_skills(resume_skills: List[Dict], job_requirements: List[str]) -> List[str]:
        """Get list of missing skills from job requirements."""
        if not job_requirements:
            return []
        
        resume_skill_names = [skill["name"].lower() for skill in resume_skills]
        missing = []
        
        for req in job_requirements:
            found = False
            for skill in resume_skill_names:
                if req in skill or skill in req:
                    found = True
                    break
            if not found:
                missing.append(req.title())
        
        return missing
    
    @staticmethod
    def generate_explanation(resume_skills: List[Dict], job_requirements: List[str], match_score: float) -> str:
        """Generate explanation for the match score."""
        resume_skill_names = [skill["name"] for skill in resume_skills]
        missing_skills = MatchingService.get_missing_skills(resume_skills, job_requirements)
        
        matched_count = len(job_requirements) - len(missing_skills)
        total_requirements = len(job_requirements)
        
        if match_score >= 0.8:
            explanation = f"Excellent match! Candidate has {matched_count} out of {total_requirements} required skills."
        elif match_score >= 0.6:
            explanation = f"Good match. Candidate has {matched_count} out of {total_requirements} required skills."
        elif match_score >= 0.4:
            explanation = f"Moderate match. Candidate has {matched_count} out of {total_requirements} required skills."
        else:
            explanation = f"Low match. Candidate has {matched_count} out of {total_requirements} required skills."
        
        if missing_skills:
            explanation += f" Missing: {', '.join(missing_skills[:5])}"
            if len(missing_skills) > 5:
                explanation += f" and {len(missing_skills) - 5} more."
        
        return explanation


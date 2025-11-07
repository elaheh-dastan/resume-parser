import re
from typing import List
import httpx
from bs4 import BeautifulSoup


class JobPostingService:
    """Service for fetching and parsing job postings."""
    
    @staticmethod
    async def fetch_job_posting(url: str) -> str:
        """Fetch and extract text content from a job posting URL."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, follow_redirects=True)
                response.raise_for_status()
                
                # Parse HTML content
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Remove script and style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                
                # Get text content
                text = soup.get_text(separator=' ', strip=True)
                return text
        except Exception as e:
            print(f"Error fetching URL {url}: {str(e)}")
            return ""
    
    @staticmethod
    def extract_job_requirements(text: str) -> List[str]:
        """Extract required skills/technologies from job posting text."""
        requirements = []
        
        # Common technical skills keywords (same as resume skills)
        skill_keywords = [
            'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue',
            'node.js', 'django', 'flask', 'spring', 'sql', 'mongodb', 'postgresql',
            'aws', 'azure', 'docker', 'kubernetes', 'git', 'linux', 'android',
            'ios', 'swift', 'kotlin', 'go', 'rust', 'c++', 'c#', '.net',
            'machine learning', 'ai', 'data science', 'tensorflow', 'pytorch',
            'devops', 'ci/cd', 'jenkins', 'terraform', 'ansible'
        ]
        
        text_lower = text.lower()
        
        # Look for requirements section
        requirements_patterns = [
            r'(?:requirements?|qualifications?|skills?|technologies?|tech\s+stack)[:\s]*(.*?)(?:\n\n|\n[A-Z][a-z]+:)',
            r'(?:must\s+have|required|essential)[:\s]*(.*?)(?:\n\n|\n[A-Z][a-z]+:)',
        ]
        
        requirements_text = ""
        for pattern in requirements_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                requirements_text = match.group(1)
                break
        
        # If no requirements section found, search entire text
        if not requirements_text:
            requirements_text = text
        
        # Extract skills mentioned
        for keyword in skill_keywords:
            if re.search(r'\b' + re.escape(keyword) + r'\b', requirements_text, re.IGNORECASE):
                requirements.append(keyword.lower())
        
        return list(set(requirements))  # Remove duplicates


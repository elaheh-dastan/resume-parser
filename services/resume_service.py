import re
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
import pdfplumber

from services.base_resume_service import BaseResumeService


class ResumeService(BaseResumeService):
    """Service for parsing and extracting data from resume PDFs using regex-based extraction."""
    
    @staticmethod
    def extract_text_from_pdf(pdf_path: Path) -> str:
        """Extract text from PDF file."""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
            return text
        except Exception as e:
            raise Exception(f"Error reading PDF: {str(e)}")
    
    @staticmethod
    def extract_email(text: str) -> Optional[str]:
        """Extract email address from text."""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(email_pattern, text)
        return match.group(0) if match else None
    
    @staticmethod
    def extract_phone(text: str) -> Optional[str]:
        """Extract phone number from text."""
        # Common phone patterns
        patterns = [
            r'\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
            r'\(\d{3}\)\s?\d{3}[-.\s]?\d{4}',
            r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return None
    
    @staticmethod
    def extract_full_name(text: str) -> Optional[str]:
        """Extract full name from text (usually at the beginning)."""
        lines = text.split('\n')
        # Look for name in first few lines (usually capitalized, 2-4 words)
        for line in lines[:5]:
            line = line.strip()
            if line and len(line.split()) >= 2 and len(line.split()) <= 4:
                # Check if it looks like a name (has capital letters)
                if re.match(r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+$', line):
                    return line
        return None
    
    @staticmethod
    def extract_years_experience(text: str) -> Optional[int]:
        """Extract total years of experience."""
        # Look for patterns like "5 years", "10+ years", etc.
        patterns = [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'experience[:\s]+(\d+)\+?\s*years?',
            r'(\d+)\+?\s*years?\s*in',
        ]
        years_found = []
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    years_found.append(int(match.group(1)))
                except:
                    pass
        
        # Also look for date ranges in experience section
        date_pattern = r'(\d{4})\s*[-–]\s*(\d{4}|present|current)'
        matches = re.finditer(date_pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                start_year = int(match.group(1))
                end_year_str = match.group(2).lower()
                if end_year_str in ['present', 'current']:
                    from datetime import datetime
                    end_year = datetime.now().year
                else:
                    end_year = int(end_year_str)
                years_found.append(end_year - start_year)
            except:
                pass
        
        return max(years_found) if years_found else None
    
    @staticmethod
    def extract_skills(text: str) -> List[Dict[str, any]]:
        """Extract skills with years of experience."""
        skills = []
        
        # Common technical skills keywords
        skill_keywords = [
            'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue',
            'node.js', 'django', 'flask', 'spring', 'sql', 'mongodb', 'postgresql',
            'aws', 'azure', 'docker', 'kubernetes', 'git', 'linux', 'android',
            'ios', 'swift', 'kotlin', 'go', 'rust', 'c++', 'c#', '.net',
            'machine learning', 'ai', 'data science', 'tensorflow', 'pytorch',
            'devops', 'ci/cd', 'jenkins', 'terraform', 'ansible'
        ]
        
        # Look for skills section
        skill_section_pattern = r'(?:skills?|technologies?|technical\s+skills?)[:\s]*\n(.*?)(?:\n\n|\n[A-Z][a-z]+:)'
        skill_section_match = re.search(skill_section_pattern, text, re.IGNORECASE | re.DOTALL)
        
        if skill_section_match:
            skill_text = skill_section_match.group(1)
            # Extract skills mentioned
            for keyword in skill_keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', skill_text, re.IGNORECASE):
                    # Try to find years for this skill
                    years_pattern = rf'{re.escape(keyword)}[:\s]*(\d+)\+?\s*years?'
                    years_match = re.search(years_pattern, skill_text, re.IGNORECASE)
                    years_used = int(years_match.group(1)) if years_match else None
                    
                    skills.append({
                        "name": keyword.title(),
                        "years_used": years_used
                    })
        
        # If no skills found in section, search entire text
        if not skills:
            for keyword in skill_keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', text, re.IGNORECASE):
                    skills.append({
                        "name": keyword.title(),
                        "years_used": None
                    })
        
        return skills[:20]  # Limit to top 20 skills
    
    @staticmethod
    def extract_projects(text: str) -> List[Dict[str, str]]:
        """Extract projects with name and summary."""
        projects = []
        
        # Look for projects section
        project_section_pattern = r'(?:projects?|personal\s+projects?)[:\s]*\n(.*?)(?:\n\n|\n(?:education|experience|skills?):)'
        project_section_match = re.search(project_section_pattern, text, re.IGNORECASE | re.DOTALL)
        
        if project_section_match:
            project_text = project_section_match.group(1)
            # Split by common project delimiters
            project_items = re.split(r'\n(?=[A-Z][^:]+:)', project_text)
            
            for item in project_items[:10]:  # Limit to 10 projects
                lines = item.strip().split('\n')
                if lines:
                    name = lines[0].strip().rstrip(':')
                    summary = ' '.join(lines[1:]).strip() if len(lines) > 1 else ""
                    if name and len(name) < 100:  # Reasonable name length
                        projects.append({
                            "name": name,
                            "summary": summary[:500]  # Limit summary length
                        })
        
        return projects
    
    @staticmethod
    def extract_education(text: str) -> Optional[str]:
        """Extract education information."""
        education_pattern = r'(?:education|academic\s+background)[:\s]*\n(.*?)(?:\n\n|\n(?:experience|skills?|projects?):)'
        education_match = re.search(education_pattern, text, re.IGNORECASE | re.DOTALL)
        
        if education_match:
            education_text = education_match.group(1).strip()
            # Clean up and return first few lines
            lines = [line.strip() for line in education_text.split('\n') if line.strip()]
            return ' | '.join(lines[:3])  # Return top 3 education entries
        
        return None
    
    @staticmethod
    def extract_languages(text: str) -> Optional[str]:
        """Extract languages information."""
        language_pattern = r'(?:languages?|language\s+proficiency)[:\s]*\n(.*?)(?:\n\n|\n(?:education|experience|skills?|projects?):)'
        language_match = re.search(language_pattern, text, re.IGNORECASE | re.DOTALL)
        
        if language_match:
            language_text = language_match.group(1).strip()
            lines = [line.strip() for line in language_text.split('\n') if line.strip()]
            return ' | '.join(lines[:5])  # Return top 5 languages
        
        return None
    
    @staticmethod
    def extract_summary(text: str) -> Optional[str]:
        """Extract summary/objective section."""
        summary_patterns = [
            r'(?:summary|objective|profile|about)[:\s]*\n(.*?)(?:\n\n|\n(?:experience|education|skills?):)',
            r'(?:executive\s+summary)[:\s]*\n(.*?)(?:\n\n|\n(?:experience|education|skills?):)',
        ]
        
        for pattern in summary_patterns:
            summary_match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if summary_match:
                summary_text = summary_match.group(1).strip()
                # Clean up whitespace
                summary_text = re.sub(r'\s+', ' ', summary_text)
                return summary_text[:1000]  # Limit length
        
        # If no summary section, use first paragraph
        lines = text.split('\n')
        first_paragraph = []
        for line in lines[:10]:
            if line.strip() and len(line.strip()) > 20:
                first_paragraph.append(line.strip())
                if len(' '.join(first_paragraph)) > 200:
                    break
        
        return ' '.join(first_paragraph)[:1000] if first_paragraph else None
    
    @staticmethod
    def _parse_resume_sync(pdf_path: Path) -> Dict:
        """Parse a resume PDF and extract structured data (synchronous implementation)."""
        file_name = pdf_path.name
        # Generate stable resume_id based on file name
        resume_id = hashlib.md5(file_name.encode()).hexdigest()
        
        # Extract text from PDF
        text = ResumeService.extract_text_from_pdf(pdf_path)
        
        # Extract all fields
        full_name = ResumeService.extract_full_name(text)
        email = ResumeService.extract_email(text)
        phone = ResumeService.extract_phone(text)
        years_experience_total = ResumeService.extract_years_experience(text)
        skills = ResumeService.extract_skills(text)
        projects = ResumeService.extract_projects(text)
        education = ResumeService.extract_education(text)
        languages = ResumeService.extract_languages(text)
        summary_text = ResumeService.extract_summary(text)
        
        resume_data = {
            "resume_id": resume_id,
            "file_name": file_name,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "years_experience_total": years_experience_total,
            "skills": skills,
            "projects": projects,
            "education": education,
            "languages": languages,
            "summary_text": summary_text
        }
        
        return resume_data
    
    async def parse_resume(self, pdf_path: Path) -> Dict:
        """Parse a resume PDF and extract structured data (async interface)."""
        # Run sync method in async context (compatible with Python 3.8+)
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._parse_resume_sync, pdf_path)


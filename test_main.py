import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from pathlib import Path
import httpx
from bs4 import BeautifulSoup

from main import app, storage_service
from services.resume_service import ResumeService
from services.job_posting_service import JobPostingService
from services.matching_service import MatchingService

# Create service instances for testing
resume_service = ResumeService()
job_posting_service = JobPostingService()
matching_service = MatchingService()

# Alias functions for backward compatibility with tests
parse_resume = resume_service.parse_resume
fetch_job_posting = job_posting_service.fetch_job_posting
extract_job_requirements = job_posting_service.extract_job_requirements
calculate_match_score = matching_service.calculate_match_score

client = TestClient(app)


class TestResumeParsing:
    """Test resume parsing with mocked PDF operations."""
    
    @patch('services.resume_service.pdfplumber.open')
    def test_parse_resume_with_pdf_error(self, mock_pdf_open):
        """Test edge case: PDF file cannot be read/parsed."""
        # Mock PDF opening to raise an exception
        mock_pdf_open.side_effect = Exception("Corrupted PDF file")
        
        pdf_path = Path("test_resume.pdf")
        
        # Should handle the error gracefully
        with pytest.raises(Exception) as exc_info:
            parse_resume(pdf_path)
        
        assert "Corrupted PDF file" in str(exc_info.value)
    
    @patch('services.resume_service.pdfplumber.open')
    def test_parse_resume_with_empty_pdf(self, mock_pdf_open):
        """Test edge case: PDF file is empty or has no extractable text."""
        # Mock PDF with empty pages
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = None
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = Mock(return_value=mock_pdf)
        mock_pdf.__exit__ = Mock(return_value=None)
        mock_pdf_open.return_value = mock_pdf
        
        pdf_path = Path("empty_resume.pdf")
        result = parse_resume(pdf_path)
        
        # Should still return a valid structure with None/empty values
        assert result is not None
        assert "resume_id" in result
        assert result.get("full_name") is None
        assert result.get("email") is None
        assert result.get("skills") == []
    
    @patch('services.resume_service.pdfplumber.open')
    def test_parse_resume_with_malformed_text(self, mock_pdf_open):
        """Test edge case: PDF text is malformed or contains special characters."""
        # Mock PDF with malformed text
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "!!!@@@###$$$%%%^^^&&&***\n\n\n\n"
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = Mock(return_value=mock_pdf)
        mock_pdf.__exit__ = Mock(return_value=None)
        mock_pdf_open.return_value = mock_pdf
        
        pdf_path = Path("malformed_resume.pdf")
        result = parse_resume(pdf_path)
        
        # Should handle malformed text gracefully
        assert result is not None
        assert "resume_id" in result


class TestJobPostingFetching:
    """Test job posting fetching with mocked HTTP calls."""
    
    @pytest.mark.asyncio
    @patch('services.job_posting_service.httpx.AsyncClient')
    async def test_fetch_job_posting_http_error(self, mock_client_class):
        """Test edge case: HTTP request fails with error status."""
        # Mock HTTP client to raise an error
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found",
            request=Mock(),
            response=mock_response
        )
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client_class.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client_class.return_value.__aexit__ = AsyncMock(return_value=None)
        
        result = await fetch_job_posting("https://example.com/job")
        
        # Should return empty string on error
        assert result == ""
    
    @pytest.mark.asyncio
    @patch('services.job_posting_service.httpx.AsyncClient')
    async def test_fetch_job_posting_timeout(self, mock_client_class):
        """Test edge case: HTTP request times out."""
        # Mock HTTP client to raise timeout
        mock_client = AsyncMock()
        # httpx.TimeoutException can be raised directly
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("Request timeout"))
        mock_client_class.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client_class.return_value.__aexit__ = AsyncMock(return_value=None)
        
        result = await fetch_job_posting("https://example.com/slow-job")
        
        # Should return empty string on timeout
        assert result == ""
    
    @pytest.mark.asyncio
    @patch('services.job_posting_service.httpx.AsyncClient')
    async def test_fetch_job_posting_empty_content(self, mock_client_class):
        """Test edge case: Job posting URL returns empty HTML."""
        # Mock HTTP client with empty response
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.text = "<html><body></body></html>"
        mock_response.raise_for_status = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client_class.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client_class.return_value.__aexit__ = AsyncMock(return_value=None)
        
        result = await fetch_job_posting("https://example.com/empty-job")
        
        # Should return empty or minimal text
        assert isinstance(result, str)


class TestMatchEndpoint:
    """Test the /match endpoint with mocked external calls."""
    
    def test_match_with_invalid_resume_id(self):
        """Test edge case: Resume ID not found in cache."""
        # Clear cache and try to match with non-existent ID
        storage_service.clear()
        
        response = client.post(
            "/match",
            json={
                "resume_id": "nonexistent-id-12345",
                "urls": ["https://example.com/job1"]
            }
        )
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @patch('services.job_posting_service.JobPostingService.fetch_job_posting')
    def test_match_with_failed_url_fetch(self, mock_fetch):
        """Test edge case: All job posting URLs fail to fetch."""
        # Setup a resume in cache
        test_resume_id = "test-resume-123"
        storage_service.set(test_resume_id, {
            "resume_id": test_resume_id,
            "skills": [{"name": "Python", "years_used": 3}],
            "file_name": "test.pdf"
        })
        
        # Mock all URL fetches to fail
        mock_fetch.return_value = ""
        
        response = client.post(
            "/match",
            json={
                "resume_id": test_resume_id,
                "urls": ["https://example.com/job1", "https://example.com/job2", "https://example.com/job3"]
            }
        )
        
        # Should return 3 matches with 0.0 scores
        assert response.status_code == 200
        response_data = response.json()
        assert len(response_data["matches"]) == 3
        assert all(match["match_score"] == 0.0 for match in response_data["matches"])
    
    @patch('services.job_posting_service.JobPostingService.fetch_job_posting')
    def test_match_with_no_requirements_in_job_posting(self, mock_fetch):
        """Test edge case: Job posting has no extractable requirements."""
        # Setup a resume in cache
        test_resume_id = "test-resume-456"
        storage_service.set(test_resume_id, {
            "resume_id": test_resume_id,
            "skills": [{"name": "Python", "years_used": 3}, {"name": "JavaScript", "years_used": 2}],
            "file_name": "test.pdf"
        })
        
        # Mock job posting with no technical requirements
        mock_fetch.return_value = "This is a job posting about a marketing position. No technical skills required."
        
        response = client.post(
            "/match",
            json={
                "resume_id": test_resume_id,
                "urls": ["https://example.com/marketing-job"]
            }
        )
        
        # Should handle gracefully with 0.0 score
        assert response.status_code == 200
        response_data = response.json()
        assert len(response_data["matches"]) >= 1
        # If no requirements found, score should be 0.0
        # (based on calculate_match_score logic)
        assert response_data["matches"][0]["match_score"] == 0.0


class TestMatchScoring:
    """Test match scoring logic with various edge cases."""
    
    def test_calculate_match_score_no_requirements(self):
        """Test edge case: Job has no requirements."""
        resume_skills = [{"name": "Python"}, {"name": "JavaScript"}]
        job_requirements = []
        
        score = calculate_match_score(resume_skills, job_requirements)
        
        assert score == 0.0
    
    def test_calculate_match_score_perfect_match(self):
        """Test edge case: Resume has all required skills."""
        resume_skills = [{"name": "Python"}, {"name": "JavaScript"}, {"name": "React"}]
        job_requirements = ["python", "javascript", "react"]
        
        score = calculate_match_score(resume_skills, job_requirements)
        
        assert score == 1.0
    
    def test_calculate_match_score_partial_match(self):
        """Test edge case: Resume has some but not all required skills."""
        resume_skills = [{"name": "Python"}, {"name": "JavaScript"}]
        job_requirements = ["python", "javascript", "react", "node.js"]
        
        score = calculate_match_score(resume_skills, job_requirements)
        
        assert 0.0 < score < 1.0
        assert score == 0.5  # 2 out of 4 requirements


class TestGetResumesEndpoint:
    """Test the /resumes endpoint with mocked file system operations."""
    
    @patch('main.resume_controller.resumes_folder')
    def test_get_resumes_folder_not_found(self, mock_folder):
        """Test edge case: Resumes folder doesn't exist."""
        mock_folder.exists.return_value = False
        
        response = client.get("/resumes")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @patch('main.resume_controller.resumes_folder')
    @patch('services.resume_service.ResumeService.parse_resume')
    def test_get_resumes_with_parsing_error(self, mock_parse, mock_folder):
        """Test edge case: One resume fails to parse but others succeed."""
        mock_folder.exists.return_value = True
        mock_folder.glob.return_value = [
            Path("resume1.pdf"),
            Path("resume2.pdf"),
            Path("resume3.pdf")
        ]
        
        # Mock parse_resume to succeed for first two, fail for third
        def side_effect(pdf_path):
            if pdf_path.name == "resume3.pdf":
                raise Exception("Corrupted PDF")
            return {
                "resume_id": f"id-{pdf_path.name}",
                "file_name": pdf_path.name,
                "skills": []
            }
        
        mock_parse.side_effect = side_effect
        
        response = client.get("/resumes")
        
        # Should return successfully with 2 resumes (one failed)
        assert response.status_code == 200
        resumes = response.json()
        assert len(resumes) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


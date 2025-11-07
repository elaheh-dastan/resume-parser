# Resume Parser API

A FastAPI service for parsing resume PDFs and extracting structured information.

## Quick Start

### Using Docker Compose

```bash
docker-compose up
```

### Using Local Virtual Environment

1. Create and activate virtual environment:
```bash
uv venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
uv pip install -e .
```

3. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Endpoints

### GET /resumes

Retrieves all resumes from the configured folder and returns parsed information.

**Request:**
```bash
curl http://localhost:8000/resumes
```

**Response:**
```json
[
  {
    "resume_id": "uuid-here",
    "file_name": "example-resume.pdf",
    "full_name": "John Doe",
    "email": "john.doe@example.com",
    "phone": "+1-234-567-8900",
    "years_experience_total": 5,
    "skills": [
      {
        "name": "Python",
        "years_used": 3
      }
    ],
    "projects": [
      {
        "name": "Project Name",
        "summary": "Project description"
      }
    ],
    "education": "Bachelor's Degree in Computer Science",
    "languages": "English (Native) | Spanish (Fluent)",
    "summary_text": "Experienced software engineer..."
  }
]
```

### POST /match

Matches a resume against job postings from provided URLs and returns the top 3 matches sorted by match score.

**Request:**
```bash
curl -X POST http://localhost:8000/match \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "aecc5b1ee2eeb102d0194fecc22167cb",
    "urls": [
      "https://careers.divar.ir/positions/AI-Software-Engineer-C9D9A5F4A7",
      "https://careers.divar.ir/positions/Chief-Marketing-Officer-CB52B0DF94",
      "https://careers.divar.ir/positions/Senior-Software-Engineer-C7E4CB97D3"
    ]
  }'
```

**Response:**
```json
{
  "matches": [
    {
      "url": "https://example.com/job1",
      "match_score": 0.85,
      "missing_skills": ["Kubernetes", "Terraform"],
      "explanation": "Excellent match! Candidate has 8 out of 10 required skills. Missing: Kubernetes, Terraform"
    },
    {
      "url": "https://example.com/job2",
      "match_score": 0.65,
      "missing_skills": ["React", "TypeScript", "AWS"],
      "explanation": "Good match. Candidate has 6 out of 9 required skills. Missing: React, TypeScript, AWS"
    },
    {
      "url": "https://example.com/job3",
      "match_score": 0.45,
      "missing_skills": ["Java", "Spring", "Docker", "Kubernetes"],
      "explanation": "Moderate match. Candidate has 4 out of 8 required skills. Missing: Java, Spring, Docker, Kubernetes"
    }
  ]
}
```

**Note:** The endpoint returns exactly 3 matches, sorted in descending order by `match_score` (0-1 float). If fewer than 3 URLs are provided, the remaining slots will be filled with placeholder entries.

## Testing

The project includes comprehensive unit tests with mocked external dependencies to test edge cases.

### Running Tests

1. Install test dependencies:
```bash
uv pip install -e ".[dev]"
```

2. Run all tests:
```bash
pytest
```

3. Run tests with verbose output:
```bash
pytest -v
```

4. Run specific test file:
```bash
pytest test_main.py
```

### Test Coverage

The test suite includes:
- **PDF parsing edge cases**: Corrupted PDFs, empty PDFs, malformed text
- **HTTP request edge cases**: Failed requests, timeouts, empty responses
- **Match endpoint edge cases**: Invalid resume IDs, failed URL fetches, missing requirements
- **Scoring logic edge cases**: No requirements, perfect matches, partial matches
- **Resume endpoint edge cases**: Missing folders, parsing errors

All external calls (PDF reading, HTTP requests) are properly mocked to ensure tests run quickly and reliably without external dependencies.


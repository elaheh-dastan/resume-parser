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
      "https://careers.divar.ir/positions/Senior-Software-Engineer-C7E4CB97D3",
      "https://careers.divar.ir/positions/Senior-Front-End-Engineer-3F27CA465F"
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

### POST /questions

Generates three bespoke technical interview questions for a candidate based on their missing skills for a specific job posting.

**Request:**

```bash
curl -X POST http://localhost:8000/questions \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "aecc5b1ee2eeb102d0194fecc22167cb",
    "url": "https://careers.divar.ir/positions/AI-Software-Engineer-C9D9A5F4A7"
  }'
```

**Response:**

```json
{
  "url": "https://careers.divar.ir/positions/AI-Software-Engineer-C9D9A5F4A7",
  "questions": [
    "Can you explain your understanding of Kubernetes and how you would use it in a production environment?",
    "Describe a scenario where you would implement container orchestration using Kubernetes. What challenges might you face?",
    "How would you approach learning Kubernetes if you needed to deploy a microservices architecture? What resources and strategies would you use?"
  ]
}
```

**Note:** The endpoint uses an LLM to generate three tailored technical questions based on the candidate's missing skills. Set the `OPENROUTER_API_KEY` environment variable for LLM functionality. If the API key is not set, the service will return fallback questions.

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

## Storage Backend

The application supports two storage backends:

- **In-Memory Storage** (default): Fast, ephemeral storage for development and testing
- **Neo4j Graph Database**: Persistent graph database for production use with advanced querying capabilities

### Switching Storage Backends

Set the `STORAGE_BACKEND` environment variable:

```bash
# Use in-memory storage (default)
export STORAGE_BACKEND=memory

# Use Neo4j
export STORAGE_BACKEND=neo4j
```

When using Docker Compose, Neo4j is automatically available. Set `STORAGE_BACKEND=neo4j` in your `.env` file or as an environment variable.

### Neo4j Setup

1. **Run migrations** (if using Neo4j directly):

   ```bash
   # Connect to Neo4j browser at http://localhost:7474
   # Or use cypher-shell
   cypher-shell -u neo4j -p password < migrations/001_initial_schema.cypher
   ```

2. **Access Neo4j Browser**:
   - URL: `http://localhost:7474`
   - Default credentials: `neo4j` / `password` (change via `NEO4J_PASSWORD` env var)

### Querying Neo4j

Once resumes are loaded via the `/resumes` endpoint, you can query the graph database directly using Cypher queries.

#### Basic Queries

**Get all resumes:**

```cypher
MATCH (r:Resume)
RETURN r.resume_id, r.full_name, r.email, r.years_experience_total
LIMIT 10
```

```text
+-------------------------------------------------------------------------------------------------------------------+
| r.resume_id                        | r.full_name          | r.email                    | r.years_experience_total |
+-------------------------------------------------------------------------------------------------------------------+
| "aecc5b1ee2eeb102d0194fecc22167cb" | "Alina Began"        | "alina.began@gmail.com"    | 2                        |
| "382601711f3502457998d25b7daba82b" | "Thi Schump"         | "thi.schump@gmail.com"     | 3                        |
| "becef2d5501de038bb78bf29cd77a8d7" | "Thom Wilson"        | "email@email.com"          | 4                        |
| "de221e5b0d50133a68c2ccedbe0e7ecd" | "Paul CALIARI"       | "pcali@email.com"          | 5                        |
| "6dd55c2b0a451f90b182a57ae963eb42" | "Lakshmi Banitt"     | "lakshmi.banitt@gmail.com" | 1                        |
| "a816597e0fa0cae2b3e51ab7eb77cbd7" | "Eugene Poluiakhtov" | "epguitars@yahoo.com"      | 3                        |
+-------------------------------------------------------------------------------------------------------------------+
```

**Get a specific resume with all skills:**

```cypher
MATCH (r:Resume {resume_id: 'your-resume-id'})-[:HAS_SKILL]->(s:Skill)
RETURN r, collect(s) as skills
```

**Find resumes by skill:**

```cypher
MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
WHERE toLower(s.name) CONTAINS toLower('python')
RETURN r.full_name, r.email, s.name as skill, s.years_used
ORDER BY s.years_used DESC
```

**Find resumes with multiple specific skills:**

```cypher
MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
WHERE s.name IN ['Python', 'Docker', 'Kubernetes']
WITH r, collect(DISTINCT s.name) as skills
WHERE size(skills) >= 2
RETURN r.full_name, r.email, skills
```

**Search resumes by name:**

```cypher
MATCH (r:Resume)
WHERE toLower(r.full_name) CONTAINS toLower('john')
RETURN r.full_name, r.email, r.phone
```

**Find most common skills:**

```cypher
MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
RETURN s.name as skill, count(r) as resume_count
ORDER BY resume_count DESC
LIMIT 20
```

**Find candidates with experience in a skill:**

```cypher
MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
WHERE s.name = 'Python' AND s.years_used >= 3
RETURN r.full_name, r.email, s.years_used
ORDER BY s.years_used DESC
```

#### Advanced Queries

**Find resumes matching multiple skills with years of experience:**

```cypher
MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
WHERE s.name IN ['Python', 'Docker'] AND s.years_used >= 2
WITH r, collect({skill: s.name, years: s.years_used}) as skill_details
WHERE size(skill_details) = 2
RETURN r.full_name, r.email, skill_details
```

**Find candidates with similar skill sets:**

```cypher
MATCH (r1:Resume)-[:HAS_SKILL]->(s:Skill)<-[:HAS_SKILL]-(r2:Resume)
WHERE r1.resume_id <> r2.resume_id
WITH r1, r2, count(DISTINCT s) as common_skills
WHERE common_skills >= 3
RETURN r1.full_name as candidate1, r2.full_name as candidate2, common_skills
ORDER BY common_skills DESC
LIMIT 10
```

**Get resume statistics:**

```cypher
MATCH (r:Resume)
OPTIONAL MATCH (r)-[:HAS_SKILL]->(s:Skill)
RETURN
  count(DISTINCT r) as total_resumes,
  count(DISTINCT s) as total_skills,
  avg(r.years_experience_total) as avg_years_experience,
  max(r.years_experience_total) as max_years_experience
```

**Find top candidates by total experience:**

```cypher
MATCH (r:Resume)
WHERE r.years_experience_total IS NOT NULL
RETURN r.full_name, r.email, r.years_experience_total,
       [(r)-[:HAS_SKILL]->(s:Skill) | s.name] as skills
ORDER BY r.years_experience_total DESC
LIMIT 10
```

#### Using the Neo4j Browser

1. Start the application with `STORAGE_BACKEND=neo4j`
2. Load resumes via `GET /resumes`
3. Open Neo4j Browser at `http://localhost:7474`
4. Login with credentials (default: `neo4j` / `password`)
5. Run any of the queries above in the query editor

#### Programmatic Access

You can also query Neo4j programmatically using the Python driver:

```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))

with driver.session() as session:
    result = session.run("""
        MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
        WHERE s.name = 'Python'
        RETURN r.full_name, s.years_used
    """)

    for record in result:
        print(f"{record['r.full_name']}: {record['s.years_used']} years")
```

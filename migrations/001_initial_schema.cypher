// Neo4j Schema Migration
// This migration sets up the initial schema for storing resumes and skills

// Create unique constraint on resume_id to ensure no duplicates
CREATE CONSTRAINT resume_id_unique IF NOT EXISTS
FOR (r:Resume) REQUIRE r.resume_id IS UNIQUE;

// Create index on skill names for faster searches
CREATE INDEX skill_name_index IF NOT EXISTS
FOR (s:Skill) ON (s.name);

// Create index on full_name for faster name searches
CREATE INDEX resume_name_index IF NOT EXISTS
FOR (r:Resume) ON (r.full_name);

// Create index on email for faster email lookups
CREATE INDEX resume_email_index IF NOT EXISTS
FOR (r:Resume) ON (r.email);

// Note: The HAS_SKILL relationship is created automatically when resumes are stored
// Structure:
//   (Resume)-[:HAS_SKILL]->(Skill)
//
// Resume nodes contain:
//   - resume_id (unique)
//   - file_name
//   - full_name
//   - email
//   - phone
//   - years_experience_total
//   - education
//   - languages
//   - summary_text
//   - projects (JSON string)
//
// Skill nodes contain:
//   - name (indexed)
//   - years_used


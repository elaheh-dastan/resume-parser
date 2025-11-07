from typing import Dict, Optional, List
import json
import os
from .base_storage_service import BaseStorageService

try:
    from neo4j import GraphDatabase
except ImportError:
    GraphDatabase = None


class Neo4jStorageService(BaseStorageService):
    """Service for managing resume storage in Neo4j graph database."""
    
    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize Neo4j storage service.
        
        Args:
            uri: Neo4j connection URI (default: from env NEO4J_URI or 'bolt://localhost:7687')
            user: Neo4j username (default: from env NEO4J_USER or 'neo4j')
            password: Neo4j password (default: from env NEO4J_PASSWORD or 'password')
        """
        if GraphDatabase is None:
            raise ImportError(
                "neo4j package is required. Install it with: pip install neo4j"
            )
        
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.getenv("NEO4J_USER", "neo4j")
        self.password = password or os.getenv("NEO4J_PASSWORD", "password")
        
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self._create_constraints()
    
    def _create_constraints(self):
        """Create unique constraints and indexes for better performance."""
        with self.driver.session() as session:
            try:
                # Create unique constraint on resume_id
                session.run("""
                    CREATE CONSTRAINT resume_id_unique IF NOT EXISTS
                    FOR (r:Resume) REQUIRE r.resume_id IS UNIQUE
                """)
            except Exception:
                # Constraint might already exist, ignore
                pass
            
            try:
                # Create index on skill names for faster searches
                session.run("""
                    CREATE INDEX skill_name_index IF NOT EXISTS
                    FOR (s:Skill) ON (s.name)
                """)
            except Exception:
                # Index might already exist, ignore
                pass
            
            try:
                # Create index on full_name for faster name searches
                session.run("""
                    CREATE INDEX resume_name_index IF NOT EXISTS
                    FOR (r:Resume) ON (r.full_name)
                """)
            except Exception:
                # Index might already exist, ignore
                pass
            
            try:
                # Create index on email for faster email lookups
                session.run("""
                    CREATE INDEX resume_email_index IF NOT EXISTS
                    FOR (r:Resume) ON (r.email)
                """)
            except Exception:
                # Index might already exist, ignore
                pass
    
    def _close(self):
        """Close the Neo4j driver connection."""
        if self.driver:
            self.driver.close()
    
    def __del__(self):
        """Cleanup on deletion."""
        self._close()
    
    def get(self, resume_id: str) -> Optional[Dict]:
        """Get a resume from Neo4j by ID."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (r:Resume {resume_id: $resume_id})
                OPTIONAL MATCH (r)-[:HAS_SKILL]->(s:Skill)
                WITH r, collect(s) as skills
                RETURN r, skills
            """, resume_id=resume_id)
            
            record = result.single()
            if not record:
                return None
            
            resume_node = record["r"]
            skill_nodes = record["skills"]
            
            # Reconstruct resume data
            resume_data = dict(resume_node)
            
            # Reconstruct skills list
            skills = []
            for skill_node in skill_nodes:
                if skill_node:
                    skills.append({
                        "name": skill_node.get("name"),
                        "years_used": skill_node.get("years_used")
                    })
            resume_data["skills"] = skills
            
            # Parse projects if it's a JSON string
            if isinstance(resume_data.get("projects"), str):
                try:
                    resume_data["projects"] = json.loads(resume_data["projects"])
                except:
                    resume_data["projects"] = []
            
            return resume_data
    
    def set(self, resume_id: str, resume_data: Dict) -> None:
        """Store a resume in Neo4j."""
        with self.driver.session() as session:
            # Store resume as a node with all properties
            resume_props = {
                "resume_id": resume_data.get("resume_id"),
                "file_name": resume_data.get("file_name"),
                "full_name": resume_data.get("full_name"),
                "email": resume_data.get("email"),
                "phone": resume_data.get("phone"),
                "years_experience_total": resume_data.get("years_experience_total"),
                "education": resume_data.get("education"),
                "languages": resume_data.get("languages"),
                "summary_text": resume_data.get("summary_text"),
                "projects": json.dumps(resume_data.get("projects", [])) if resume_data.get("projects") else None
            }
            
            # Create or update Resume node
            session.run("""
                MERGE (r:Resume {resume_id: $resume_id})
                SET r += $props
            """, resume_id=resume_id, props=resume_props)
            
            # Handle skills - create Skill nodes and relationships
            # First, remove existing skill relationships
            session.run("""
                MATCH (r:Resume {resume_id: $resume_id})-[rel:HAS_SKILL]->(s:Skill)
                DELETE rel
            """, resume_id=resume_id)
            
            # Create new skill nodes and relationships
            skills = resume_data.get("skills", [])
            for skill in skills:
                skill_name = skill.get("name")
                years_used = skill.get("years_used")
                
                if skill_name:
                    # Create or merge skill node
                    session.run("""
                        MERGE (s:Skill {name: $name})
                        SET s.years_used = $years_used
                    """, name=skill_name, years_used=years_used)
                    
                    # Create relationship
                    session.run("""
                        MATCH (r:Resume {resume_id: $resume_id})
                        MATCH (s:Skill {name: $name})
                        MERGE (r)-[:HAS_SKILL]->(s)
                    """, resume_id=resume_id, name=skill_name)
    
    def clear(self) -> None:
        """Clear all stored resumes from Neo4j."""
        with self.driver.session() as session:
            # Delete all Resume nodes and their relationships
            # Skills will remain but can be cleaned up separately if needed
            session.run("MATCH (r:Resume) DETACH DELETE r")
    
    def get_all(self) -> Dict[str, Dict]:
        """Get all stored resumes from Neo4j."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (r:Resume)
                OPTIONAL MATCH (r)-[:HAS_SKILL]->(s:Skill)
                WITH r, collect(s) as skills
                RETURN r, skills
            """)
            
            resumes = {}
            for record in result:
                resume_node = record["r"]
                skill_nodes = record["skills"]
                
                resume_data = dict(resume_node)
                
                # Reconstruct skills list
                skills = []
                for skill_node in skill_nodes:
                    if skill_node:
                        skills.append({
                            "name": skill_node.get("name"),
                            "years_used": skill_node.get("years_used")
                        })
                
                resume_data["skills"] = skills
                
                # Parse projects if it's a JSON string
                if isinstance(resume_data.get("projects"), str):
                    try:
                        resume_data["projects"] = json.loads(resume_data["projects"])
                    except:
                        resume_data["projects"] = []
                
                resume_id = resume_data.get("resume_id")
                if resume_id:
                    resumes[resume_id] = resume_data
            
            return resumes
    
    def search_by_skill(self, skill_name: str) -> List[Dict]:
        """Search resumes by skill name."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (r:Resume)-[:HAS_SKILL]->(s:Skill)
                WHERE toLower(s.name) CONTAINS toLower($skill_name)
                OPTIONAL MATCH (r)-[:HAS_SKILL]->(all_skills:Skill)
                WITH r, collect(DISTINCT all_skills) as skills
                RETURN r, skills
            """, skill_name=skill_name)
            
            resumes = []
            for record in result:
                resume_node = record["r"]
                skill_nodes = record["skills"]
                
                resume_data = dict(resume_node)
                
                skills = []
                for skill_node in skill_nodes:
                    if skill_node:
                        skills.append({
                            "name": skill_node.get("name"),
                            "years_used": skill_node.get("years_used")
                        })
                
                resume_data["skills"] = skills
                
                if isinstance(resume_data.get("projects"), str):
                    try:
                        resume_data["projects"] = json.loads(resume_data["projects"])
                    except:
                        resume_data["projects"] = []
                
                resumes.append(resume_data)
            
            return resumes
    
    def search_by_name(self, name: str) -> List[Dict]:
        """Search resumes by full name."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (r:Resume)
                WHERE toLower(r.full_name) CONTAINS toLower($name)
                OPTIONAL MATCH (r)-[:HAS_SKILL]->(s:Skill)
                WITH r, collect(s) as skills
                RETURN r, skills
            """, name=name)
            
            resumes = []
            for record in result:
                resume_node = record["r"]
                skill_nodes = record["skills"]
                
                resume_data = dict(resume_node)
                
                skills = []
                for skill_node in skill_nodes:
                    if skill_node:
                        skills.append({
                            "name": skill_node.get("name"),
                            "years_used": skill_node.get("years_used")
                        })
                
                resume_data["skills"] = skills
                
                if isinstance(resume_data.get("projects"), str):
                    try:
                        resume_data["projects"] = json.loads(resume_data["projects"])
                    except:
                        resume_data["projects"] = []
                
                resumes.append(resume_data)
            
            return resumes


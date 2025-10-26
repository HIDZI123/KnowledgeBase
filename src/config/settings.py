import os
import yaml
from pathlib import Path
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent.parent
#print(PROJECT_ROOT)

class RepoConfig(BaseModel):
    """Config of Single Github Repo"""
    owner : str
    repo: str
    enabled : bool
    
class ScrapingConfig(BaseModel):
    interval_hours : int = 1
    max_relases_per_run : int = 5
    breaking_change_keywords : List[str]
    
class EmbeddingConfig(BaseModel):
    """Config for text Embedding"""
    chunk_size: int = 1000
    chunk_overlap: int = 200
    strategy: str = "by_section" # or "fixed_size"
    
class ChromaDBConfig(BaseModel):
    """Config for ChromaDB"""
    collection_prefix: str = "releases"
    distance_prefix : str = "cosine" # or: cosine, l2, ip
    n_results: int = 5

class RAGConfig(BaseModel):
    """Config for Rag Model"""
    top_k : int = 5,
    min_similarity_score: float = 0.5
    temperature : float = 0.3
    max_token: int = 1000
    
class Settings(BaseModel):
    """Main Application Settings"""
    
    #File Paths
    project_root : Path = PROJECT_ROOT
    config_file : Path = PROJECT_ROOT / "config.yaml"
    chroma_persist_dir : Path = Field(default_factory=lambda: Path(os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db")))
    log_file : Path = Field(default_factory=lambda: Path(os.getenv("LOG_FILE", "./data/logs/app.log")))
    
    # Ollama settings
    ollama_base_url: str = Field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    ollama_embedding_model: str = Field(default_factory=lambda: os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"))
    ollama_llm_model: str = Field(default_factory=lambda: os.getenv("OLLAMA_LLM_MODEL", "llama3.2"))
    
    # API settings
    api_host: str = Field(default_factory=lambda: os.getenv("API_HOST", "0.0.0.0"))
    api_port: int = Field(default_factory=lambda: int(os.getenv("API_PORT", "8000")))
    
    # GitHub token (optional, for higher rate limits)
    github_token: Optional[str] = Field(default_factory=lambda: os.getenv("GITHUB_TOKEN"))
    
    # Logging
    log_level: str = Field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    
    # Loaded from config.yaml
    target_repos: List[RepoConfig] = []
    scraping: ScrapingConfig = ScrapingConfig(breaking_change_keywords=[])
    embeddings: EmbeddingConfig = EmbeddingConfig()
    chromadb: ChromaDBConfig = ChromaDBConfig()
    rag: RAGConfig = RAGConfig()
    
    model_config = {
        "arbitrary_types_allowed": True
    }
        
    @classmethod
    def load(cls) -> "Settings":
        """Load settings from Yaml and env"""
        
        settings = cls()
        
        #Load Yaml Config
        if settings.config_file.exists():
            with open(settings.config_file, 'r') as f:
                config_data = yaml.safe_load(f)
            
            #Parse nested Config
            if 'target_repos' in config_data:
                settings.target_repos = [
                    RepoConfig(**repo) for repo in config_data['target_repos']
                ]
                
            if 'scraping' in config_data:
                settings.scraping = ScrapingConfig(**config_data['scraping'])
            
            if 'embedding' in config_data:
                settings.scraping = EmbeddingConfig(**config_data['embedding'])
            
            if 'chromadb' in config_data:
                settings.scraping = ChromaDBConfig(**config_data['chromadb'])
            
            if 'rag' in config_data:
                settings.rag = RAGConfig(**config_data['rag'])
            
        
        #Ensure DB exists
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        settings.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        return settings
    
settings = Settings.load()

#Comon functions
def get_enabled_repos() -> List[RepoConfig]:
    return [repo for repo in settings.target_repos if repo.enabled]

def get_collection_name(package_name: str) -> str:
    safe_name = package_name.replace("/", "_").replace(".", "_")
    return f"{settings.chromadb.collection_prefix}{safe_name}"

if __name__ == "__main__":
    # Test configuration loading
    print("=== Configuration Loaded Successfully ===")
    print(f"Project Root: {settings.project_root}")
    print(f"Ollama URL: {settings.ollama_base_url}")
    print(f"Embedding Model: {settings.ollama_embedding_model}")
    print(f"LLM Model: {settings.ollama_llm_model}")
    print(f"ChromaDB Path: {settings.chroma_persist_dir}")
    print(f"\nMonitoring {len(settings.target_repos)} repositories:")
    for repo in settings.target_repos:
        status = "✓" if repo.enabled else "✗"
        print(f"  {status} {repo.owner}/{repo.repo}")
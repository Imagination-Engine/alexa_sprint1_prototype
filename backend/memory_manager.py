# imagination_canvas/backend/memory_manager.py
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
# OR better yet, just clean up imports
from pinecone import Pinecone, PodSpec
from py2neo import Graph, Node, Relationship
from sentence_transformers import SentenceTransformer
import uuid

load_dotenv()

# --- Configuration ---
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENVIRONMENT = os.getenv("PINECONE_ENVIRONMENT")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "imagination-canvas")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

class MemoryManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(MemoryManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        print("Initializing MemoryManager...")
        self.pinecone_client: Optional[Pinecone] = None
        self.pinecone_index: Optional[Any] = None
        self.neo4j_graph: Optional[Graph] = None
        self.embedding_model: Optional[SentenceTransformer] = None

        # Initialize Embedding Model
        try:
            self.embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            print(f"Loaded embedding model: {EMBEDDING_MODEL_NAME}")
        except Exception as e:
            print(f"Error loading embedding model: {e}")

        # Initialize Pinecone
        if PINECONE_API_KEY and PINECONE_ENVIRONMENT and self.embedding_model:
            try:
                self.pinecone_client = Pinecone(api_key=PINECONE_API_KEY, environment=PINECONE_ENVIRONMENT)
                
                # Check if index exists, create if not
                if PINECONE_INDEX_NAME not in self.pinecone_client.list_indexes().names():
                    print(f"Creating Pinecone index: {PINECONE_INDEX_NAME}")
                    self.pinecone_client.create_index(
                        name=PINECONE_INDEX_NAME,
                        dimension=self.embedding_model.get_sentence_embedding_dimension(),
                        metric="cosine",
                        spec=PodSpec(environment=PINECONE_ENVIRONMENT) # Use PodSpec for serverless
                    )
                self.pinecone_index = self.pinecone_client.Index(PINECONE_INDEX_NAME)
                print(f"Connected to Pinecone index: {PINECONE_INDEX_NAME}")
            except Exception as e:
                print(f"Error initializing Pinecone: {e}")
        else:
            print("Pinecone environment variables or embedding model not fully configured. Pinecone will be inactive.")

        # Initialize Neo4j
        try:
            self.neo4j_graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
            # Test connection
            self.neo4j_graph.run("RETURN 1")
            print("Connected to Neo4j Knowledge Graph.")
        except Exception as e:
            print(f"Error connecting to Neo4j: {e}. Is the Docker container running?")
        
        self._initialized = True

    # --- Vector Database Methods (Pinecone) ---
    def _generate_embedding(self, text: str) -> List[float]:
        if not self.embedding_model:
            raise RuntimeError("Embedding model not loaded.")
        return self.embedding_model.encode(text).tolist()

    async def add_block_to_memory(self, block_id: str, content: str, metadata: Dict[str, Any]):
        if not self.pinecone_index:
            print("Pinecone is not active. Skipping vector memory addition.")
            return

        print(f"Adding block {block_id} to vector memory...")
        try:
            embedding = self._generate_embedding(content)
            self.pinecone_index.upsert(
                vectors=[
                    {
                        "id": block_id,
                        "values": embedding,
                        "metadata": metadata,
                    }
                ]
            )
            print(f"Block {block_id} added to Pinecone.")
        except Exception as e:
            print(f"Error adding block {block_id} to Pinecone: {e}")

    async def query_vector_memory(self, query: str, top_k: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not self.pinecone_index:
            print("Pinecone is not active. Skipping vector memory query.")
            return []
        
        print(f"Querying vector memory for: {query}")
        try:
            query_embedding = self._generate_embedding(query)
            results = self.pinecone_index.query(
                vector=query_embedding,
                top_k=top_k,
                filter=filters,
                include_metadata=True
            )
            return results.matches
        except Exception as e:
            print(f"Error querying Pinecone: {e}")
            return []

    # --- Knowledge Graph Methods (Neo4j) ---
    async def add_entity_relationship(self, 
                                      entity1_name: str, 
                                      entity1_type: str, 
                                      relationship_type: str, 
                                      entity2_name: str, 
                                      entity2_type: str,
                                      properties: Optional[Dict[str, Any]] = None):
        if not self.neo4j_graph:
            print("Neo4j is not active. Skipping knowledge graph addition.")
            return

        print(f"Adding relationship: ({entity1_name}:{entity1_type}) -[{relationship_type}]-> ({entity2_name}:{entity2_type})")
        try:
            tx = self.neo4j_graph.begin()
            
            node1 = Node(entity1_type, name=entity1_name)
            node2 = Node(entity2_type, name=entity2_name)
            
            # Merge nodes to create if not exists, otherwise retrieve
            tx.merge(node1, entity1_type, "name")
            tx.merge(node2, entity2_type, "name")

            # Create relationship
            rel = Relationship(node1, relationship_type, node2, **(properties or {}))
            tx.create(rel)
            tx.commit()
            print("Relationship added to Neo4j.")
        except Exception as e:
            print(f"Error adding relationship to Neo4j: {e}")

    async def query_knowledge_graph(self, query_cypber: str) -> List[Dict[str, Any]]:
        if not self.neo4j_graph:
            print("Neo4j is not active. Skipping knowledge graph query.")
            return []
        
        print(f"Querying knowledge graph with Cypher: {query_cypber}")
        try:
            results = self.neo4j_graph.run(query_cypber).data()
            return results
        except Exception as e:
            print(f"Error querying Neo4j: {e}")
            return []

# Singleton instance for easy access
memory_manager = MemoryManager()

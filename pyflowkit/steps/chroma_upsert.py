"""Chroma vector database integration step implementation."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import Field

from pyflowkit.engine.step import Step, StepConfig


class ChromaUpsertStepConfig(StepConfig):
    """Configuration for Chroma vector database step."""
    
    # Database configuration
    collection_name: str = Field(..., description="Name of the Chroma collection")
    persist_directory: str = Field("./chroma_db", description="Directory to persist the database")
    
    # Data configuration
    text_column: str = Field("text", description="Column containing text to embed")
    embedding_column: Optional[str] = Field(None, description="Column containing pre-computed embeddings")
    id_column: Optional[str] = Field(None, description="Column containing document IDs")
    metadata_columns: Optional[List[str]] = Field(None, description="Columns to include as metadata")
    
    # Embedding configuration
    embedding_model: str = Field("sentence-transformers/all-MiniLM-L6-v2", description="Embedding model to use")
    embedding_function: Optional[str] = Field(None, description="Custom embedding function")
    
    # Operation configuration
    operation: str = Field("upsert", description="Operation to perform (upsert, query, delete)")
    batch_size: int = Field(100, description="Batch size for processing")
    
    # Query configuration (for query operations)
    query_texts: Optional[List[str]] = Field(None, description="Texts to query for")
    n_results: int = Field(10, description="Number of results to return for queries")
    where: Optional[Dict[str, Any]] = Field(None, description="Metadata filter for queries")
    include: List[str] = Field(["documents", "metadatas", "distances"], description="What to include in results")


class ChromaUpsertStep(Step[ChromaUpsertStepConfig]):
    """Step for interacting with Chroma vector database.
    
    This step can:
    - Create and manage Chroma collections
    - Upsert documents with embeddings
    - Query for similar documents
    - Delete documents by ID or filter
    - Handle both pre-computed and generated embeddings
    
    Example configuration:
    ```toml
    [[steps]]
    id = "store_embeddings"
    type = "chroma_upsert"
    config = {
        collection_name = "documents",
        persist_directory = "./chroma_db",
        text_column = "content",
        metadata_columns = ["title", "author", "source"],
        embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
    }
    ```
    
    Note: This is a skeleton implementation. In a real implementation,
    you would need to install the chromadb library.
    """

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Chroma vector database step.
        
        Args:
            inputs: Inputs from upstream steps
            
        Returns:
            Dictionary containing:
            - operation: Operation that was performed
            - processed_count: Number of items processed
            - collection_info: Information about the collection
            - results: Query results (for query operations)
        """
        # Initialize Chroma client and collection
        client, collection = self._initialize_chroma()
        
        # Collect input data
        data = self._collect_input_data(inputs)
        
        if self.config.operation == "upsert":
            return self._perform_upsert(collection, data)
        elif self.config.operation == "query":
            return self._perform_query(collection, data)
        elif self.config.operation == "delete":
            return self._perform_delete(collection, data)
        else:
            raise ValueError(f"Unsupported operation: {self.config.operation}")

    def _initialize_chroma(self):
        """Initialize Chroma client and collection (skeleton implementation)."""
        # Skeleton implementation - returns mock objects
        
        # Real implementation would look like:
        # import chromadb
        # from chromadb.config import Settings
        # 
        # # Initialize client
        # client = chromadb.PersistentClient(
        #     path=self.config.persist_directory,
        #     settings=Settings(anonymized_telemetry=False)
        # )
        # 
        # # Get or create collection
        # if self.config.embedding_function:
        #     # Use custom embedding function
        #     embedding_function = self._get_embedding_function()
        # else:
        #     # Use default embedding function
        #     from chromadb.utils import embedding_functions
        #     embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
        #         model_name=self.config.embedding_model
        #     )
        # 
        # collection = client.get_or_create_collection(
        #     name=self.config.collection_name,
        #     embedding_function=embedding_function
        # )
        # 
        # return client, collection
        
        # Mock implementation
        class MockCollection:
            def add(self, ids, documents, metadatas=None, embeddings=None):
                return {"processed": len(ids)}
            
            def upsert(self, ids, documents, metadatas=None, embeddings=None):
                return {"processed": len(ids)}
            
            def query(self, query_texts=None, n_results=10, where=None, include=None):
                return {
                    "ids": [["doc1", "doc2"]],
                    "documents": [["Sample document 1", "Sample document 2"]],
                    "metadatas": [[{"source": "test"}, {"source": "test"}]],
                    "distances": [[0.1, 0.2]],
                }
            
            def delete(self, ids=None, where=None):
                return {"deleted": len(ids) if ids else 1}
            
            def count(self):
                return 100
        
        return None, MockCollection()

    def _collect_input_data(self, inputs: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Collect input data from upstream steps."""
        data = []
        
        for step_id, step_output in inputs.items():
            if isinstance(step_output, dict) and 'data' in step_output:
                step_data = step_output['data']
                if isinstance(step_data, list):
                    data.extend(step_data)
        
        return data

    def _perform_upsert(self, collection, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perform upsert operation on the collection."""
        if not data:
            return {
                "operation": "upsert",
                "processed_count": 0,
                "message": "No data to upsert"
            }
        
        processed_count = 0
        
        # Process data in batches
        for i in range(0, len(data), self.config.batch_size):
            batch = data[i:i + self.config.batch_size]
            
            # Prepare batch data
            ids = []
            documents = []
            metadatas = []
            embeddings = []
            
            for idx, item in enumerate(batch):
                # Generate ID if not provided
                if self.config.id_column and self.config.id_column in item:
                    doc_id = str(item[self.config.id_column])
                else:
                    doc_id = f"doc_{i + idx}_{hash(str(item)) % 10000}"
                
                ids.append(doc_id)
                
                # Extract text
                if self.config.text_column in item:
                    documents.append(str(item[self.config.text_column]))
                else:
                    documents.append("")
                
                # Extract metadata
                metadata = {}
                if self.config.metadata_columns:
                    for col in self.config.metadata_columns:
                        if col in item:
                            metadata[col] = item[col]
                metadatas.append(metadata)
                
                # Extract embeddings if provided
                if self.config.embedding_column and self.config.embedding_column in item:
                    embeddings.append(item[self.config.embedding_column])
            
            # Upsert batch
            try:
                if embeddings:
                    collection.upsert(
                        ids=ids,
                        documents=documents,
                        metadatas=metadatas,
                        embeddings=embeddings
                    )
                else:
                    collection.upsert(
                        ids=ids,
                        documents=documents,
                        metadatas=metadatas
                    )
                
                processed_count += len(batch)
                
            except Exception as e:
                raise Exception(f"Failed to upsert batch: {e}")
        
        return {
            "operation": "upsert",
            "processed_count": processed_count,
            "collection_info": {
                "name": self.config.collection_name,
                "total_count": collection.count(),
            }
        }

    def _perform_query(self, collection, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perform query operation on the collection."""
        query_texts = []
        
        # Determine what to query
        if self.config.query_texts:
            query_texts = self.config.query_texts
        elif data:
            # Use text from input data
            for item in data:
                if self.config.text_column in item:
                    query_texts.append(str(item[self.config.text_column]))
        
        if not query_texts:
            return {
                "operation": "query",
                "results": [],
                "message": "No query texts provided"
            }
        
        try:
            results = collection.query(
                query_texts=query_texts,
                n_results=self.config.n_results,
                where=self.config.where,
                include=self.config.include
            )
            
            return {
                "operation": "query",
                "results": results,
                "query_count": len(query_texts),
            }
            
        except Exception as e:
            raise Exception(f"Failed to query collection: {e}")

    def _perform_delete(self, collection, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perform delete operation on the collection."""
        if not data:
            return {
                "operation": "delete",
                "deleted_count": 0,
                "message": "No data provided for deletion"
            }
        
        # Extract IDs to delete
        ids_to_delete = []
        
        for item in data:
            if self.config.id_column and self.config.id_column in item:
                ids_to_delete.append(str(item[self.config.id_column]))
        
        if not ids_to_delete:
            return {
                "operation": "delete",
                "deleted_count": 0,
                "message": "No valid IDs found for deletion"
            }
        
        try:
            result = collection.delete(ids=ids_to_delete)
            
            return {
                "operation": "delete",
                "deleted_count": len(ids_to_delete),
                "collection_info": {
                    "name": self.config.collection_name,
                    "total_count": collection.count(),
                }
            }
            
        except Exception as e:
            raise Exception(f"Failed to delete from collection: {e}")

    def _get_embedding_function(self):
        """Get custom embedding function (skeleton implementation)."""
        # This would implement custom embedding functions
        # based on the config.embedding_function parameter
        pass

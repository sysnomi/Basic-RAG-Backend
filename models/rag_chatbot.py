from typing import Dict, List, Any, Optional, Iterator
from services.vector_store import VectorStore
from services.llm_service import LLMService
from services.conversation_manager import ConversationManager
from utils.logger import setup_logger

logger = setup_logger(__name__)

class RAGChatbot:
    def __init__(self):
        """Initialize RAG Chatbot with all services"""
        try:
            self.vector_store = VectorStore()
            self.llm_service = LLMService()
            self.conversation_manager = ConversationManager()
            
            logger.info("RAG Chatbot initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize RAG Chatbot: {str(e)}")
            raise
    
    def add_document(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Add document to vector store"""
        try:
            return self.vector_store.add_document(text, metadata)
        except Exception as e:
            logger.error(f"Error adding document: {str(e)}")
            raise
    
    def add_documents_batch(self, documents: List[str], metadatas: Optional[List[Dict[str, Any]]] = None) -> List[str]:
        """Add multiple documents to vector store"""
        try:
            return self.vector_store.add_documents_batch(documents, metadatas)
        except Exception as e:
            logger.error(f"Error adding documents batch: {str(e)}")
            raise
    
    def retrieve_documents(self, query: str, n_results: int = None) -> Dict[str, List]:
        """Retrieve relevant documents"""
        try:
            return self.vector_store.retrieve_documents(query, n_results)
        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}")
            return {'documents': [], 'metadatas': [], 'distances': []}
    
    def chat(self, query: str, conversation_id: str = None, n_results: int = None) -> Dict[str, Any]:
        """Main chat function with source URLs"""
        try:
            # Get or create conversation
            conversation_id = self.conversation_manager.get_or_create_conversation(conversation_id)
            
            # Retrieve relevant documents
            retrieved_docs = self.retrieve_documents(query, n_results)
            
            # Get conversation history
            conversation_history = self.conversation_manager.get_conversation_history(conversation_id)
            
            # Generate response with metadata for source URLs
            response = self.llm_service.generate_response(
                query,
                retrieved_docs['documents'],
                retrieved_docs.get('metadatas', []),  # Pass metadata
                conversation_history
            )
            
            # Update conversation history
            self.conversation_manager.add_message(conversation_id, "user", query)
            self.conversation_manager.add_message(conversation_id, "assistant", response)
            
            logger.info(f"Processed chat for conversation: {conversation_id}")
            
            # Extract source URLs
            source_urls = []
            try:
                source_urls = self.llm_service._extract_source_urls(retrieved_docs.get('metadatas', []))
            except Exception as e:
                logger.warning(f"Error extracting source URLs: {str(e)}")
            
            return {
                'response': response,
                'conversation_id': conversation_id,
                'retrieved_docs_count': len(retrieved_docs['documents']),
                'context_used': retrieved_docs['documents'][:2] if retrieved_docs['documents'] else [],
                'source_urls': source_urls
            }
            
        except Exception as e:
            logger.error(f"Error in chat function: {str(e)}")
            raise

    def chat_stream(self, query: str, conversation_id: str = None, n_results: int = None) -> Iterator[Dict[str, Any]]:
        """Main chat function with streaming and source URLs"""
        try:
            # Get or create conversation
            conversation_id = self.conversation_manager.get_or_create_conversation(conversation_id)
            
            # Retrieve relevant documents
            retrieved_docs = self.retrieve_documents(query, n_results)
            
            # Get conversation history
            conversation_history = self.conversation_manager.get_conversation_history(conversation_id)
            
            # Extract source URLs
            source_urls = []
            try:
                source_urls = self.llm_service._extract_source_urls(retrieved_docs.get('metadatas', []))
            except Exception as e:
                logger.warning(f"Error extracting source URLs: {str(e)}")
            
            # Send initial metadata with source URLs
            yield {
                'type': 'metadata',
                'conversation_id': conversation_id,
                'retrieved_docs_count': len(retrieved_docs['documents']),
                'context_used': retrieved_docs['documents'][:2] if retrieved_docs['documents'] else [],
                'source_urls': source_urls
            }
            
            # Generate streaming response
            full_response = ""
            try:
                for chunk in self.llm_service.generate_streaming_response(
                    query,
                    retrieved_docs['documents'],
                    retrieved_docs.get('metadatas', []),  # Pass metadata
                    conversation_history
                ):
                    full_response += chunk
                    yield {
                        'type': 'content',
                        'content': chunk
                    }
            except Exception as e:
                logger.error(f"Error in streaming response generation: {str(e)}")
                yield {
                    'type': 'error',
                    'error': str(e)
                }
                return
            
            # Send completion signal
            yield {
                'type': 'done',
                'full_response': full_response
            }
            
            # Update conversation history
            try:
                self.conversation_manager.add_message(conversation_id, "user", query)
                self.conversation_manager.add_message(conversation_id, "assistant", full_response)
            except Exception as e:
                logger.warning(f"Error updating conversation history: {str(e)}")
            
            logger.info(f"Processed streaming chat for conversation: {conversation_id}")
            
        except Exception as e:
            logger.error(f"Error in chat_stream function: {str(e)}")
            yield {
                'type': 'error',
                'error': str(e)
            }
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get vector store collection info"""
        try:
            return self.vector_store.get_collection_info()
        except Exception as e:
            logger.error(f"Error getting collection info: {str(e)}")
            raise
    
    def get_conversation_history(self, conversation_id: str) -> Dict[str, Any]:
        """Get conversation history"""
        try:
            return self.conversation_manager.get_conversation_info(conversation_id)
        except Exception as e:
            logger.error(f"Error getting conversation history: {str(e)}")
            raise
    
    def get_all_conversations(self) -> List[str]:
        """Get all conversation IDs"""
        try:
            return self.conversation_manager.get_all_conversations()
        except Exception as e:
            logger.error(f"Error getting all conversations: {str(e)}")
            return []
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation"""
        try:
            return self.conversation_manager.delete_conversation(conversation_id)
        except Exception as e:
            logger.error(f"Error deleting conversation {conversation_id}: {str(e)}")
            return False
    
    def search_documents(self, query: str, n_results: int = 10, 
                        filter_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Advanced document search with filtering"""
        try:
            # Retrieve documents with optional filtering
            retrieved_docs = self.retrieve_documents(query, n_results)
            
            # Apply metadata filtering if specified
            if filter_metadata and retrieved_docs['metadatas']:
                filtered_docs = []
                filtered_metadatas = []
                filtered_distances = []
                
                for i, metadata in enumerate(retrieved_docs['metadatas']):
                    # Check if metadata matches all filter criteria
                    match = True
                    for key, value in filter_metadata.items():
                        if key not in metadata or metadata[key] != value:
                            match = False
                            break
                    
                    if match:
                        filtered_docs.append(retrieved_docs['documents'][i])
                        filtered_metadatas.append(metadata)
                        if i < len(retrieved_docs['distances']):
                            filtered_distances.append(retrieved_docs['distances'][i])
                
                retrieved_docs = {
                    'documents': filtered_docs,
                    'metadatas': filtered_metadatas,
                    'distances': filtered_distances
                }
            
            # Extract source URLs
            source_urls = []
            try:
                source_urls = self.llm_service._extract_source_urls(retrieved_docs.get('metadatas', []))
            except Exception as e:
                logger.warning(f"Error extracting source URLs: {str(e)}")
            
            return {
                'query': query,
                'total_results': len(retrieved_docs['documents']),
                'documents': retrieved_docs['documents'],
                'metadatas': retrieved_docs['metadatas'],
                'distances': retrieved_docs['distances'],
                'source_urls': source_urls,
                'filter_applied': filter_metadata is not None
            }
            
        except Exception as e:
            logger.error(f"Error in document search: {str(e)}")
            raise
    
    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get specific document by ID"""
        try:
            # This would require additional implementation in vector_store
            # For now, return None as placeholder
            logger.warning(f"get_document_by_id not fully implemented for doc_id: {doc_id}")
            return None
        except Exception as e:
            logger.error(f"Error getting document by ID {doc_id}: {str(e)}")
            return None
    
    def get_chat_statistics(self) -> Dict[str, Any]:
        """Get chatbot usage statistics"""
        try:
            # Get collection info
            collection_info = self.get_collection_info()
            
            # Get conversation statistics
            all_conversations = self.get_all_conversations()
            
            # Calculate total messages across all conversations
            total_messages = 0
            for conv_id in all_conversations:
                try:
                    conv_info = self.get_conversation_history(conv_id)
                    total_messages += conv_info.get('message_count', 0)
                except:
                    continue
            
            return {
                'total_documents': collection_info.get('document_count', 0),
                'total_conversations': len(all_conversations),
                'total_messages': total_messages,
                'database_path': collection_info.get('database_path', 'Unknown'),
                'collection_name': collection_info.get('collection_name', 'Unknown')
            }
            
        except Exception as e:
            logger.error(f"Error getting chat statistics: {str(e)}")
            return {
                'total_documents': 0,
                'total_conversations': 0,
                'total_messages': 0,
                'database_path': 'Unknown',
                'collection_name': 'Unknown'
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on all services"""
        health_status = {
            'overall_status': 'healthy',
            'services': {},
            'timestamp': None
        }
        
        try:
            from datetime import datetime
            health_status['timestamp'] = datetime.now().isoformat()
            
            # Check vector store
            try:
                collection_info = self.vector_store.get_collection_info()
                health_status['services']['vector_store'] = {
                    'status': 'healthy',
                    'document_count': collection_info.get('document_count', 0)
                }
            except Exception as e:
                health_status['services']['vector_store'] = {
                    'status': 'unhealthy',
                    'error': str(e)
                }
                health_status['overall_status'] = 'degraded'
            
            # Check LLM service
            try:
                api_key_valid = self.llm_service.validate_api_key()
                health_status['services']['llm_service'] = {
                    'status': 'healthy' if api_key_valid else 'unhealthy',
                    'api_key_valid': api_key_valid
                }
                if not api_key_valid:
                    health_status['overall_status'] = 'degraded'
            except Exception as e:
                health_status['services']['llm_service'] = {
                    'status': 'unhealthy',
                    'error': str(e)
                }
                health_status['overall_status'] = 'degraded'
            
            # Check conversation manager
            try:
                conversations = self.conversation_manager.get_all_conversations()
                health_status['services']['conversation_manager'] = {
                    'status': 'healthy',
                    'active_conversations': len(conversations)
                }
            except Exception as e:
                health_status['services']['conversation_manager'] = {
                    'status': 'unhealthy',
                    'error': str(e)
                }
                health_status['overall_status'] = 'degraded'
            
        except Exception as e:
            logger.error(f"Error in health check: {str(e)}")
            health_status['overall_status'] = 'unhealthy'
            health_status['error'] = str(e)
        
        return health_status
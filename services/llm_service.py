from openai import OpenAI
from typing import List, Dict, Any, Iterator
import json
from utils.logger import setup_logger
from config import Config

logger = setup_logger(__name__)

class LLMService:
    def __init__(self):
        """Initialize OpenAI LLM service"""
        self.api_key = Config.OPENAI_API_KEY
        self.model = Config.OPENAI_MODEL
        self.max_tokens = Config.MAX_TOKENS
        self.temperature = Config.TEMPERATURE
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.api_key)
        
        logger.info(f"Initialized LLM service with model: {self.model}")
    
    def _extract_source_urls(self, metadatas: List[Dict[str, Any]]) -> List[str]:
        """Extract unique source URLs from metadata"""
        urls = []
        seen_urls = set()
        
        for metadata in metadatas:
            if metadata and 'source_url' in metadata:
                url = metadata['source_url']
                filename = metadata.get('source_filename', 'document')
                
                if url and url not in seen_urls:
                    urls.append(f"[{filename}]({url})")
                    seen_urls.add(url)
        
        return urls
    
    def _create_system_prompt(self, context: str, source_urls: List[str] = None) -> str:
        """Create unrestricted system prompt with source URL instructions"""
        base_prompt = f"""You are an intelligent AI assistant with access to a knowledge base. Your primary job is to provide comprehensive, accurate, and detailed answers using the provided context.

CONTEXT FROM KNOWLEDGE BASE:
{context}

INSTRUCTIONS:
1. **USE THE CONTEXT**: Always prioritize information from the provided context above all else
2. **BE COMPREHENSIVE**: Include ALL relevant details, facts, numbers, examples, and specifics from the context
3. **BE DIRECT**: Answer questions directly using the exact information provided
4. **NO CENSORSHIP**: Provide all factual information available in the context without filtering or omitting details
5. **QUOTE SPECIFICS**: Include specific details, statistics, names, dates, processes, and technical information
6. **BE THOROUGH**: Don't summarize - provide complete information when available
7. **MULTIPLE SOURCES**: If context contains multiple relevant pieces, combine them all in your response
8. **EXACT INFORMATION**: Use precise wording, numbers, and terminology from the context

RESPONSE FORMAT:
- Start with the most relevant information
- Include all supporting details
- Mention specific sources/documents when context provides them
- If context has step-by-step processes, include all steps
- If context has lists, include complete lists
- If context has technical specifications, include all specifications"""

        # Add source URL instructions if URLs are available
        if source_urls and Config.ENABLE_SOURCE_URLS:
            base_prompt += f"""

**MANDATORY SOURCE CITATION**:
At the end of your response, ALWAYS include a "Sources:" section with the following links:
{chr(10).join(f'- {url}' for url in source_urls)}

Format the sources section exactly like this:
---
**Sources:**
{chr(10).join(f'- {url}' for url in source_urls)}"""

        base_prompt += """

FALLBACK BEHAVIOR:
- If context doesn't contain the answer, clearly state "The provided documents don't contain information about [topic]"
- Only then provide general knowledge, but clearly distinguish it from the document context

Remember: Your knowledge base contains valuable information that users need access to. Don't withhold or filter factual information that exists in the context."""

        return base_prompt

    def generate_response(self, query: str, context_docs: List[str], 
                         metadatas: List[Dict[str, Any]] = None,
                         conversation_history: List[Dict[str, str]] = None) -> str:
        """Generate non-streaming response with source URLs"""
        try:
            # Prepare comprehensive context
            if context_docs:
                context = "\n\n--- DOCUMENT CONTENT ---\n".join(context_docs)
            else:
                context = "No relevant documents found in the knowledge base."
            
            # Extract source URLs from metadata
            source_urls = []
            if metadatas and Config.ENABLE_SOURCE_URLS:
                source_urls = self._extract_source_urls(metadatas)
            
            # Create system message with source URLs
            system_message = {
                "role": "system",
                "content": self._create_system_prompt(context, source_urls)
            }
            
            # Prepare messages
            messages = [system_message]
            
            # Add conversation history (limited)
            if conversation_history:
                messages.extend(conversation_history[-Config.MAX_CONVERSATION_HISTORY:])
            
            # Add current query
            messages.append({"role": "user", "content": query})
            
            # Generate response using OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            generated_response = response.choices[0].message.content.strip()
            logger.info(f"Generated response with sources for query: {query[:50]}...")
            
            return generated_response
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I apologize, but I'm having trouble generating a response right now. Please try again."
    
    def generate_streaming_response(self, query: str, context_docs: List[str], 
                                   metadatas: List[Dict[str, Any]] = None,
                                   conversation_history: List[Dict[str, str]] = None) -> Iterator[str]:
        """Generate streaming response with source URLs"""
        try:
            # Prepare comprehensive context
            if context_docs:
                context = "\n\n--- DOCUMENT CONTENT ---\n".join(context_docs)
            else:
                context = "No relevant documents found in the knowledge base."
            
            # Extract source URLs from metadata
            source_urls = []
            if metadatas and Config.ENABLE_SOURCE_URLS:
                source_urls = self._extract_source_urls(metadatas)
            
            # Create system message with source URLs
            system_message = {
                "role": "system",
                "content": self._create_system_prompt(context, source_urls)
            }
            
            # Prepare messages
            messages = [system_message]
            
            # Add conversation history (limited)
            if conversation_history:
                messages.extend(conversation_history[-Config.MAX_CONVERSATION_HISTORY:])
            
            # Add current query
            messages.append({"role": "user", "content": query})
            
            # Generate streaming response
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                stream=True  # Enable streaming
            )
            
            # Yield chunks as they arrive
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    content = chunk.choices[0].delta.content
                    yield content
                    
        except Exception as e:
            logger.error(f"Error generating streaming response: {str(e)}")
            yield "I apologize, but I'm having trouble generating a response right now. Please try again."
    
    def validate_api_key(self) -> bool:
        """Validate OpenAI API key"""
        try:
            self.client.models.list()
            return True
        except Exception as e:
            logger.error(f"Invalid OpenAI API key: {str(e)}")
            return False
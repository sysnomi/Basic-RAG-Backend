# Conversational Query Flow (2-3 lines):

# Request hits /gpt4-spark → If session_id exists, get_conversation_history() retrieves past Q&A from database
# Conversation history gets injected into system prompt via {conversation_history} placeholder in query_with_chroma_db()
# LLM receives enhanced prompt with both current query + conversation context → generates contextually aware response → saves to database with session_id

# Key Change: Added conversation history parameter that flows from database → prompt → LLM for context-aware responses.RetryClaude can make mistakes. Please double-check responses.



import os
import json
import openai
from cryptography.fernet import Fernet
from llama_index.llms import OpenAI
from llama_index import ServiceContext, OpenAIEmbedding, Document, VectorStoreIndex
from llama_index.vector_stores import ChromaVectorStore
from llama_index.storage.storage_context import StorageContext
import chromadb

# Encryption setup (same as your up-index.py)
os.environ["ENCRYPTION_KEY"] = "TzUlAs5AkgDIx_DonjBW"
os.environ["ENCRYPTED_OPENAI_KEY"] = "b64:gAAAXJWhA596uEVGFMpYyH3OwrFxI1-JtJ7wJXhTt6-43moLZ6bg= ="

key = os.environ.get("ENCRYPTION_KEY")
cipher_suite = Fernet(key)

def decrypt_value(encrypted_value):
    if encrypted_value.startswith('b64:'):
        encrypted_value = encrypted_value[4:]
        decrypted_value = cipher_suite.decrypt(encrypted_value.encode())
        return decrypted_value.decode()

# OpenAI API Key setup
ENCRYPTED_OPENAI_API_KEY = os.getenv("ENCRYPTED_OPENAI_KEY")
DECRYPTED_OPENAI_API_KEY = decrypt_value(ENCRYPTED_OPENAI_API_KEY)
os.environ['OPENAI_API_KEY'] = DECRYPTED_OPENAI_API_KEY
openai.api_key = DECRYPTED_OPENAI_API_KEY

def create_service_context():
    llm = OpenAI(model='gpt-3.5-turbo', temperature=0)
    embed_model = OpenAIEmbedding()
    service_context = ServiceContext.from_defaults(
        llm=llm,
        embed_model=embed_model,
    )
    return service_context

def ingest_json_metadata_to_chroma(json_file_path, chroma_index_path, org_type):
    """
    Ingest JSON metadata into existing ChromaDB index
    
    Args:
        json_file_path: Path to your JSON metadata file
        chroma_index_path: Path to existing ChromaDB index
        org_type: Organization type for filtering (e.g., "Spark", "Visionet")
    """
    print(f"Loading JSON metadata from: {json_file_path}")
    
    # Load your JSON metadata
    with open(json_file_path, 'r', encoding='utf-8') as f:
        metadata_dict = json.load(f)
    
    print(f"Found {len(metadata_dict)} documents in JSON")
    
    # Create documents from JSON metadata
    documents = []
    for key, value in metadata_dict.items():
        # Create rich content for better searching
        doc_content = f"""
Document Title: {value['title']}
Document Type: {value['doc_type']}
Document Key: {key}
Created: {value.get('created_at', 'Unknown')}

Content Description: This is a {value['doc_type']} document titled "{value['title'].replace('-', ' ').replace('_', ' ')}".

Topics covered may include: {' '.join(value['title'].replace('-', ' ').replace('_', ' ').split())}

This document provides comprehensive information about {value['title'].replace('-', ' ').replace('_', ' ').lower()}.
        """.strip()
        
        # Create document with complete metadata
        doc = Document(
            text=doc_content,
            metadata={
                "title": value['title'],
                "doc_type": value['doc_type'],
                "source": value['source'],  # This is your URL!
                "document_id": value['document_id'],
                "created_at": value.get('created_at', ''),
                "type": org_type,  # For organization filtering
                "file_name": f"{value['title']}.{value['doc_type']}",  # Virtual filename
                "page_label": "1"  # Default page
            }
        )
        documents.append(doc)
        print(f"Created document: {value['title']} ({value['doc_type']})")
    
    # Connect to existing ChromaDB
    print(f"Connecting to ChromaDB at: {chroma_index_path}")
    db = chromadb.PersistentClient(path=chroma_index_path)
    chroma_collection = db.get_or_create_collection("proceduralindex")
    
    # Set up vector store and storage context
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    
    # Add documents to existing index
    print("Adding documents to ChromaDB index...")
    index = VectorStoreIndex.from_documents(
        documents, 
        storage_context=storage_context, 
        service_context=create_service_context(), 
        show_progress=True
    )
    
    print(f"Successfully ingested {len(documents)} JSON metadata documents!")
    return index

def main():
    """
    Main function to run the JSON metadata ingestion
    Modify these paths according to your setup
    """
    
    # Configuration - UPDATE THESE PATHS
    json_file_path = "your_metadata.json"  # Path to your JSON metadata file
    chroma_index_path = "chroma_vsi_plq_sl_vspl_web_spark_vid_06_24_2025"  # Your ChromaDB path
    org_type = "Spark"  # Organization type for filtering
    
    # Verify JSON file exists
    if not os.path.exists(json_file_path):
        print(f"❌ JSON file not found: {json_file_path}")
        print("Please update the json_file_path variable with the correct path to your JSON file")
        return
    
    # Verify ChromaDB path exists
    if not os.path.exists(chroma_index_path):
        print(f"❌ ChromaDB path not found: {chroma_index_path}")
        print("Please update the chroma_index_path variable with the correct path to your ChromaDB")
        return
    
    try:
        # Run the ingestion
        print("🚀 Starting JSON metadata ingestion...")
        index = ingest_json_metadata_to_chroma(json_file_path, chroma_index_path, org_type)
        print("✅ JSON metadata ingestion completed successfully!")
        
        # Test query (optional)
        print("\n🧪 Testing a sample query...")
        query_engine = index.as_query_engine()
        test_response = query_engine.query("What documents do we have about Salesforce?")
        print(f"Test response: {test_response}")
        
    except Exception as e:
        print(f"❌ Error during ingestion: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()


    
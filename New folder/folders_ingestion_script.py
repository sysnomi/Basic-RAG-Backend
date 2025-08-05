import os
import json
import openai
from cryptography.fernet import Fernet
from llama_index.llms import OpenAI
from llama_index import ServiceContext, OpenAIEmbedding, VectorStoreIndex, SimpleDirectoryReader
from llama_index.vector_stores import ChromaVectorStore
from llama_index.storage.storage_context import StorageContext
import chromadb
from pathlib import Path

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

def determine_document_type(file_path, folder_name):
    """
    Intelligently determine document type based on filename and folder
    """
    file_name = os.path.basename(file_path).lower()
    folder_name = folder_name.lower()
    
    # Case studies
    if any(term in file_name or term in folder_name for term in [
        'case_study', 'case-study', 'casestudy', 'case study', 'implementation', 'client_story'
    ]):
        return 'case_study'
    
    # White papers
    if any(term in file_name or term in folder_name for term in [
        'whitepaper', 'white_paper', 'white-paper', 'research', 'analysis', 'strategy'
    ]):
        return 'whitepaper'
    
    # eBooks
    if any(term in file_name or term in folder_name for term in [
        'ebook', 'e-book', 'guide', 'handbook', 'manual'
    ]):
        return 'ebook'
    
    # Brochures
    if any(term in file_name or term in folder_name for term in [
        'brochure', 'flyer', 'overview', 'services', 'solutions'
    ]):
        return 'brochure'
    
    # Resumes
    if any(term in file_name or term in folder_name for term in [
        'resume', 'cv', 'profile', 'leadership', 'executive', 'bio'
    ]):
        return 'resume'
    
    # Policies
    if any(term in file_name or term in folder_name for term in [
        'policy', 'procedure', 'handbook', 'hr', 'employee'
    ]):
        return 'policy'
    
    # Video transcripts
    if any(term in file_name or term in folder_name for term in [
        'transcript', 'video', 'session', 'ai.now', 'meeting'
    ]):
        return 'transcript'
    
    # Default
    return 'document'

def enhance_document_metadata(doc, file_path, folder_name, org_type):
    """
    Enhance document metadata with intelligent categorization
    """
    file_name = os.path.basename(file_path)
    doc_type = determine_document_type(file_path, folder_name)
    
    # Update metadata
    doc.metadata.update({
        "type": org_type,
        "doc_type": doc_type,
        "folder_name": folder_name,
        "file_path": file_path,
        "title": file_name.replace('.pdf', '').replace('.docx', '').replace('.txt', ''),
        "source_folder": folder_name
    })
    
    return doc

def ingest_folder_to_chroma(folder_path, chroma_index_path, org_type, folder_description=""):
    """
    Ingest a single folder into ChromaDB
    
    Args:
        folder_path: Path to folder containing documents
        chroma_index_path: Path to existing ChromaDB index
        org_type: Organization type (e.g., "Visionet", "Spark", "VSPL")
        folder_description: Optional description of folder contents
    """
    print(f"\n📁 Processing folder: {folder_path}")
    
    if not os.path.exists(folder_path):
        print(f"❌ Folder not found: {folder_path}")
        return None
    
    # Load documents from folder (recursive)
    try:
        documents = SimpleDirectoryReader(
            folder_path, 
            recursive=True,
            required_exts=[".pdf", ".docx", ".txt", ".md"]  # Supported file types
        ).load_data()
        
        if not documents:
            print(f"⚠️  No supported documents found in {folder_path}")
            return None
            
        print(f"📄 Found {len(documents)} documents")
        
    except Exception as e:
        print(f"❌ Error loading documents from {folder_path}: {str(e)}")
        return None
    
    # Enhance metadata for each document
    folder_name = os.path.basename(folder_path)
    for doc in documents:
        # Get file path from metadata if available
        file_path = doc.metadata.get('file_path', doc.metadata.get('file_name', 'unknown'))
        doc = enhance_document_metadata(doc, file_path, folder_name, org_type)
        
        # Add folder description if provided
        if folder_description:
            doc.metadata["folder_description"] = folder_description
    
    # Connect to existing ChromaDB
    print(f"🔗 Connecting to ChromaDB at: {chroma_index_path}")
    db = chromadb.PersistentClient(path=chroma_index_path)
    chroma_collection = db.get_or_create_collection("proceduralindex")
    
    # Set up vector store and storage context
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    
    # Add documents to existing index
    print("⚡ Adding documents to ChromaDB index...")
    try:
        index = VectorStoreIndex.from_documents(
            documents, 
            storage_context=storage_context, 
            service_context=create_service_context(), 
            show_progress=True
        )
        print(f"✅ Successfully ingested {len(documents)} documents from {folder_name}!")
        return index
        
    except Exception as e:
        print(f"❌ Error ingesting documents: {str(e)}")
        return None

def ingest_multiple_folders_to_chroma(folder_configs, chroma_index_path):
    """
    Ingest multiple folders into ChromaDB
    
    Args:
        folder_configs: List of dictionaries with folder configuration
        chroma_index_path: Path to existing ChromaDB index
    """
    print("🚀 Starting multi-folder ingestion to ChromaDB...")
    print(f"🎯 Target ChromaDB: {chroma_index_path}")
    
    total_processed = 0
    successful_ingestions = 0
    
    for config in folder_configs:
        folder_path = config['path']
        org_type = config['org_type']
        description = config.get('description', '')
        
        print(f"\n{'='*60}")
        print(f"Processing: {folder_path} -> {org_type}")
        print(f"{'='*60}")
        
        result = ingest_folder_to_chroma(folder_path, chroma_index_path, org_type, description)
        
        if result:
            successful_ingestions += 1
        total_processed += 1
    
    print(f"\n🎊 INGESTION SUMMARY:")
    print(f"📊 Total folders processed: {total_processed}")
    print(f"✅ Successful ingestions: {successful_ingestions}")
    print(f"❌ Failed ingestions: {total_processed - successful_ingestions}")
    print(f"🎯 ChromaDB location: {chroma_index_path}")

def main():
    """
    Main function - Configure your folders here
    """
    
    # 🔧 CONFIGURATION - UPDATE THESE PATHS AND SETTINGS
    chroma_index_path = "/home/adminuser/nomansami/update_index/us1.hostedftp.com/chroma_vsi_plq_sl_vspl_web_spark_vid_testing"
    
    # Define your folder configurations
    folder_configs = [
        {
            'path': '/home/adminuser/GenSys/Visionet_Documents',
            'org_type': 'Visionet',
            'description': 'Visionet Systems Inc. corporate documents and materials'
        },
        {
            'path': '/home/adminuser/GenSys/Systems_Documents', 
            'org_type': 'Systems',
            'description': 'Systems Limited company documentation'
        },
        {
            'path': '/home/adminuser/GenSys/PLQ_Documents',
            'org_type': 'PartnerLinQ', 
            'description': 'PartnerLinQ business documents and resources'
        },
        {
            'path': '/home/adminuser/GenSys/VSPL_Documents',
            'org_type': 'VSPL',
            'description': 'Visionet Systems Private Limited documentation'
        },
        {
            'path': '/home/adminuser/GenSys/Case_Studies',
            'org_type': 'Visionet',
            'description': 'Client case studies and implementation stories'
        },
        {
            'path': '/home/adminuser/GenSys/White_Papers',
            'org_type': 'Visionet', 
            'description': 'Research papers and industry analysis'
        },
        {
            'path': '/home/adminuser/GenSys/Leadership_Resumes',
            'org_type': 'Visionet',
            'description': 'Executive and leadership team profiles'
        },
        {
            'path': '/home/adminuser/GenSys/Video_Transcripts',
            'org_type': 'Spark',
            'description': 'AI.now video session transcripts and meeting notes'
        }
        # Add more folders as needed
    ]
    
    # Verify ChromaDB path exists
    if not os.path.exists(chroma_index_path):
        print(f"❌ ChromaDB path not found: {chroma_index_path}")
        print("Please update the chroma_index_path variable with the correct path")
        return
    
    # Show configuration before starting
    print("📋 FOLDER INGESTION CONFIGURATION:")
    print(f"🎯 ChromaDB Path: {chroma_index_path}")
    print(f"📁 Folders to process: {len(folder_configs)}")
    
    for i, config in enumerate(folder_configs, 1):
        exists = "✅" if os.path.exists(config['path']) else "❌"
        print(f"  {i}. {exists} {config['path']} -> {config['org_type']}")
    
    # Confirm before proceeding
    response = input("\n❓ Do you want to proceed with ingestion? (y/N): ")
    if response.lower() != 'y':
        print("🛑 Ingestion cancelled by user")
        return
    
    try:
        # Run the ingestion
        ingest_multiple_folders_to_chroma(folder_configs, chroma_index_path)
        print("\n🎉 All folder ingestion completed!")
        
    except Exception as e:
        print(f"\n❌ Critical error during ingestion: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()






#for single folder ingestion use this
# Same imports and setup as above...

def main():
    """
    Single folder ingestion - easier for testing
    """
    
    # 🔧 SINGLE FOLDER CONFIGURATION
    folder_path = "/home/adminuser/GenSys/Case_Studies"  # UPDATE THIS
    chroma_index_path = "/home/adminuser/nomansami/update_index/us1.hostedftp.com/chroma_vsi_plq_sl_vspl_web_spark_vid_testing"  # UPDATE THIS
    org_type = "Visionet"  # UPDATE THIS
    folder_description = "Client case studies and success stories"  # UPDATE THIS
    
    print(f"🚀 Single Folder Ingestion")
    print(f"📁 Source: {folder_path}")
    print(f"🎯 Target: {chroma_index_path}")
    print(f"🏢 Organization: {org_type}")
    
    if not os.path.exists(folder_path):
        print(f"❌ Source folder not found: {folder_path}")
        return
        
    if not os.path.exists(chroma_index_path):
        print(f"❌ ChromaDB not found: {chroma_index_path}")
        return
    
    try:
        result = ingest_folder_to_chroma(folder_path, chroma_index_path, org_type, folder_description)
        if result:
            print("🎉 Single folder ingestion completed successfully!")
        else:
            print("❌ Folder ingestion failed")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
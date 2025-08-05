import os
import json
import openai
import pandas as pd
import openpyxl
from cryptography.fernet import Fernet
from llama_index.llms import OpenAI
from llama_index import ServiceContext, OpenAIEmbedding, VectorStoreIndex, SimpleDirectoryReader, Document
from llama_index.vector_stores import ChromaVectorStore
from llama_index.storage.storage_context import StorageContext
import chromadb
from pathlib import Path

# Encryption setup (same as before)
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

def process_xlsx_file(file_path):
    """
    Convert XLSX file to searchable text format
    Returns a Document object with structured content
    """
    try:
        print(f"📊 Processing XLSX file: {os.path.basename(file_path)}")
        
        # Read Excel file
        excel_file = pd.ExcelFile(file_path)
        content_parts = []
        
        # Get file metadata
        file_name = os.path.basename(file_path)
        content_parts.append(f"Excel File: {file_name}")
        content_parts.append(f"Total Sheets: {len(excel_file.sheet_names)}")
        content_parts.append("")
        
        # Process each sheet
        for sheet_name in excel_file.sheet_names:
            try:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                if df.empty:
                    continue
                
                content_parts.append(f"=== SHEET: {sheet_name} ===")
                content_parts.append(f"Rows: {len(df)}, Columns: {len(df.columns)}")
                content_parts.append("")
                
                # Add column headers
                if not df.columns.empty:
                    content_parts.append("COLUMNS:")
                    content_parts.append(" | ".join([str(col) for col in df.columns]))
                    content_parts.append("")
                
                # Process data intelligently
                if len(df) <= 100:  # Small datasets - include all data
                    content_parts.append("DATA:")
                    for idx, row in df.iterrows():
                        row_data = []
                        for col in df.columns:
                            value = row[col]
                            if pd.notna(value):
                                row_data.append(f"{col}: {value}")
                        if row_data:
                            content_parts.append(" | ".join(row_data))
                    
                else:  # Large datasets - include summary and samples
                    content_parts.append("DATA SUMMARY:")
                    
                    # Numeric columns summary
                    numeric_cols = df.select_dtypes(include=['number']).columns
                    if len(numeric_cols) > 0:
                        content_parts.append("\nNUMERIC SUMMARY:")
                        for col in numeric_cols:
                            stats = df[col].describe()
                            content_parts.append(f"{col}: Mean={stats['mean']:.2f}, Max={stats['max']}, Min={stats['min']}, Count={stats['count']}")
                    
                    # Categorical columns summary
                    categorical_cols = df.select_dtypes(include=['object']).columns
                    if len(categorical_cols) > 0:
                        content_parts.append("\nCATEGORICAL SUMMARY:")
                        for col in categorical_cols:
                            unique_values = df[col].value_counts().head(10)
                            content_parts.append(f"{col}: {len(df[col].unique())} unique values")
                            if len(unique_values) > 0:
                                top_values = ", ".join([f"{val}({count})" for val, count in unique_values.items()])
                                content_parts.append(f"  Top values: {top_values}")
                    
                    # Sample data
                    content_parts.append("\nSAMPLE DATA (First 10 rows):")
                    for idx, row in df.head(10).iterrows():
                        row_data = []
                        for col in df.columns:
                            value = row[col]
                            if pd.notna(value):
                                row_data.append(f"{col}: {value}")
                        if row_data:
                            content_parts.append(" | ".join(row_data))
                
                content_parts.append("")
                content_parts.append("-" * 50)
                content_parts.append("")
                
            except Exception as sheet_error:
                print(f"⚠️  Error processing sheet '{sheet_name}': {str(sheet_error)}")
                content_parts.append(f"Sheet '{sheet_name}': Error processing - {str(sheet_error)}")
                continue
        
        # Create final content
        final_content = "\n".join(content_parts)
        
        # Create Document object
        doc = Document(
            text=final_content,
            metadata={
                "file_name": file_name,
                "file_path": file_path,
                "file_type": "xlsx",
                "sheet_names": ", ".join(excel_file.sheet_names),
                "total_sheets": len(excel_file.sheet_names)
            }
        )
        
        print(f"✅ Successfully processed XLSX: {file_name} ({len(excel_file.sheet_names)} sheets)")
        return doc
        
    except Exception as e:
        print(f"❌ Error processing XLSX file {file_path}: {str(e)}")
        return None

def determine_document_type(file_path, folder_name):
    """
    Enhanced document type determination including XLSX
    """
    file_name = os.path.basename(file_path).lower()
    folder_name = folder_name.lower()
    file_ext = os.path.splitext(file_path)[1].lower()
    
    # XLSX files
    if file_ext == '.xlsx':
        # Try to determine specific XLSX type
        if any(term in file_name or term in folder_name for term in [
            'financial', 'revenue', 'budget', 'expense', 'cost', 'profit'
        ]):
            return 'financial_data'
        elif any(term in file_name or term in folder_name for term in [
            'employee', 'staff', 'hr', 'payroll', 'roster'
        ]):
            return 'hr_data'
        elif any(term in file_name or term in folder_name for term in [
            'client', 'customer', 'contact', 'lead', 'prospect'
        ]):
            return 'client_data'
        elif any(term in file_name or term in folder_name for term in [
            'project', 'task', 'timeline', 'milestone', 'tracker'
        ]):
            return 'project_data'
        elif any(term in file_name or term in folder_name for term in [
            'inventory', 'asset', 'equipment', 'resource'
        ]):
            return 'inventory_data'
        else:
            return 'spreadsheet'
    
    # Existing logic for other file types
    if any(term in file_name or term in folder_name for term in [
        'case_study', 'case-study', 'casestudy', 'case study', 'implementation', 'client_story'
    ]):
        return 'case_study'
    
    if any(term in file_name or term in folder_name for term in [
        'whitepaper', 'white_paper', 'white-paper', 'research', 'analysis', 'strategy'
    ]):
        return 'whitepaper'
    
    if any(term in file_name or term in folder_name for term in [
        'ebook', 'e-book', 'guide', 'handbook', 'manual'
    ]):
        return 'ebook'
    
    if any(term in file_name or term in folder_name for term in [
        'brochure', 'flyer', 'overview', 'services', 'solutions'
    ]):
        return 'brochure'
    
    if any(term in file_name or term in folder_name for term in [
        'resume', 'cv', 'profile', 'leadership', 'executive', 'bio'
    ]):
        return 'resume'
    
    if any(term in file_name or term in folder_name for term in [
        'policy', 'procedure', 'handbook', 'hr', 'employee'
    ]):
        return 'policy'
    
    if any(term in file_name or term in folder_name for term in [
        'transcript', 'video', 'session', 'ai.now', 'meeting'
    ]):
        return 'transcript'
    
    return 'document'

def enhance_document_metadata(doc, file_path, folder_name, org_type):
    """
    Enhanced metadata with XLSX support
    """
    file_name = os.path.basename(file_path)
    doc_type = determine_document_type(file_path, folder_name)
    
    # Update metadata
    doc.metadata.update({
        "type": org_type,
        "doc_type": doc_type,
        "folder_name": folder_name,
        "file_path": file_path,
        "title": file_name.replace('.pdf', '').replace('.docx', '').replace('.txt', '').replace('.xlsx', ''),
        "source_folder": folder_name
    })
    
    return doc

def load_documents_with_xlsx_support(folder_path):
    """
    Load documents including XLSX files with custom processing
    """
    all_documents = []
    
    # Process regular documents (PDF, DOCX, TXT, MD)
    try:
        regular_docs = SimpleDirectoryReader(
            folder_path, 
            recursive=True,
            required_exts=[".pdf", ".docx", ".txt", ".md"]
        ).load_data()
        all_documents.extend(regular_docs)
        print(f"📄 Loaded {len(regular_docs)} regular documents")
    except Exception as e:
        print(f"⚠️  Error loading regular documents: {str(e)}")
    
    # Process XLSX files separately
    xlsx_count = 0
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.lower().endswith('.xlsx') and not file.startswith('~'):  # Skip temp files
                file_path = os.path.join(root, file)
                xlsx_doc = process_xlsx_file(file_path)
                if xlsx_doc:
                    all_documents.append(xlsx_doc)
                    xlsx_count += 1
    
    print(f"📊 Processed {xlsx_count} XLSX files")
    return all_documents

def ingest_folder_to_chroma(folder_path, chroma_index_path, org_type, folder_description=""):
    """
    Enhanced folder ingestion with XLSX support
    """
    print(f"\n📁 Processing folder: {folder_path}")
    
    if not os.path.exists(folder_path):
        print(f"❌ Folder not found: {folder_path}")
        return None
    
    # Load documents including XLSX files
    try:
        documents = load_documents_with_xlsx_support(folder_path)
        
        if not documents:
            print(f"⚠️  No supported documents found in {folder_path}")
            return None
            
        print(f"📄 Total documents loaded: {len(documents)}")
        
    except Exception as e:
        print(f"❌ Error loading documents from {folder_path}: {str(e)}")
        return None
    
    # Enhance metadata for each document
    folder_name = os.path.basename(folder_path)
    for doc in documents:
        file_path = doc.metadata.get('file_path', doc.metadata.get('file_name', 'unknown'))
        doc = enhance_document_metadata(doc, file_path, folder_name, org_type)
        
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
        
        # Show document type breakdown
        doc_types = {}
        for doc in documents:
            doc_type = doc.metadata.get('doc_type', 'unknown')
            doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
        
        print(f"✅ Successfully ingested {len(documents)} documents from {folder_name}!")
        print("📊 Document breakdown:")
        for doc_type, count in doc_types.items():
            print(f"   - {doc_type}: {count}")
        
        return index
        
    except Exception as e:
        print(f"❌ Error ingesting documents: {str(e)}")
        return None

def ingest_multiple_folders_to_chroma(folder_configs, chroma_index_path):
    """
    Same as before - no changes needed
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
    Main function with XLSX support
    """
    
    # 🔧 CONFIGURATION
    chroma_index_path = "/home/adminuser/nomansami/update_index/us1.hostedftp.com/chroma_vsi_plq_sl_vspl_web_spark_vid_testing"
    
    folder_configs = [
        {
            'path': '/home/adminuser/GenSys/Visionet_Documents',
            'org_type': 'Visionet',
            'description': 'Visionet Systems Inc. corporate documents and materials'
        },
        {
            'path': '/home/adminuser/GenSys/Financial_Data',
            'org_type': 'Visionet',
            'description': 'Financial reports and budget spreadsheets'
        },
        {
            'path': '/home/adminuser/GenSys/HR_Data',
            'org_type': 'Visionet',
            'description': 'HR databases and employee information'
        },
        {
            'path': '/home/adminuser/GenSys/Project_Tracking',
            'org_type': 'Visionet',
            'description': 'Project management and tracking spreadsheets'
        },
        # Add your existing folder configs here...
    ]
    
    # Verify ChromaDB path exists
    if not os.path.exists(chroma_index_path):
        print(f"❌ ChromaDB path not found: {chroma_index_path}")
        return
    
    # Show configuration
    print("📋 ENHANCED FOLDER INGESTION (WITH XLSX SUPPORT):")
    print(f"🎯 ChromaDB Path: {chroma_index_path}")
    print(f"📁 Folders to process: {len(folder_configs)}")
    print("📊 Supported file types: PDF, DOCX, TXT, MD, XLSX")
    
    for i, config in enumerate(folder_configs, 1):
        exists = "✅" if os.path.exists(config['path']) else "❌"
        print(f"  {i}. {exists} {config['path']} -> {config['org_type']}")
    
    # Confirm before proceeding
    response = input("\n❓ Do you want to proceed with enhanced ingestion? (y/N): ")
    if response.lower() != 'y':
        print("🛑 Ingestion cancelled by user")
        return
    
    try:
        # Run the ingestion
        ingest_multiple_folders_to_chroma(folder_configs, chroma_index_path)
        print("\n🎉 All folder ingestion with XLSX support completed!")
        
    except Exception as e:
        print(f"\n❌ Critical error during ingestion: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
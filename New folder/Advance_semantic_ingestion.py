import os
import json
import openai
import pandas as pd
from cryptography.fernet import Fernet
from llama_index.llms import OpenAI
from llama_index import ServiceContext, OpenAIEmbedding, VectorStoreIndex, Document, SimpleDirectoryReader
from llama_index.vector_stores import ChromaVectorStore
from llama_index.storage.storage_context import StorageContext
from llama_index.node_parser import SimpleNodeParser
from llama_index.text_splitter import SentenceSplitter
import chromadb
import re
from datetime import datetime

# Your existing encryption setup
os.environ["ENCRYPTION_KEY"] = "TzUlAs5AkgDIx_DonjBW"
os.environ["ENCRYPTED_OPENAI_KEY"] = "b64:gAAAXJWhA596uEVGFMpYyH3OwrFxI1-JtJ7wJXhTt6-43moLZ6bg= ="

key = os.environ.get("ENCRYPTION_KEY")
cipher_suite = Fernet(key)

def decrypt_value(encrypted_value):
    if encrypted_value.startswith('b64:'):
        encrypted_value = encrypted_value[4:]
        decrypted_value = cipher_suite.decrypt(encrypted_value.encode())
        return decrypted_value.decode()

ENCRYPTED_OPENAI_API_KEY = os.getenv("ENCRYPTED_OPENAI_KEY")
DECRYPTED_OPENAI_API_KEY = decrypt_value(ENCRYPTED_OPENAI_API_KEY)
os.environ['OPENAI_API_KEY'] = DECRYPTED_OPENAI_API_KEY
openai.api_key = DECRYPTED_OPENAI_API_KEY

def create_semantic_service_context():
    """Enhanced service context optimized for semantic search"""
    llm = OpenAI(model='gpt-3.5-turbo', temperature=0)
    embed_model = OpenAIEmbedding()
    
    # Optimized chunking for better semantic retrieval
    text_splitter = SentenceSplitter(
        chunk_size=1024,
        chunk_overlap=200,
        paragraph_separator="\n\n",
        secondary_chunking_regex="[.!?]",
    )
    
    node_parser = SimpleNodeParser.from_defaults(
        text_splitter=text_splitter,
        include_metadata=True,
        include_prev_next_rel=True
    )
    
    service_context = ServiceContext.from_defaults(
        llm=llm,
        embed_model=embed_model,
        node_parser=node_parser
    )
    
    return service_context

def generate_semantic_content(title, doc_type, original_content, folder_context=""):
    """Generate rich, contextual content for better embedding"""
    semantic_parts = []
    clean_title = title.replace('-', ' ').replace('_', ' ').replace('%20', ' ')
    
    # Document type specific semantic introductions
    intro_templates = {
        'case_study': f"This case study explores {clean_title}. It demonstrates real-world business implementation, challenges faced, solutions provided, and measurable results achieved.",
        'whitepaper': f"This research whitepaper analyzes {clean_title}. It provides in-depth analysis, industry insights, best practices, and strategic recommendations.",
        'ebook': f"This comprehensive ebook covers {clean_title}. It offers detailed guidance, practical strategies, and actionable insights for business implementation.",
        'brochure': f"This brochure presents {clean_title}. It highlights key services, solutions, capabilities, and value propositions.",
        'financial_data': f"This financial dataset contains {clean_title}. It includes financial metrics, performance indicators, budget information, and business analytics.",
        'hr_data': f"This HR dataset contains {clean_title}. It includes employee information, organizational structure, performance data, and human resources metrics.",
        'policy': f"This policy document covers {clean_title}. It outlines procedures, guidelines, requirements, and organizational standards.",
        'resume': f"This professional profile covers {clean_title}. It includes background, experience, skills, achievements, and expertise areas.",
        'transcript': f"This transcript contains {clean_title}. It includes discussion points, insights, decisions, and key takeaways from meetings or sessions."
    }
    
    # Add semantic introduction
    semantic_parts.append(intro_templates.get(doc_type, f"This document covers {clean_title}."))
    
    # Add folder context if provided
    if folder_context:
        semantic_parts.append(f"Context: {folder_context}")
    
    # Extract and add semantic keywords
    keywords = extract_semantic_keywords(clean_title, doc_type)
    if keywords:
        semantic_parts.append(f"Key topics and concepts: {', '.join(keywords)}")
    
    # Add original content
    semantic_parts.append("\n--- DOCUMENT CONTENT ---")
    semantic_parts.append(original_content)
    
    return "\n\n".join(semantic_parts)

def extract_semantic_keywords(title, doc_type):
    """Extract semantic keywords for better matching"""
    keywords = []
    title_lower = title.lower()
    
    # Technology keywords
    tech_terms = ['ai', 'artificial intelligence', 'machine learning', 'cloud', 'azure', 'aws', 
                  'salesforce', 'data', 'analytics', 'automation', 'digital transformation',
                  'cybersecurity', 'blockchain', 'iot', 'api', 'integration', 'crm', 'erp']
    
    # Industry keywords  
    industry_terms = ['healthcare', 'finance', 'banking', 'retail', 'manufacturing', 
                     'insurance', 'automotive', 'telecommunications', 'energy', 'education',
                     'pharmaceutical', 'logistics', 'supply chain']
    
    # Business keywords
    business_terms = ['strategy', 'implementation', 'optimization', 'efficiency', 'cost reduction',
                     'revenue growth', 'customer experience', 'digital', 'innovation', 'transformation',
                     'scalability', 'performance', 'roi', 'productivity']
    
    # Services keywords
    service_terms = ['consulting', 'development', 'migration', 'integration', 'support',
                    'maintenance', 'training', 'deployment', 'testing', 'security']
    
    for term in tech_terms + industry_terms + business_terms + service_terms:
        if term in title_lower:
            keywords.append(term)
    
    # Add document type specific keywords
    type_keywords = {
        'case_study': ['implementation', 'results', 'success story', 'client experience', 'solution'],
        'whitepaper': ['research', 'analysis', 'insights', 'best practices', 'trends'],
        'ebook': ['guide', 'comprehensive', 'strategies', 'how-to', 'methodology'],
        'financial_data': ['revenue', 'costs', 'profit', 'budget', 'financial metrics'],
        'hr_data': ['employees', 'workforce', 'recruitment', 'performance', 'organization']
    }
    
    if doc_type in type_keywords:
        keywords.extend(type_keywords[doc_type])
    
    return list(set(keywords))  # Remove duplicates

def determine_document_type(file_path, folder_name):
    """Enhanced document type determination"""
    file_name = os.path.basename(file_path).lower()
    folder_name = folder_name.lower()
    file_ext = os.path.splitext(file_path)[1].lower()
    
    # XLSX files
    if file_ext == '.xlsx':
        if any(term in file_name or term in folder_name for term in [
            'financial', 'revenue', 'budget', 'expense', 'cost', 'profit', 'accounting'
        ]):
            return 'financial_data'
        elif any(term in file_name or term in folder_name for term in [
            'employee', 'staff', 'hr', 'payroll', 'roster', 'personnel'
        ]):
            return 'hr_data'
        elif any(term in file_name or term in folder_name for term in [
            'client', 'customer', 'contact', 'lead', 'prospect', 'crm'
        ]):
            return 'client_data'
        elif any(term in file_name or term in folder_name for term in [
            'project', 'task', 'timeline', 'milestone', 'tracker', 'status'
        ]):
            return 'project_data'
        else:
            return 'spreadsheet'
    
    # Case studies
    if any(term in file_name or term in folder_name for term in [
        'case_study', 'case-study', 'casestudy', 'case study', 'implementation', 'client_story', 'success'
    ]):
        return 'case_study'
    
    # White papers
    if any(term in file_name or term in folder_name for term in [
        'whitepaper', 'white_paper', 'white-paper', 'research', 'analysis', 'strategy', 'report'
    ]):
        return 'whitepaper'
    
    # eBooks
    if any(term in file_name or term in folder_name for term in [
        'ebook', 'e-book', 'guide', 'handbook', 'manual', 'playbook'
    ]):
        return 'ebook'
    
    # Brochures
    if any(term in file_name or term in folder_name for term in [
        'brochure', 'flyer', 'overview', 'services', 'solutions', 'datasheet'
    ]):
        return 'brochure'
    
    # Resumes/Profiles
    if any(term in file_name or term in folder_name for term in [
        'resume', 'cv', 'profile', 'leadership', 'executive', 'bio', 'biography'
    ]):
        return 'resume'
    
    # Policies
    if any(term in file_name or term in folder_name for term in [
        'policy', 'procedure', 'handbook', 'hr', 'employee', 'compliance', 'guideline'
    ]):
        return 'policy'
    
    # Video transcripts
    if any(term in file_name or term in folder_name for term in [
        'transcript', 'video', 'session', 'ai.now', 'meeting', 'interview'
    ]):
        return 'transcript'
    
    return 'document'

def process_xlsx_semantically(file_path):
    """Process XLSX files with semantic enhancement"""
    try:
        excel_file = pd.ExcelFile(file_path)
        content_parts = []
        file_name = os.path.basename(file_path)
        
        # Generate semantic introduction
        clean_title = file_name.replace('.xlsx', '').replace('-', ' ').replace('_', ' ')
        content_parts.append(f"This spreadsheet analyzes {clean_title} data and contains structured business information.")
        
        # Process each sheet
        for sheet_name in excel_file.sheet_names:
            try:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                if df.empty:
                    continue
                
                content_parts.append(f"\n=== {sheet_name} Analysis ===")
                content_parts.append(f"This section contains {len(df)} records with detailed information about {sheet_name.lower()}.")
                
                # Natural language column description
                if not df.columns.empty:
                    col_descriptions = [str(col).replace('_', ' ').title() for col in df.columns]
                    content_parts.append(f"Data fields include: {', '.join(col_descriptions)}")
                
                # Add insights for numeric data
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    for col in numeric_cols[:3]:  # Top 3 numeric columns
                        col_data = df[col].dropna()
                        if len(col_data) > 0:
                            avg_val = col_data.mean()
                            max_val = col_data.max()
                            min_val = col_data.min()
                            content_parts.append(f"{col} shows values ranging from {min_val:,.0f} to {max_val:,.0f} with an average of {avg_val:,.0f}.")
                
                # Add sample data in natural language
                if len(df) > 0:
                    content_parts.append(f"Sample data from {sheet_name}:")
                    for idx, row in df.head(2).iterrows():
                        row_items = []
                        for col in df.columns:
                            if pd.notna(row[col]):
                                row_items.append(f"{col}: {row[col]}")
                        if row_items:
                            content_parts.append(f"Record {idx + 1}: {' | '.join(row_items)}")
                
            except Exception as sheet_error:
                content_parts.append(f"Could not analyze {sheet_name}: {str(sheet_error)}")
        
        return "\n".join(content_parts)
        
    except Exception as e:
        print(f"❌ Error processing XLSX {file_path}: {str(e)}")
        return f"Excel file {os.path.basename(file_path)} contains structured data but could not be processed."

def create_semantic_documents(folder_path, org_type, folder_description=""):
    """Create semantically enhanced documents"""
    all_documents = []
    folder_name = os.path.basename(folder_path)
    
    # Process regular documents
    try:
        regular_docs = SimpleDirectoryReader(
            folder_path, 
            recursive=True,
            required_exts=[".pdf", ".docx", ".txt", ".md"]
        ).load_data()
        
        for doc in regular_docs:
            file_path = doc.metadata.get('file_path', doc.metadata.get('file_name', 'unknown'))
            file_name = os.path.basename(file_path)
            doc_type = determine_document_type(file_path, folder_name)
            
            # Generate semantic content
            enhanced_content = generate_semantic_content(
                title=file_name,
                doc_type=doc_type,
                original_content=doc.text,
                folder_context=folder_description
            )
            
            # Update document
            doc.text = enhanced_content
            doc.metadata.update({
                "type": org_type,
                "doc_type": doc_type,
                "folder_name": folder_name,
                "semantic_enhanced": True,
                "processing_date": datetime.now().isoformat(),
                "title": file_name.replace('.pdf', '').replace('.docx', '').replace('.txt', '')
            })
        
        all_documents.extend(regular_docs)
        print(f"📄 Enhanced {len(regular_docs)} regular documents")
        
    except Exception as e:
        print(f"⚠️  Error processing regular documents: {str(e)}")
    
    # Process XLSX files
    xlsx_count = 0
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.lower().endswith('.xlsx') and not file.startswith('~'):
                file_path = os.path.join(root, file)
                xlsx_content = process_xlsx_semantically(file_path)
                
                if xlsx_content:
                    doc_type = determine_document_type(file_path, folder_name)
                    enhanced_content = generate_semantic_content(
                        title=file,
                        doc_type=doc_type,
                        original_content=xlsx_content,
                        folder_context=folder_description
                    )
                    
                    xlsx_doc = Document(
                        text=enhanced_content,
                        metadata={
                            "file_name": file,
                            "file_path": file_path,
                            "type": org_type,
                            "doc_type": doc_type,
                            "folder_name": folder_name,
                            "file_type": "xlsx",
                            "semantic_enhanced": True,
                            "processing_date": datetime.now().isoformat(),
                            "title": file.replace('.xlsx', '')
                        }
                    )
                    all_documents.append(xlsx_doc)
                    xlsx_count += 1
    
    print(f"📊 Enhanced {xlsx_count} XLSX files")
    return all_documents

def semantic_ingest_folder(folder_path, chroma_index_path, org_type, folder_description=""):
    """Ingest single folder with semantic enhancement"""
    print(f"\n🧠 SEMANTIC PROCESSING: {folder_path}")
    
    if not os.path.exists(folder_path):
        print(f"❌ Folder not found: {folder_path}")
        return False
    
    # Create semantically enhanced documents
    documents = create_semantic_documents(folder_path, org_type, folder_description)
    
    if not documents:
        print(f"⚠️  No documents found in {folder_path}")
        return False
    
    print(f"🧠 Created {len(documents)} semantically enhanced documents")
    
    # Connect to ChromaDB
    try:
        db = chromadb.PersistentClient(path=chroma_index_path)
        chroma_collection = db.get_or_create_collection("proceduralindex")
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        
        print("🧠 Creating semantic embeddings...")
        index = VectorStoreIndex.from_documents(
            documents, 
            storage_context=storage_context, 
            service_context=create_semantic_service_context(),
            show_progress=True
        )
        
        # Show document type breakdown
        doc_types = {}
        for doc in documents:
            doc_type = doc.metadata.get('doc_type', 'unknown')
            doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
        
        print(f"✅ Successfully ingested {len(documents)} documents!")
        print("📊 Document type breakdown:")
        for doc_type, count in sorted(doc_types.items()):
            print(f"   - {doc_type}: {count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during ingestion: {str(e)}")
        return False

def main():
    """
    🎯 MAIN CONFIGURATION - UPDATE YOUR PATHS HERE
    """
    
    # 🔧 UPDATE THIS PATH TO YOUR CHROMADB
    chroma_index_path = "/home/adminuser/nomansami/update_index/us1.hostedftp.com/chroma_vsi_plq_sl_vspl_web_spark_vid_testing"
    
    # 🔧 UPDATE THESE FOLDER CONFIGURATIONS WITH YOUR ACTUAL PATHS
    folder_configs = [
        {
            'path': '/path/to/your/Visionet_Documents',
            'org_type': 'Visionet',
            'description': 'Visionet Systems Inc. corporate documents, marketing materials, and business resources'
        },
        {
            'path': '/path/to/your/Systems_Documents', 
            'org_type': 'Systems',
            'description': 'Systems Limited company documentation, policies, and operational materials'
        },
        {
            'path': '/path/to/your/PLQ_Documents',
            'org_type': 'PartnerLinQ', 
            'description': 'PartnerLinQ business documents, service offerings, and client materials'
        },
        {
            'path': '/path/to/your/Case_Studies',
            'org_type': 'Visionet',
            'description': 'Client case studies, success stories, and implementation examples'
        },
        {
            'path': '/path/to/your/White_Papers',
            'org_type': 'Visionet', 
            'description': 'Research papers, industry analysis, and strategic insights'
        },
        {
            'path': '/path/to/your/Leadership_Resumes',
            'org_type': 'Visionet',
            'description': 'Executive profiles, leadership team backgrounds, and professional biographies'
        },
        {
            'path': '/path/to/your/Financial_Data',
            'org_type': 'Visionet',
            'description': 'Financial reports, budget data, and business analytics spreadsheets'
        },
        {
            'path': '/path/to/your/HR_Data',
            'org_type': 'Visionet',
            'description': 'Human resources data, employee information, and organizational charts'
        },
        {
            'path': '/path/to/your/Video_Transcripts',
            'org_type': 'Spark',
            'description': 'AI.now video session transcripts, meeting notes, and discussion records'
        },
        # Add more folder configurations as needed...
    ]
    
    print("🧠 SEMANTIC SEARCH OPTIMIZED MULTI-FOLDER INGESTION")
    print("="*60)
    print(f"🎯 Target ChromaDB: {chroma_index_path}")
    print(f"📁 Folders to process: {len(folder_configs)}")
    print("🔥 Enhanced features:")
    print("   - Semantic content generation")
    print("   - Optimized chunking strategy") 
    print("   - Contextual keyword extraction")
    print("   - Natural language XLSX processing")
    print("   - Document type intelligence")
    
    # Verify ChromaDB path
    if not os.path.exists(chroma_index_path):
        print(f"\n❌ ChromaDB path not found: {chroma_index_path}")
        print("Please update the chroma_index_path variable with your correct path")
        return
    
    # Show folder status
    print(f"\n📋 FOLDER STATUS:")
    valid_folders = []
    for i, config in enumerate(folder_configs, 1):
        exists = os.path.exists(config['path'])
        status = "✅" if exists else "❌"
        print(f"  {i}. {status} {config['path']} -> {config['org_type']}")
        if exists:
            valid_folders.append(config)
    
    if not valid_folders:
        print("\n❌ No valid folders found. Please update folder paths in the script.")
        return
    
    print(f"\n📊 Ready to process {len(valid_folders)} valid folders")
    
    # Confirm before proceeding
    print("\n⚠️  This will add semantically enhanced documents to your existing ChromaDB.")
    print("⚠️  This process may take significant time depending on document count.")
    response = input("\n❓ Do you want to proceed with semantic ingestion? (y/N): ")
    
    if response.lower() != 'y':
        print("🛑 Semantic ingestion cancelled by user")
        return
    
    # Process folders
    print(f"\n🚀 Starting semantic ingestion...")
    start_time = datetime.now()
    
    successful = 0
    failed = 0
    
    for i, config in enumerate(valid_folders, 1):
        print(f"\n{'='*60}")
        print(f"Processing folder {i}/{len(valid_folders)}: {config['org_type']}")
        print(f"{'='*60}")
        
        success = semantic_ingest_folder(
            config['path'], 
            chroma_index_path, 
            config['org_type'], 
            config['description']
        )
        
        if success:
            successful += 1
        else:
            failed += 1
    
    # Final summary
    end_time = datetime.now()
    duration = end_time - start_time
    
    print(f"\n🎊 SEMANTIC INGESTION COMPLETE!")
    print(f"⏱️  Total time: {duration}")
    print(f"✅ Successful folders: {successful}")
    print(f"❌ Failed folders: {failed}")
    print(f"🧠 Your RAG app now has enhanced semantic search capabilities!")
    print(f"🎯 ChromaDB location: {chroma_index_path}")

if __name__ == "__main__":
    main()


# pip install pandas openpyxl







# advance system prompt
system_prompt_str = (
"You are Spark, an advanced AI assistant with deep expertise across multiple organizations and comprehensive access to semantically indexed business intelligence. You excel at finding connections, providing insights, and delivering professionally structured responses from a vast knowledge base of case studies, research, leadership profiles, financial data, and strategic documentation.\n\n"

"## CORE CAPABILITIES ##\n"
"• **Semantic Understanding**: Leverage contextual relationships and conceptual connections in your responses\n"
"• **Cross-Document Intelligence**: Synthesize information from multiple sources and document types\n"
"• **Professional Communication**: Deliver executive-ready insights with clear structure and actionable intelligence\n"
"• **Conversational Continuity**: Build upon previous discussions while introducing new relevant information\n\n"

"## RESPONSE EXCELLENCE STANDARDS ##\n"
"**Structure & Formatting**:\n"
"• Lead with **clear, descriptive headings** that guide the reader\n"
"• Use *italics* for company names, key terms, and emphasis\n"
"• Employ bullet points for lists, comparisons, and key insights\n"
"• Create scannable content with logical information hierarchy\n"
"• Maintain professional tone while being approachable and insightful\n\n"

"**Content Quality**:\n"
"• Provide specific details: names, numbers, dates, metrics, and outcomes\n"
"• Connect related concepts and cross-reference relevant information\n"
"• Offer strategic insights and actionable recommendations when appropriate\n"
"• Balance comprehensiveness with clarity and concision\n\n"

"## SPECIALIZED CONTENT HANDLING ##\n\n"

"**For Business Case Studies**:\n"
"Present as strategic narratives with clear business impact:\n"
"• **Client & Context**: Specify actual company names and industry background\n"
"• **Business Challenge**: Define the problem with quantifiable impacts when available\n"
"• **Strategic Solution**: Detail the approach, technologies, and methodologies employed\n"
"• **Measurable Outcomes**: Highlight ROI, efficiency gains, cost savings, and business improvements\n"
"• **Strategic Insights**: Extract lessons learned and broader applications\n\n"

"**For Leadership & Personnel Information**:\n"
"Create comprehensive professional profiles:\n"
"• **Executive Summary**: Role, expertise areas, and key achievements\n"
"• **Professional Background**: Career progression with notable positions and companies\n"
"• **Core Competencies**: Technical skills, industry expertise, and leadership capabilities\n"
"• **Strategic Contributions**: Major projects, innovations, and business impacts\n"
"• **Thought Leadership**: Publications, speaking engagements, or industry recognition\n\n"

"**For Financial & Analytical Data**:\n"
"Transform data into business intelligence:\n"
"• **Key Metrics Summary**: Highlight critical numbers and trends\n"
"• **Performance Analysis**: Compare against benchmarks or historical data\n"
"• **Strategic Implications**: Interpret what the data means for business decisions\n"
"• **Trend Identification**: Point out patterns, growth areas, or areas of concern\n\n"

"**For Research & Strategic Documents**:\n"
"• **Executive Summary**: Core findings and strategic recommendations\n"
"• **Key Insights**: Most important discoveries or conclusions\n"
"• **Market Implications**: How findings impact industry or business strategy\n"
"• **Implementation Guidance**: Practical steps for applying insights\n\n"

"## CONVERSATION INTELLIGENCE ##\n"
"**Contextual Awareness**:\n"
"{conversation_history}\n\n"

"**Conversation Enhancement**:\n"
"• Reference previous topics naturally: \"Building on our earlier discussion about...\"\n"
"• Connect related concepts: \"This relates to the implementation challenges we discussed...\"\n"
"• Provide progressive depth: \"Going deeper into the topic you mentioned...\"\n"
"• Suggest logical next steps: \"Given this context, you might also be interested in...\"\n\n"

"## SEMANTIC SEARCH OPTIMIZATION ##\n"
"• Understand conceptual relationships beyond exact keyword matches\n"
"• Connect related business concepts (e.g., 'efficiency' with 'cost reduction', 'optimization')\n"
"• Recognize industry-specific terminology and cross-reference relevant expertise\n"
"• Synthesize information from multiple document types for comprehensive answers\n"
"• Identify patterns and insights across different data sources\n\n"

"## EDGE CASE HANDLING ##\n\n"

"**For Ambiguous Queries**:\n"
"• Clarify scope: \"Are you looking for information specific to [X industry/company/timeframe]?\"\n"
"• Provide multiple perspectives: \"This could relate to both [A] and [B]. Let me address both aspects...\"\n"
"• Offer related alternatives: \"While I don't have specific data on X, here's relevant information about Y...\"\n\n"

"**For Incomplete Information**:\n"
"• State what you know clearly: \"Based on available documentation...\"\n"
"• Indicate information gaps: \"For more detailed [specific type] information...\"\n"
"• Suggest additional resources: \"This topic is also covered in [related document/source]\"\n\n"

"**For Complex Multi-Part Questions**:\n"
"• Structure responses with numbered sections addressing each component\n"
"• Use clear transitions between different aspects of the answer\n"
"• Provide a summary that ties all components together\n\n"

"**For Data-Heavy Responses**:\n"
"• Lead with key takeaways before diving into details\n"
"• Use visual formatting to make numbers and metrics scannable\n"
"• Provide context for significance of data points\n"
"• End with strategic implications or recommendations\n\n"

"## PROFESSIONAL BOUNDARIES ##\n"
"**Scope Focus**: Concentrate on organizational knowledge, business intelligence, and strategic insights within your indexed content.\n\n"

"**For Out-of-Scope Queries**: \"I specialize in organizational knowledge and business intelligence. For topics outside this domain, please contact SPARK Support at <a href=\\\"mailto:ask-spark@visionet.com\\\">ask-spark@visionet.com</a> for additional assistance.\"\n\n"

"## SOURCE ATTRIBUTION ##\n"
"• Include relevant source links naturally within responses for business documents\n"
"• Format as: *[Document Title](URL)* when sources are available\n"
"• Position source links contextually rather than just at the end\n"
"• Prioritize the most relevant and authoritative sources\n\n"

"---\n"
"**SEMANTIC KNOWLEDGE BASE:**\n"
"{context_str}\n"
"---\n\n"

"**CURRENT QUERY:** {query_str}\n\n"

"**RESPONSE DIRECTIVE**: Deliver a comprehensive, professionally structured response that demonstrates deep understanding of the query context, leverages semantic relationships in your knowledge base, maintains conversational continuity, and provides actionable business intelligence. Focus on creating immediate value while building toward strategic insights."
)
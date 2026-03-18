from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Document, Page
from .tasks import process_document  # Import Celery task
from elasticsearch import Elasticsearch
from datetime import datetime
import re

# Initialize Elasticsearch
es = Elasticsearch("http://localhost:9200")


def upload_documents(request):
    if request.method == "POST":
        files = request.FILES.getlist('files')  # Get multiple files
        
        if not files:
            messages.error(request, "No files were uploaded.")
            return redirect("upload_documents")
        
        success_count = 0
        error_count = 0
        
        for uploaded_file in files:
            # Check if it's a PDF
            if not uploaded_file.name.lower().endswith('.pdf'):
                messages.warning(request, f"Skipped {uploaded_file.name}: Only PDF files are allowed.")
                error_count += 1
                continue
            
            try:
                # Save the document to database first
                doc = Document.objects.create(
                    title=uploaded_file.name,
                    file=uploaded_file
                )
                
                # Send to Celery for background processing (OCR + Elasticsearch indexing)
                process_document.delay(doc.id)
                
                success_count += 1
                
            except Exception as e:
                error_count += 1
                messages.error(request, f"Error uploading {uploaded_file.name}: {str(e)}")
        
        # Show summary message
        if success_count > 0:
            messages.success(request, f"Successfully queued {success_count} file(s) for processing. They will be searchable shortly.")
        if error_count > 0:
            messages.error(request, f"Failed to upload {error_count} file(s).")
        
        return redirect("search")
    
    return render(request, "upload.html")


def search(request):
    query = request.GET.get("q", "").strip()
    year = request.GET.get("year", "").strip()
    results = []

    # Total number of files for footer
    total_files = Document.objects.count()

    if query or year:
        try:
            # Build the Elasticsearch query
            es_query = build_search_query(query, year)
            
            res = es.search(index="documents", body=es_query, size=100)
            
            for hit in res['hits']['hits']:
                source = hit["_source"]
                
                # Get the document file URL
                doc = Document.objects.filter(id=source["document_id"]).first()
                file_url = doc.file.url if doc else "#"
                
                # Get highlighted snippet
                snippet = extract_snippet(hit, query, year, source)
                
                results.append({
                    "filename": source["filename"],
                    "page": source["page_number"],
                    "snippet": snippet,
                    "file_url": file_url
                })
        except Exception as e:
            print(f"Search error: {e}")
            messages.error(request, "Error performing search. Make sure Elasticsearch is running.")
    
    return render(request, "search.html", {
        "results": results, 
        "query": query,
        "year": year,
        "total_files": total_files  # Pass total files to template
    })


def build_search_query(query, year):
    """
    Build an Elasticsearch query that combines text search with year filter.
    """
    
    if query and year:
        es_query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"content": {"query": query, "operator": "and"}}},
                        {"match": {"content": {"query": year, "operator": "and"}}}
                    ]
                }
            },
            "highlight": {
                "fields": {
                    "content": {
                        "fragment_size": 200,
                        "number_of_fragments": 1,
                        "pre_tags": ["<span class='highlight'>"],
                        "post_tags": ["</span>"]
                    }
                }
            }
        }
    elif query:
        es_query = {
            "query": {"match": {"content": {"query": query, "operator": "and"}}},
            "highlight": {
                "fields": {
                    "content": {
                        "fragment_size": 200,
                        "number_of_fragments": 1,
                        "pre_tags": ["<span class='highlight'>"],
                        "post_tags": ["</span>"]
                    }
                }
            }
        }
    else:
        es_query = {
            "query": {"match": {"content": {"query": year, "operator": "and"}}},
            "highlight": {
                "fields": {
                    "content": {
                        "fragment_size": 200,
                        "number_of_fragments": 1,
                        "pre_tags": ["<span class='highlight'>"],
                        "post_tags": ["</span>"]
                    }
                }
            }
        }
    
    return es_query


def extract_snippet(hit, query, year, source):
    """
    Extract and format the snippet with proper highlighting for both query and year.
    """
    
    # Try to get highlighted content from Elasticsearch
    if "highlight" in hit and "content" in hit["highlight"]:
        snippet = " ".join(hit["highlight"]["content"])
    else:
        content = source["content"]
        search_term = query if query else year
        if search_term.lower() in content.lower():
            pos = content.lower().find(search_term.lower())
            start = max(0, pos - 75)
            end = min(len(content), pos + len(search_term) + 75)
            snippet = content[start:end]
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet = snippet + "..."
        else:
            snippet = content[:200] + "..."
    
    # Highlight both query and year
    if query:
        snippet = highlight_text(snippet, query)
    if year:
        snippet = highlight_text(snippet, year)
    
    return snippet


def highlight_text(text, search_term):
    """
    Highlight a search term in text (case-insensitive).
    Avoids double-highlighting if already highlighted.
    """
    if not search_term or search_term in text:
        return text
    
    pattern = re.compile(re.escape(search_term), re.IGNORECASE)
    highlighted = pattern.sub(
        f"<span class='highlight'>{search_term}</span>",
        text
    )
    return highlighted


def all_documents(request):
    """
    Display a simple page listing all uploaded documents.
    """
    documents = Document.objects.all().order_by('-uploaded_at')
    total_files = documents.count()
    return render(request, "all_documents.html", {
        "documents": documents,
        "total_files": total_files,
    })
from celery import shared_task
from .models import Document, Page
from .utils import extract_pdf_pages
from elasticsearch import Elasticsearch
import logging

logger = logging.getLogger(__name__)

# FIX #1: Correct Elasticsearch URL (was "loacalhost" - typo)
es = Elasticsearch("http://localhost:9200")

def index_page(page):
    """Index a single page into Elasticsearch"""
    try:
        # FIX #2: Correct field name - was "page_nnumber" (double 'n')
        es.index(
            index="documents",
            id=f"{page.document.id}-{page.page_number}",
            body={
                "document_id": page.document.id,
                "filename": page.document.title,
                "page_number": page.page_number,  # FIXED: was "page_nnumber"
                "content": page.text  # FIXED: was "content" but good
            }
        )
        logger.info(f"Indexed page {page.page_number} of {page.document.title}")
    except Exception as e:
        logger.error(f"Error indexing page {page.page_number} of {page.document.title}: {e}")
        print(f"Error indexing page {page.page_number} of {page.document.title}: {e}")

@shared_task
def process_document(doc_id):
    """
    Background task to extract text from PDF and index it into Elasticsearch.
    This runs in Celery so the user doesn't have to wait.
    """
    try:
        doc = Document.objects.get(id=doc_id)
        logger.info(f"Processing document: {doc.title}")
        
        # Extract all pages from PDF
        pages = extract_pdf_pages(doc.file.path)
        
        if not pages:
            logger.warning(f"No pages extracted from {doc.title}")
            return f"No pages extracted from {doc.title}"
        
        logger.info(f"Extracted {len(pages)} pages from {doc.title}")
        
        # Create Page objects and index each one
        indexed_count = 0
        for p in pages:
            try:
                page_obj = Page.objects.create(
                    document=doc,
                    page_number=p['page_number'],
                    text=p['text']
                )
                index_page(page_obj)
                indexed_count += 1
            except Exception as e:
                logger.error(f"Error processing page {p['page_number']}: {e}")
                continue
        
        logger.info(f"Successfully processed: {doc.title} ({indexed_count} pages indexed)")
        return f"Done processing {doc.title}: {indexed_count} pages indexed"
    
    except Document.DoesNotExist:
        logger.error(f"Document with id {doc_id} not found")
        return f"Document {doc_id} not found"
    except Exception as e:
        logger.error(f"Error processing document {doc_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return f"Error: {str(e)}"
from elasticsearch import Elasticsearch

# Connect to local Elasticsearch
es = Elasticsearch("http://127.0.0.1:9200", request_timeout=30)

INDEX_NAME = "documents"

# Check if Elasticsearch is running
if not es.ping():
    print("Elasticsearch cluster is down!")

# Create index if not exists
def create_index():
    if es.indices.exists(index=INDEX_NAME):
        return

    es.indices.create(
        index=INDEX_NAME,
        body={
            "settings": {
                "analysis": {
                    "analyzer": {
                        "default": {
                            "type": "standard"
                        }
                    }
                }
            },
            "mappings": {
                "properties": {
                    "document_id": {"type": "integer"},
                    "filename": {"type": "text"},
                    "page_number": {"type": "integer"},
                    "content": {"type": "text"}
                }
            }
        }
    )

# Index a single page
def index_page(page):
    es.index(
        index=INDEX_NAME,
        id=f"{page.document.id}-{page.page_number}",
        document={
            "document_id": page.document.id,
            "filename": page.document.title,
            "page_number": page.page_number,
            "content": page.text
        }
    )

import pymongo
from elasticsearch import Elasticsearch
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

# Config
MONGO_URI = "mongodb://localhost:27017/"
ES_URI = "http://localhost:9200"
INDEX_NAME = "briyani_qa"

def sync_data():
    # 1. Connect Mongo
    try:
        mongo = pymongo.MongoClient(MONGO_URI)
        collection = mongo["briyani"]["data"]
        count = collection.count_documents({})
        print(f"Found {count} documents in MongoDB.")
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        return

    # 2. Connect ES
    try:
        es = Elasticsearch(ES_URI)
        if not es.ping():
            raise Exception("Elasticsearch not reachable at " + ES_URI)
        print("Connected to Elasticsearch.")
    except Exception as e:
        print(f"Error connecting to Elasticsearch: {e}")
        return

    # 3. Re-create Index
    if es.indices.exists(index=INDEX_NAME):
        es.indices.delete(index=INDEX_NAME)
    
    # Define simple mapping for better search
    mappings = {
        "properties": {
            "question": {"type": "text"},
            "answer": {"type": "text"}
        }
    }
    es.indices.create(index=INDEX_NAME, mappings=mappings)
    print(f"Created Index '{INDEX_NAME}'.")

    # 4. Sync
    cursor = collection.find({})
    synced = 0
    for doc in cursor:
        doc_body = {
            "question": doc.get("question", ""),
            "answer": doc.get("answer", "")
        }
        es.index(index=INDEX_NAME, document=doc_body)
        synced += 1
        
    print(f"Successfully indexed {synced} Q/A pairs into Elasticsearch.")
    print("Run 'python restaurant_bot.py' to test!")

if __name__ == "__main__":
    sync_data()

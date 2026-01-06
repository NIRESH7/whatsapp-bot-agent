from brain import ask_brain
import pymongo
from elasticsearch import Elasticsearch
import sys
import re

# Force UTF-8 encoding for Windows console output
sys.stdout.reconfigure(encoding='utf-8')

# --- CONFIG ---
MONGO_DB = "briyani"
MONGO_COLL = "data"
ES_INDEX = "briyani_qa"

# --- CONNECTIONS ---
# 1. MongoDB (Always required as source of truth/backup)
try:
    mongo_client = pymongo.MongoClient("mongodb://localhost:27017/")
    db = mongo_client[MONGO_DB]
    collection = db[MONGO_COLL]
    mongo_client.admin.command('ping')
    Mongo_Available = True
except:
    Mongo_Available = False

# 2. Elasticsearch (Primary Search)
try:
    es = Elasticsearch("http://localhost:9200")
    if es.ping():
        ES_Available = True
    else:
        ES_Available = False
except:
    ES_Available = False


def search_elasticsearch(query):
    try:
        res = es.search(
            index=ES_INDEX,
            body={
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["question", "answer"],
                        "fuzziness": "AUTO"
                    }
                },
                "size": 3
            }
        )
        hits = res['hits']['hits']
        if not hits: return None
        
        results = []
        for hit in hits:
            item = hit['_source']
            results.append(f"Q: {item['question']}\nA: {item['answer']}")
        return "\n---\n".join(results)
    except:
        return None

def search_mongodb(query):
    try:
        # Keyword split logic
        keywords = query.split()
        keywords = [k for k in keywords if len(k) > 3]
        if not keywords: return None
        
        regex_pattern = "|".join([re.escape(k) for k in keywords])
        mongo_query = {
            "$or": [
                {"question": {"$regex": regex_pattern, "$options": "i"}},
                {"answer": {"$regex": regex_pattern, "$options": "i"}}
            ]
        }
        cursor = collection.find(mongo_query).limit(3)
        results = list(cursor)
        if not results: return None
        
        results_str = []
        for item in results:
            results_str.append(f"Q: {item['question']}\nA: {item['answer']}")
        return "\n---\n".join(results_str)
    except:
        return None

def main():
    print("--- BIRYANI AND BIRYANI BOT (Hybrid Edition) ---")
    
    # Status Check
    status = []
    if ES_Available: status.append("ELASTICSEARCH: ON (Primary)")
    else: status.append("ELASTICSEARCH: OFF")
    
    if Mongo_Available: status.append("MONGODB: ON (Active)")
    else: status.append("MONGODB: OFF (Critical Error)")
    
    print(" | ".join(status))
    print("Welcome to Erode's best briyani spot! (Type 'exit' to quit)")
    
    while True:
        try:
            user_input = input("\nYou: ")
            if user_input.lower() in ["exit", "quit"]:
                print("Bot: Nandri! Come back for more biryani!")
                break
                
            print("Bot: Thinking...")
            
            search_context = None
            source = "None"
            
            # 1. Try Elasticsearch First
            if ES_Available:
                search_context = search_elasticsearch(user_input)
                if search_context:
                    source = "Elasticsearch"
            
            # 2. Fallback to MongoDB if ES failed or returned nothing
            if not search_context and Mongo_Available:
                search_context = search_mongodb(user_input)
                if search_context:
                    source = "MongoDB"
            
            # Debug info (Optional, good for user validation)
            # print(f"(Debug: Answered using {source})")
            
            # 3. Ask Brain
            response = ask_brain(user_input, context=search_context)
            print(f"Bot: {response}")
            
        except KeyboardInterrupt:
            print("\nBot: Nandri! Come back soon!")
            break
        except Exception as e:
            print(f"Bot: Oops, something went wrong: {e}")

if __name__ == "__main__":
    main()

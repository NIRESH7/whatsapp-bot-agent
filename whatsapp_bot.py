import os
import sys
import logging
import sys

# Force UTF-8 encoding for Windows console output
sys.stdout.reconfigure(encoding='utf-8')

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
import requests
from dotenv import load_dotenv
load_dotenv()
from elasticsearch import Elasticsearch
import pymongo
import re

# Import existing brain
# Ensure strict import to avoid side effects if possible, but brain.py seems simple enough
from brain import ask_brain

# Setup logging
logging.basicConfig(level=logging.INFO)
# Suppress noisy library logs
logging.getLogger("elastic_transport").setLevel(logging.ERROR)
logging.getLogger("urllib3").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)

# Load Env
# Load Env (Moved to top)

app = FastAPI()

# --- CONFIG ---
MONGO_DB = "briyani"
MONGO_COLL = "data"
ES_INDEX = "briyani_qa"

# --- ENV VARS ---
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

# --- DATABASE CONNECTIONS ---
# 1. MongoDB
try:
    mongo_client = pymongo.MongoClient("mongodb://localhost:27017/")
    db = mongo_client[MONGO_DB]
    collection = db[MONGO_COLL]
    # Quick Check
    mongo_client.admin.command('ping')
    Mongo_Available = True
    logger.info("MongoDB Connection: SUCCESS")
except Exception as e:
    logger.error(f"MongoDB Connection Failed: {e}")
    Mongo_Available = False

# 2. Elasticsearch
try:
    es = Elasticsearch("http://localhost:9200")
    if es.ping():
        ES_Available = True
        logger.info("Elasticsearch Connection: SUCCESS")
    else:
        ES_Available = False
        print("WARNING: Elasticsearch is OFF (Using MongoDB/AI only)")
except Exception:
    ES_Available = False
    print("WARNING: Elasticsearch is OFF (Using MongoDB/AI only)")


# --- SEARCH LOGIC (Reused from restaurant_bot.py) ---
def search_elasticsearch(query):
    if not ES_Available: return None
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
    except Exception as e:
        logger.error(f"ES Search Error: {e}")
        return None

def search_mongodb(query):
    if not Mongo_Available: return None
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
    except Exception as e:
        logger.error(f"Mongo Search Error: {e}")
        return None


# --- WEBHOOK ROUTES ---

@app.get("/")
def home():
    return {"status": "running", "service": "Briyani WhatsApp Bot"}

@app.get("/webhook")
async def verify_webhook(request: Request):
    """
    Handles the webhook verification step from Meta/Facebook.
    """
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode and token:
        if mode == "subscribe" and token == VERIFY_TOKEN:
            logger.info("Webhook Verified!")
            return PlainTextResponse(content=challenge, status_code=200)
        else:
            logger.error("Verification Token Mismatch!")
            raise HTTPException(status_code=403, detail="Verification failed")
    else:
        raise HTTPException(status_code=400, detail="Missing parameters")


@app.post("/webhook")
async def handle_message(request: Request):
    """
    Receives messages from WhatsApp.
    """
    try:
        # 1. READ RAW DATA
        data = await request.json()
        
        # --- VERBOSE LOGGING FOR USER ---
        print("\n" + "="*50)
        print(">>> INCOMING WHATSAPP MESSAGE (RAW DATA) <<<")
        print(f"{data}")
        print("="*50 + "\n")
        # --------------------------------
        
        # Check structure
        if data.get("object") == "whatsapp_business_account":
            for entry in data.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    
                    if "messages" in value:
                        msg_data = value["messages"][0]
                        if msg_data.get("type") == "text":
                            phone_number = msg_data["from"]
                            msg_body = msg_data["text"]["body"]
                            
                            print(f"✅ MESSAGE FROM: {phone_number}")
                            print(f"✅ CONTENT: {msg_body}")
                            
                            # --- BOT LOGIC ---
                            bot_response = "Sorry, I am processing..." # Default
                            
                            try:
                                # 1. Search (Optional)
                                search_context = None
                                if ES_Available:
                                    search_context = search_elasticsearch(msg_body)
                                elif Mongo_Available:
                                    search_context = search_mongodb(msg_body)
                                
                                # 2. Ask AI
                                print("🤔 Asking AI Brain...")
                                bot_response = ask_brain(msg_body, context=search_context)
                                print(f"🤖 AI RESPONSE: {bot_response}")

                            except Exception as e:
                                print(f"❌ AI/DB ERROR: {e}")
                                print("⚠️ FALLBACK: Sending Static Message")
                                bot_response = "🤖 Keep Calm! I am alive, but my brain had a small error. (Static Reply)"

                            # 3. Send Response
                            print(f"📤 SENDING REPLY TO {phone_number}...")
                            send_whatsapp_message(phone_number, bot_response)
                            print("✅ REPLY SENT SUCCESSFULLY!")

                    elif "statuses" in value:
                        # Ack status updates (delivered/read)
                        stat = value["statuses"][0]["status"]
                        print(f"ℹ️ STATUS UPDATE: {stat}")
                    else:
                        print("❓ UNKNOWN EVENT TYPE")

        return {"status": "ok"}
        
    except Exception as e:
        print(f"❌ CRITICAL WEBHOOK ERROR: {e}")
        logger.error(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}


# --- HELPER FUNCTIONS ---

def send_whatsapp_message(to_number, message_body):
    """
    Sends a text message via WhatsApp API
    """
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        logger.error("Cannot send message: Missing WHATSAPP_TOKEN or PHONE_NUMBER_ID in .env")
        print("DEBUG: ERROR: Missing WHATSAPP_TOKEN or PHONE_NUMBER_ID")
        return {"status": "error", "error": "Missing WHATSAPP_TOKEN or PHONE_NUMBER_ID"}

    url = f"https://graph.facebook.com/v17.0/{PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message_body}
    }
    
    try:
        print(f"DEBUG: Attempting to send message to {to_number}")
        print(f"DEBUG: Payload: {payload}")
        
        response = requests.post(url, json=payload, headers=headers)
        
        print(f"DEBUG: Facebook API Response Code: {response.status_code}")
        print(f"DEBUG: Facebook API Response Body: {response.text}")
        
        response.raise_for_status()
        logger.info(f"Message sent to {to_number}: {message_body[:20]}...")
        return {"status": "success", "data": response.json()}
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to send message: {e}")
        print(f"DEBUG: ERROR sending message: {e}") # Explicit print for user
        return {"status": "error", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

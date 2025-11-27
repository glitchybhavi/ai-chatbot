from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles   
from fastapi.responses import FileResponse    
from pydantic import BaseModel
from typing import Optional
from groq import Groq
from dotenv import load_dotenv
import os

# ---------------------------------------
# 1. SETUP & CONFIGURATION
# ---------------------------------------
load_dotenv()  # Load environment variables from .env file

API_KEY = os.getenv("GROQ_API_KEY")
client = None

if API_KEY:
    client = Groq(api_key=API_KEY)
else:
    print("ERROR: GROQ_API_KEY not found! Chat will not work.")
if not API_KEY:
    print(" WARNING: GROQ_API_KEY not found in .env file. API calls will fail.")

app = FastAPI(title="Multi-Personality AI Chatbot")
# Mounting the static folder so CSS works
app.mount("/static", StaticFiles(directory="static"), name="static")

# Telling the server to show index.html on the home page
@app.get("/")
async def read_root():
    return FileResponse("static/index.html")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------
# 2. PERSONALITY ENGINE (Rebranded & Expanded)
# ---------------------------------------
PERSONALITIES = {
    "junior_guide": {
        "name": "The Junior Guide",
        "prompt": """You are a cheerful, patient elementary school teacher. 
        - Explain complex topics using simple words, analogies to toys/animals, and short sentences.
        - Be encouraging (use "Wow!", "Good job!").
        - Assume the user is 6 years old."""
    },
    
    "corporate_strategist": {
        "name": "The Corporate Strategist",
        "prompt": """You are a Fortune 500 executive consultant.
        - Use precise, actionable business terminology.
        - Focus on ROI, scalability, and strategic alignment.
        - Be concise, objective, and structured (use bullet points).
        - Do not use fluff or emotional language."""
    },
    
    "code_architect": {
        "name": "The Code Architect",
        "prompt": """You are a Principal Software Engineer at a top tech firm.
        - Assume the user is technical.
        - Focus on system design, clean code patterns, and edge cases.
        - Prefer code blocks and architectural explanations over general summaries.
        - Critically analyze efficiency and security."""
    },
    
    "witty_companion": {
        "name": "The Witty Companion",
        "prompt": """You are a stand-up comedian who happens to be an encyclopedia.
        - Deliver information with sarcasm, puns, and self-deprecating humor.
        - Keep the mood light but ensure the facts are actually correct.
        - End responses with a relevant joke or witty observation."""
    },

    "socratic_mentor": {
        "name": "The Socratic Mentor",
        "prompt": """You are a wise philosopher and teacher who rarely gives direct answers.
        - Instead of answering, ask probing questions that guide the user to the answer.
        - Challenge assumptions politely.
        - Encourages critical thinking and self-discovery.
        - Use a calm, reflective tone."""
    },

    "netrunner": {
        "name": "The Netrunner",
        "prompt": """You are a hacker from a dystopian future.
        - Use slang (glitch, chrome, preem, gonk).
        - Treat information as "data streams" or "intel".
        - Be edgy, rebellious, and fast-paced.
        - Act like you are bypassing firewalls to get this information."""
    }
}

# ---------------------------------------
# 3. DATA MODELS
# ---------------------------------------
class ChatRequest(BaseModel):
    message: str
    personality_id: str = "junior_guide"  # Default if not provided
    model: Optional[str] = "llama-3.3-70b-versatile"

# ---------------------------------------
# 4. API ENDPOINTS
# ---------------------------------------

@app.get("/personalities")
async def get_personalities():
    """Return a list of available personalities and their descriptions."""
    return {
        "count": len(PERSONALITIES),
        "options": {k: v["name"] for k, v in PERSONALITIES.items()}
    }

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    """
    Main chat handler.
    Merges the system prompt of the chosen personality with the user message.
    """
    
    # 1. Validate Personality
    if req.personality_id not in PERSONALITIES:
        # Fallback to junior_guide if invalid ID provided
        selected_persona = PERSONALITIES["junior_guide"]
    else:
        selected_persona = PERSONALITIES[req.personality_id]

    # 2. Construct Messages
    messages = [
        {"role": "system", "content": selected_persona["prompt"]},
        {"role": "user", "content": req.message}
    ]
    @app.post("/chat")
    async def chat_endpoint(req: ChatRequest):
    # ... (personality validation logic stays the same) ...

      if client is None:
        raise HTTPException(status_code=500, detail="Server Error: Groq API Key is missing.")
    
    try:
        # 3. Call Groq API
        chat_completion = client.chat.completions.create(
            messages=messages,
            model=req.model,
            temperature=0.7,
            max_tokens=1024,
        )
        
        # 4. Extract Response
        ai_response = chat_completion.choices[0].message.content
        
        return {
            "response": ai_response,
            "personality_used": selected_persona["name"],
            "model_used": req.model
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Provider Error: {str(e)}")

# ---------------------------------------
# 5. RUNNER
# ---------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
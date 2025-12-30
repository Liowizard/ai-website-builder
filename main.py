from fastapi import FastAPI
from pydantic import BaseModel
from groq import Groq
from fastapi.middleware.cors import CORSMiddleware
import dotenv
dotenv.load_dotenv()

import os

# ---------------- CONFIG ----------------
GROQ_API_KEY= os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

app = FastAPI()

# Allow Vue.js frontend to call API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- MODELS ----------------
class PromptRequest(BaseModel):
    prompt: str
    previous_html: str = ""


# ---------------- UTILITIES ----------------
def clean_html(html_code):
    html_code = html_code.strip()
    if html_code.startswith("```html"):
        html_code = html_code[len("```html"):].strip()
    if html_code.startswith("```"):
        html_code = html_code[3:].strip()
    if html_code.endswith("```"):
        html_code = html_code[:-3].strip()
    return html_code


def generate_html_and_response(prompt: str, previous_html: str = ""):
    system_content = (
        "You are an expert frontend developer. "
        "All links (<a>) must have target='_blank'. "
        "All buttons must NOT submit forms that reload the page. "
        "You must ALWAYS respond in the following format:\n\n"
        "===ASSISTANT MESSAGE===\n"
        "<Your message>\n\n"
        "===HTML CODE===\n"
        "<Full HTML page with valid HTML + CSS>\n"
    )

    if previous_html:
        system_content += f"\n\nHere is the current HTML:\n{previous_html}\nUpdate it according to user's instructions."

    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_content},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=3000
    )

    full_response = completion.choices[0].message.content
    assistant_msg = ""
    html_code = previous_html or ""
    # html_code = html_code

    if "===ASSISTANT MESSAGE===" in full_response and "===HTML CODE===" in full_response:
        parts = full_response.split("===HTML CODE===")
        assistant_msg = parts[0].replace("===ASSISTANT MESSAGE===", "").strip()
        html_code = parts[1].strip()

    return assistant_msg, clean_html(html_code)

# ---------------- API ROUTE ----------------
@app.post("/generate")
async def generate(request: PromptRequest):
    assistant_msg, html_code = generate_html_and_response(request.prompt, request.previous_html)
    warning = ""
    if not html_code.lower().strip().endswith("</html>"):
        warning = (
            "The generated HTML may be incomplete due to token limits. "
        )

    return {
        "assistant_message": assistant_msg,
        "html": html_code,
        "warning": warning
    }

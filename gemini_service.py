import google.generativeai as genai
from dotenv import load_dotenv
import os
import json

load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel(
    "gemini-3.1-flash-lite-preview"
)

def generate_solutions(cpp_code):

    prompt = f"""
You are a DSA expert.

Convert the given CPP solution into:

1. Java
2. C
3. Python

make NO changes in the cpp code or comments, output it as it is.
make sure to add comments for Java, C, and Python.

Also determine:

- Time Complexity - only give the time complexity no explanation
- Space Complexity - only give the space complexity no explanation

Return ONLY JSON.

Format:

{{
    "C++":"...",
    "Java":"...",
    "C":"...",
    "Python":"...",
    "time_complexity":"...",
    "space_complexity":"..."
}}

CPP CODE:

{cpp_code}
"""

    response = model.generate_content(prompt)

    text = response.text.strip()

    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    data = json.loads(text)
    data["C++"] = cpp_code
    return data
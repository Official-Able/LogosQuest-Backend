import os
import json
import requests

import os

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

url = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    # Optional app attribution headers:
    # "HTTP-Referer": "https://your-site.com",
    # "X-OpenRouter-Title": "LogosQuest",
}

system_prompt = """
You are a biblical scholar and quiz writer.

Generate accurate Bible quiz questions only.

Rules:
- Base the question on real scripture.
- Do not invent verses.
- Return exactly 1 multiple-choice question.
- Return exactly 4 options: A, B, C, D.
- Only one option may be correct.
- Include a short explanation.
- Include at least one scripture citation.
- Return JSON only, with no markdown fences.
"""

user_prompt = """
Generate 1 EASY Bible quiz question for a mobile app called LogosQuest.

Return this JSON shape exactly:
{
  "question": "string",
  "options": {
    "A": "string",
    "B": "string",
    "C": "string",
    "D": "string"
  },
  "correct_answer": "A",
  "explanation": "string",
  "citation": "Book Chapter:Verse"
}
"""

payload = {
    "model": "openai/gpt-5.2",
    "messages": [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ],
    "temperature": 0.2,
    "max_tokens": 250
}

response = requests.post(url, headers=headers, json=payload, timeout=60)

print("STATUS:", response.status_code)
print(response.text)
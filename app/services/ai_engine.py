import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def normalize_question(payload: dict) -> dict:
    raw_options = payload.get("options", {})

    options = []
    for key in ["A", "B", "C", "D"]:
        options.append({
            "key": key,
            "text": str(raw_options.get(key, "")).strip()
        })

    return {
        "question": str(payload.get("question", "")).strip(),
        "options": options,
        "correct_answer": str(payload.get("correct_answer", "")).strip(),
        "explanation": str(payload.get("explanation", "")).strip(),
        "citation": str(payload.get("citation", "")).strip()
    }


def validate_question(payload: dict) -> None:
    if not payload.get("question"):
        raise Exception("Missing question")

    if not payload.get("options"):
        raise Exception("Missing options")

    for key in ["A", "B", "C", "D"]:
        if key not in payload["options"]:
            raise Exception(f"Missing option {key}")
        if not str(payload["options"][key]).strip():
            raise Exception(f"Empty option {key}")

    if payload.get("correct_answer") not in ["A", "B", "C", "D"]:
        raise Exception("Invalid correct answer")

    if not payload.get("explanation"):
        raise Exception("Missing explanation")

    if not payload.get("citation"):
        raise Exception("Missing citation")


def build_recent_questions_block(recent_questions: list[str]):
    if not recent_questions:
        return "None"

    return "\n".join([f"- {q}" for q in recent_questions])


def generate_bible_question(difficulty: str, scope: str, recent_questions=None):
    questions = generate_bible_questions_batch(
        difficulty=difficulty,
        scope=scope,
        total_questions=1,
        recent_questions=recent_questions or []
    )
    return questions[0]


def generate_bible_questions_batch(
    difficulty: str,
    scope: str,
    total_questions: int,
    recent_questions=None
):
    if recent_questions is None:
        recent_questions = []

    recent_block = build_recent_questions_block(recent_questions)

    prompt = f"""
You are a biblical scholar generating quiz questions for a premium mobile app called LogosQuest.

Generate exactly {total_questions} multiple-choice Bible quiz questions.

Rules:
- Every question must come from real scripture
- Do not invent verses
- Produce exactly 4 options: A, B, C, D
- Only one correct answer per question
- Include a short explanation
- Include a citation in this format: Book Chapter:Verse or Book Chapter:Verse-Verse
- Difficulty: {difficulty}
- Scope: {scope}
- Avoid repeating recent questions
- Avoid repeating the same person/event/theme within this batch if possible
- Keep questions clear, concise, and answerable
- Return ONLY valid JSON
- Do not wrap in markdown
- Do not add commentary before or after the JSON

Avoid repeating these recent questions:
{recent_block}

Return JSON with this exact shape:
{{
  "questions": [
    {{
      "question": "",
      "options": {{
        "A": "",
        "B": "",
        "C": "",
        "D": ""
      }},
      "correct_answer": "A",
      "explanation": "",
      "citation": ""
    }}
  ]
}}
"""

    response = client.responses.create(
        model=OPENAI_MODEL,
        input=prompt,
        max_output_tokens=1800
    )

    text = response.output_text.strip()

    try:
        parsed = json.loads(text)
    except Exception:
        raise Exception(f"Failed to parse AI output: {text}")

    if "questions" not in parsed:
        raise Exception("Missing 'questions' array in AI output")

    questions = parsed["questions"]

    if not isinstance(questions, list):
        raise Exception("'questions' must be a list")

    if len(questions) != total_questions:
        raise Exception(
            f"Expected {total_questions} questions but got {len(questions)}"
        )

    normalized = []
    seen_questions = set()

    for item in questions:
        validate_question(item)
        normalized_item = normalize_question(item)

        question_text = normalized_item["question"].lower().strip()
        if question_text in seen_questions:
            raise Exception("Duplicate question detected in batch output")

        seen_questions.add(question_text)
        normalized.append(normalized_item)

    return normalized

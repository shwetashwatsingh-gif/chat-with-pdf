
from google import genai
from core.config import GEMINI_API_KEY

client = genai.Client(api_key=GEMINI_API_KEY)


def generate_answer(question: str, context: str):

    prompt = f"""
    Answer the question using only the context provided below.

    If the answer is not available in the context,
    say: "The information is not available in the uploaded document."

    Context:
    {context}

    Question:
    {question}

    Answer:
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text

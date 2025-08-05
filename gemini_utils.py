from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

# Automatically loads GEMINI_API_KEY from the environment
client = genai.Client()


def generate_next_question(cv_text, chat_history):
    """
    Generates the next interview question based on CV and chat history.
    """
    try:
        prompt_parts = []

        prompt_parts.append(
            "You are a professional interview assistant. Your role is to simulate a realistic, thoughtful technical interview experience. Keep your questions concise and professional."
        )
        prompt_parts.append(
            f"The candidate's resume and specialty information is below. Use this to tailor your questions:\n{cv_text}"
        )

        if chat_history:
            prompt_parts.append(
                "Here are the previous interview turns with questions and candidate answers. Use them to inform your next question."
            )
            for turn in chat_history:
                prompt_parts.append(f"Question: {turn['question']}")
                prompt_parts.append(f"Answer: {turn['answer']}")

        prompt_parts.append(
            "Now generate the next interview question. It should be relevant to the candidate's resume and the discussion so far. Keep it under 100 words."
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt_parts
        )

        question = response.text.strip()
        print(f"DEBUG: Generated question from Gemini: {question}")
        return question

    except Exception as e:
        print(f"ERROR in generate_next_question: {e}")
        # Return a fallback question
        if not chat_history:
            return "Tell me about yourself and your background in software engineering."
        else:
            return "Can you elaborate on your experience with the technologies mentioned in your resume?"


def analyze_response(question, answer, history=None):
    """
    Analyzes the candidate's response to a given question, with optional history for context.
    """
    try:
        prompt_parts = []

        if history:
            for turn in history[:-1]:  # Don't include the current turn
                prompt_parts.append(f"Question: {turn['question']}")
                prompt_parts.append(f"Answer: {turn['answer']}")

        prompt_parts.append(
            f"Evaluate the following interview answer:\nQuestion: {question}\nAnswer: {answer}\n"
            f"Provide brief, constructive feedback on the response in 2-3 sentences. Focus on strengths and areas for improvement."
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt_parts
        )

        feedback = response.text.strip()
        print(f"DEBUG: Generated feedback from Gemini: {feedback}")
        return feedback

    except Exception as e:
        print(f"ERROR in analyze_response: {e}")
        return "Thank you for your response. Let's continue with the next question."
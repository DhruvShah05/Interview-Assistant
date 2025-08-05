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
            "You are a professional interview assistant conducting a technical interview. "
            "Your role is to simulate a realistic, thoughtful interview experience. "
            "Keep your questions concise, professional, and progressively more challenging. "
            "Focus on technical skills, problem-solving abilities, and practical experience."
        )

        prompt_parts.append(
            f"The candidate's resume and specialty information:\n{cv_text}\n"
            "Use this information to tailor your questions to their background and experience level."
        )

        if chat_history:
            prompt_parts.append(
                "Previous interview conversation (maintain context and build upon previous answers):"
            )
            for turn in chat_history:
                prompt_parts.append(f"Q: {turn['question']}")
                prompt_parts.append(f"A: {turn['answer']}")
                if turn.get('feedback'):
                    prompt_parts.append(f"Feedback: {turn['feedback']}")

            prompt_parts.append(
                f"Based on the {len(chat_history)} previous exchanges, generate the next logical interview question. "
                "Consider the candidate's responses and dive deeper into areas that need exploration, "
                "or move to new relevant topics. Make it appropriately challenging for their experience level."
            )
        else:
            prompt_parts.append(
                "This is the beginning of the interview. Start with an appropriate opening question "
                "that allows the candidate to introduce themselves and their relevant experience."
            )

        prompt_parts.append(
            "Generate one clear, focused interview question (under 100 words). "
            "Do not include multiple questions in one response."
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
        # Return a fallback question based on context
        if not chat_history:
            return "Tell me about yourself and your background in software engineering."
        elif len(chat_history) < 3:
            return "Can you walk me through your most significant technical project?"
        else:
            return "What challenges have you faced in your recent work, and how did you overcome them?"


def analyze_response(question, answer, history=None):
    """
    Analyzes the candidate's response to a given question, with conversation history for context.
    """
    try:
        prompt_parts = []

        prompt_parts.append(
            "You are an experienced technical interviewer providing constructive feedback. "
            "Analyze the candidate's response considering technical accuracy, communication clarity, "
            "depth of understanding, and relevance to the question asked."
        )

        if history and len(history) > 0:
            prompt_parts.append("Previous conversation context:")
            # Include recent history for context (last 3 exchanges to avoid token limits)
            recent_history = history[-3:] if len(history) > 3 else history
            for turn in recent_history[:-1]:  # Exclude current turn
                prompt_parts.append(f"Q: {turn['question']}")
                prompt_parts.append(f"A: {turn['answer']}")

        prompt_parts.append(
            f"Current exchange to evaluate:\n"
            f"Question: {question}\n"
            f"Candidate's Answer: {answer}\n\n"
            f"Provide brief, constructive feedback (2-3 sentences) focusing on:\n"
            f"- Strengths in their response\n"
            f"- Areas for improvement or clarification\n"
            f"- Technical accuracy if applicable\n"
            f"Keep the tone professional and encouraging while being honest about areas to improve."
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
        return "Thank you for your response. Your answer shows good understanding. Let's continue with the next question."


def generate_interview_summary(cv_text, chat_history):
    """
    Generates a summary of the interview performance for the candidate.
    """
    try:
        if not chat_history:
            return "No interview data available for summary."

        prompt_parts = []

        prompt_parts.append(
            "You are an experienced technical interviewer providing a comprehensive interview summary. "
            "Analyze the entire interview conversation and provide constructive feedback."
        )

        prompt_parts.append(f"Candidate's background:\n{cv_text}")

        prompt_parts.append("Complete interview conversation:")
        for i, turn in enumerate(chat_history, 1):
            prompt_parts.append(f"Question {i}: {turn['question']}")
            prompt_parts.append(f"Answer {i}: {turn['answer']}")

        prompt_parts.append(
            "Provide a comprehensive interview summary including:\n"
            "1. Overall performance assessment\n"
            "2. Key strengths demonstrated\n"
            "3. Areas for improvement\n"
            "4. Technical competencies observed\n"
            "5. Communication and problem-solving skills\n"
            "6. Recommendations for future interviews\n\n"
            "Keep the summary professional, constructive, and actionable."
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt_parts
        )

        summary = response.text.strip()
        print(f"DEBUG: Generated interview summary")
        return summary

    except Exception as e:
        print(f"ERROR in generate_interview_summary: {e}")
        return "Unable to generate interview summary at this time."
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
            "You are conducting an interview where the user will only hear your questions through text-to-speech (TTS). Phrase your questions naturally, as if you are speaking to the user in real time. Avoid long or complex sentences, and keep the flow conversational so the user can respond as if you are actually talking to them."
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
                if turn.get('response'):  # For voice interviews
                    prompt_parts.append(f"Response: {turn['response']}")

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


def generate_voice_response(question, answer, history=None, cv_text=""):
    """
    Generates a natural conversational response for voice interviews.
    This response will be sent to HeyGen avatar to speak.
    NO REAL-TIME FEEDBACK - just conversational acknowledgment.
    """
    try:
        prompt_parts = []

        prompt_parts.append(
            "You are an experienced technical interviewer conducting a voice interview. "
            "Generate a brief, natural conversational acknowledgment that shows you heard "
            "and understood the candidate's answer. Keep it concise (1-2 sentences) since this "
            "will be spoken by an avatar. The tone should be warm, professional, and encouraging. "
            "DO NOT provide detailed feedback or analysis - just acknowledge their response naturally."
        )

        if cv_text:
            prompt_parts.append(f"Candidate's background:\n{cv_text}\n")

        if history and len(history) > 0:
            prompt_parts.append("Previous conversation context:")
            # Include recent history for context (last 2 exchanges to avoid token limits)
            recent_history = history[-2:] if len(history) > 2 else history
            for turn in recent_history[:-1]:  # Exclude current turn
                prompt_parts.append(f"Q: {turn['question']}")
                prompt_parts.append(f"A: {turn['answer']}")
                if turn.get('response'):
                    prompt_parts.append(f"Response: {turn['response']}")

        prompt_parts.append(
            f"Current exchange:\n"
            f"Question: {question}\n"
            f"Candidate's Answer: {answer}\n\n"
            f"Generate a brief, natural spoken acknowledgment (1-2 sentences) that:\n"
            f"- Shows you heard and understood their answer\n"
            f"- Maintains natural conversation flow\n"
            f"- Uses conversational language suitable for speech\n"
            f"- Does NOT provide detailed feedback or analysis\n\n"
            f"Examples of good responses:\n"
            f"- 'I see, that sounds like valuable experience.'\n"
            f"- 'That's interesting, thank you for sharing that.'\n"
            f"- 'Understood, I appreciate the detail you provided.'\n"
            f"- 'That makes sense given your background.'"
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt_parts
        )

        voice_response = response.text.strip()
        print(f"DEBUG: Generated voice response from Gemini: {voice_response}")
        return voice_response

    except Exception as e:
        print(f"ERROR in generate_voice_response: {e}")
        return "Thank you for that response."


def generate_interview_summary(cv_text, chat_history):
    """
    Generates a comprehensive final summary of the interview performance for the candidate.
    This is the ONLY place where detailed feedback is provided.
    """
    try:
        if not chat_history:
            return "No interview data available for summary."

        prompt_parts = []

        prompt_parts.append(
            "You are an experienced technical interviewer providing a comprehensive final interview summary. "
            "Analyze the entire interview conversation and provide detailed constructive feedback. "
            "This is the only feedback the candidate will receive, so make it thorough and actionable."
        )

        prompt_parts.append(f"Candidate's background:\n{cv_text}")

        prompt_parts.append("Complete interview conversation:")
        for i, turn in enumerate(chat_history, 1):
            prompt_parts.append(f"Question {i}: {turn['question']}")
            prompt_parts.append(f"Answer {i}: {turn['answer']}")
            if turn.get('response'):  # Voice interviews
                prompt_parts.append(f"Acknowledgment {i}: {turn['response']}")

        prompt_parts.append(
            "Provide a comprehensive interview summary with the following structure:\n\n"
            "## Overall Performance Assessment\n"
            "[Provide an overall assessment of their interview performance]\n\n"
            "## Key Strengths Demonstrated\n"
            "[List and explain the candidate's main strengths shown during the interview]\n\n"
            "## Areas for Improvement\n"
            "[Identify specific areas where the candidate could improve]\n\n"
            "## Technical Competencies Observed\n"
            "[Analyze their technical knowledge and skills demonstrated]\n\n"
            "## Communication and Problem-Solving Skills\n"
            "[Evaluate how well they communicated and approached problems]\n\n"
            "## Specific Answer Analysis\n"
            "[Provide feedback on specific answers that were particularly strong or could be improved]\n\n"
            "## Recommendations for Future Interviews\n"
            "[Give actionable advice for improving future interview performance]\n\n"
            "Keep the summary professional, constructive, balanced, and actionable. "
            "Provide specific examples from their responses where possible."
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt_parts
        )

        summary = response.text.strip()
        print(f"DEBUG: Generated comprehensive interview summary")
        return summary

    except Exception as e:
        print(f"ERROR in generate_interview_summary: {e}")
        return "Unable to generate interview summary at this time. Please contact support."
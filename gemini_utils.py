import base64
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
import time

load_dotenv()

# Initialize Gemini client with API key
client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY"),
)

MODEL = "gemini-2.5-flash"
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

# Session storage (in-memory)
interview_sessions = {}


def get_or_create_session(session_id):
    """Get or create a chat session for context management"""
    if session_id not in interview_sessions:
        interview_sessions[session_id] = {
            "gemini_contents": [],  # Full Gemini conversation history
            "pdf_data": None,
            "pdf_added": False
        }
    return interview_sessions[session_id]


def add_user_answer_to_session(user_answer, session_id="default"):
    """
    Add user's answer to the Gemini conversation history.
    This should be called after each user response, before generating next question.
    """
    try:
        session = get_or_create_session(session_id)
        
        # Add user's answer to conversation
        session["gemini_contents"].append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_answer)]
            )
        )
        
        print(f"DEBUG: Added user answer to session (turn {len(session['gemini_contents'])})")
        
    except Exception as e:
        print(f"ERROR in add_user_answer_to_session: {e}")
        import traceback
        traceback.print_exc()


def generate_next_question(cv_file_data, chat_history, session_id="default"):
    """
    Generates the next interview question using Gemini's built-in session management.
    Maintains full conversation history with Gemini for contextual questions.
    PDF is sent only once at the beginning of the conversation.
    """
    for attempt in range(MAX_RETRIES):
        try:
            session = get_or_create_session(session_id)
            
            # Store PDF data if not already stored
            if cv_file_data and not session["pdf_data"]:
                session["pdf_data"] = cv_file_data
            
            # Determine question number
            question_num = len(chat_history) if chat_history else 0
            
            # If this is the first question, initialize the conversation with system prompt + PDF
            if question_num == 0:
                parts = []
                
                # Add PDF at the start (ONLY ONCE)
                if session["pdf_data"]:
                    parts.append(types.Part.from_bytes(
                        data=session["pdf_data"],
                        mime_type="application/pdf"
                    ))
                    print(f"DEBUG: PDF attached to first message ({len(session['pdf_data'])} bytes)")
                
                # Add initial system prompt
                prompt = (
                    "You are a professional interview assistant conducting a technical interview. "
                    "Your role is to simulate a realistic, thoughtful interview experience. "
                    "Keep your questions concise, professional, and progressively more challenging. "
                    "Focus on technical skills, problem-solving abilities, and practical experience. "
                    "You are conducting an interview where the user will only hear your questions through text-to-speech (TTS). "
                    "Phrase your questions naturally, as if you are speaking to the user in real time. "
                    "Avoid long or complex sentences, and keep the flow conversational.\n\n"
                )
                
                if session["pdf_data"]:
                    prompt += "I have analyzed the candidate's resume (PDF provided above).\n\n"
                
                prompt += (
                    "This is the beginning of the interview. Start with an appropriate opening question "
                    "that allows the candidate to introduce themselves and their relevant experience.\n\n"
                    "Generate one clear, focused interview question (under 100 words). Do not include multiple questions."
                )
                
                parts.append(types.Part.from_text(text=prompt))
                
                # Initialize Gemini conversation with first user message
                session["gemini_contents"] = [
                    types.Content(role="user", parts=parts)
                ]
                print(f"DEBUG: Initialized Gemini session with {len(parts)} parts (PDF + prompt)")
            
            # Use the built-up conversation history (PDF already in first message)
            contents = session["gemini_contents"]
            
            generate_content_config = types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(
                    thinking_budget=0,
                ),
                safety_settings=[
                    types.SafetySetting(
                        category="HARM_CATEGORY_HARASSMENT",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_HATE_SPEECH",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_DANGEROUS_CONTENT",
                        threshold="BLOCK_NONE",
                    ),
                ],
                response_mime_type="text/plain",
            )
            
            print(f"DEBUG: Sending request to Gemini (attempt {attempt + 1}/{MAX_RETRIES})...")
            
            # Generate question using full conversation history
            full_response = ""
            for chunk in client.models.generate_content_stream(
                model=MODEL,
                contents=contents,
                config=generate_content_config,
            ):
                full_response += chunk.text
            
            question = full_response.strip()
            
            # Add model's response to conversation history
            session["gemini_contents"].append(
                types.Content(
                    role="model",
                    parts=[types.Part.from_text(text=question)]
                )
            )
            
            print(f"DEBUG: Generated question from Gemini (turn {len(session['gemini_contents'])}): {question}")
            return question

        except Exception as e:
            error_msg = str(e)
            print(f"ERROR in generate_next_question (attempt {attempt + 1}/{MAX_RETRIES}): {error_msg}")
            
            if attempt < MAX_RETRIES - 1:
                if "timeout" in error_msg.lower() or "unavailable" in error_msg.lower():
                    print(f"Network issue detected. Retrying in {RETRY_DELAY} seconds...")
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    # For non-network errors, don't retry
                    import traceback
                    traceback.print_exc()
                    break
            else:
                import traceback
                traceback.print_exc()
        
    # Return a fallback question if all retries failed
    question_num = len(chat_history) if chat_history else 0
    if question_num == 0:
        return "Tell me about yourself and your background."
    elif question_num < 3:
        return "Can you walk me through your most significant technical project?"
    else:
        return "What challenges have you faced in your recent work, and how did you overcome them?"


def generate_voice_response(question, answer, history=None, cv_file_data=None, session_id="default"):
    """
    DEPRECATED: This function is no longer used.
    Voice responses are generated directly through the session-based conversation.
    Keeping for backward compatibility only.
    """
    print("WARNING: generate_voice_response is deprecated. Use session-based conversation instead.")
    return "Understood."


def generate_interview_summary(cv_file_data, chat_history, session_id="default"):
    """
    Generates a comprehensive final summary of the interview performance.
    This is a separate request (not using the session) to provide detailed feedback.
    PDF and full conversation history are sent for context.
    """
    for attempt in range(MAX_RETRIES):
        try:
            if not chat_history:
                return "No interview data available for summary."

            # Create a separate summary request with full context
            parts = []
            
            # Add PDF if available
            if cv_file_data:
                parts.append(types.Part.from_bytes(
                    data=cv_file_data,
                    mime_type="application/pdf"
                ))
                print(f"DEBUG: PDF attached to summary request ({len(cv_file_data)} bytes)")
            
            prompt = (
                "You are an experienced technical interviewer providing a comprehensive final interview summary. "
                "Analyze the entire interview conversation and provide detailed constructive feedback. "
                "This is the only feedback the candidate will receive, so make it thorough and actionable.\n\n"
            )
            
            if cv_file_data:
                prompt += "Candidate's resume is provided in the PDF above.\n\n"
            
            prompt += "Complete interview conversation:\n"
            for i, turn in enumerate(chat_history, 1):
                prompt += f"Question {i}: {turn['question']}\n"
                prompt += f"Answer {i}: {turn['answer']}\n"
            
            prompt += (
                "\nProvide a comprehensive interview summary with the following structure:\n\n"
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
            
            parts.append(types.Part.from_text(text=prompt))
            
            contents = [
                types.Content(
                    role="user",
                    parts=parts,
                ),
            ]
            
            generate_content_config = types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(
                    thinking_budget=0,
                ),
                safety_settings=[
                    types.SafetySetting(
                        category="HARM_CATEGORY_HARASSMENT",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_HATE_SPEECH",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        threshold="BLOCK_NONE",
                    ),
                    types.SafetySetting(
                        category="HARM_CATEGORY_DANGEROUS_CONTENT",
                        threshold="BLOCK_NONE",
                    ),
                ],
                response_mime_type="text/plain",
            )
            
            print(f"DEBUG: Generating summary (attempt {attempt + 1}/{MAX_RETRIES})...")
            
            full_response = ""
            for chunk in client.models.generate_content_stream(
                model=MODEL,
                contents=contents,
                config=generate_content_config,
            ):
                if chunk.text:
                    full_response += chunk.text
            
            summary = full_response.strip()
            print(f"DEBUG: Generated comprehensive interview summary ({len(summary)} chars)")
            return summary

        except Exception as e:
            error_msg = str(e)
            print(f"ERROR in generate_interview_summary (attempt {attempt + 1}/{MAX_RETRIES}): {error_msg}")
            
            if attempt < MAX_RETRIES - 1:
                if "timeout" in error_msg.lower() or "unavailable" in error_msg.lower():
                    print(f"Network issue detected. Retrying in {RETRY_DELAY} seconds...")
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    import traceback
                    traceback.print_exc()
                    break
            else:
                import traceback
                traceback.print_exc()
    
    return "Unable to generate interview summary at this time. Please try again later."
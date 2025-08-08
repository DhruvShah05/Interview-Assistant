from faster_whisper import WhisperModel

# Initialize model once
model = WhisperModel(model_size_or_path="base.en")


def transcribe(audio_path):
    """
    Transcribe audio file using Faster Whisper
    Returns the transcribed text as a string
    """
    try:
        segments, info = model.transcribe(audio_path)

        # Extract text from all segments
        transcription = ""
        for segment in segments:
            transcription += segment.text + " "

        return transcription.strip()
    except Exception as e:
        print(f"Error in transcription: {e}")
        return ""
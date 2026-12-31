from groq import Groq
from django.conf import settings


def transcribe_audio(audio_path):

    api_key = settings.GROQ_API_KEY

    if not api_key:
        raise ValueError('Groq API key is missing.')

    client = Groq(api_key=api_key)

    with open(audio_path, 'rb') as audio_file:

        transcription = client.audio.transcriptions.create(
            file=audio_file,
            model='whisper-large-v3',
            language='en',
            response_format='json',
            temperature=0,
            prompt=(
                'This is employee workplace feedback. '
                'The conversation may contain technical terms '
                'about software development, computers, '
                'downloads, projects and system issues. '
                'Transcribe the spoken words accurately.'
            )
        )

    return transcription.text.strip()
import os
from google import genai
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def generate_lesson_from_pdf(file_path):
    """
    Takes a PDF file path, sends it to Gemini, and returns an HTML formatted lesson.
    """
    # 1. Initialize the client using your key from settings
    if not settings.GEMINI_API_KEY:
        raise ImproperlyConfigured("Set GEMINI_API_KEY in the environment to generate lessons.")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    # 2. Upload the file to Gemini's servers securely
    gemini_file = client.files.upload(file=file_path)

    # 3. Create the prompt (You can customize this to fit your teaching style!)
    prompt = """
    You are an expert educator. Read this uploaded document and generate a comprehensive lesson based on it.
    Please format your response strictly in HTML (using <h2>, <h3>, <p>, <ul>, <li> tags) so it looks good in a rich text editor.
    Render equations with LaTeX. Use \( and \) for inline equations and \[ and \] for display equations.
    Do not use dollar signs as math delimiters, and do not put equations in code blocks.
    Include:
    - A brief engaging introduction.
    - The core concepts explained clearly.
    - A summary of the key takeaways.
    Do NOT include ```html markdown blocks, just return the raw HTML code.
    """

    # 4. Generate the content using the fast and capable Flash model
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[gemini_file, prompt]
    )

    return response.text

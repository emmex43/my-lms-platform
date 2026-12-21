from google import genai

# Paste your real API key right here inside the quotes
API_KEY = "YOUR_ACTUAL_API_KEY_HERE"

print("Attempting to connect to Gemini...")

try:
    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents='Hello, Gemini! Can you hear me?'
    )
    print("✅ SUCCESS! Gemini says:", response.text)
    
except Exception as e:
    print("❌ CONNECTION FAILED:")
    print(e)
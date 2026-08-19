import os
from groq import Groq

key = os.getenv("GROQ_API_KEY", "")
if not key:
    print("GROQ_API_KEY is not set.")
    exit(0)

client = Groq(api_key=key)

try:
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "user", "content": "What is Spring Boot in 1 line?"}
        ],
        temperature=0.7,
        max_completion_tokens=100
    )
    print("SUCCESS with llama-3.3-70b-versatile!")
    print(completion.choices[0].message.content)
except Exception as e:
    print(f"FAILED: {e}")

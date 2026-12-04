from dotenv import load_dotenv
import anthropic

load_dotenv()                      # reads ANTHROPIC_API_KEY from .env

client = anthropic.Anthropic()     # automatically picks up the key

response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=200,
    messages=[
        {"role": "user", "content": "Say hello to a new drone pilot in one sentence."}
    ],
)

print(response.content[0].text)
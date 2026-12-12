import os
from dotenv import load_dotenv
import anthropic

load_dotenv()
client = anthropic.Anthropic(
    api_key=os.environ["AI_GATEWAY_API_KEY"],
    base_url="https://ai-gateway.vercel.sh",
)
msg = client.messages.create(
    model=os.environ["LLM_MODEL"],
    max_tokens=200,
    messages=[{"role": "user", "content": "Dis bonjour en une phrase."}],
)
print(msg.content[0].text)
print(msg.usage)
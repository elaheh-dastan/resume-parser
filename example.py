"""
Example usage of the OpenAI-like SDK client.
"""
import asyncio
import logging
from sdk import OpenAIClient

# Setup logging to see token and elapsed time information
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


async def main():
    # Initialize the client
    client = OpenAIClient(
        api_key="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",
        model="google/gemini-2.0-flash-exp:free",
        base_url="https://openrouter.ai/api",  # or your custom endpoint
    )
    
    try:
        # Example 1: Chat completions
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, how are you?"}
        ]
        
        response = await client.chat_completions(
            messages=messages,
            temperature=0.7,
            max_tokens=100
        )
        
        print("Chat completion response:")
        print(response)
        
        # Example 2: Text completions
        response = await client.completions(
            prompt="The future of AI is",
            temperature=0.7,
            max_tokens=50
        )
        
        print("\nCompletion response:")
        print(response)
        
    finally:
        # Always close the client
        await client.close()


# Alternative: Using context manager
async def main_with_context():
    async with OpenAIClient(
        api_key="your-api-key-here",
        model="gpt-3.5-turbo",
        base_url="https://api.openai.com",
    ) as client:
        messages = [
            {"role": "user", "content": "What is Python?"}
        ]
        
        response = await client.chat_completions(messages=messages)
        print(response)


if __name__ == "__main__":
    asyncio.run(main())


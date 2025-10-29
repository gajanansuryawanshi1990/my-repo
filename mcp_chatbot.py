import os
import json
from dotenv import load_dotenv
import asyncio
# Load environment variables from .env file
load_dotenv()

from openai import AzureOpenAI
# Import the tools specification and the tool execution function from mcp_client.py
from mcp_client import TOOLS_SPEC, call_fastapi_tool

# Azure OpenAI Configuration
AOAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AOAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AOAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AOAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION")
AOAI_CHAT_MODEL = os.getenv("AZURE_OPENAI_CHAT_MODEL")

# Validate required environment variables
required_env_vars = {
    "AZURE_OPENAI_ENDPOINT": AOAI_ENDPOINT,
    "AZURE_OPENAI_API_KEY": AOAI_API_KEY,
    "AZURE_OPENAI_CHAT_MODEL": AOAI_CHAT_MODEL,
    "AZURE_OPENAI_API_VERSION": AOAI_API_VERSION
}

missing_vars = [key for key, value in required_env_vars.items() if not value]
if missing_vars:
    raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")

# Initialize Azure OpenAI Client
client = AzureOpenAI(
    api_key=AOAI_API_KEY,
    azure_endpoint=AOAI_ENDPOINT,
    api_version=AOAI_API_VERSION
)

async def run_chatbot():
    print("Welcome to the Patient Management Chatbot!")
    print("Type 'exit' to quit.\n")

    messages = [
        {
            "role": "system",
            "content": '''You are a helpful assistant that can manage patient and
            doctor information. Use the available tools to answer questions and fulfill requests. Always provide clear,
            professional and summarized responses.'''
        },
    ]

    while True:
        try:
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['exit', 'quit', 'bye']:
                print("Bot: Goodbye! Have a great day!")
                break

            messages.append({"role": "user", "content": user_input})

            # Step 1: Send user input and conversation history to the model
            response = client.chat.completions.create(
                model=AOAI_CHAT_MODEL,
                messages=messages,
                tools=TOOLS_SPEC,
                tool_choice="auto",
            )

            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls

            # Step 2: Check if the model wants to call a tool
            if tool_calls:
                print("Bot: Looking up information...\n")
                
                # Convert response_message to dict for appending
                messages.append({
                    "role": "assistant",
                    "content": response_message.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        } for tc in tool_calls
                    ]
                })

                # Step 3: Execute the tool calls
                for tool_call in tool_calls:
                    print(f"  → Calling: {tool_call.function.name}")
                    
                    try:
                        tool_output = await call_fastapi_tool(tool_call)
                        
                        # Check if tool execution returned an error
                        if isinstance(tool_output, dict) and "error" in tool_output:
                            print(f"  ✗ Error: {tool_output['error']}")
                        else:
                            print(f"  ✓ Success")

                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": tool_call.function.name,
                            "content": json.dumps(tool_output),
                        })
                    except Exception as e:
                        print(f"  ✗ Tool execution error: {str(e)}")
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": tool_call.function.name,
                            "content": json.dumps({"error": f"Tool execution failed: {str(e)}"}),
                        })

                print()  # Empty line for readability

                # Step 4: Send tool output back to the model for final response
                final_response = client.chat.completions.create(
                    model=AOAI_CHAT_MODEL,
                    messages=messages,
                )
                
                final_message = final_response.choices[0].message
                print(f"Bot: {final_message.content}\n")
                messages.append({"role": "assistant", "content": final_message.content})

            else:
                # If no tool call, just print the model's direct response
                print(f"Bot: {response_message.content}\n")
                messages.append({"role": "assistant", "content": response_message.content})

        except KeyboardInterrupt:
            print("\n\nBot: Interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\nBot: I encountered an error: {str(e)}")
            print("Please try again.\n")
            # Don't append error to messages to avoid polluting conversation history

if __name__ == "__main__":
    try:
        asyncio.run(run_chatbot())
    except KeyboardInterrupt:
        print("\nExiting...")
    except Exception as e:
        print(f"Fatal error: {e}")
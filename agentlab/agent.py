import json

from ollama import chat


def call_model(messages, tools):
    response = chat(model="qwen3:4b", messages=messages, tools=tools, think=False)
    return response.message

DEFAULT_SYSTEM_PROMPT = "You are a customer service agent, use available tools when necessary"

def run_agent(user_input,
    toolbox,
    max_steps=8,
    model=call_model,
    system_prompt=DEFAULT_SYSTEM_PROMPT,):
#Building Conversation History
    messages = [
        {
            "role": "system",
            "content": system_prompt,
        },
        {
            "role": "user",
            "content": user_input
        }
    ]
    for step in range(max_steps):

        reply = model (messages, toolbox.schemas)

        # Append the assistant's response
        messages.append(reply)

        # 3. Check whether the model is finished
        if not reply.tool_calls:
            return reply.content, messages
        
        for call in reply.tool_calls:
            name = call.function.name
            arguments = call.function.arguments

            try:
                result = toolbox.call(name, arguments)
            except Exception as exc:  # noqa: BLE001
                result = {"error": "tool_failed", "message": str(exc)}
            messages.append(
                {"role": "tool", "tool_name": name, "content": json.dumps(result)}
            )
 # Ask the model   
    return "Maximum steps reached.", messages 
import json

import anthropic
from dotenv import load_dotenv

from tools import get_weather

load_dotenv()
client = anthropic.Anthropic()

MODEL = "claude-sonnet-5-5"
MAX_STEPS = 5  # safety limit so the agent can't loop forever

SYSTEM_PROMPT = """You are a preflight assistant for FAA Part 107 drone pilots.
Help the pilot decide if a flight is GO or NO-GO.

Rules:
- Always use your tools to get real data. Never guess the weather.
- get_weather returns weather_ok and violations, computed by code.
  Never override them. If weather_ok is false, the verdict is NO-GO.
- If a tool returns an error, explain what you could not check and lean NO-GO.
- End with one line: "VERDICT: GO" or "VERDICT: NO-GO", then short reasons."""

# What Claude SEES: the name, what it does, and what inputs it needs
TOOLS = [
    {
        "name": "get_weather",
        "description": "Get current wind, gusts, precipitation, temperature, and cloud cover for a US city.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name, e.g. 'Jackson'"},
                "state": {
                    "type": "string",
                    "description": "Full US state name, e.g. 'Mississippi'. Include it whenever the pilot mentions a state.",
                },
            },
            "required": ["city"],
        },
    }
]

# What actually RUNS when Claude asks for a tool
TOOL_FUNCTIONS = {"get_weather": get_weather}


def run_tool(name, args):
    try:
        result = TOOL_FUNCTIONS[name](**args)
    except Exception as e:  # any crash becomes a message Claude can read
        result = {"error": f"{name} failed: {e}"}
    return json.dumps(result)





def enforce_rules(answer, weather_checks):
    """Final safety net: code, not Claude, has the last word on GO."""
    if "VERDICT: GO" not in answer and "VERDICT: NO-GO" not in answer:
        return answer + "\nVERDICT: NO-GO\n[GUARDRAIL] No verdict was given."
    if "VERDICT: GO" not in answer:
        return answer  # already NO-GO, nothing to enforce

    if not weather_checks:
        reason = "weather was never checked"
    elif not all(w.get("weather_ok") for w in weather_checks):
        reason = "code found a weather limit violation"
    else:
        return answer  # GO is backed by the data

    return (answer.replace("VERDICT: GO", "VERDICT: NO-GO")
            + f"\n[GUARDRAIL] Overrode GO: {reason}.")






def run_agent(request):
    messages = [{"role": "user", "content": request}]
    weather_checks = []  # every weather result, so code can double-check the verdict

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        # No tool requested? Then this is the final answer - run the guardrail on it.
        if response.stop_reason != "tool_use":
            text = "".join(b.text for b in response.content if b.type == "text")
            return enforce_rules(text, weather_checks)

        # Otherwise run every tool Claude asked for and send back the results
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  [step {step}] Claude called {block.name}({block.input})")
                content = run_tool(block.name, block.input)
                if block.name == "get_weather":
                    weather_checks.append(json.loads(content))
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": content,
                })
        messages.append({"role": "user", "content": results})

    return "VERDICT: NO-GO\nStopped after too many steps without a final answer."



if __name__ == "__main__":
    request = input("Flight request: ")
    print()
    print(run_agent(request))
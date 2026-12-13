
import json
from decimal import Decimal
from .llm import chat
from .tools import (
    TOOLS,
    find_customer,
    match_product,
    check_stock,
    create_order,
)

TOOL_FUNCTIONS = {
    "find_customer" : find_customer,
    "match_product": match_product,
    "check_stock": check_stock,
    "create_order": create_order,
}

SYSTEM_PROMPT = """
You are an order-entry assistant for a manufacturing company.

Read the customer's email and use the tools to:

1. Match every product mentioned.If a product has zero or multiple matches, it is unclear.
2. Check stock for every matched product.
3. Create the order:
    - Use status 'draft_order' only if everything is clear and in stock.
    - Otherwise, use status 'flag_for_human'.

If the email claims to be from a different person or company than the verified customer,
use status flag_for_human
Never guess a product or quantity.
Finish with a short reply to the customer.
"""
def json_serializer(obj):
    if isinstance(obj, Decimal):
        return float(obj)

    raise TypeError(f"Type {type(obj).__name__} is not JSON serializable")

def run_agent(sender_email, email_body, max_steps=10):
    steps=[]
    customer = find_customer(sender_email)
    if not customer["found"]:
        return {"reply" : f"No customer found for email {sender_email}, flagged for human" , "steps" : steps}
    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": (
            f"Verified Customer : {customer['name']} (customer_id {customer['id']}) \n\n\n"
            f"Email: \n{email_body}"
        )}
    ]

    for step in range(max_steps):
        reply = chat(messages, TOOLS)

        if not reply.tool_calls:
            return {"reply" : reply.content , "steps" : steps}

        messages.append({
            "role": "assistant",
            "content": reply.content or "",
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in reply.tool_calls
            ],
        })

        for call in reply.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments)

            if name not in TOOL_FUNCTIONS:
                raise ValueError(f"Unknown tool: {name}")

            result = TOOL_FUNCTIONS[name](**args)

            print(f" -> {name}({args}) = {result}")
            steps.append({"tool" : name, "args" : args , "result" : result})

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, default=json_serializer),
            })

    return {"reply" : "Stopped: too many steps." , "steps" : steps}

if __name__ == "__main__":
    email = """
From: ravi@saktifab.in

Hi, this is Ravi from Shakti Fab.
Please send 120 Steel L-Bracket 19mm and 50 Hinge 35mm
to our Pune plant.
"""

    print(run_agent(email))

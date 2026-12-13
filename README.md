# Order-entry AI agent

An AI agent that reads messy customer order emails, checks them against a real PostgreSQL database, and either saves a draft order or flags it for a human.

**Live demo:** https://order-entry-app.streamlit.app

Manufacturers still receive most orders as free-text emails, and someone types each one into the order system by hand. This project automates that step, with the safety checks a real business would need.

![Architecture](docs/architecture.svg)

## What it does

1. Looks up the sender in the `customers` table (in code, not by the model).
2. Matches every product mentioned in the email to the catalog, using Postgres full-text search so "hinges" still matches "Hinge 35mm".
3. Checks stock for each product.
4. Saves the order as `draft_order` if everything is clear, or `flag_for_human` if anything is unclear, out of stock or suspicious.
5. Replies to the customer.

## How it works

- **Agent loop, written from scratch** (`agents/agent.py`): the model picks a tool, my code runs it and sends back the result, repeat until the model is done. A `max_steps` limit stops runaway loops.
- **Tools** (`agents/tools.py`): plain Python functions over PostgreSQL. The model never touches the database directly; it can only request a tool.
- **LLM wrapper** (`agents/llm.py`): the only file that talks to the LLM provider (Groq, `openai/gpt-oss-120b`), so swapping models is a one-file change.

## Guardrails

The model proposes, the code verifies:

- **Customer identity is decided in code.** The sender comes from the email's From field and is looked up before the model runs. The customer id on the order is locked to the verified sender, so text in the email body ("my email is ...") can't move an order to another account.
- **`create_order` refuses** unknown customers and empty orders, and returns an error the model can act on.
- **Safe default:** when anything is unclear, the order is flagged for a human rather than approved.

## Evals

I wrote the eval set before building the agent, and every change is checked against it.

- `evals/test_cases.json`: each case has an email, the sender and the expected result (customer, items, decision).
- `evals/run_evals.py`: before each case it reloads the seed data and applies that case's stock levels, so every case starts from the same state. It runs the agent, reads back what was saved in the database and compares.
- Cases cover clean orders, stock combinations, typos, unknown products, missing quantities, emails that aren't orders, unknown senders and spoofing attempts.

**Current score: X/Y**

## Tech stack

Python, PostgreSQL (local, and Neon in production), psycopg, Groq, Streamlit (deployed on Streamlit Community Cloud).

## Run it locally

1. Create the database and load the data: run `db/schema.sql`, then `db/seed.sql`.
2. Create a virtual environment and install the packages:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Create a `.env` file:
   ```
   GROQ_API_KEYS=your_groq_key
   DATABASE_URL=postgresql://postgres:password@localhost:5432/order_agent
   ```
4. Run the demo, the agent on its own, or the evals:
   ```bash
   streamlit run app.py
   python -m agents.agent
   python evals/run_evals.py
   ```

## What's next

- Enforce the stock rule inside `create_order`, so it can't depend on the model calling `check_stock`
- Rebuild the agent loop with LangGraph and compare it on the same eval set
- A human approval queue for flagged orders
- Meaning-based product matching with pgvector (e.g. "3/4 inch" = "19mm")
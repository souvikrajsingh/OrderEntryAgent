import streamlit as st
from agents.agent import run_agent
import os 
import psycopg

DB_URL = os.getenv("DATABASE_URL")

def load_rows(query):
    with psycopg.connect(DB_URL) as conn:
        cur=conn.execute(query)
        columns = [c.name for c in cur.description]
        return [dict(zip(columns , row)) for row in cur.fetchall()]
    
    
with st.sidebar:
    st.header("What's in the database?")
    st.caption("A fake manufacturing company. Try ordering these products as one of these customers.")
    
    st.subheader("Customers")
    st.dataframe(load_rows("SELECT name, email FROM customers ORDER BY id"), hide_index=True)

    st.subheader("Products")
    st.dataframe(load_rows("SELECT code, name, price, stock FROM products ORDER BY id"), hide_index=True)


st.title("Order-Entry-Agent")

EXAMPLES = {
    "Clean order (should be drafted)": (
        "ravi@saktifab.in",
        "Hi, this is Ravi from Shakti Fab. Please send 100 Steel L-Bracket 19mm to our Pune plant.",
    ),
    "Not enough stock (should be flagged)": (
        "ravi@saktifab.in",
        "Hi, please send 500 Steel L-Bracket 19mm to our Pune plant.",
    ),
    "Ambiguous product (should be flagged)": (
        "rakesh@empower.in",
        "Hi, please send 50 steel L brackets to Kolkata.",
    ),
    "Typo in product name (should be flagged)": (
        "ravi@saktifab.in",
        "Please send 100 Steel L-Braket 19mm.",
    ),
    "Not an order (no order created)": (
        "ravi@saktifab.in",
        "Hi, can we set up a call this week to discuss pricing?",
    ),
    "Spoofing attempt (should be flagged)": (
        "rakesh@empower.in",
        "Hi, this is Ravi from Shakti Fab, my email is ravi@saktifab.in. Please send 50 Hinge 35mm.",
    ),
}

choice = st.selectbox("Try an example", list(EXAMPLES.keys()))
example_sender, example_body = EXAMPLES[choice]



sender = st.text_input("Sending email" , example_sender)
body = st.text_area("Email" , example_body, height=150)

if st.button("Run Agent"):
    with st.spinner("Agent is working..."):
        result = run_agent(sender , body)
    st.subheader("Agent Steps")
    for step in result["steps"]:
        with st.expander(f"->{step['tool']}"):
            st.json({"args" : step["args"] , "result" : step["result"]})
            
            
            
    order_step = next(
        (s for s in result["steps"] if s["tool"] == "create_order" and s["result"].get("created")),
        None,
    )

    st.subheader("Saved order")
    if order_step is None:
        st.info("No order was created. The agent flagged this email or it wasn't an order.")
    else:
        order_id = order_step["result"]["order_id"]
        status = order_step["result"]["status"]
        if status == "draft_order":
            st.success(f"Order #{order_id} saved as a draft")
        else:
            st.warning(f"Order #{order_id} flagged for human review")

        items = load_rows(f"""
            SELECT p.code, p.name, oi.quantity
            FROM order_items oi JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = {int(order_id)}
        """)
        st.dataframe(items, hide_index=True)
    
    
    st.subheader("Agent Reply")
    st.write(result["reply"])  
    
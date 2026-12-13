import streamlit as st
from agents.agent import run_agent


st.title("Order-Entry-Agent")

sender = st.text_input("Sender Email" , "ravi@saktifab.in")
body = st.text_area(
    "Email",
    "Hi, this is Ravi from Shakti Fab. Please send 200 Steel L-Bracket 19mm to our Pune plant.",
    height=150
)

if st.button("Run Agent"):
    with st.spinner("Agent is working..."):
        result = run_agent(sender , body)
    st.subheader("Agent Steps")
    for step in result["steps"]:
        with st.expander(f"->{step['tool']}"):
            st.json({"args" : step["args"] , "result" : step["result"]})
    st.subheader("Agent Reply")
    st.write(result["reply"])  
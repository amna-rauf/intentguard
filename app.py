import streamlit as st

st.set_page_config(
    page_title="INTENTGUARD",
    page_icon="🛡️",
    layout="wide"
)
st.title("INTENTGUARD")
st.subheader("Your AI Business Operations Interface")
st.write("Understand your business through natural language.")
request = st.text_input("What would you like to know about your business?")
if st.button("Analyze Request"):
    if request.strip():
        st.success(f"Request received: {request}")
    else:
        st.warning("Please enter a request.")
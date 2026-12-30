"""
Main application entry point for EVSE Hybrid Assistant
"""

import streamlit as st

from evse_scoring import score_evse
from llm_local import generate_response
from router import route_request


def main():
    """Main Streamlit application"""
    st.title("EVSE Hybrid Assistant")

    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")

    # Main interface
    user_input = st.text_area("Enter your EVSE question:")

    if st.button("Get Response"):
        if user_input:
            with st.spinner("Processing..."):
                # Route the request
                route_result = route_request({"query": user_input})

                # Generate response based on routing decision
                if route_result["route"] == "local":
                    response = generate_response(user_input)
                else:
                    from llm_api import call_external_llm

                    response = call_external_llm(user_input)

                # Score the EVSE result
                evse_score = score_evse({"query": user_input, "response": response})

            st.success("Response:")
            st.write(response)

            with st.expander("EVSE Scoring Details"):
                st.json(evse_score)


if __name__ == "__main__":
    main()

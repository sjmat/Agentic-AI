import streamlit as st
import google.generativeai as genai
import json

# Function to book flight (same as before)
def book_flight(passenger_name: str, 
                from_city: str, 
                to_city: str, 
                travel_date: str) -> dict:
    # simply returns a dict
    return {"response": f"A {travel_date} flight has been booked from {from_city} to {to_city} for {passenger_name}"}

# Configure Gemini
api_key = "AIzaSyDgZac_leQRIfiomjCENdIutXzxF2ErHcY"
#st.secrets["GEMINI_API_KEY"] if "GEMINI_API_KEY" in st.secrets else st.text_input("Enter your Gemini API Key", type="password")

if api_key:
    genai.configure(api_key=api_key)

    # Define tool using dictionary format
    from google.generativeai.types import FunctionDeclaration, Tool
    
    book_flight_func = FunctionDeclaration(
        name="book_flight",
        description="Book a flight for the customer. Call this whenever you need to book a flight, for example when a customer asks 'I want to book a flight from Los Angeles to New York'",
        parameters={
            "type": "object",
            "properties": {
                "passenger_name": {
                    "type": "string",
                    "description": "The passenger's legal name.",
                },
                "from_city": {
                    "type": "string",
                    "description": "The departure city.",
                },
                "to_city": {
                    "type": "string",
                    "description": "The arrival city.",
                },
                "travel_date": {
                    "type": "string",
                    "description": "The date of travel.",
                },
            },
            "required": ["passenger_name", "from_city", "to_city", "travel_date"],
        },
    )
    
    tools = [Tool(function_declarations=[book_flight_func])]

    system_instruction = """You are a helpful travel agent assistant. 
    Use the supplied tools to assist the customer. 
    If you don't have enough information to book, just ask. 
    When you have the travel cities, dates and name, you can use the tool to book the ticket."""

    # Initialize messages for the model
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Initialize model for chat with system instruction
    model = genai.GenerativeModel(
        model_name="gemini-3-flash-preview",
        tools=tools,
        system_instruction=system_instruction
    )
    
    # Initialize chat session
    if "chat_session" not in st.session_state:
        st.session_state.chat_session = model.start_chat()

    # Travel agent function
    def travel_agent(user_message: str) -> str:
        try:
            # Send message to model
            response = st.session_state.chat_session.send_message(user_message)
            print("Model response:", response)

            # Check if response has candidates
            if not response or not response.candidates:
                return "Sorry, I didn't get a valid response from the model. Please try again."
            
            # Check if function call was made
            if response.candidates[0].content and response.candidates[0].content.parts:
                print("Model response has content parts:", response.candidates[0].content.parts)
                print("Model response candidates:", response.candidates[0].content)
                part = response.candidates[0].content.parts[0]
                print("Model response part:", part)
                if hasattr(part, 'function_call') and part.function_call:
                    function_call = part.function_call
                    print("Model made a function call:", function_call)
                    arguments = dict(function_call.args)
                    print("Function call arguments:", arguments)
                    # Call our travel booking function
                    booking_confirmation = book_flight(**arguments)
                    
                    # Send function response back to model
                    final_response = st.session_state.chat_session.send_message(
                        genai.protos.Content(
                            role="user",
                            parts=[
                                genai.protos.Part(
                                    function_response=genai.protos.FunctionResponse(
                                        name=function_call.name,
                                        response=booking_confirmation
                                    )
                                )
                            ]
                        )
                    )
                    return final_response.text if final_response.text else "Booking confirmed!"
            
            # No function call, just return the text response
            return response.text if response.text else "I didn't understand that. Could you please rephrase?"
            
        except Exception as e:
            return f"An error occurred: {str(e)}"

    # Streamlit UI
    st.title("AI Travel Agent Chatbot")

    # Display chat messages from history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Accept user input
    if prompt := st.chat_input("What can I help you with?"):
        # Display user message in chat message container
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        print("Going to call travel agent with prompt:", prompt)
        # Get bot response
        response = travel_agent(prompt)
        
        # Add and display assistant response
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)
else:
    st.warning("Please enter your Gemini API Key to continue.")
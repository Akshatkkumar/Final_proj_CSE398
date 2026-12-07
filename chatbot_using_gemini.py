import google.generativeai as genai
import PIL.Image
import chainlit as cl

genai.configure(api_key='gemini_api_key')

# Initialize the generative model and start the chat
model = genai.GenerativeModel(model_name="gemini-1.5-flash")
chat_session = model.start_chat(history=[])

@cl.on_message
async def handle_message(message: cl.Message):
    try:
        prompt = message.content
        response = chat_session.send_message(prompt)
        response_message = cl.Message(content=response.text)
        await response_message.send()

    except Exception as e:
        error_message = cl.Message(content=f"An error occurred: {str(e)}")
        await error_message.send()

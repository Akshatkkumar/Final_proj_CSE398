from openai import OpenAI
import base64
import chainlit as cl

client = OpenAI(api_key='OPEN_AI_API_KEY')


def append_messages(image_url=None, query=None, audio_transcript=None):
    message_list = []

    if image_url:
        message_list.append({"type": "image_url", "image_url": {"url": image_url}})

    if query and not audio_transcript:
        message_list.append({"type": "text", "text": query})

    if audio_transcript:
        message_list.append({"type": "text", "text": query + "\n" + audio_transcript})

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": message_list}],
        max_tokens=1024,
    )

    return response.choices[0].message.content


def process_audio(audio_path):
    with open(audio_path, "rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            model="whisper-1", file=audio_file
        )
    return transcription.text


@cl.on_message
async def chat_handler(message: cl.Message):
    images = [file for file in message.elements if "image" in file.mime]
    audios = [file for file in message.elements if "audio" in file.mime]

    response_message = cl.Message(content="")

    if len(audios) > 0:
        text = process_audio(audios[0].path)
        response = append_messages(query=message.content, audio_transcript=text)

    else:
        response = append_messages(query=message.content)

    response_message.content = response

    await response_message.send()

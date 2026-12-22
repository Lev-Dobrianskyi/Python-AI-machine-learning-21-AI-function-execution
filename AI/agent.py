from google import genai
from google.genai import types

import os
from dotenv import load_dotenv # for work with .env

load_dotenv()

def useGemini(prompt):
    if prompt == "": # to potentially not waste tokens
        return ""

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction="You have to interpret what the prompt meant. If prompt says that user wants to execute a function, open an app or open a website - you should write a message in the following format at the start of your answer: 'Function should be used, {function},', without the parentheses, if they also asked a question - answer it afterwards, if not then add a small text about the function executing. if the user only asks about a function or doesnt want to use a function do not ever write 'Function should be used' at the start of your answer, only answer the question they have. The function list is: 'калькулятор', 'calculator', 'провідник', 'explorer', 'youtube', 'труба'"
        )
    )

    return(response.text)
import pygame # used for tts
import edge_tts # tts
import asyncio # sound

import speech_recognition as sr

import subprocess

async def speak(text_to_speak):
    voice = "uk-UA-OstapNeural"

    comm = edge_tts.Communicate(
        text_to_speak,
        voice
    )
    await comm.save("sound1.mp3")

def textToSpeech(text = "NO TEXT GIVEN"):
    asyncio.run(speak(text))

    pygame.mixer.init()

    pygame.mixer.music.load("sound1.mp3")
    pygame.mixer.music.play()

    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    pygame.mixer.music.unload()

recognition = sr.Recognizer()


def listen():
    try:
        with sr.Microphone() as source:
            print("Calibrating microphone...")
            recognition.adjust_for_ambient_noise(source, duration=1)
            print("Listening...")
            audio = recognition.listen(source)

            text = recognition.recognize_google(audio, language="uk-UA")
            return text.lower()
    except Exception as e:
        print("Не вдалось отримати команду", e)
        return ""

def startProgram(program):
    subprocess.Popen(program)
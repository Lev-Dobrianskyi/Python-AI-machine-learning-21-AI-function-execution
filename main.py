from tools.pcProcess import listen, startProgram, textToSpeech
from AI.agent import useGemini
from core.webProcess import openWebsite

if __name__ == "__main__":
    while True:
        prompt = listen()
        if prompt == "":
            continue
        choice = input("You said: " + prompt + "\nDo you want to continue? (y / n)").lower()
        if choice == "n":
            continue
        elif choice != "y":
            break
        answer = useGemini(prompt)
        if not answer:
            print("Couldnt get an answer")
            continue
        useFunction = answer.lower().startswith("function should be used")
        if useFunction:
            function = answer.split(",")[1].strip()
            if function == "калькулятор":
                startProgram("calc.exe")
            if function == "провідник":
                startProgram("explorer.exe")
            if function == "youtube":
                openWebsite("https://youtube.com")

        textToSpeech(answer.split(",")[1:].strip())
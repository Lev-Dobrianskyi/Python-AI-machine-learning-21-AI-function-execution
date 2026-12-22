from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from AI.agent import useGemini
from core.webProcess import openWebsite
from tools.pcProcess import listen, startProgram, textToSpeech


class VoiceWorker(QThread):
    command_ready = Signal(str)

    def run(self):
        self.command_ready.emit(listen())


class AssistantWorker(QThread):
    result_ready = Signal(str, str)
    speech_started = Signal()
    speech_failed = Signal(str)
    failed = Signal(str)

    def __init__(self, prompt):
        super().__init__()
        self.prompt = prompt

    def run(self):
        try:
            answer = useGemini(self.prompt)
            if not answer:
                raise RuntimeError("Could not get an answer from the assistant.")

            spoken_text, action = self._handle_action(answer)
            self.result_ready.emit(answer, action)

            self.speech_started.emit()
            try:
                textToSpeech(spoken_text)
            except Exception as error:
                self.speech_failed.emit(str(error))
        except Exception as error:
            self.failed.emit(str(error))

    @staticmethod
    def _handle_action(answer):
        parts = answer.split(",", 2)
        if len(parts) < 3 or parts[0].strip().casefold() != "function should be used":
            return answer, ""

        function = parts[1].strip().casefold()
        spoken_text = parts[2].strip() or answer
        actions = {
            "калькулятор": ("Calculator", lambda: startProgram("calc.exe")),
            "calculator": ("Calculator", lambda: startProgram("calc.exe")),
            "провідник": ("File Explorer", lambda: startProgram("explorer.exe")),
            "explorer": ("File Explorer", lambda: startProgram("explorer.exe")),
            "youtube": ("YouTube", lambda: openWebsite("https://youtube.com")),
            "труба": ("YouTube", lambda: openWebsite("https://youtube.com")),
        }
        if function not in actions:
            raise ValueError(f"Assistant requested an unsupported action: {parts[1].strip()}")

        action, execute = actions[function]
        execute()
        return spoken_text, action


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._worker = None
        self.setWindowTitle("AI Assistant")
        self.setMinimumSize(520, 440)
        self.resize(680, 520)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(28, 26, 28, 24)
        layout.setSpacing(16)

        title = QLabel("AI Assistant")
        title.setObjectName("title")
        subtitle = QLabel("Ask a question or give a voice command.")
        subtitle.setObjectName("subtitle")

        self.response = QTextBrowser()
        self.response.setObjectName("response")
        self.response.setPlaceholderText("Your assistant's response will appear here.")
        self.response.setOpenExternalLinks(True)

        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Type a message...")
        self.prompt.returnPressed.connect(self._send_prompt)

        self.listen_button = QPushButton("Listen")
        self.listen_button.setObjectName("secondaryButton")
        self.listen_button.clicked.connect(self._listen)

        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(self._send_prompt)

        input_row = QHBoxLayout()
        input_row.setSpacing(10)
        input_row.addWidget(self.prompt, 1)
        input_row.addWidget(self.listen_button)
        input_row.addWidget(self.send_button)

        self.status = QLabel("Ready")
        self.status.setObjectName("status")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.response, 1)
        layout.addLayout(input_row)
        layout.addWidget(self.status)

        self.setCentralWidget(central)
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #f5f7fb;
                color: #172033;
                font-family: "Segoe UI", sans-serif;
                font-size: 14px;
            }
            QLabel#title {
                font-size: 26px;
                font-weight: 700;
            }
            QLabel#subtitle, QLabel#status {
                color: #647089;
            }
            QTextBrowser {
                background: #ffffff;
                border: 1px solid #dce2ec;
                border-radius: 12px;
                padding: 14px;
                selection-background-color: #cbd9ff;
            }
            QLineEdit {
                background: #ffffff;
                border: 1px solid #dce2ec;
                border-radius: 9px;
                padding: 11px 12px;
            }
            QLineEdit:focus {
                border: 1px solid #5978e8;
            }
            QPushButton {
                border: 0;
                border-radius: 9px;
                padding: 11px 16px;
                font-weight: 600;
            }
            QPushButton#primaryButton {
                background: #4968dc;
                color: #ffffff;
            }
            QPushButton#primaryButton:hover {
                background: #3856c4;
            }
            QPushButton#secondaryButton {
                background: #e7ebf4;
                color: #26334d;
            }
            QPushButton#secondaryButton:hover {
                background: #dce2ef;
            }
            QPushButton:disabled {
                background: #d9deea;
                color: #78839a;
            }
            """
        )

    def _set_busy(self, busy, message):
        self.prompt.setEnabled(not busy)
        self.listen_button.setEnabled(not busy)
        self.send_button.setEnabled(not busy)
        self.status.setText(message)

    def _start_worker(self, worker):
        self._worker = worker
        worker.finished.connect(self._worker_finished)
        worker.start()

    def _worker_finished(self):
        self._worker = None
        self.prompt.setEnabled(True)
        self.listen_button.setEnabled(True)
        self.send_button.setEnabled(True)
        if self.status.text() == "Speaking response...":
            self.status.setText("Response ready.")

    def _listen(self):
        self._set_busy(True, "Listening... Speak now.")
        worker = VoiceWorker()
        worker.command_ready.connect(self._voice_command_ready)
        self._start_worker(worker)

    def _voice_command_ready(self, command):
        if command:
            self.prompt.setText(command)
            self.status.setText("Voice command recognized. Review it, then press Send.")
        else:
            self.status.setText("No speech recognized. Please try again.")

    def _send_prompt(self):
        prompt = self.prompt.text().strip()
        if not prompt:
            self.status.setText("Enter a message or use Listen first.")
            return

        self.response.setPlainText("")
        self._set_busy(True, "Thinking...")
        worker = AssistantWorker(prompt)
        worker.result_ready.connect(self._show_result)
        worker.speech_started.connect(lambda: self.status.setText("Speaking response..."))
        worker.speech_failed.connect(self._speech_failed)
        worker.failed.connect(self._show_error)
        self._start_worker(worker)

    def _show_result(self, answer, action):
        self.response.setPlainText(answer)
        if action:
            self.status.setText(f"Opened {action}.")
        else:
            self.status.setText("Response ready.")

    def _speech_failed(self, message):
        self.status.setText(f"Response ready, but speech playback failed: {message}")

    def _show_error(self, message):
        self.response.setPlainText(f"Unable to complete the request:\n{message}")
        self.status.setText("Request failed.")

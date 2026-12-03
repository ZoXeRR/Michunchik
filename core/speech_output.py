
import base64
import subprocess


class SpeechOutput:
    """Синтез речи через встроенный движок Windows SAPI."""

    def __init__(self, rate=0, volume=100):
        self.rate = rate
        self.volume = max(0, min(100, volume))

    def speak(self, text: str):
        if not text or not text.strip():
            return

        encoded_text = base64.b64encode(
            text.encode("utf-8")
        ).decode("ascii")

        script = f"""
Add-Type -AssemblyName System.Speech

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer

$text = [System.Text.Encoding]::UTF8.GetString(
    [Convert]::FromBase64String('{encoded_text}')
)

$synth.Rate = {self.rate}
$synth.Volume = {self.volume}

$voice = $synth.GetInstalledVoices() |
    Where-Object {{ $_.VoiceInfo.Culture.Name -like 'ru-*' }} |
    Select-Object -First 1

if ($voice) {{
    $synth.SelectVoice($voice.VoiceInfo.Name)
}}

$synth.Speak($text)
$synth.Dispose()
"""

        encoded_script = base64.b64encode(
            script.encode("utf-16le")
        ).decode("ascii")

        try:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-EncodedCommand",
                    encoded_script,
                ],
                check=True,
                capture_output=True,
                timeout=60,
            )

        except subprocess.TimeoutExpired:
            print("Мишган: Превышено время озвучивания.")

        except subprocess.CalledProcessError as error:
            print(f"Мишган: Ошибка голосового движка: {error}")

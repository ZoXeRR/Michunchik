
import os
from pathlib import Path
from core.settings import load_settings
import time
from collections import deque

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel


class SpeechRecognizer:
    """Распознавание речи с автоматическим определением пауз."""

    def __init__(
        self,
        model_size=None,
        sample_rate=16000,
        silence_duration=0.8,
        max_recording_seconds=15,
        start_timeout=3,
        silence_threshold=0.012,
    ):
        settings = load_settings()

        self.model_size = model_size or settings["whisper_model"]
        self.sample_rate = sample_rate
        self.silence_duration = silence_duration
        self.block_duration = 0.1
        self.block_size = int(self.sample_rate * self.block_duration)
        self.max_recording_seconds = max_recording_seconds
        self.start_timeout = start_timeout
        self.silence_threshold = silence_threshold

        cache_path = Path(settings["models_dir"]) / "whisper"
        cache_path.mkdir(parents=True, exist_ok=True)

        self.model = WhisperModel(
            self.model_size,
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            num_workers=1,
            download_root=str(cache_path),
        )

    def listen_and_recognize(self):
        """Записывает речь до обнаружения продолжительной тишины."""

        audio_blocks = []
        pre_roll = deque(maxlen=7)

        speech_started = False
        silence_blocks = 0
        total_blocks = 0

        max_silence_blocks = int(
            self.silence_duration / self.block_duration
        )

        max_recording_blocks = int(
            self.max_recording_seconds / self.block_duration
        )

        start_timeout_blocks = int(
            self.start_timeout / self.block_duration
        )

        print("Говори сейчас...")

        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=self.block_size,
            ) as stream:

                while total_blocks < max_recording_blocks:
                    block, overflowed = stream.read(self.block_size)

                    block = block.flatten()

                    total_blocks += 1

                    volume = np.sqrt(
                        np.mean(block ** 2)
                    )

                    if not speech_started:
                        pre_roll.append(block)

                        if volume >= self.silence_threshold:
                            speech_started = True

                            audio_blocks.extend(pre_roll)

                            print("Мишган: Слышу речь...")

                        elif total_blocks >= start_timeout_blocks:
                            print("Мишган: Речь не обнаружена.")
                            return None

                        continue

                    audio_blocks.append(block)

                    if volume < self.silence_threshold:
                        silence_blocks += 1
                    else:
                        silence_blocks = 0

                    if silence_blocks >= max_silence_blocks:
                        break

            if not speech_started or not audio_blocks:
                return None

            audio = np.concatenate(audio_blocks)

            print("Мишган: Распознаю речь...")

            segments, _ = self.model.transcribe(
                audio,
                language="ru",
                beam_size=1,
                best_of=1,
                vad_filter=False,
                condition_on_previous_text=False,
            )

            text = " ".join(
                segment.text.strip()
                for segment in segments
            ).strip()
            if text and text[-1] in "!?,.":
                text = text[:-1]

            return text.lower() or None

        except Exception as error:
            print(f"Мишган: Ошибка распознавания: {error}")
            return None

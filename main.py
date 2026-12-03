from core.wake_word import WakeWordListener


if __name__ == "__main__":
    listener = WakeWordListener()
    listener.run_forever()
"""
JARVIS CLI Entry Point
Run: python main.py
Uses Groq when GROQ_API_KEY is configured, otherwise falls back to Ollama
"""
import sys
from brain.llm import Brain
from utils.logger import get_logger

logger = get_logger("Main")


def main():
    logger.info("Starting JARVIS CLI...")
    print("\n" + "=" * 50)
    print("  JARVIS - Personal AI Assistant")
    print("  Type 'exit' to quit | 'clear' to reset memory")
    print("=" * 50)
    print("Initializing JARVIS brain...\n")

    try:
        jarvis = Brain()
        print("JARVIS: I am online. How can I help you?\n")

        while True:
            try:
                user_input = input("You: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nJARVIS: Goodbye.")
                break

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit", "bye"]:
                print("JARVIS: Goodbye.")
                logger.info("JARVIS shutting down.")
                break

            if user_input.lower() == "clear":
                jarvis.clear_history()
                print("JARVIS: Memory cleared.\n")
                continue

            response = jarvis.think(user_input)
            print(f"JARVIS: {response}\n")

    except Exception as e:
        logger.critical(f"Critical error: {e}")
        print(f"\nJARVIS: Critical failure - {e}")
        print("Check GROQ_API_KEY in .env.local, or start Ollama for local fallback.")
        sys.exit(1)


if __name__ == "__main__":
    main()

import os
import sys

from dotenv import load_dotenv

load_dotenv()


def validate_environment():
    missing = []
    fred_key = os.getenv("FRED_API_KEY")
    if not fred_key:
        missing.append("FRED_API_KEY")
    if missing:
        print(f"FATAL: Missing required environment variables: {', '.join(missing)}")
        print("Create a .env file in the project root with:")
        for var in missing:
            print(f"  {var}=<your-value>")
        sys.exit(1)
    return fred_key


FRED_API_KEY = validate_environment()

OLLAMA_ENDPOINT = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
CLOUD_API_KEY = os.getenv("CLOUD_API_KEY", "")
CLOUD_API_PROVIDER = os.getenv("CLOUD_API_PROVIDER", "openai")

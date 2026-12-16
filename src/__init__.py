"""The capstone package. Importing anything from src loads .env first, so every module (the API, the CLIs, the tests)
sees the same settings. A variable already set in the environment always wins over .env."""
try:
    from dotenv import load_dotenv
    load_dotenv()                       # finds .env in the repo root (or the nearest parent folder that has one)
except ImportError:                     # pip install python-dotenv, or set the variables in the environment
    pass
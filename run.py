from dotenv import load_dotenv

load_dotenv()

from src.orchestrator.api import app

if __name__ == '__main__':
    app.run()
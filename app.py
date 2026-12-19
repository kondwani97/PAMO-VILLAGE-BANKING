from dotenv import load_dotenv

load_dotenv("pamo.env")  # must run before the config is read

from src import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
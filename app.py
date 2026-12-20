"""本機：python app.py。Colab 由 notebook 建立並啟動同一個 app。"""
import os
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

from market_emoji.ui import build_app, CSS

if __name__ == "__main__":
    build_app().queue(max_size=8, default_concurrency_limit=1).launch(css=CSS, show_error=False, run_history=False)

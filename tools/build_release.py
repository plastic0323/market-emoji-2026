"""建立 Colab 啟動器、執行包與 GitHub 上傳包，使用明確檔案清單。"""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def cell(kind, source):
    result = {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True)}
    if kind == "code":
        result.update(execution_count=None, outputs=[])
    return result


bootstrap = '''# 上傳 dist/market-emoji-colab.zip，或填入 GitHub 上的 ZIP 下載網址。
# 例如：https://raw.githubusercontent.com/帳號/專案/main/dist/market-emoji-colab.zip
# ZIP_URL 留白時會跳出上傳視窗。不需掛載 Google Drive。
ZIP_URL = ""

from pathlib import Path
from io import BytesIO
import os, sys, subprocess, tempfile, zipfile

if ZIP_URL.strip():
    import requests
    if not ZIP_URL.startswith("https://"):
        raise ValueError("下載網址必須使用 HTTPS；只執行自己信任的專案。")
    with requests.get(ZIP_URL, timeout=(10, 60), stream=True) as response:
        response.raise_for_status()
        chunks, total = [], 0
        for chunk in response.iter_content(65536):
            total += len(chunk)
            if total > 20_000_000:
                raise ValueError("ZIP 超過 20 MB；請只提供此專案。")
            chunks.append(chunk)
    archive_bytes = b"".join(chunks)
else:
    from google.colab import files
    uploaded = files.upload()
    candidates = [value for name, value in uploaded.items() if name.lower().endswith(".zip")]
    if len(candidates) != 1:
        raise ValueError("請上傳一個專案 ZIP。")
    archive_bytes = candidates[0]

# 解壓縮至新的暫存目錄，避免覆蓋原資料；拒絕越界路徑與過大檔案。
extract_root = Path(tempfile.mkdtemp(prefix="market-emoji-"))
with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
    members = archive.infolist()
    if len(members) > 1000 or sum(x.file_size for x in members) > 50_000_000:
        raise ValueError("專案封存檔過大。")
    for member in members:
        destination = (extract_root / member.filename).resolve()
        if not destination.is_relative_to(extract_root.resolve()):
            raise ValueError("ZIP 含不安全路徑。")
        if (member.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError("ZIP 不接受符號連結。")
    archive.extractall(extract_root)
roots = [p.parent for p in extract_root.rglob("requirements.txt") if (p.parent / "market_emoji" / "ui.py").is_file()]
if len(roots) != 1:
    raise ValueError("ZIP 內找不到唯一的專案根目錄。")
PROJECT_ROOT = roots[0]
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", str(PROJECT_ROOT / "requirements.txt")])
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))
print("初始化完成：", PROJECT_ROOT)
'''

launch = '''import os
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
from market_emoji.ui import build_app, CSS

if "demo" in globals():
    demo.close()

# 每位使用者自行啟動自己的 Colab；遊戲不另設帳號密碼。
# API key 在 AI 頁籤輸入。
demo = build_app()
demo.queue(max_size=8, default_concurrency_limit=1).launch(
    share=True, inline=True,
    css=CSS, show_error=False, debug=False, run_history=False
)
print("遊戲已啟動，不需登入。此 Gradio 連結可由持有網址的人開啟；執行階段停止後失效。")
'''

notebook = {
    "nbformat": 4, "nbformat_minor": 5,
    "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}, "colab": {"name": "猜市場_Colab.ipynb"}},
    "cells": [
        cell("markdown", "# 🧩 猜市場 · 回顧 2026\n\n12 個月份、12 則事件，使用四格 Emoji 拼句回顧這一年。年度關卡不需 key；AI 時事會從候選新聞挑題，支援市場變動、產品發布、投資建設與事件動態。\n\n依序執行初始化與啟動，CPU 即可。AI 區使用自己的 Groq 或 Gemini key。程式、題庫、字典、句型與 prompts 都是獨立檔案，由執行 ZIP 載入。"),
        cell("markdown", "## 1. 初始化\n\n從專案儲存庫下載 `dist/market-emoji-colab.zip`，執行此格後上傳。也可以在 `ZIP_URL` 填入 ZIP 的 HTTPS 直接下載網址。留白則使用手動上傳。不需掛載 Google Drive。"),
        cell("code", bootstrap),
        cell("markdown", "## 2. 啟動遊戲\n\n執行後直接進入遊戲，不需設定帳號密碼。若內嵌介面無法顯示，開啟輸出的 Gradio 連結。沒有 API key 也能玩年度關卡；使用 AI 時再填自己的 key。\n\n此臨時分享連結沒有登入限制，持有網址的人都能開啟。分享作品請提供 notebook，讓各自啟動自己的執行階段。AI key 不會寫入檔案，出題後清空欄位。更新版本時請重新啟動執行階段再初始化，避免保留舊模組。"),
        cell("code", launch),
        cell("markdown", "## 3. 結束\n\n玩完可執行下一格關閉介面，再從 Colab 選單中斷並刪除執行階段。分享作品時請分享 notebook，不要分享暫時的 Gradio 網址。"),
        cell("code", 'if "demo" in globals():\n    demo.close()\nprint("遊戲已關閉。")\n')
    ]
}
for i, item in enumerate(notebook["cells"]):
    item["id"] = f"market-{i}"
(ROOT / "猜市場_Colab.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")
(ROOT / "dist").mkdir(exist_ok=True)
files = [ROOT / name for name in ["app.py", "requirements.txt", "README.md", "TESTING.md", "HISTORY_SOURCES.md", "GITHUB_GUIDE.md", "猜市場_Colab.ipynb"]]
for folder, pattern in [("market_emoji", "*.py"), ("data", "*.json"), ("prompts", "*.txt")]:
    files.extend((ROOT / folder).glob(pattern))
with ZipFile(ROOT / "dist" / "market-emoji-colab.zip", "w", ZIP_DEFLATED) as archive:
    for path in sorted(files):
        archive.write(path, "market-emoji/" + path.relative_to(ROOT).as_posix())
source_files = [*files, ROOT / ".gitignore", ROOT / "dist/market-emoji-colab.zip"]
source_files.extend((ROOT / "tools").glob("*.py"))
source_files.extend((ROOT / "tests").glob("*.py"))
source_files.extend((ROOT / "tests/fixtures").glob("*.json"))
with ZipFile(ROOT / "dist/github-upload.zip", "w", ZIP_DEFLATED) as archive:
    for path in sorted(set(source_files)):
        archive.write(path, "market-emoji/" + path.relative_to(ROOT).as_posix())
print("Built 猜市場_Colab.ipynb, dist/market-emoji-colab.zip, dist/github-upload.zip")

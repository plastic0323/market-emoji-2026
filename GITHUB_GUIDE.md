# GitHub 檔案管理與 Colab 執行教程

發布後的使用方式：**GitHub 閱讀說明／下載 ZIP → Colab 執行 notebook → 玩遊戲**。不需要啟用 GitHub Pages、部署後端或設定 GitHub Actions。

## 1. 準備上傳內容

打包工具會在 `dist/` 產生兩個檔案：

| 檔案 | 用途 | 是否解壓 |
|---|---|---|
| `github-upload.zip` | 作者準備 GitHub 儲存庫用，含完整專案與執行包 | **先解壓，再上傳裡面的檔案與資料夾** |
| `market-emoji-colab.zip` | 使用者在 Colab 初始化時載入 | **保持 ZIP 格式**，放在儲存庫的 `dist/` |

將 `github-upload.zip` 解壓到一個新資料夾，進入裡面的 `market-emoji` 資料夾。應能直接看到 `README.md`、`猜市場_Colab.ipynb`、`data/`、`market_emoji/`、`dist/` 等項目。

這個上傳包已排除虛擬環境、快取、原始構想筆記與其他作業 notebook。請使用它的內容上傳，不要將整個工作目錄拖入 GitHub。

## 2. 建立 GitHub 儲存庫

1. 登入 [GitHub](https://github.com/)，點右上角 **+ → New repository**，或前往 [建立儲存庫](https://github.com/new)。
2. Repository name 可用 `market-emoji-2026`。
3. 選 **Public**，方便老師直接查看檔案與下載執行包。
4. 不勾選自動產生 README、`.gitignore` 或 License，專案已有 README 與 `.gitignore`。
5. 按 **Create repository**。

私人儲存庫也能管理檔案，但公開下載連結不能直接讀取私人內容；私人分享可改用授權檢視搭配手動 ZIP 上傳。

## 3. 上傳檔案（不用 Git 指令）

1. 在空儲存庫頁面點 **uploading an existing file**；已有內容的儲存庫可用 **Add file → Upload files**。
2. 把解壓後 `market-emoji` 資料夾**裡面的所有項目**拖入上傳區。不要把最外層 `market-emoji` 資料夾本身包進去，也不要只上傳 `github-upload.zip`。
3. 確認待上傳清單包含 `dist/market-emoji-colab.zip`。這個執行包必須保留 ZIP 格式。
4. Commit message 可填 `Add market emoji project`，按 **Commit changes**。
5. 回到儲存庫首頁，確認 README 已自動呈現，根目錄直接看得到 notebook 與 `data/`。

Windows 檔案總管若沒有顯示 `.gitignore`，可開啟「顯示隱藏的項目」。忽略檔已設定允許提交 `dist/market-emoji-colab.zip`，其餘打包產物不納入版本管理。

GitHub 網頁上傳每個檔案上限為 25 MiB、每次最多 100 個檔案，此專案的發布包在這個範圍內。[GitHub 官方上傳說明](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

完成後根目錄應類似：

```text
README.md
GITHUB_GUIDE.md
TESTING.md
HISTORY_SOURCES.md
猜市場_Colab.ipynb
app.py
requirements.txt
.gitignore
data/
market_emoji/
prompts/
tests/
tools/
dist/
  market-emoji-colab.zip
```

## 4. 在 README 加上 Colab 入口

假設 GitHub 帳號是 `YOUR_NAME`，儲存庫是 `market-emoji-2026`，分支是 `main`，Colab 網址就是：

```text
https://colab.research.google.com/github/YOUR_NAME/market-emoji-2026/blob/main/猜市場_Colab.ipynb
```

把 `YOUR_NAME` 與儲存庫名稱換成自己的。若預設分支不是 `main`，也要換成實際分支。

在 GitHub 開啟 `README.md`，按鉛筆圖示編輯，在標題下加入：

```markdown
[▶ 在 Colab 開始遊戲](https://colab.research.google.com/github/YOUR_NAME/market-emoji-2026/blob/main/猜市場_Colab.ipynb)
```

按 **Commit changes** 儲存。README 已有執行 ZIP 的相對連結，通常不需另改；點進 ZIP 檔案頁後，用 **Download raw file** 下載。

Colab 可以載入 GitHub 上的 notebook；實際程式會在各使用者自己的執行階段運行。[Colab 官方 FAQ](https://research.google.com/colaboratory/faq.html)

## 5. 選用：初始化自動下載 ZIP

手動下載 ZIP 再上傳 Colab 已能完整使用。若想省去這一步，在 notebook 的初始化儲存格將 `ZIP_URL = ""` 改成：

```python
ZIP_URL = "https://raw.githubusercontent.com/YOUR_NAME/market-emoji-2026/main/dist/market-emoji-colab.zip"
```

這是執行 ZIP 的直接下載網址，與 GitHub 的 `blob` 檔案瀏覽頁不同。

可在 Colab 修改此行，再用 **File → Download → Download .ipynb** 下載；將檔名保持為 `猜市場_Colab.ipynb`，回 GitHub 上傳到同一路徑以更新檔案。沒有填寫網址時，啟動器仍會要求手動上傳 ZIP。

若會使用本機打包工具，請同步修改 `tools/build_release.py` 中的 `ZIP_URL` 範本，因為它會重新產生 notebook。執行包內也附有 notebook，重建後可一起同步。

## 6. 發布後確認

1. 從 GitHub README 點 Colab 入口，確認能開啟 notebook。
2. 下載 `dist/market-emoji-colab.zip`，確認不是 HTML 網頁或完整儲存庫壓縮檔。
3. 在新的 Colab 執行階段初始化，玩一題年度關卡；再用自己的 key 測一題 AI 新聞。
4. 分享儲存庫網址或 README 中的 Colab 入口。不要把會隨執行階段停止的 Gradio 臨時網址當成永久入口。

## 修改專案後怎麼更新

1. 修改程式、題庫或提示檔。
2. 在專案目錄執行 `python tools/build_release.py`。
3. 將修改過的原始檔、重新產生的 notebook，以及 `dist/market-emoji-colab.zip` 上傳 GitHub。同時更新原始檔與 ZIP，才能讓使用者執行到對應內容。
4. `dist/github-upload.zip` 只是方便整理完整上傳內容，不需要再放進儲存庫。

這個流程不會從 GitHub 自動執行程式，也不需要提供 API key 給 GitHub。

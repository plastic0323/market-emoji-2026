# 猜市場 · 回顧 2026

用四格 Emoji 猜一則新聞：逐格選擇文字答案，拼出完整事件，揭曉符號讀法與新聞背景。

**[下載 Colab 執行包](dist/market-emoji-colab.zip)** · **[開啟啟動筆記本](猜市場_Colab.ipynb)** · **[GitHub 發布教程](GITHUB_GUIDE.md)**

GitHub 負責保存程式、題庫與下載檔案；遊戲在使用者自己的 Google Colab 執行。

## 遊戲模式

- **回顧 2026**：一月至十二月各一題，按事件發生日排序，共 12 關，不需 API key。
- **AI 時事實驗**：使用自己的 Groq 或 Gemini key，讓 AI 從近期新聞選題，也能自行貼上標題與摘要。

兩種模式共用四格選答、提示、判分與解析介面。年度關卡的來源與編排見 [題庫來源說明](HISTORY_SOURCES.md)。

## 在 Colab 開始遊戲

1. 下載 [猜市場_Colab.ipynb](猜市場_Colab.ipynb) 與 [market-emoji-colab.zip](dist/market-emoji-colab.zip)。GitHub 檔案頁可使用 **Download raw file** 下載。
2. 在 [Google Colab](https://colab.research.google.com/) 上傳並開啟 notebook，使用 CPU 執行階段即可。
3. (快速跳轉：[▶ 在 Colab 開始遊戲](https://colab.research.google.com/github/plastic0323/market-emoji-2026/blob/main/猜市場_Colab.ipynb))
4. 執行「初始化」，選取下載的 `market-emoji-colab.zip`。程式會解壓並安裝依賴，不需掛載 Google Drive。
5. 執行「啟動遊戲」，直接進入介面，不需帳號密碼。若內嵌介面沒有顯示，可開啟輸出的 Gradio 連結。
6. 直接玩年度關卡；想玩 AI 時事時，再選擇供應商並輸入自己的 key。

`ZIP_URL` 可以填入 ZIP 的 HTTPS 直接下載網址，省去手動上傳；設定方式見 [發布教程](GITHUB_GUIDE.md)。執行包內包含程式、資料、提示檔與說明，不含虛擬環境或開發測試工具。

遊玩進度只保存在執行階段中。結束時關閉介面並中斷 Colab；分享作品請提供 notebook 入口，讓其他人啟動自己的執行階段。替換程式檔案後，請重新啟動執行階段再初始化。

## 操作與計分

- 每格有 3–4 個選項，四格選好才能送出。下方會即時顯示拼出的句子。
- 每欄 25 分，每次提示扣 10 分，最低 0 分。
- 送出後顯示逐格對錯、符號解釋、事件背景與來源。年度關卡可以重玩，同一執行階段保留首次成績。
- 「AI 出題對照」只在 AI 題作答後顯示；年度題直接閱讀「結果與解析」。

### Emoji 怎麼讀

符號可以使用形象、拆字、諧音、品牌配色、首字母或產業代稱：

| Emoji | 表達方式 | 對應內容 |
|---|---|---|
| 🟨🧑🎖️ | 黃、人、勳章的拆字諧音 | 黃仁勳 |
| 🟩⬛N | 品牌配色與首字母 | 輝達 |
| ⭐️⭐️⭐️ | 三顆星 | 三星 |
| 🏭💾 | 工廠與晶片的產業意象 | 某半導體公司 |
| ⬆️🐻 | 高、熊的諧音 | 高雄 |

字典提供參考讀法，模型可以重排、替換或補充符號。沒有合適的名稱聯想時，可使用產業或角色代稱。謎面允許少量字母與數字，並以 Emoji 為主；顯示效果可能受裝置字型影響。

## AI 出題流程

```text
RSS 新聞或手動素材
  → 別名與分類字典檢索
  → Planner 選題、選句型、規劃四格答案
  → 格式整理與來源摘句檢查
  → Writer 生成 Emoji、干擾選項、提示與解析
  → 程式組裝題目並載入遊戲
```

預設讀取近 14 天的 Google 新聞台灣財經 RSS，最多保留 8 則，交給 Planner 比較其中最多 5 則。讀取的是標題與 RSS 摘要，不是新聞全文。字典使用本地 JSON 詞條、別名與分類檢索。

正常出題使用兩次模型請求，不自動重試或切換供應商；全部候選都不適合時會在規劃階段停止。

| 句型 | 四格內容 |
|---|---|
| 市場變動 | 主體／事件／影響對象／結果 |
| 產品或政策發布 | 主體／行動／發布內容／特色或時間 |
| 投資或建設 | 主體／行動／投資或建設對象／規模或地點 |
| 事件動態 | 主體／行動／相關對象／細節或時間 |

標題本身足夠時，摘要可以留白。例如「某科技公司計畫在高雄設立研發中心」可拆成主體、行動、對象與地點，不需要補出股價結果。題目應保留原文中的計畫、預期或傳聞語氣。

### 素材調整與錯誤診斷

1. 按「取得近期新聞」，展開素材工作台查看實際文字。
2. 指定一則新聞，或清空選擇讓 AI 比較候選。
3. 若需補充，按「把選定新聞複製到下方」，編輯標題與摘要後生成。來源網址只作標示，不會下載全文。
4. 失敗時閱讀診斷摘要中的原因、進度與下一步；完整資料保留在收合的「技術資料 JSON」。未完成的新題不會覆蓋正在遊玩的題目。

格式整理可處理連接詞缺漏、欄位排序、文字型編號等差異，不增加 API 呼叫。連接詞無法使用時，以逗號分隔四格，不推測因果。缺少答案、欄位無法對應或有效選項不足時仍會停止，不自行編造內容。

來源摘句比對會忽略空白與標點；缺少或找不到摘句時顯示待核對提醒。字面匹配不代表語意或因果已獲驗證，AI 題的解讀與選項仍需參考新聞來源判斷。

## API 設定

- [Groq Console](https://console.groq.com/keys)：預設模型 `openai/gpt-oss-120b`。
- [Google AI Studio](https://aistudio.google.com/apikey)：預設模型 `gemini-3.5-flash-lite`。
- 模型名稱可以在介面或 `data/settings.json` 修改，可用性與額度依帳號而異。
- key 用於當次請求，不寫入題庫、notebook 或診斷；生成後清空輸入欄，下一次需重填。Gradio run history 關閉。
- 臨時 Gradio 網址沒有登入限制，持有網址的人可以開啟。不要將 key 寫入程式或上傳至 GitHub。

401／403 通常涉及 key 或權限，404 涉及模型名稱或可用性，429 涉及額度或頻率限制。回覆逾時或被截斷時，可依提示手動再試。

## 專案結構

| 位置 | 用途 |
|---|---|
| `猜市場_Colab.ipynb` | Colab 初始化與啟動 |
| `dist/market-emoji-colab.zip` | 提供使用者下載的執行包 |
| `data/history.json` | 12 題年度題庫 |
| `data/emoji_dictionary.json` | Emoji 詞條、別名與分類 |
| `data/question_templates.json` | 句型名稱、欄位標籤與說明 |
| `data/settings.json` | 模型、RSS、筆數與時間範圍 |
| `prompts/` | Planner 與 Writer 提示 |
| `market_emoji/` | 遊戲、新聞、檢索、模型呼叫、格式整理與介面 |
| `app.py` | 本機啟動入口 |
| `tools/build_release.py` | 建立 notebook、執行包與 GitHub 上傳包 |
| `tools/curate_2026.py` | 年度題庫的選題來源稿 |
| `tests/` | 模擬回覆、資料驗證與遊戲測試 |

題庫內四個 id `subject/event/target/result` 是位置代號，畫面名稱由 `labels` 決定。答案以文字儲存，選項顯示順序會打亂。日常編修直接修改 JSON；執行 `curate_2026.py` 會從來源稿重建題庫，覆蓋直接編輯的內容。

## 本機執行與打包

使用 Python 3.11 以上版本，在專案目錄執行：

```bash
python -m venv .venv
# 啟用虛擬環境後：
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

修改完成後，以 `python tools/build_release.py` 重建：

- `猜市場_Colab.ipynb`：啟動器。
- `dist/market-emoji-colab.zip`：Colab 執行包，納入 GitHub 儲存庫。
- `dist/github-upload.zip`：包含程式、文件、測試與執行包的上傳準備包，解壓後上傳內容。

打包工具會重建 notebook；自訂其啟動設定時，也請修改 `tools/build_release.py` 中的範本。驗證範圍見 [TESTING.md](TESTING.md)，發布步驟見 [GITHUB_GUIDE.md](GITHUB_GUIDE.md)。

本專案無常駐後端與定期更新工作。外部 API、RSS、模型與執行平台的變動可能需要調整設定。年度關卡聚焦 2026 年科技與市場，十二月素材截至 2026-12-20；內容作為娛樂與課堂展示，不構成投資建議。

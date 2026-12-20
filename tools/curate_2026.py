"""年度題庫的選題來源稿。日常編修請直接改 data/history.json。

只有要從這份來源稿重建時才執行；不列入 Colab 初始化。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = {t["id"]: t for t in json.loads((ROOT / "data/question_templates.json").read_text(encoding="utf-8"))}
IDS = ["subject", "event", "target", "result"]
questions = []


def f(answer, symbols, distractors, explanation):
    return {"answer": answer, "emoji": symbols, "options": [answer, *distractors], "explanation": explanation}


def add(month, day, title, template, connectors, fields, hints, background, source_title, source_url, source_date=None):
    date = f"2026-{month:02d}-{day:02d}"
    for i, field in enumerate(fields):
        field.update(id=IDS[i], level="entity" if i == 0 else IDS[i])
    questions.append({"id": f"review-2026-{month:02d}", "title": f"{month:02d}｜{month} 月：{title}",
                      "date": date, "template_id": template, "labels": TEMPLATES[template]["labels"],
                      "connectors": connectors, "fields": fields, "hints": hints, "background": background,
                      "source": {"title": source_title, "url": source_url, "date": source_date or date}})


add(1, 5, "六位搭檔的新舞台", "release", ["", "", "，採用"], [
    f("黃仁勳", "🟨🧑🎖️", ["蘇姿丰", "馬斯克", "庫克"], "黃、人、勳章：用拆字諧音提示黃仁勳。"),
    f("在 CES 發表", "🎤💡📺", ["在法院作證", "在球場比賽", "在餐廳掌廚"], "麥克風與消費電子產品代表在 CES 科技展發表。"),
    f("新一代 AI 運算平台", "🆕🤖🖥️", ["新一代電動車", "全新訂餐平台", "新款遊戲手把"], "新、人工智慧與電腦，對應 AI 運算平台。"),
    f("六款晶片協同設計", "6️⃣💾🤝", ["單一晶片獨立運作", "三款電池串聯", "十座水壩供電"], "六、晶片與握手表示六款晶片共同設計。")],
    ["主體是常穿皮衣的科技業人物。第一格用姓名諧音。", "這是一月的消費電子展消息，最後一格的數字是晶片種類數。"],
    "2026 年 1 月 5 日，黃仁勳在 CES 展示 NVIDIA Rubin 平台。官方介紹以六款晶片協同設計構成新一代 AI 運算平台。本題問的是發布內容與設計特色，沒有假設股價因此上漲。",
    "NVIDIA Rubin Platform, Open Models, Autonomous Driving: NVIDIA Presents Blueprint for the Future at CES",
    "https://blogs.nvidia.com/blog/2026-ces-special-presentation/")

add(2, 25, "旁邊的人看不到", "release", ["", "", "，特色是"], [
    f("三星", "⭐️⭐️⭐️", ["蘋果", "索尼", "小米"], "三顆星直接拆讀品牌名稱三星。"),
    f("推出", "📦🚀", ["召回", "停產", "拆解"], "包裹與起飛表示推出新產品。"),
    f("新款旗艦智慧型手機", "📱👑🆕", ["入門款筆記型電腦", "新款智慧冰箱", "無線遊戲手把"], "手機、皇冠與新標記代表新款旗艦手機。"),
    f("內建防窺顯示", "👀🚫📱", ["內建摺疊鉸鏈", "搭配外接鍵盤", "使用電子紙螢幕"], "眼睛被阻擋，表示防止旁人窺看螢幕。")],
    ["品牌來自韓國，名字可以用三個相同圖案表達。", "本題特色屬於當次發表的 Ultra 機型，不代表整個系列都有。"],
    "三星於 2026 年 2 月 25 日發表 Galaxy S26 系列，其中 Galaxy S26 Ultra 搭載內建 Privacy Display。本題的旗艦手機特指 Ultra，不能把該功能推廣到系列全部機型。",
    "Samsung Unveils Galaxy S26 Series: The Most Intuitive Galaxy AI Phone Yet",
    "https://www.samsungmobilepress.com/articles/samsung-unveils-galaxy-s26-series-intuitive-galaxy-ai", "2026-02-26")

add(3, 4, "背包裡的新選擇", "release", ["", "", "，美國起價為"], [
    f("蘋果", "🍎", ["三星", "聯想", "華碩"], "水果圖像借用蘋果公司的名稱。"),
    f("發表", "🎤🆕", ["召回", "停止銷售", "銷毀"], "麥克風與新標記表示公開發表。"),
    f("入門款筆記型電腦", "🎒💻", ["高階攝影機", "智慧型手錶", "桌上型遊戲機"], "背包與筆電表示較容易入手、便於攜帶的筆電；入門定位由價格線索輔助。"),
    f("599 美元", "🇺🇸💵5️⃣9️⃣9️⃣", ["599 台幣", "999 美元", "599 日圓"], "美國國旗、鈔票與數字表示 599 美元。")],
    ["這款電腦名叫 MacBook Neo，主打入門價位。", "價格請辨識幣別；這裡問美國市場的公布起價。"],
    "蘋果於 2026 年 3 月 4 日發表 MacBook Neo，公告美國起價為 599 美元。本題記錄發布時的價格，不代表現在的售價或其他地區的定價。",
    "Say hello to MacBook Neo", "https://www.apple.com/newsroom/2026/03/say-hello-to-macbook-neo/")

add(4, 20, "購物車牽起 AI 夥伴", "investment", ["", "，對象是", "，當次金額為"], [
    f("亞馬遜", "🛒📦A→Z", ["蘋果", "三星", "台積電"], "購物車、包裹與 A 到 Z 的品牌聯想表示 Amazon。"),
    f("宣布追加投資", "📣➕💰", ["宣布出售持股", "宣布停止合作", "宣布關閉商店"], "公告、加號與資金表示追加投資。"),
    f("Anthropic", "🐜🤖", ["OpenAI", "NVIDIA", "Samsung"], "螞蟻 ANT 借用 Anthropic 名稱開頭，再加 AI 機器人；屬遊戲聯想，不是公司標誌。"),
    f("50 億美元", "🇺🇸💰5️⃣0️⃣🏦", ["5 億美元", "50 億日圓", "500 億美元"], "美國、金錢和 50 表示 50 億美元；單位由選項與提示協助。")],
    ["主體是兼營電商與雲端的大型企業，合作對象開發 Claude。", "問的是當次宣布投入的 5 billion 美元，不含有條件的未來追加金額。"],
    "亞馬遜於 2026 年 4 月 20 日宣布擴大與 Anthropic 的合作，當次投資 50 億美元，另有最多 200 億美元的未來投資安排並附商業里程碑條件。本題只問當次 50 億美元，不把有條件金額當成已全數投入。",
    "Amazon and Anthropic expand strategic collaboration",
    "https://www.aboutamazon.com/news/company-news/amazon-invests-additional-5-billion-anthropic-ai")

add(5, 19, "雙子登上開發者舞台", "release", ["", "", "，發布場合是"], [
    f("Google", "🔵🔴🟡🟢G", ["Microsoft", "Apple", "Amazon"], "品牌常見的四色與首字母 G 指向 Google。"),
    f("推出", "📦🚀", ["停用", "召回", "出售"], "打包後起飛，表示推出。"),
    f("新一代 Gemini AI 模型", "♊🤖🆕", ["新款電動車", "新型攝影機", "新款遊戲主機"], "雙子座對應 Gemini，機器人代表 AI。"),
    f("I/O 開發者大會", "💻👥🎤", ["世界盃足球賽", "汽車展", "音樂頒獎典禮"], "電腦、聚會與演講代表開發者大會。")],
    ["這家公司常用紅黃藍綠四色，AI 模型名字來自雙子。", "這是五月舉行的年度開發者活動。"],
    "Google 在 2026 年 5 月 19 日 I/O 發表 Gemini 3.5 系列等 AI 更新。本題聚焦發布者、模型類別與發布場合，不要求玩家背版本號。",
    "All the news from the Google I/O 2026 Developer keynote",
    "https://developers.googleblog.com/all-the-news-from-the-google-io-2026-developer-keynote/")

add(6, 8, "會看畫面的助理", "release", ["", "", "，新增能力包括"], [
    f("蘋果", "🍎", ["三星", "索尼", "任天堂"], "蘋果圖像對應公司名稱。"),
    f("介紹升級版", "🎤⬆️🆕", ["全面停用", "宣布出售", "召回硬體"], "介紹、新版與向上箭頭表示升級。"),
    f("Siri AI 助理", "🗣️🤖📱", ["手機相機鏡頭", "遊戲手把", "影音訂閱價格"], "能對話的機器人與手機，表示手機 AI 助理；結合主體辨識 Siri。"),
    f("理解螢幕上的內容", "👀📱🧠", ["生成背景音樂", "辨識環境聲音", "自動整理行事曆"], "眼睛、螢幕與大腦表示看懂畫面內容。")],
    ["這位助理早已在 iPhone 上出現，這次是能力更新。", "公布不等於所有使用者當天就能使用，當時先開放開發者測試。"],
    "蘋果於 2026 年 6 月 8 日介紹 Siri AI，包含螢幕感知與個人情境理解等能力。公告當天開放開發者測試，使用者 beta 安排在稍後；本題描述發表內容，不宣稱當日已全面推出。",
    "Apple introduces Siri AI, a profoundly more capable and personal assistant",
    "https://www.apple.com/newsroom/2026/06/apple-introduces-siri-ai-a-profoundly-more-capable-and-personal-assistant/")

add(7, 30, "財報登上新高峰", "market", ["", "，其中", "呈現"], [
    f("三星電子", "⭐️⭐️⭐️💻", ["蘋果", "台積電", "英特爾"], "三顆星與電子產品表示三星電子。"),
    f("公布第二季財報", "📣2️⃣📋💰", ["公布第四季財報", "召回手機", "宣布拆股"], "公告、二與財務報表表示第二季財報。"),
    f("營業利益", "🏢💰➖🧾", ["員工人數", "公司成立年份", "工廠樓層數"], "企業收入扣除營業成本費用，示意營業利益。"),
    f("創下季度新高", "🏆📈🆕", ["創下季度新低", "完全歸零", "連續持平"], "獎盃、上升和新標記表示創新高。")],
    ["主體名字可以拆成三顆星。", "公告是在七月，但報告的是截至六月底的第二季成績。"],
    "三星於 2026 年 7 月 30 日公布第二季財報，營收與營業利益均創季度新高。這一關按公告日放在七月，並非把第二季當成七月；也不把營業利益與股價混為一談。",
    "Samsung Electronics Announces Second Quarter 2026 Results",
    "https://news.samsung.com/global/samsung-electronics-announces-second-quarter-2026-results")

add(8, 12, "口袋裡的雙子搭檔", "release", ["", "", "，搭載"], [
    f("Google", "🔵🔴🟡🟢G", ["Apple", "Samsung", "Sony"], "品牌四色加 G 是 Google 的聯想。"),
    f("發表", "🎤🆕", ["停產", "收購", "拆股"], "公開介紹新產品。"),
    f("Pixel 11 手機系列", "📱1️⃣1️⃣", ["Pixel 8 手機系列", "Pixel 9 手機系列", "Pixel 10 手機系列"], "手機與 11 指向第十一代 Pixel；品牌由第一格補充。"),
    f("Tensor G6 晶片", "💾G6", ["Tensor G3 晶片", "Tensor G4 晶片", "Tensor G5 晶片"], "晶片圖示與 G6 是型號線索，允許少量字母與數字。")],
    ["這是搜尋與 AI 大廠自己設計的手機。", "這題的數字是產品世代，不是價格或發表日期。"],
    "Google 於 2026 年 8 月 12 日發表 Pixel 11、Pixel 11 Pro 與 Pixel 11 Pro XL，使用 Tensor G6 晶片。本題只記錄公布的機型與晶片，不延伸為未經核對的銷量或股價結果。",
    "The Pixel 11 series: Your most personal Pixel yet",
    "https://blog.google/products-and-platforms/devices/pixel/google-pixel-11-pro-xl/")

add(9, 9, "手機也會翻書", "release", ["", "", "，採用"], [
    f("蘋果", "🍎", ["三星", "索尼", "小米"], "水果表示公司名稱。"),
    f("發表", "🎤🆕", ["停止銷售", "拆分股票", "出售部門"], "麥克風與新標記表示發表。"),
    f("首款摺疊 iPhone", "1️⃣📱📖", ["首款電動汽車", "首款智慧冰箱", "首款遊戲手把"], "一、手機與翻開的書表示首款可像書一樣展開的手機。"),
    f("內外雙螢幕設計", "📱↔️📱", ["單面電子紙設計", "完全無螢幕設計", "外接投影幕設計"], "兩個螢幕與切換箭頭表示開合時使用內外顯示器。")],
    ["新機名稱是 iPhone Duo；它的形態和過去直板手機不同。", "第三格的書不是閱讀軟體，而是在暗示開合方式。"],
    "蘋果於 2026 年 9 月 9 日發表 iPhone Duo，官方稱其為首款摺疊 iPhone，具備內外兩個顯示器。本題依發表日期編排，不把發表日等同上市日。",
    "Apple unveils iPhone Duo", "https://www.apple.com/newsroom/2026/09/apple-unveils-iphone-duo/")

add(10, 15, "晶圓廠的季度成績單", "market", ["", "，其中", "相比去年同期"], [
    f("台積電", "🇹🇼💾🏭", ["三星電子", "英特爾", "輝達"], "台灣、晶片與工廠，搭配選項辨識台灣晶圓代工公司台積電。"),
    f("公布第三季財報", "📣3️⃣📋", ["公布第一季財報", "宣布停止生產", "宣布一股拆十股"], "三與報表表示第三季財報。"),
    f("以新台幣計算的營收", "🇹🇼💰📥", ["以美元計算的股價", "以日圓計算的成本", "員工人數"], "台灣、金錢流入表示新台幣營收。"),
    f("增加", "📈⬆️", ["減少", "持平", "歸零"], "上升的線圖與箭頭表示增加。")],
    ["主體是台灣知名晶圓代工公司，第一格不是所有半導體公司的通用唯一代號。", "比較基準是去年同期；幣別會影響成長率，所以題目特別標明新台幣。"],
    "台積電於 2026 年 10 月 15 日公布第三季財報，新台幣合併營收較去年同期增加。題目只問方向，沒有要求背成長率，也沒有從營收推測股票價格。",
    "TSMC Reports Third Quarter EPS of NT$29.43",
    "https://investor.tsmc.com/english/encrypt/files/encrypt_file/reports/2026-10/526b65af7305df2dde6b9ece6812b1fdf1e49f9b/3Q26%20EarningsRelease.pdf")

add(11, 19, "小螞蟻走進交易所", "activity", ["的", "，地點在", "，交易代號是"], [
    f("Anthropic", "🐜🤖", ["OpenAI", "Google", "NVIDIA"], "螞蟻 ANT 借用 Anthropic 字首，搭配 AI 機器人作聯想。"),
    f("股票開始交易", "🔔📈🤝", ["產品停止服務", "工廠開始拆除", "公司更換商標"], "開市鐘、股票圖與交易表示股票開始交易，不代表股價一定上漲。"),
    f("Nasdaq", "🇺🇸🏦N", ["台灣證交所", "東京證交所", "香港交易所"], "美國金融場所與 N 表示 Nasdaq；不是銀行存款產品。"),
    f("ANT", "🐜", ["CAT", "DOG", "FOX"], "螞蟻的英文是 ant，對應股票代號 ANT。")],
    ["這家公司開發 Claude；第一格借用字首的英文聯想。", "最後一格不是猜動物本身，而是把動物英文轉成交易代號。"],
    "依 Anthropic 2026 年 11 月 20 日的完成上市公告，其 A 類普通股於 11 月 19 日在 Nasdaq Global Select Market 開始交易，代號 ANT。本題以開始交易的事件日編排，來源發布日在翌日。",
    "Anthropic announces closing of initial public offering",
    "https://www.anthropic.com/news/ipo-close", "2026-11-20")

add(12, 15, "小電腦的新產線", "investment", ["", "，產品是", "，地點在"], [
    f("蘋果", "🍎", ["三星", "聯想", "索尼"], "水果借用公司名稱。"),
    f("開始最終組裝並出貨", "🏭🔧📦🚚", ["宣布停止生產", "召回所有產品", "只發布概念設計"], "工廠組裝、包裝與貨車表示已開始組裝並出貨。"),
    f("Mac mini 小型桌上型電腦", "🖥️🤏", ["iPhone 智慧型手機", "AirPods 無線耳機", "Apple Watch 智慧手錶"], "桌機與小的手勢指向小型桌上型電腦 Mac mini。"),
    f("美國休士頓", "🇺🇸🚀🏙️", ["日本東京", "台灣新竹", "韓國首爾"], "美國與太空城意象提示休士頓；火箭是地點聯想，不是該工廠製造火箭。")],
    ["產品是小型桌機，地點常與太空任務聯想在一起。", "問的是十二月已開始出貨的進展，不是較早的建廠預告。"],
    "蘋果於 2026 年 12 月 15 日宣布，休士頓設施已開始出貨當地最終組裝的 Mac mini。官方也說明零件來自世界各地，因此不能把最終組裝地解讀成全部零件都在美國製造。",
    "Apple begins Mac mini final assembly in Houston",
    "https://www.apple.com/newsroom/2026/12/apple-begins-mac-mini-final-assembly-in-houston/")

if __name__ == "__main__":
    questions.sort(key=lambda q: q["date"])
    (ROOT / "data/history.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 回顧 2026：題庫來源與編排", "", "每月一題，共 12 題，聚焦科技與市場；不是全年所有重大事件的排名。依事件日排序，來源發布日可不同。12 月只涵蓋截至 2026-12-20 已發生的事件。", "", "| 關卡 | 事件日 | 事件摘要 | 來源發布日與原文 |", "|---|---|---|---|"]
    for q in questions:
        lines.append(f"| {q['title']} | {q['date']} | {q['background']} | {q['source']['date']} · [{q['source']['title']}]({q['source']['url']}) |")
    lines += ["", "## 選題備註", "", "- 各題只摘述足以支持玩法的事實，不複製整篇新聞。品牌、諧音與 Emoji 解讀屬本專案創作，不是來源官方定義。", "- 2 月按美國當地發表日 2/25 編排，來源頁刊載日為 2/26；11 月按開始交易日 11/19 編排，完成上市公告為 11/20。", "- 財報題按公告日期，不按季度結束日；產品題保留發表與上市的區別。", "- 年度題庫可逐題調整。日常調整 data/history.json；只有要重建本稿時才執行 tools/curate_2026.py，以免覆蓋後續人工編輯。"]
    (ROOT / "HISTORY_SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Built 12 monthly questions and HISTORY_SOURCES.md")

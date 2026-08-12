# Wikipedia 聲優出演作品爬蟲

這是一個 Python CLI，會直接抓取中文或日文 Wikipedia 條目 HTML，不使用 MediaWiki API。使用者輸入的聲優姓名必須與所選 Wikipedia 條目名稱完全一致，例如日文版 `花澤香菜`。

## 安裝

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install beautifulsoup4 requests
```

依賴套件也寫在 [wiki_voice_actor_scraper.py](C:/Users/lwx1368894/.codex/.chatgpt-projects/g-p-6a7c03d2f0308191a2510b50f551fa37/wiki_voice_actor_scraper.py) 的 `REQUIRED_PACKAGES` 中，不另外使用 `requirements.txt`。

## 使用

### 圖形介面

啟動本機介面：

```powershell
.\.venv\Scripts\python.exe .\web_app.py
```

然後開啟：

```text
http://127.0.0.1:8765
```

介面可以用按鈕選擇日文或中文 Wikipedia、輸入聲優姓名、顯示查詢後的作品與角色，並預覽或下載 JSON 檔案。畫面不顯示聲優 ID 與作品 ID，這兩個欄位只保留在 JSON 裡。

JSON 結構：

```json
{
  "voice_actor_id": "va_xxxxxxxxxxxx",
  "voice_actor_name": "花澤香菜",
  "language": "ja",
  "works": [
    {
      "category": "テレビアニメ",
      "work_name": "作品名字",
      "work_id": "work_xxxxxxxxxxxx",
      "role_name": "角色名稱"
    }
  ]
}
```

### CLI

直接輸入姓名：

```powershell
.\.venv\Scripts\python.exe .\wiki_voice_actor_scraper.py 花澤香菜
```

選擇中文或日文 Wikipedia：

```powershell
.\.venv\Scripts\python.exe .\wiki_voice_actor_scraper.py 花澤香菜 --lang ja
.\.venv\Scripts\python.exe .\wiki_voice_actor_scraper.py 花澤香菜 --lang zh
```

或啟動後再輸入：

```powershell
.\.venv\Scripts\python.exe .\wiki_voice_actor_scraper.py
```

輸出 JSON：

```powershell
.\.venv\Scripts\python.exe .\wiki_voice_actor_scraper.py 花澤香菜 --json
```

## 輸出內容

程式會尋找日文 `出演` 或中文常見的 `演出作品`、`配音作品` 等章節，並依其下方子分類整理條目，例如：

- `テレビアニメ`
- `劇場アニメ`
- `OVA`
- `Webアニメ`
- `ゲーム`
- `ドラマCD`
- `吹き替え`

若 Wikipedia 條目使用年份作為更細的小標，例如 `2024年`，程式會把作品保留在前一個作品分類底下，而不是把年份當成新的分類。

作品會整理成：

```text
作品名字：角色名字
```

程式會擷取括號 `（ ）` 或 `( )` 中的角色字串，以 `、` 拆分多個角色；若某個片段含有 `-`、`–`、`—`、`〜` 或 `~`，會視為年份/期間資訊並移除。

## HTML 容錯

日文 Wikipedia 可能同時出現舊式標題：

```html
<h2><span class="mw-headline" id="出演">出演</span></h2>
```

以及新版包裝：

```html
<div class="mw-heading mw-heading2"><h2 id="出演">出演</h2></div>
```

本程式會同時支援這兩種結構，並在解析作品項目時移除參考註腳，例如 `[1]`。

## 測試

```powershell
python -m unittest tests.test_parser
```

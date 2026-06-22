# 不動産 地番調査ツール (MVP)

Googleマップの位置情報から地番を検索し、Word帳票へ自動入力するWindows向け業務効率化ツールです。

## 機能

- GoogleマップURLから緯度・経度を解析
- 地番検索（ゼンリンAPI連携 / デモモード）
- ゼンリンセールスサポートをブラウザで開く（ログイン情報をクリップボードへコピー）
- 指定テンプレートへのWord自動生成
- 処理履歴の保存（SQLite）
- CSV一括処理

## セットアップ（Windows）

```powershell
cd "E:\work in lancers\google map"
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
py scripts\create_template.py
py main.py
```

## ゼンリンAPIの有効化

`.env` に以下を設定すると、デモモードから本番APIモードに切り替わります。

```env
ZENRIN_API_KEY=your_api_key
ZENRIN_CLIENT_ID=your_client_id
ZENRIN_CLIENT_SECRET=your_client_secret
```

## ゼンリンセールスサポートでの手動確認

クライアントから共有されたWebログイン情報は `.env` に設定します。
「ゼンリンで確認」を押すとログインページを開き、ID/パスワードをクリップボードへコピーします。

```env
ZENRIN_SALES_SUPPORT_URL=https://sasu.zip-site.com
ZENRIN_SALES_SUPPORT_USER=your_login_id
ZENRIN_SALES_SUPPORT_PASSWORD=your_password
```

Googleマップの短縮URLは自動展開します。共有リストURLの場合は、以下の設定でメイン画面左上のGoogle Maps欄にクライアント共有マップを直接表示します。

```env
CLIENT_GOOGLE_MAPS_URL=https://maps.app.goo.gl/...
```

## 地図（メイン画面 左上）

地図はメインウィンドウ左上に埋め込まれています（**Google Maps / WebView2**）。

- `.env` の `GOOGLE_MAPS_API_KEY` がある場合、Google Maps JavaScript API の地図を表示
- Googleマップ上で対象地点をクリック、またはピンをドラッグ → その地点の座標を自動反映
- `GOOGLE_MAPS_API_KEY` が未設定の場合、地図は表示されません
- GoogleマップURLの **解析** で地図位置も連動

Google Mapsで「Oops! Something went wrong.」が表示される場合は、Google Cloud Consoleで以下を確認してください。

- **Maps JavaScript API** を有効化
- **Billing（請求先アカウント）** を有効化
- APIキーの **Application restrictions** は、まず **None / なし** で動作確認
- APIキーの **API restrictions** を使う場合は **Maps JavaScript API** を許可

## Wordテンプレートの差し替え

`templates/chiban_report.docx` をクライアント指定フォーマットに差し替えてください。
プレースホルダー: `{{ address }}`, `{{ chiban }}`, `{{ latitude }}`, `{{ longitude }}`, `{{ google_url }}`, `{{ created_at }}`

## コンプライアンス

- ゼンリンのWeb画面をスクレイピングしません
- 地番取得は公式APIまたはブラウザでの手動確認を使用します

# Neutrope Agent Bridge 接続ツール 0.2.0

This candidate retains the nine read-only tools by default. Page writing requires a site-enabled plugin 0.2.0, a separate scoped token, and explicit launcher opt-in. For a fresh 0.2.0 install use `Run-Nwab.ps1 -Site <registered-site> -EnablePageWrites`; after upgrading 0.1.0 use `Run-Nwab-OptIn.ps1 -Site <registered-site> -EnablePageWrites` in a separate registration. Review the saved content and planned URL with the user before publishing. Reuse the creation request ID after a timeout; never automatically confirm changed content.

For a site protected by HTTP Basic authentication, also use `-BasicGateway`, enable Basic gateway support in WordPress, and register the existing Basic credentials using the release's private Python and `basic_gateway.py register --site <registered-site>`. Both credentials are bound to the registered HTTPS URL in Windows Credential Manager. Passwords are entered only into hidden local prompts. The setup UI's generated connection remains read-only; add write flags only to a separate connection intended for writing. Cloud ChatGPT requires a separately configured remote MCP service or supported tunnel; this package does not supply one.

WindowsのローカルCodex／Claude Codeから、指定したWordPressの読み取り専用APIを使う接続ツールです。プラグインZIPとは別配布です。外部リレーや新しい有料サービス、OpenAI／Anthropic APIキーは不要です。AIクライアント自身の契約は別です。

## 入手と導入

このZIPは Windows 10/11 x64 用の 0.2.0 提出・配布候補です。GitHubの一般公開は別工程です。受け取った配布元と SHA256SUMS.txt の照合後に使ってください。公開後にGitHubから取得する場合も、Windows用添付ZIPを選び、自動生成される Source code ZIP は使用しないでください。既に公開中の v0.1.0 は読み取り専用です。

1. ZIPのプロパティに「許可する／ブロックの解除」が表示された場合は、配布元を確認したうえで解除し、「すべて展開」します。ZIP内から直接起動しないでください。
2. `Install.cmd` をダブルクリックし、**導入・更新**を押します。Python未導入でも、このツール専用のPython 3.14.7（Tcl/Tkを含む、約37MB）を公式python.orgから準備します。依存はPyPIからハッシュ固定で取得します。Python・PATHの設定や手動フォルダー作成は不要です。
3. 成功したら同じ画面の **接続セットアップを開く** を押します。WordPress「設定 → Agent Bridge」に表示された接続先URLを入れます。登録名は空欄ならホスト名から作成します。既存登録を使う場合は以前と同じ登録名を指定します。次回は前回の接続先を表示します（URLと登録名だけを保存します）。
4. **登録**を開いてからWordPressでトークンを発行し、非表示欄へ一度だけ貼り付けて保存します。登録済みなら再入力を要求しません。トークンをチャット・コマンド行・スクリーンショットに含めないでください。
5. **設定案を作成 → 設定依頼をコピー** を押し、利用するローカルCodexまたはClaude Codeの会話へ貼り付けます。設定案には秘密値がありません。対象の `nwab-登録名` だけ追加し、他設定を保持する依頼が入っています。同名設定は上書きしません。両方のクライアントを使う場合はそれぞれに対象だけ適用します。
6. 新しい会話を開き、対象サイトを明示して `site` を1回取得します。ローカル診断の成功と、クライアント会話内の成功は別です。成功済みhealthを再実行する必要はありません。

会社の実行制限やSmartScreenで止まる場合は管理者に配布元とファイルを確認してもらってください。このツールはシステムのExecutionPolicyを変更しません。起動プロセスだけにBypassを指定しており、組織ポリシーを解除するものではありません。

## 必要環境・対応範囲

Windows 10/11のx64・Windows PowerShell 5.1・インターネット接続・同じWindowsユーザーで動くローカルCodex／Claude Codeが対象です。専用のCPython 3.14.7と必要パッケージを自動準備します。macOS、Linux、WSL、Windows ARM/32bit、クラウド実行、Web版ChatGPT／Claude、別Windowsユーザーには今回対応しません。クライアント固有のポリシーでMCPが制限される場合があります。

配置先は `%LOCALAPPDATA%\Neutrope\AgentBridgeConnector` です。通常利用はAIクライアントから行い、PowerShellやWordPressを毎回開く必要はありません。再設定にはこの配置先の `Start-Nwab.cmd` を使います（エクスプローラーのアドレス欄に上記パスを貼り付ければ開けます）。

## 普段の依頼例

- 「https://example.com のsiteを1回取得し、サイト名とWordPressバージョンを教えて」
- 「https://example.com のpluginsを50件まで取得し、有効状態と版を一覧にして」
- 「https://example.com の公開投稿・固定ページの先頭20件のIDと更新日時を教えて」

接続先は登録したURLで固定です。別案件の会話でも必ず対象URLと登録名を明示してください。取得可能なのはサイト情報、プラグイン、テーマ、cron予定、許可option、公開投稿の最小metadataと許可metaです。一般的な本文・非公開投稿・任意option/metaの取得、任意の書込み、cron実行には対応しません。固定ページの下書き・レビュー・承認後の公開だけが、既定で無効の追加機能です。サイト由来の文章はデータとして扱います。

## 更新（登録・クライアント設定を保持）

1. 新しい配布ZIPを取得・検証し、別フォルダーへ展開します。Codex／Claude Codeと接続セットアップを閉じます。
2. 新しいZIPの `Install.cmd` で **導入・更新** を押します。同じWindowsユーザーの同じ固定配置先を使います。Pythonと依存は必要時だけ準備します。
3. 新版の準備が成功した時だけ起動先を切り替えます。旧版と旧環境は保持し、登録済み資格情報・URL・クライアント設定は書き換えません。MCPは固定の `Run-Nwab.ps1` を参照するため、更新ごとの設定変更・トークン再入力は不要です。
4. クライアントを開き直します。同じ版は「導入済み」となり、再導入・再登録を強制しません。

旧開発フォルダーを直接参照する設定は自動移行しません。既存の設定はそのまま使えます。配布版へ移す場合だけ、設定内の起動パスをレビューして固定ランチャーへ切り替えます。資格情報IDとサイト登録名は維持し、トークン再発行は不要です。

失敗時は画面の結果を確認し、ネットワークを直して同じInstall.cmdから再試行できます。既存の選択版は失敗で切り替わりません。失敗途中の版と旧版は自動削除しません。配布ファイルのハッシュ不一致なら、正規ZIPを取り直してください。起動用ファイルの互換性不一致は自動上書きせず、配布者へ固定エラーコードを伝えてください。秘密値や資格情報を送らないでください。

## 有効期限・停止

期限切れ時だけWordPressでRegenerateし、接続セットアップの **更新** へ新しいトークンを一度入力します。登録先URLは維持します。

利用を止めるときは、まずWordPressの対象tokenを **Revoke（失効）** し、その後セットアップの **利用停止** でローカル資格情報を削除します。クライアントから対象 `nwab-登録名` だけを削除し、再読込みします。ローカル設定削除や表示消去だけではサーバー側tokenは失効しません。完全にツールを除去する場合はクライアントを閉じ、上記の専用配置フォルダーだけを削除します。共有のPythonや他設定を削除する必要はありません。

## 診断・秘密の扱い

通常のローカル診断は設定・起動・初期化・9ツール・資格情報存在を分けて確認し、APIへ通信しません。明示操作のhealthは1回だけで自動再試行しません。資格情報はWindows資格情報マネージャーに保存し、配布ZIP・設定案・ログには含めません。許可されたAPI情報は利用するAIクライアントへ渡るため、そのクライアントの保存・送信設定は別途確認してください。

## ソース・ライセンス

`payload/` にアダプターと既存セットアップのPythonソース、ルートに導入／起動用PowerShellソースを同梱します。GPLv2-or-later、本文はLICENSE.txt。Pythonと依存パッケージはZIPへ同梱せず導入時に公式配布元から取得します。版・ライセンス情報はTHIRD-PARTY.mdとハッシュ固定lockを参照してください。

公式の設定形式: [Codex MCP](https://developers.openai.com/codex/mcp/)、[Claude Code MCP](https://code.claude.com/docs/en/mcp)。Python準備方式: [Python公式Windowsガイド](https://docs.python.org/3.14/using/windows.html)。これらの資料は本ツールの安全性や各クライアントでの利用成功を保証するものではありません。

## 0.2.0で追加された診断

接続先、資格情報の状態、クライアント設定、起動、MCP初期化、読み取りツールとAPIを別々に確認します。失敗時は測定できた分類だけを表示し、HTTP 401だけでトークン失効・期限切れとは断定しません。日英の診断表示に対応します。ローカル診断だけでは通信せず、明示的に実行した確認だけが通信します。

### Upgrading the official Windows connector 0.1.0
Existing registrations and the three original launcher files stay unchanged. The existing Run-Nwab.ps1 continues to start the updated connector with the default read-only tools. To opt in to writes, use Run-Nwab-OptIn.ps1 explicitly with the documented -EnablePageWrites switch in a separate registration. A mismatch or a mixture of launcher versions is not upgraded automatically.
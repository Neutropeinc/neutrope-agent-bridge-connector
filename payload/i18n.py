"""Local UI text only. Site responses never supply messages or instructions."""
import locale
import os


def preferred_language():
    explicit = os.environ.get('NWAB_LANGUAGE')
    if explicit in ('ja', 'en'):
        return explicit
    try:
        return 'ja' if (locale.getlocale()[0] or '').lower().startswith(('ja', 'japanese')) else 'en'
    except Exception:
        return 'en'


def translator(language=None):
    language = language or preferred_language()
    return lambda text: EN.get(text, text) if language == 'en' else text


EN = {
    '\nplanned-diff.txtをクライアントに渡し、nwab-': '\nGive planned-diff.txt to your client and request only nwab-',
    '\n診断用アダプターの結果です。クライアント会話内の利用成功とは別です。': '\nStandalone adapter results; use inside a client conversation is not verified.',
    '  /  新規接続先: ': '  /  New destination: ',
    '  /  登録済み接続先: ': '  /  Registered destination: ',
    ' のsiteを1回取得し、サイト名とWordPressの版を教えて。': ': fetch site once and report the site name and WordPress version.',
    '1 接続ツール準備 → 2 トークン発行・登録 → 3 利用開始': '1 Prepare connector → 2 Issue and register token → 3 Start using it',
    'Claude Codeユーザー設定': 'Claude Code user configuration',
    'Codexユーザー設定': 'Codex user configuration',
    'HTTPSの接続先URLと、英小文字から始まる48字以内の登録名を確認してください。': 'Check the HTTPS URL and a registration name of up to 48 characters starting with a lowercase letter.',
    'MCP初期化': 'MCP initialization',
    'NWAB 接続セットアップ': 'NWAB Connection Setup',
    'WordPress「設定 → Agent Bridge」の接続先URLを入力してください。': 'Enter the connection URL shown in WordPress Settings → Agent Bridge.',
    'このサイトを使う': 'Use this site',
    'だけの追加を依頼してください。設定はまだ変更していません。': ' to be added. No client configuration has been changed.',
    'だけを削除してください。': ' only.',
    'だけを追加してください。他設定を保持し、同名登録は上書きしないでください。トークン操作や実API通信は不要です。\n\n': ' only. Preserve other settings; do not overwrite an existing entry. No token changes or live API requests are needed.\n\n',
    'アダプターのプロセス起動': 'Adapter process startup',
    'キャンセル': 'Cancel',
    'セットアップを開けません。同じ登録名の画面が開いている場合は、そちらを利用してください。': 'Cannot open setup. If a window for this registration is already open, use it.',
    'ローカル削除に失敗しました。同じWindowsユーザーで確認してください。': 'Could not remove local credentials. Check using the same Windows user.',
    'ローカル登録を削除しました。クライアント設定を撤去する場合はnwab-': 'Local credentials removed. To remove the client entry, delete nwab-',
    'ローカル登録を削除しました。以前の診断結果は利用できません。': 'Local credentials removed. Previous diagnostic results no longer apply.',
    'ローカル診断（通信なし）': 'Local diagnosis (no network)',
    'ローカル資格情報の存在': 'Local credential presence',
    '依頼例: nwab-': 'Example: nwab-',
    '保存': 'Save',
    '保存しました。通信はしていません。次はローカル診断とクライアントの設定確認へ進んでください。': 'Saved without a network request. Continue with local diagnosis and client configuration.',
    '保存できませんでした。入力は消去しました。形式・Windowsユーザーを確認し、再入力またはキャンセルしてください。': 'Could not save. Input cleared. Check the format and Windows user, then retry or cancel.',
    '先に対象サイトのAgent Bridge管理画面でRevoke（失効）してください。\nサーバー側を失効しましたか？「はい」でローカル登録を削除します。\nローカル削除だけではサーバー側は失効しません。': "First revoke this token in the target site's Agent Bridge settings.\nHas it been revoked on the server? Yes removes local credentials.\nLocal deletion alone does not revoke the server token.",
    '入力を取り消しました。登録は変更していません。': 'Input canceled. Registration unchanged.',
    '利用停止': 'Stop using',
    '利用開始: 設定案を確認してクライアントに適用し、新しい会話を開きます。\n普段はこの画面もWordPress管理画面も開かず、対象サイトを指定して依頼します。\n読み取り専用です。本文・非公開投稿・設定変更・cron実行には対応しません。\nWindowsの同一ユーザーのローカルCodex / Claude Code向けです。Web版への直接接続は非対応。': 'Start: review and apply the configuration preview, then open a new conversation.\nFor daily use, name the target site; this window and WordPress settings need not be open.\nRead-only: no post bodies, private posts, settings changes, or cron execution.\nFor local Codex / Claude Code under the same Windows user. Direct web-app connections are unsupported.',
    '削除を取り消しました。必要な場合はサーバー側の失効を先に行ってください。': 'Deletion canceled. Revoke on the server first if needed.',
    '同名設定があるため上書きしません。ローカル診断で確認してください。': 'An entry with this name exists. It was not overwritten. Review local diagnosis.',
    '固定9ツール認識': 'Exactly nine tools recognized',
    '失敗': 'Failed',
    '実API認証': 'Live API authentication',
    '実API認証はこの画面での前回結果です（再送信なし）。': 'Live API authentication shows the previous result in this window (no new request).',
    '実API認証を確認（health 1回）': 'Check live API (one health request)',
    '成功': 'Passed',
    '接続先URLを確認し、管理画面でトークンを発行してください。': 'Confirm the destination URL, then issue a token in WordPress settings.',
    '接続先を選ぶ': 'Choose destination',
    '操作に失敗しました。秘密値は表示しません。画面で状態を確認してください。': 'Operation failed. Secret values are not displayed. Review the status in this window.',
    '更新': 'Update',
    '期限を選んでサーバー側で再生成し、新しい値を入力してください。登録先URLは保持します。': 'Select an expiry and regenerate on the server, then enter the new token. The registered URL is retained.',
    '未実施': 'Not checked',
    '未登録': 'Not registered',
    '未登録です。「登録」を開いてから、WordPress管理画面でトークンを発行してください。': 'Not registered. Choose Register before issuing a token in WordPress settings.',
    '未登録です。先に「登録」を選んでください。': 'Not registered. Choose Register first.',
    '次の設定案でnwab-': 'Using this preview, add nwab-',
    '登録': 'Register',
    '登録あり': 'Registered',
    '登録名: nwab-': 'Registration: nwab-',
    '登録名（任意）。登録済みの場合は前と同じ名前。空欄ならホスト名から作成します。': 'Registration name (optional). Use the previous name for an existing registration. If empty, the hostname is used.',
    '登録済みです。再入力は不要です。期限切れ時は「更新」、終了時は「利用停止」。': 'Registered. No re-entry needed. Use Update for an expired token or Stop using to discontinue access.',
    '登録済みサイトにhealthを1回だけ送信します。自動再試行はありません。実行しますか？': 'Send one health request to the registered site? There is no automatic retry.',
    '登録状態または接続先URLを確認できません。HTTPSのサイトURLとWindowsユーザーを確認してください。入力は開始しません。': 'Cannot check registration or destination. Check the HTTPS URL and Windows user. Input has not started.',
    '登録状態を確認できません。同じWindowsユーザーで実行してください。既存値は変更していません。': 'Cannot check registration. Run as the same Windows user. Existing values were not changed.',
    '管理画面で発行したトークンを一度だけ貼り付けてください（チャットには貼らない）。': 'Paste the token issued in WordPress settings once. Do not paste it into a chat.',
    '要確認': 'Review needed',
    '設定依頼をコピー': 'Copy setup request',
    '設定依頼をコピーしました。利用するクライアントへ貼り付けてください。秘密値は含みません。': 'Setup request copied. Paste it into your chosen client. It contains no token.',
    '設定案をコピーできません。設定案を作り直してください。': 'Could not copy the preview. Generate it again.',
    '設定案を作成': 'Create configuration preview',
    '設定案を作成しました: ': 'Configuration preview created: ',
    '設定案を作成できません。クライアント設定とフォルダーの権限を確認してください。': 'Could not create the preview. Check client configuration and folder permissions.',
    '設定案を作成できません。フォルダーの権限を確認してください。': 'Could not create the preview. Check folder permissions.',
    '診断できませんでした。設定・依存環境を確認してください。': 'Could not complete diagnosis. Check configuration and dependencies.',
    '診断中です…（最大25秒）': 'Diagnosing… (up to 25 seconds)',
    '診断未実施。実API認証は明示操作時だけ確認します。': 'Not diagnosed. Live API authentication is checked only on an explicit request.',
    '診断終了後に閉じてください。通信を自動反復しません。': 'Wait for diagnosis to finish before closing. Requests are not automatically repeated.',
    '資格情報が変わりました。以前の実API診断結果は利用できません。新しい通信は自動実行しません。': 'Credentials changed. Previous live results no longer apply. No new request is made automatically.',
    '）のsiteを1回取得し、サイト名とWordPressの版を教えて。': '): fetch site once and report the site name and WordPress version.',
}


REASONS = {
    'destination_changed': ('選択した接続先と登録先が一致しないため通信しません。接続先を確認して画面を開き直してください。', 'The selected destination differs from registration; no request was made. Verify the destination and reopen setup.'),
    'authenticated': ('healthで認証成功。表示は確認時点の結果です。', 'Authenticated by health. This is an observation at the time of the check.'),
    'unauthorized': ('HTTP 401: 認証が拒否されました。期限切れ・失効・値の違い・認証ヘッダーの未到達は区別できません。管理画面で状態を確認し、必要な場合だけ「更新」してください。', 'HTTP 401: authentication was rejected. Expiry, revocation, a different token, or a missing Authorization header cannot be distinguished. Check server token status; use Update only if needed.'),
    'forbidden': ('HTTP 403: アクセスが拒否されました。拒否元は未特定です。サイト側のアクセス制御を確認してください。', 'HTTP 403: access was refused. The rejecting component is unknown. Review site access controls.'),
    'not_found': ('HTTP 404: 指定経路が見つかりません。接続先とプラグインの有効状態を確認してください。未導入とは断定できません。', 'HTTP 404: the requested route was not found. Check the destination and plugin state; absence of the plugin is not proven.'),
    'rate_limited': ('HTTP 429: 要求回数が制限されました。自動再試行せず、時間を置いて必要時に確認してください。', 'HTTP 429: requests were rate limited. No automatic retry; wait before an explicit recheck if needed.'),
    'upstream_error': ('成功以外のHTTP応答を受信しました。詳しい原因は未特定です。サイト管理者に確認してください。', 'A non-success HTTP response was received. The specific cause is unknown; consult the site administrator.'),
    'redirect_refused': ('HTTPリダイレクトを受信し、追跡を停止しました。HTTPSの正しい接続先を確認してください。別サイトへ資格情報は転送しません。', 'An HTTP redirect was refused. Check the correct HTTPS destination. Credentials are not forwarded to another site.'),
    'timeout': ('制限時間内に完了しませんでした。ネットワークと応答元のどちらが原因かは未特定です。自動再試行はしません。', 'The request did not finish in time. Network versus server cause is unknown. There is no automatic retry.'),
    'tls_verification_failed': ('証明書検証の例外を確認しました。証明書・端末時刻・信頼設定を確認し、TLS検証は無効にしないでください。', 'A certificate-verification exception was observed. Check certificates, system time, and trust configuration; keep TLS verification enabled.'),
    'dns_error': ('名前解決の例外を確認しました。接続先の綴りと端末の名前解決を確認してください。', 'A name-resolution exception was observed. Check the destination spelling and local name resolution.'),
    'connection_refused': ('接続拒否の例外を確認しました。到達先やネットワークの確認が必要です。拒否した機器は未特定です。', 'A connection-refused exception was observed. Check reachability; the rejecting component is unknown.'),
    'connection_failed': ('接続を確立できませんでした。DNS・TLS・プロキシ等の個別原因を特定する根拠はありません。', 'A connection could not be established. There is no evidence to identify DNS, TLS, proxy, or another specific cause.'),
    'transport_error': ('通信処理が失敗しました。個別原因は未特定です。接続先と端末環境を確認してください。', 'Transport failed. The specific cause is unknown. Review the destination and local environment.'),
    'credential_unavailable': ('ローカル資格情報を利用できません。同じWindowsユーザーと登録状態を確認してください。既存値を上書きしません。', 'Local credentials are unavailable. Check the Windows user and registration. Existing values are not overwritten.'),
    'invalid_response': ('応答が固定契約に一致しません。内容は表示しません。プラグインとコネクタの対応版を確認してください。', 'The response did not match the fixed contract. Its contents are withheld. Check plugin and connector compatibility.'),
    'unsafe_response_headers': ('必要な非キャッシュ応答ヘッダーを確認できませんでした。サーバー・キャッシュ設定を確認してください。', 'Required non-cache response headers were not confirmed. Check server and cache configuration.'),
    'response_too_large': ('応答が上限を超えたか、サイズヘッダーが不正でした。内容は表示しません。', 'The response exceeded its size limit or had an invalid size header. Contents are withheld.'),
    'local_error': ('ローカル処理が失敗しました。原因の詳細は未特定です。依存環境を確認してください。', 'Local processing failed. The specific cause is unknown. Check dependencies.'),
}


def diagnostic_report(result, language='ja', historical=False):
    en = language == 'en'
    def text(ja, english): return english if en else ja
    if not result:
        return text('診断できませんでした。設定・依存環境を確認してください。', 'Diagnosis failed. Review configuration and dependencies.')
    labels = {
        'target': ('接続先の登録', 'Destination registration'),
        'credential': ('資格情報の存在', 'Credential presence'),
        'credential_read': ('資格情報のローカル読出し', 'Local credential readability'),
        'codex_config': ('Codexユーザー設定', 'Codex user configuration'),
        'claude_config': ('Claude Codeユーザー設定', 'Claude Code user configuration'),
        'startup': ('プロセス起動', 'Process startup'),
        'initialize': ('MCP初期化', 'MCP initialization'),
        'tools': ('固定9ツール', 'Exactly nine tools'),
        'api': ('実API認証', 'Live API authentication'),
    }
    states = {'pass': ('成功', 'Passed'), 'present': ('登録あり', 'Present'),
              'missing': ('未登録', 'Missing'), 'review': ('要確認', 'Review needed'),
              'fail': ('失敗', 'Failed'), 'not_run': ('未実施', 'Not checked')}
    lines = [text(*label) + ': ' + text(*states.get(result.get(key), states['review'])) for key, label in labels.items()]
    lines.append(text('利用するクライアントの設定だけが必要です。設定検査はユーザー設定とこのツールの配置先に限定され、別案件の上書き設定は保証しません。', 'Only your chosen client needs configuration. Inspection covers user settings and this tool location; overrides in another project are not verified.'))
    from vault import base_url
    try:
        if result.get('target_url'):
            lines.insert(1, text('診断対象: ', 'Diagnostic destination: ') + base_url(result['target_url']))
    except Exception:
        pass
    from contracts import valid, UTC
    observed = result.get('api_observed_at')
    if isinstance(observed, str) and valid(observed, UTC):
        lines.append(text('実API確認日時: ', 'Live API observed at: ') + observed)
    reason = result.get('api_reason')
    lines.append(text(*REASONS.get(reason, ('期限と認証状態はローカルの登録有無だけでは確認できません。', 'Local registration alone does not establish expiry or API authentication.'))))
    if result.get('credential_read') == 'review':
        lines.append(text(*REASONS['credential_unavailable']))
    if result.get('api') == 'pass' and 'token_expiry' in result:
        from contracts import valid, UTC
        expiry = result['token_expiry']
        if expiry is None:
            lines.append(text('確認時の有効期限: 指定なし（失効の可能性は残ります）。', 'Expiry at the time of the check: none set (revocation remains possible).'))
        elif valid(expiry, UTC):
            lines.append(text('確認時の有効期限: ', 'Expiry at the time of the check: ') + expiry + ' (UTC)')
    if historical:
        lines.append(text('実APIはこの画面の前回結果です。ローカル診断で再送信しません。資格情報の外部変更はこの結果に反映されません。', 'Live API shows the previous result in this window. Local diagnosis does not resend it. External credential changes are not reflected in this observation.'))
    lines.append(text('診断用アダプターの結果です。クライアント会話内の利用成功とは別です。', 'Standalone adapter results; use inside a client conversation is not verified.'))
    return '\n'.join(lines)

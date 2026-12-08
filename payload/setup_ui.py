"""Single-window local setup. No secrets in logs, previews or process arguments."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from vault import Vault, Credential, SafeError, base_url, site_id
from setup_lock import single_instance
from manage import preview
from diagnose import diagnose
from i18n import translator, preferred_language, diagnostic_report
from launch import installation_root




class SetupWindow:
    def __init__(self, root, site, url, vault=None, diagnostic=diagnose, language=None):
        self.language = language or preferred_language()
        self.tr = translator(self.language)
        self.api_details = {}
        self.root, self.site, self.url = root, site_id(site), base_url(url)
        self.vault = vault or Vault()
        self.diagnostic = diagnostic if diagnostic is not diagnose else lambda site, live: diagnose(site, live, expected_url=self.url)
        self.busy = False
        self.live_attempted = False
        self.api_result = None
        self.mode = None
        self.events = queue.Queue()
        root.title(self.tr('NWAB 接続セットアップ'))
        root.geometry('880x760')
        root.minsize(760, 600)
        canvas = tk.Canvas(root, highlightthickness=0)
        outer_scroll = ttk.Scrollbar(root, orient='vertical', command=canvas.yview)
        outer_scroll.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=outer_scroll.set)
        frame = ttk.Frame(canvas, padding=18)
        window = canvas.create_window((0, 0), window=frame, anchor='nw')
        frame.bind('<Configure>', lambda event: canvas.configure(scrollregion=canvas.bbox('all')))
        def resize(event):
            canvas.itemconfigure(window, width=event.width)
            for widget in frame.winfo_children():
                if isinstance(widget, ttk.Label):
                    widget.configure(wraplength=max(500, event.width-42))
        canvas.bind('<Configure>', resize)
        ttk.Label(frame, text=self.tr('NWAB 接続セットアップ'), font=('', 17, 'bold')).pack(anchor='w')
        ttk.Label(frame, text=self.tr('1 接続ツール準備 → 2 トークン発行・登録 → 3 利用開始')).pack(anchor='w', pady=8)
        self.target = ttk.Label(frame, text=self.tr('登録名: nwab-') + site + self.tr('  /  新規接続先: ') + self.url, wraplength=810)
        self.target.pack(anchor='w')
        self.url_input = ttk.Entry(frame, width=65)
        self.url_input.insert(0, self.url)
        self.url_input.pack(anchor='w', pady=4)
        self.status = tk.StringVar()
        ttk.Label(frame, textvariable=self.status, wraplength=810).pack(anchor='w', pady=10)
        row = ttk.Frame(frame); row.pack(fill='x')
        self.buttons = []
        for label, command in [(self.tr('設定案を作成'), self.make_preview), (self.tr('登録'), lambda: self.begin('register')),
                               (self.tr('更新'), lambda: self.begin('update')), (self.tr('利用停止'), self.stop)]:
            button = ttk.Button(row, text=label, command=command); button.pack(side='left', padx=3)
            self.buttons.append(button)
        self.preview_file = None
        self.preview_button = ttk.Button(frame, text=self.tr('設定依頼をコピー'), command=self.copy_preview, state='disabled')
        self.preview_button.pack(anchor='w', pady=5)
        self.entry_frame = ttk.Frame(frame)
        ttk.Label(self.entry_frame, text=self.tr('管理画面で発行したトークンを一度だけ貼り付けてください（チャットには貼らない）。'), wraplength=810).pack(anchor='w')
        self.secret = ttk.Entry(self.entry_frame, show='*', width=75)
        self.secret.pack(fill='x', pady=5)
        ttk.Button(self.entry_frame, text=self.tr('保存'), command=self.save).pack(side='left')
        ttk.Button(self.entry_frame, text=self.tr('キャンセル'), command=self.cancel).pack(side='left', padx=5)
        self.diagnostic_row = ttk.Frame(frame)
        row = self.diagnostic_row; row.pack(fill='x', pady=12)
        self.local_button = ttk.Button(row, text=self.tr('ローカル診断（通信なし）'), command=lambda: self.start_diagnosis(False))
        self.local_button.pack(side='left'); self.buttons.append(self.local_button)
        self.live_button = ttk.Button(row, text=self.tr('実API認証を確認（health 1回）'), command=lambda: self.start_diagnosis(True))
        self.live_button.pack(side='left', padx=8); self.buttons.append(self.live_button)
        self.report = tk.StringVar(value=self.tr('診断未実施。実API認証は明示操作時だけ確認します。'))
        report_frame = ttk.Frame(frame)
        report_frame.pack(fill='both', expand=True)
        self.report_text = tk.Text(report_frame, height=11, wrap='word', state='disabled')
        self.report_text.pack(side='left', fill='both', expand=True)
        scrollbar = ttk.Scrollbar(report_frame, orient='vertical', command=self.report_text.yview)
        scrollbar.pack(side='right', fill='y')
        self.report_text.configure(yscrollcommand=scrollbar.set)
        def update_report(*unused):
            self.report_text.configure(state='normal')
            self.report_text.delete('1.0', 'end')
            self.report_text.insert('1.0', self.report.get())
            self.report_text.configure(state='disabled')
        self.report.trace_add('write', update_report)
        update_report()
        ttk.Separator(frame).pack(fill='x', pady=12)
        ttk.Label(frame, text=self.tr('利用開始: 設定案を確認してクライアントに適用し、新しい会話を開きます。\n普段はこの画面もWordPress管理画面も開かず、対象サイトを指定して依頼します。\n読み取り専用です。本文・非公開投稿・設定変更・cron実行には対応しません。\nWindowsの同一ユーザーのローカルCodex / Claude Code向けです。Web版への直接接続は非対応。'), wraplength=810).pack(anchor='w')
        self.example = ttk.Label(frame, text=self.tr('依頼例: nwab-') + site + self.tr(' のsiteを1回取得し、サイト名とWordPressの版を教えて。'), wraplength=810)
        self.example.pack(anchor='w', pady=8)
        self.refresh()
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.timer = root.after(80, self.poll)

    def refresh(self):
        try:
            exists = self.vault.exists(self.site)
            self.url_input.state(['disabled'] if exists else ['!disabled'])
            if exists:
                credential = self.vault.read(self.site)
                try:
                    self.url = credential.url
                    self.url_input.state(['!disabled'])
                    self.url_input.delete(0, 'end')
                    self.url_input.insert(0, self.url)
                    self.url_input.state(['disabled'])
                    self.target.config(text=self.tr('登録名: nwab-') + self.site + self.tr('  /  登録済み接続先: ') + credential.url)
                    self.example.config(text=self.tr('依頼例: nwab-') + self.site + '（' + credential.url + self.tr('）のsiteを1回取得し、サイト名とWordPressの版を教えて。'))
                finally:
                    credential.token = ''
            else:
                self.target.config(text=self.tr('登録名: nwab-') + self.site + self.tr('  /  新規接続先: ') + self.url)
            self.status.set(self.tr('登録済みです。再入力は不要です。期限切れ時は「更新」、終了時は「利用停止」。') if exists else self.tr('未登録です。「登録」を開いてから、WordPress管理画面でトークンを発行してください。'))
        except Exception:
            self.status.set(self.tr('登録状態を確認できません。同じWindowsユーザーで実行してください。既存値は変更していません。'))

    def begin(self, mode):
        if self.busy:
            return
        try:
            exists = self.vault.exists(self.site)
            if mode == 'register' and exists:
                self.cancel(); self.refresh(); return
            if mode == 'update' and not exists:
                self.status.set(self.tr('未登録です。先に「登録」を選んでください。')); return
            if mode == 'register':
                self.url = base_url(self.url_input.get())
            self.cancel()
            self.mode = mode
            self.url_input.state(['disabled'])
            self.status.set(self.tr('期限を選んでサーバー側で再生成し、新しい値を入力してください。登録先URLは保持します。') if mode == 'update' else self.tr('接続先URLを確認し、管理画面でトークンを発行してください。'))
            self.entry_frame.pack(fill='x', pady=8, before=self.diagnostic_row)
            self.secret.focus_set()
        except Exception:
            self.status.set(self.tr('登録状態または接続先URLを確認できません。HTTPSのサイトURLとWindowsユーザーを確認してください。入力は開始しません。'))

    def cancel(self):
        if self.mode == 'register':
            self.url_input.state(['!disabled'])
        self.secret.delete(0, 'end')
        self.entry_frame.pack_forget()
        self.mode = None
        self.status.set(self.tr('入力を取り消しました。登録は変更していません。'))

    def save(self):
        if self.mode is None or self.busy:
            return
        value, credential = None, None
        try:
            if self.mode == 'register' and self.vault.exists(self.site):
                self.cancel(); self.refresh(); return
            url = self.url
            if self.mode == 'update':
                credential = self.vault.read(self.site)
                url = credential.url
                credential.token = ''
            value = self.secret.get()
            self.secret.delete(0, 'end')
            if not value:
                self.cancel(); return
            credential = Credential(url, value)
            self.vault.write(self.site, credential, replace=self.mode == 'update')
            self.api_result = None
            self.api_details = {}
            self.live_attempted = False
            self.live_button.state(['!disabled'])
            self.report.set(self.tr('資格情報が変わりました。以前の実API診断結果は利用できません。新しい通信は自動実行しません。'))
            self.cancel()
            self.refresh()
            self.status.set(self.tr('保存しました。通信はしていません。次はローカル診断とクライアントの設定確認へ進んでください。'))
        except Exception:
            self.secret.delete(0, 'end')
            self.status.set(self.tr('保存できませんでした。入力は消去しました。形式・Windowsユーザーを確認し、再入力またはキャンセルしてください。'))
        finally:
            value = None
            if credential is not None:
                credential.token = ''

    def stop(self):
        if self.busy:
            return
        self.cancel()
        if not messagebox.askyesno(self.tr('利用停止'), self.tr('先に対象サイトのAgent Bridge管理画面でRevoke（失効）してください。\nサーバー側を失効しましたか？「はい」でローカル登録を削除します。\nローカル削除だけではサーバー側は失効しません。'), parent=self.root):
            self.status.set(self.tr('削除を取り消しました。必要な場合はサーバー側の失効を先に行ってください。')); return
        try:
            self.vault.delete(self.site)
            self.api_result = None
            self.api_details = {}
            self.live_attempted = False
            self.live_button.state(['!disabled'])
            self.report.set(self.tr('ローカル登録を削除しました。以前の診断結果は利用できません。'))
            self.refresh()
            self.status.set(self.tr('ローカル登録を削除しました。クライアント設定を撤去する場合はnwab-') + self.site + self.tr('だけを削除してください。'))
        except Exception:
            self.status.set(self.tr('ローカル削除に失敗しました。同じWindowsユーザーで確認してください。'))

    def make_preview(self):
        if self.busy:
            return
        self.cancel()
        try:
            destination = preview(self.site)
            self.preview_file = destination / 'planned-diff.txt'
            self.preview_button.state(['!disabled'])
            self.status.set(self.tr('設定案を作成しました: ') + str(destination) + self.tr('\nplanned-diff.txtをクライアントに渡し、nwab-') + self.site + self.tr('だけの追加を依頼してください。設定はまだ変更していません。'))
        except SafeError as exc:
            self.status.set(self.tr('同名設定があるため上書きしません。ローカル診断で確認してください。') if str(exc) == 'config_entry_exists_no_overwrite' else self.tr('設定案を作成できません。クライアント設定とフォルダーの権限を確認してください。'))
        except Exception:
            self.status.set(self.tr('設定案を作成できません。フォルダーの権限を確認してください。'))

    def copy_preview(self):
        if self.busy or self.preview_file is None:
            return
        try:
            value = self.tr('次の設定案でnwab-') + self.site + self.tr('だけを追加してください。他設定を保持し、同名登録は上書きしないでください。トークン操作や実API通信は不要です。\n\n') + self.preview_file.read_text(encoding='utf-8')
            self.root.clipboard_clear(); self.root.clipboard_append(value)
            self.status.set(self.tr('設定依頼をコピーしました。利用するクライアントへ貼り付けてください。秘密値は含みません。'))
        except Exception:
            self.status.set(self.tr('設定案をコピーできません。設定案を作り直してください。'))

    def start_diagnosis(self, live):
        if self.busy or (live and self.live_attempted):
            return
        if live and not messagebox.askyesno(self.tr('実API認証'), self.tr('登録済みサイトにhealthを1回だけ送信します。自動再試行はありません。実行しますか？'), parent=self.root):
            return
        self.cancel()
        self.busy = True
        if live:
            self.live_attempted = True
        for button in self.buttons:
            button.state(['disabled'])
        self.report.set(self.tr('診断中です…（最大25秒）'))
        def worker():
            try:
                result = self.diagnostic(self.site, live)
            except Exception:
                result = None
            self.events.put(result)
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            result = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy = False
            for button in self.buttons:
                button.state(['!disabled'])
            if result and (result.get('target') == 'review' or result.get('credential_read') == 'review' or result.get('credential') == 'missing'):
                self.api_result = None
                self.api_details = {}
            if result and result.get('api') in ('pass', 'fail'):
                self.api_result = result['api']
                self.api_details = {k: result[k] for k in ('api_reason', 'token_expiry', 'api_observed_at') if k in result}
            elif result and self.api_result:
                result = dict(result, api=self.api_result, **self.api_details)
            self.live_attempted = self.api_result == 'pass'
            if self.live_attempted:
                self.live_button.state(['disabled'])
            self.report.set(diagnostic_report(result, self.language, historical=bool(self.api_result)))

        self.timer = self.root.after(80, self.poll)

    def close(self):
        if self.busy:
            self.status.set(self.tr('診断終了後に閉じてください。通信を自動反復しません。')); return
        self.cancel()
        self.root.after_cancel(self.timer)
        self.root.destroy()


def choose_site(root, initial=None, language=None):
    """Collect a destination once; no token input or credential enumeration here."""
    tr = translator(language)
    from urllib.parse import urlsplit
    frame = ttk.Frame(root, padding=24); frame.pack(fill='both', expand=True)
    root.title(tr('接続先を選ぶ')); root.geometry('700x390')
    ttk.Label(frame, text=tr('WordPress「設定 → Agent Bridge」の接続先URLを入力してください。')).pack(anchor='w')
    url = ttk.Entry(frame, width=75); url.pack(fill='x', pady=10); url.focus_set()
    ttk.Label(frame, text=tr('登録名（任意）。登録済みの場合は前と同じ名前。空欄ならホスト名から作成します。'), wraplength=630).pack(anchor='w')
    name = ttk.Entry(frame, width=50); name.pack(fill='x', pady=8)
    if initial:
        name.insert(0, initial[0]); url.insert(0, initial[1])
    status = tk.StringVar(); ttk.Label(frame, textvariable=status, wraplength=630).pack(anchor='w')
    ttk.Label(frame, text='Language / 言語').pack(anchor='w')
    selected_language = tk.StringVar(value=language or preferred_language())
    ttk.Combobox(frame, textvariable=selected_language, values=('ja', 'en'), state='readonly', width=10).pack(anchor='w')
    result = []
    done = tk.BooleanVar(value=False)
    def accept():
        try:
            target = base_url(url.get().strip())
            label = name.get().strip() or urlsplit(target).hostname.replace('.', '-')
            if label[:1].isdigit(): label = 'site-' + label
            result.extend([site_id(label), target, selected_language.get()]); done.set(True)
        except Exception:
            status.set(tr('HTTPSの接続先URLと、英小文字から始まる48字以内の登録名を確認してください。'))
    def cancel(): done.set(True)
    row = ttk.Frame(frame); row.pack(pady=12)
    ttk.Button(row, text=tr('このサイトを使う'), command=accept).pack(side='left', padx=8)
    ttk.Button(row, text=tr('キャンセル'), command=cancel).pack(side='left', padx=8)
    root.protocol('WM_DELETE_WINDOW', cancel)
    root.wait_variable(done)
    frame.destroy()
    return tuple(result) if result else None


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=site_id)
    parser.add_argument('--url', type=base_url)
    parser.add_argument('--language', choices=('ja', 'en'), default=preferred_language())
    args = parser.parse_args()
    tr = translator(args.language)
    root = None
    try:
        if bool(args.site) != bool(args.url):
            raise ValueError('site_and_url_required_together')
        root = tk.Tk()
        root.report_callback_exception = lambda *unused: messagebox.showerror('NWAB', tr('操作に失敗しました。秘密値は表示しません。画面で状態を確認してください。'), parent=root)
        if not args.site:
            import json
            folder = installation_root()
            saved = folder / 'last-site.json' if folder else None
            initial = None
            try:
                if saved and saved.exists():
                    value = json.loads(saved.read_text(encoding='utf-8'))
                    initial = site_id(value['site']), base_url(value['url'])
            except Exception:
                pass
            with single_instance('setup-selector'):
                selected = choose_site(root, initial, args.language)
            if selected is None:
                root.destroy(); return 0
            args.site, args.url, args.language = selected
            tr = translator(args.language)
            if saved:
                saved.write_text(json.dumps({'site':args.site,'url':args.url}), encoding='utf-8')
        with single_instance(args.site):
            SetupWindow(root, args.site, args.url, language=args.language)
            root.mainloop()
        return 0
    except Exception:
        if root is not None:
            messagebox.showerror('NWAB', tr('セットアップを開けません。同じ登録名の画面が開いている場合は、そちらを利用してください。'), parent=root)
            root.destroy()
        return 1


if __name__ == '__main__':
    raise SystemExit(main())

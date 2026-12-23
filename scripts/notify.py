"""Step 11a: free alerts for the automation. Logs, a Windows toast, optional Telegram.

python <skill>/scripts/notify.py --title "Title" --message "Text" [--source upload_youtube]
                                    [--no-toast] [--no-telegram] [--quiet]

Every alert is appended to out/automation/alerts.jsonl first, so a missed toast still leaves a trail.
On Windows a toast is shown through PowerShell's registered notification AppID; on other systems the
toast is skipped. If TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set in the environment, the same text
is sent to Telegram (free bot API). Secrets are read from the environment only and never printed.

Exit codes: 0 alert logged (even if a delivery channel failed), 1 bad arguments.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

SKILL = pathlib.Path(__file__).resolve().parents[1]
STUDIO = SKILL / 'shorts-studio'
ALERTS = STUDIO / 'out' / 'automation' / 'alerts.jsonl'
TELEGRAM_ATTEMPTS = 3       # total tries for the free Telegram sendMessage call
TELEGRAM_BACKOFF = 2.0      # seconds before retry 2; doubled before retry 3 (2 s, 4 s)

TOAST_PS1 = r"""
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$texts = $template.GetElementsByTagName('text')
$texts.Item(0).AppendChild($template.CreateTextNode($env:WHYSTLE_TOAST_TITLE)) | Out-Null
$texts.Item(1).AppendChild($template.CreateTextNode($env:WHYSTLE_TOAST_MESSAGE)) | Out-Null
$toast = [Windows.UI.Notifications.ToastNotification]::new($template)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Microsoft.WindowsPowerShell_8wekyb3d8bbwe!PowerShell').Show($toast)
"""


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def append_log(title, message, source):
    ALERTS.parent.mkdir(parents=True, exist_ok=True)
    record = {'at': now(), 'source': source, 'title': title, 'message': message}
    with open(ALERTS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record, ensure_ascii=False) + '\n')


def show_toast(title, message):
    if sys.platform != 'win32':
        return False, 'not Windows'
    env = dict(os.environ)
    env['WHYSTLE_TOAST_TITLE'] = title
    env['WHYSTLE_TOAST_MESSAGE'] = message
    path = None
    try:
        with tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8') as f:
            f.write(TOAST_PS1)
            path = f.name
        proc = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
             '-File', path],
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or '').strip().splitlines()[-3:]
        return False, ' / '.join(tail) or f'powerShell exit {proc.returncode}'
    return True, None


def send_telegram(title, message, attempts=None, backoff=None, sleep=None):
    """Send to Telegram (free bot API) with exponential backoff on transient failures.

    Retries HTTP 429/5xx and network/timeout errors only; other 4xx errors (bad token or chat id)
    fail at once. The bot token is never included in an error string.
    """
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat = os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat:
        return None, 'no TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID'
    attempts = TELEGRAM_ATTEMPTS if attempts is None else max(1, int(attempts))
    backoff = TELEGRAM_BACKOFF if backoff is None else max(0.0, float(backoff))
    sleep = time.sleep if sleep is None else sleep
    text = f'{title}\n{message}'
    data = urllib.parse.urlencode({
        'chat_id': chat,
        'text': text,
        'disable_web_page_preview': 'true',
    }).encode('utf-8')
    last_err = 'not sent'
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage', data=data)
        retryable = True
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 200:
                    return True, None
                last_err = f'HTTP {resp.status}'
                retryable = resp.status == 429 or resp.status >= 500
        except urllib.error.HTTPError as e:
            body = e.read(300).decode('utf-8', 'replace')
            last_err = f'HTTP {e.code}: {body}'
            retryable = e.code == 429 or e.code >= 500
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = str(e)
            retryable = True
        if not retryable or attempt >= attempts:
            return False, last_err
        sleep(backoff * (2 ** (attempt - 1)))
    return False, last_err


def send(title, message, source='notify', toast=True, telegram=True, log=True):
    title = str(title or 'Whystle alert').strip()
    message = str(message or '').strip()
    result = {'logged': False, 'toast': None, 'telegram': None}
    if log:
        try:
            append_log(title, message, source)
            result['logged'] = True
        except OSError as e:
            result['log_error'] = str(e)
    if toast:
        result['toast'] = show_toast(title, message)
    if telegram:
        result['telegram'] = send_telegram(title, message)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description='Send a free Whystle alert (log, toast, optional Telegram).')
    ap.add_argument('--title', default='Whystle alert')
    ap.add_argument('--message', required=True)
    ap.add_argument('--source', default='manual')
    ap.add_argument('--no-toast', action='store_true')
    ap.add_argument('--no-telegram', action='store_true')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args(argv)
    if not args.message.strip():
        print('notify: --message must not be empty', file=sys.stderr)
        return 1
    result = send(title=args.title, message=args.message, source=args.source,
                  toast=not args.no_toast, telegram=not args.no_telegram)
    if not args.quiet:
        toast_ok, toast_err = result['toast'] or (None, 'skipped')
        tg_ok, tg_err = result['telegram'] or (None, 'skipped')
        print(f'notify: log={"ok" if result["logged"] else "failed"} '
              f'toast={"ok" if toast_ok else "skipped" if toast_ok is None else "failed"} '
              f'telegram={"ok" if tg_ok else "skipped" if tg_ok is None else "failed"}')
        for label, err in (('toast', toast_err), ('telegram', tg_err)):
            if err and not err.startswith('no TELEGRAM') and err != 'skipped' and err != 'not Windows':
                print(f'notify: {label}: {err}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

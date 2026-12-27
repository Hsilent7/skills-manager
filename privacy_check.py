"""Check staged files and release inputs without logging matched private data."""
import argparse
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parent
PRIVATE_NAMES = {
    'platforms.json', 'folders.json', 'skill-sets.json', 'doubao.txt', 'config.toml',
    'credentials', 'credentials.json', 'id_rsa', 'id_ed25519', 'cookies', 'login data',
}
PRIVATE_DIRS = {'.ssh', '.aws', '.codex', 'backups', 'client-backups', 'desktop-webview'}
PRIVATE_TYPES = {'.pem', '.key', '.p12', '.pfx', '.bak', '.log', '.sqlite', '.db', '.lnk', '.spec'}
NOREPLY = re.compile(r'[\w.+-]+@users\.noreply\.github\.com', re.I)
RULES = {
    '本机绝对路径': re.compile(
        r'(?i)(?<![\w:])(?:[a-z]:[\\/]+(?!windows\b|users[\\/]+public\b)|/(?:home|users)/[\w.-]+/)'),
    '私人会话链接': re.compile(r'(?i)(?:doubao\.com/thread|chatgpt\.com/c|claude\.ai/chat)/[\w-]+'),
    '联系邮箱': re.compile(
        r'(?i)[\w.+-]{1,64}@(?!users\.noreply\.github\.com\b|example\.(?:org|net|com)\b)[\w.-]+\.[a-z]{2,}'),
    '密钥或令牌': re.compile(
        r'(?i)-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----|gh[pousr]_[\w]{25,}|github_pat_[\w]{25,}'
        r'|sk-[\w-]{24,}|AKIA[A-Z0-9]{16}|https?://[^/\s]+:[^/\s]+@'
        r'|(?:api[_-]?key|password|secret|token)["\x27]?\s*[:=]\s*["\x27][^\s"\x27]{10,}["\x27]'),
}


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def check_identity():
    for role in ('GIT_AUTHOR_IDENT', 'GIT_COMMITTER_IDENT'):
        identity = git('var', role).decode('utf-8', errors='replace')
        address = re.search(r'<([^<>]+)>', identity)
        if not address or not NOREPLY.fullmatch(address[1]):
            raise ValueError(f'{role} 需使用 GitHub 隐私邮箱，请检查本仓库的 user.email')


def check_file(name, data):
    path = PurePosixPath(name.lower())
    if (path.name in PRIVATE_NAMES or path.suffix in PRIVATE_TYPES
            or path.name == '.env' or path.name.startswith('.env.')
            or re.fullmatch(r'[0-9a-f]{20}\.json', path.name)
            or any(part in PRIVATE_DIRS or part.endswith('-links') for part in path.parts)):
        raise ValueError('发现本地配置、备份或凭据文件，请检查待提交文件列表')
    if any(pattern.search(name) for pattern in RULES.values()):
        raise ValueError('文件名可能包含个人信息')
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = data.decode('utf-16', errors='replace')
    elif path.suffix in {'.png', '.ico'}:
        magic = {'.png': b'\x89PNG\r\n\x1a\n', '.ico': b'\0\0\1\0'}
        if not data.startswith(magic[path.suffix]):
            raise ValueError(f'{name} 图片格式与扩展名不一致')
        # IDAT contains compressed pixels, not text. Reject embedded metadata
        # rather than writing possibly private metadata values to the log.
        if any(chunk in data for chunk in (b'eXIf', b'tEXt', b'zTXt', b'iTXt')):
            raise ValueError(f'{name} 含有需要复核的图片元数据')
        return
    elif b'\0' in data:
        raise ValueError(f'{name} 是未审核的二进制文件')
    else:
        text = data.decode('utf-8-sig', errors='replace')
    for number, line in enumerate(text.splitlines(), 1):
        for label, pattern in RULES.items():
            if pattern.search(line):
                raise ValueError(f'{name} 第 {number} 行可能含有{label}，请人工核对')


def check_staged():
    check_identity()
    names = git('diff', '--cached', '--no-renames', '--name-only', '--diff-filter=ACMT', '-z')
    for raw in names.split(b'\0'):
        if raw:
            name = raw.decode('utf-8')
            check_file(name, git('show', ':' + name))


def check_release(inputs):
    # Also cover edits not yet staged and source archives without .git.
    files = set(inputs)
    if (ROOT / '.git').exists():
        files.update(p.decode('utf-8') for p in git('ls-files', '-z').split(b'\0') if p)
    for name in sorted(files):
        path = ROOT / name
        if path.is_symlink() or path.resolve() != path:
            raise ValueError('发布输入中不允许使用链接')
        check_file(name, path.read_bytes())


def release_inputs():
    return {'manager.py', 'index.html', 'README.md', 'Desktop-README.txt', 'LICENSE',
            'requirements.txt', 'build_release.py', 'assets/skills-manager.svg',
            'assets/skills-manager.ico', 'privacy_check.py'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staged', action='store_true')
    args = parser.parse_args()
    try:
        if args.staged:
            check_staged()
        else:
            check_release(release_inputs())
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    print('Privacy check passed')

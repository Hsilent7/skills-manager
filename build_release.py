"""Build the Windows desktop ZIP and SHA-256 manifest in a dedicated directory."""
import hashlib
import importlib.metadata as metadata
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

from manager import APP_VERSION
from privacy_check import check_release, release_inputs

ROOT = Path(__file__).resolve().parent


def check_release_version(root=ROOT):
    """Keep source builds and published packages on the same version sequence."""
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', APP_VERSION):
        raise ValueError('APP_VERSION 应使用三段数字版本号')
    package = f'SkillsManager-Desktop-{APP_VERSION}-win-x64.zip'
    readme = (root / 'README.md').read_text(encoding='utf-8')
    quickstart = (root / 'Desktop-README.txt').read_text(encoding='utf-8')
    notes = root / 'docs' / f'release-{APP_VERSION}.md'
    if not quickstart.startswith(f'# Skills Manager Desktop {APP_VERSION}\n'):
        raise ValueError('Desktop-README.txt 的版本号与 APP_VERSION 不一致')
    if f'/releases/download/v{APP_VERSION}/{package}' not in readme:
        raise ValueError('README.md 下载链接与 APP_VERSION 不一致')
    if not notes.is_file() or package not in notes.read_text(encoding='utf-8'):
        raise ValueError(f'请检查 {notes.name} 和安装包文件名')
    return package


def licenses():
    yield (Path(sys.base_prefix) / 'LICENSE.txt').read_text(encoding='utf-8')
    for dist in sorted(metadata.distributions(), key=lambda d: d.name.lower()):
        for entry in dist.files or ():
            if '.dist-info' in str(entry) and entry.name.lower().startswith(('license', 'copying')):
                yield f'{dist.name} {dist.version} | {entry.name}'
                yield entry.locate().read_text(encoding='utf-8', errors='replace')


def build():
    package = check_release_version()
    notes = f'docs/release-{APP_VERSION}.md'
    check_release(release_inputs() | {notes})
    if sys.platform != 'win32' or platform.machine().lower() != 'amd64' or sys.maxsize <= 2**32:
        raise SystemExit('Build on Windows x64 with 64-bit Python')
    from PyInstaller.utils.win32.versioninfo import (
        VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct,
    )
    version = tuple(map(int, APP_VERSION.split('.'))) + (0,)
    info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=version, prodvers=version, fileType=1, OS=0x40004),
        kids=[
            StringFileInfo([StringTable('040904B0', [
                StringStruct('ProductName', 'Skills Manager'),
                StringStruct('FileDescription', 'Skills Manager Desktop'),
                StringStruct('OriginalFilename', 'SkillsManager.exe'),
                StringStruct('ProductVersion', APP_VERSION),
                StringStruct('FileVersion', APP_VERSION),
            ])]),
            VarFileInfo([VarStruct('Translation', [1033, 1200])]),
        ],
    )
    out = ROOT / 'dist' / ('v' + APP_VERSION)
    work = ROOT / 'build' / ('v' + APP_VERSION)
    work.mkdir(parents=True, exist_ok=True)
    version_file = work / 'version.txt'
    version_file.write_text(str(info), encoding='utf-8')
    subprocess.run([
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onefile', '--windowed',
        '--name', 'SkillsManager', '--collect-all', 'webview', '--version-file', version_file,
        '--icon', ROOT / 'assets/skills-manager.ico',
        '--add-data', f'{ROOT / "assets/skills-manager.svg"}{os.pathsep}assets',
        '--add-data', f'{ROOT / "assets/skills-manager.ico"}{os.pathsep}assets',
        '--add-data', f'{ROOT / "index.html"}{os.pathsep}.',
        '--distpath', out, '--workpath', work, '--specpath', work, ROOT / 'manager.py',
    ], cwd=ROOT, check=True)
    notices = out / 'THIRD-PARTY.txt'
    notices.write_text('\n\n'.join(licenses()), encoding='utf-8')
    archive = out / package
    # The v1.5.0 updater looks for SkillsManager.exe at the ZIP root.
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for file in (out / 'SkillsManager.exe', ROOT / 'Desktop-README.txt', ROOT / 'README.md',
                     ROOT / 'LICENSE', notices, ROOT / notes):
            z.write(file, file.name)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or not 1_000_000 < z.getinfo('SkillsManager.exe').file_size < 300_000_000:
            raise RuntimeError('Invalid desktop ZIP')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (out / 'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n', encoding='ascii')
    print(archive.name, digest)


if __name__ == '__main__':
    build()

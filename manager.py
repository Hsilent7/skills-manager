from pathlib import Path
import os,re,json,secrets,shutil,subprocess,tempfile,webbrowser,tomllib,tomlkit,yaml,datetime,hashlib,threading
from flask import Flask,request,abort,jsonify
from werkzeug.serving import make_server
base=Path(__file__).parent
home=Path.home()
data=Path(os.getenv('LOCALAPPDATA',home))/'SkillsManager'
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=262144
key=secrets.token_hex(24)
lock=threading.Lock()
job_lock=threading.Lock()
job={}
def progress(message):
    with job_lock:job.update(message=message)
def download(q):
    try:
        result=run(q)
        state,message='done',result['msg']
    except Exception as e:
        state,message='error',str(e)
    with job_lock:job.update(state=state,message=message)
def check(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):
    return p.read_text('utf-8-sig') if p.exists() else ''
def save(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(s.encode())
    os.replace(f.name,p)
def meta(p):
    t=read(p/'SKILL.md')
    m=re.match(r'^---\s*\n(.*?)\n---\s*(?:\n|$)',t,re.S)
    check(m,'SKILL.md 缺少说明头')
    d=yaml.safe_load(m[1])
    check(isinstance(d,dict) and isinstance(d.get('name'),str) and isinstance(d.get('description'),str),'缺少名称或说明')
    return d['name'],d['description'].strip()
def linked(p):return p.is_symlink() or p.is_junction()
def doubao(p,action='info',platform='doubao'):
    entry=profiles()[platform]
    check(entry['root'],'请先设置技能目录')
    root=Path(entry['root'])
    if root==p.parent or (platform=='codex' and p.parent==home/'.agents/skills'):return dict(state='shared',path=str(p))
    dest=root/p.name
    record=data/(platform+'-links')/(hashlib.sha256(str(p).encode()).hexdigest()+'.txt')
    check(not linked(root.parent) and not linked(root) and root.resolve()==root,'平台目录是链接，已停止操作')
    check(not root.is_relative_to(p) and not p.is_relative_to(root),'技能与平台目录重叠')
    def state():
        if platform=='doubao' and p.parent==home/'.agents/skills':return 'shared'
        if not os.path.lexists(dest):return 'free'
        if dest.is_junction() and dest.resolve()==p.resolve() and read(record)==str(dest):return 'linked'
        return 'occupied'
    if action=='connect':
        import _winapi
        check(state()=='free' and available(p) and not linked(p/'SKILL.md'),'目录已占用或技能不可用')
        meta(p)
        root.mkdir(parents=True,exist_ok=True)
        check(available(root),'目标目录不可用')
        _winapi.CreateJunction(str(p),str(dest))
        try:save(record,str(dest))
        except Exception:
            dest.rmdir()
            raise
        check(state()=='linked','未能验证目录联接')
    if action=='disconnect':
        check(state()=='linked','只允许取消本程序创建的关联')
        dest.rmdir()
        record.unlink(missing_ok=True)
    return dict(state=state(),path=str(p if state()=='shared' else dest))
APP_VERSION='1.6.0'
RELEASE_REPO='Hsilent7/skills-manager'
def app_update_api(q):
    import sys, zipfile
    d=github_json('repos/'+RELEASE_REPO+'/releases/latest')
    tag=d.get('tag_name','')
    check(re.fullmatch(r'v?\d+\.\d+\.\d+',tag),'无法识别发布版本')
    version=tag.lstrip('v')
    newer=tuple(map(int,version.split('.')))>tuple(map(int,APP_VERSION.split('.')))
    asset=next((x for x in d.get('assets',[]) if x['name'].lower().endswith('win-x64.zip')),None)
    if q['a']=='app-update-check':
        return dict(current=APP_VERSION,latest=version,newer=newer,notes=(d.get('body') or '')[:12000],page=d.get('html_url',''),available=bool(asset and (asset.get('digest') or '').startswith('sha256:')))
    check(getattr(sys,'frozen',False),'自动更新需要打包后的桌面版')
    check(newer and q.get('id')==version,'版本已变化，请重新检查')
    check(asset and re.fullmatch(r'sha256:[0-9a-f]{64}',asset.get('digest') or ''),'发布包缺少 SHA-256，请手动下载')
    url=asset['browser_download_url']
    check(url.startswith('https://github.com/'+RELEASE_REPO+'/releases/download/'),'下载地址无效')
    exe=Path(sys.executable).resolve()
    stage=Path(tempfile.mkdtemp(prefix='skills-update-'))
    try:
        archive=stage/'update.zip'
        r=subprocess.run(['curl.exe','-q','-fsSL','--proto','=https','--max-time','180','--max-filesize','300000000',url,'-o',str(archive)],capture_output=True,timeout=190,creationflags=0x08000000)
        check(r.returncode==0,'下载失败')
        check(hashlib.sha256(archive.read_bytes()).hexdigest()==asset['digest'][7:],'下载校验失败')
        with zipfile.ZipFile(archive) as z:
            matches=[x for x in z.infolist() if x.filename in ('SkillsManager.exe','package-desktop-'+version+'/SkillsManager.exe')]
            check(len(matches)==1 and 1000000<matches[0].file_size<300000000,'发布包格式不匹配')
            (stage/'new.exe').write_bytes(z.read(matches[0]))
        script="""$ErrorActionPreference='Stop'
$target=$env:SM_TARGET
$stage=$env:SM_STAGE
$backup=$target+'.previous'
try {
 $ready=$false
 for($i=0;$i -lt 90;$i++){
  try { $f=[IO.File]::Open($target,'Open','ReadWrite','None'); $f.Dispose(); $ready=$true; break } catch { Start-Sleep -Seconds 1 }
 }
 if(!$ready){throw '程序仍在运行'}
 Copy-Item -LiteralPath $target -Destination $backup -Force
 try { Copy-Item -LiteralPath (Join-Path $stage 'new.exe') -Destination $target -Force }
 catch { Copy-Item -LiteralPath $backup -Destination $target -Force; throw }
 Start-Process -FilePath $target
} catch {
 Add-Content -LiteralPath (Join-Path $stage 'error.txt') -Value $_.Exception.Message
 Add-Type -AssemblyName PresentationFramework
 [System.Windows.MessageBox]::Show('更新失败，请查看更新临时目录的 error.txt。','Skills Manager')
}
"""
        helper=stage/'update.ps1'
        helper.write_text(script,encoding='utf-8-sig')
        subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(helper)],env={**os.environ,'SM_TARGET':str(exe),'SM_STAGE':str(stage)},creationflags=0x08000000)
        threading.Timer(1,lambda: desktop_window.destroy()).start()
        return dict(msg='下载校验完成，即将重启')
    except Exception:
        shutil.rmtree(stage,ignore_errors=True)
        raise
def github_json(path,params=None):
    import urllib.parse
    url='https://api.github.com/'+path
    if params:url+='?'+urllib.parse.urlencode(params)
    try:
        r=subprocess.run(['curl.exe','-q','-fsSL','--proto','=https','--max-time','25','--max-filesize','10000000','-H','Accept: application/vnd.github+json',url],capture_output=True,timeout=30,creationflags=0x08000000)
    except (OSError,subprocess.TimeoutExpired):
        raise ValueError('无法连接 GitHub，请检查网络后重试')
    check(r.returncode==0,'GitHub 请求失败，可能达到匿名访问限额或网络不可用，请稍后重试')
    return json.loads(r.stdout)
def market_api(q):
    a=q['a']
    if a=='market-search':
        v=q.get('url') or {}
        term=str(v.get('query','')).strip()[:120]
        page=max(1,min(10,int(v.get('page',1))))
        term=re.sub(r'^https://github\.com/','',term,flags=re.I).strip('/').removesuffix('.git')
        if re.fullmatch(r'[\w-]+/[\w.-]+',term):
            x=github_json('repos/'+term)
            items=[x] if not x['private'] and page==1 else []
            more=False
        else:
            compact=re.sub(r'[\s_-]+','',term)
            query=(compact if compact else 'topic:agent-skills')
            d=github_json('search/repositories',dict(q=query,sort='stars',order='desc',per_page=20,page=page))
            items=d['items']
            more=page*20<d['total_count'] and page<10
            if term and page==1:
                spaced=re.sub(r'[\s_-]+','-',term)
                if spaced==term:
                    spaced=re.sub(r'(?i)(ppt|pdf|skill)(master|manager)$',r'\1-\2',term)
                if spaced!=compact:
                    extra=github_json('search/repositories',dict(q=spaced+' in:name',sort='stars',order='desc',per_page=10))
                    items=sorted({x['full_name']:x for x in items+extra['items']}.values(),key=lambda x:x['stargazers_count'],reverse=True)
        return dict(rows=[dict(repo=x['full_name'],desc=(x.get('description') or '')[:400],stars=x['stargazers_count'],branch=x['default_branch']) for x in items if not x['private']],more=more)
    v=q.get('url') or {}
    repo=str(v.get('repo',''))
    check(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) and '..' not in repo,'仓库地址无效')
    info=github_json('repos/'+repo)
    branch=info['default_branch']
    check(re.fullmatch(r'[A-Za-z0-9_.-]+',branch),'暂不支持此分支名')
    tree=github_json('repos/'+repo+'/git/trees/'+branch,dict(recursive='1'))
    paths=[x['path'] for x in tree['tree'] if x['type']=='blob' and x['path'].split('/')[-1]=='SKILL.md' and not any(c in x['path'] for c in ('..','\\','?', '#'))]
    return dict(rows=[dict(path=path,url='https://github.com/'+repo+('/tree/'+branch+'/'+path.rsplit('/',1)[0] if '/' in path else '')) for path in paths],truncated=tree.get('truncated',False))
def platform_catalog():
    # Directory suggestions require confirmation in the platform settings.
    rows=[
      ('Codex','.codex/skills','codex'),('Claude Code','.claude/skills','claude'),
      ('Cursor','.cursor/skills','cursor'),('Gemini CLI','.gemini/skills','gemini'),
      ('OpenCode','.config/opencode/skills','opencode'),('Qwen Code','.qwen/skills','qwen'),
      ('Windsurf','.codeium/windsurf/skills','windsurf'),('Trae','.trae/skills','trae'),
      ('GitHub Copilot','.copilot/skills','copilot'),('Goose','.config/goose/skills','goose'),
      ('Cline','.cline/skills','cline'),('Kiro','.kiro/skills','kiro'),
      ('DeepSeek Harness','','deepseek-harness'),('豆包','','doubao')]
    return [dict(name=n,root=str(home/d) if d else '',command=c) for n,d,c in rows]
def profiles():
    out={}
    for k,name,sub in [('codex','Codex','.codex'),('doubao','豆包','Doubao'),('claude','Claude Code','.claude'),('cursor','Cursor','.cursor')]:
        out[k]=dict(name=name,root=str(home/sub/'skills'),exe='',url='')
    out['doubao']['url']=read(data/'doubao.txt') or 'https://www.doubao.com/'
    out.update(json.loads(read(data/'platforms.json') or '{}'))
    return out
def linked_any(p):
    for k,v in profiles().items():
        if v['root'] and (Path(v['root'])/p.name).is_junction():
            if (Path(v['root'])/p.name).resolve()==p.resolve():return True
    return False
def detect(k,v):
    if v['exe']:return v['exe'] if Path(v['exe']).is_file() else ''
    if k=='doubao':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\App Paths\Doubao.exe') as h:
                return winreg.QueryValue(h,None).strip('"')
        except OSError:pass
        for short in [home/'Desktop/豆包.lnk',home/'OneDrive/Desktop/豆包.lnk']:
            if short.is_file():return str(short)
    cmd=shutil.which(k) if k in ('codex','cursor','claude') else None
    if cmd and k=='cursor' and len(Path(cmd).parents)>3:
        exe=Path(cmd).parents[3]/'Cursor.exe'
        if exe.is_file():return str(exe)
    return cmd or ''
def discover(cfg):
    catalog={
        'GitHub Copilot':('copilot',),'Goose':('goose',),'Cline':('cline',),
        'Visual Studio Code':('code','Visual Studio Code','Microsoft VS Code'),
        'Windsurf':('windsurf',),'Trae':('trae','trae cn','trae-cn'),
        'Kiro':('kiro',),'Antigravity':('antigravity','Google Antigravity'),
        'Gemini CLI':('gemini',),'OpenCode':('opencode',),'Qwen Code':('qwen',),
        'Kimi':('kimi','kimi 智能助手'),'Ollama':('ollama',),'LM Studio':('lm studio',),
        'ChatGPT':('chatgpt',),'Claude Desktop':('claude desktop','claude'),
        'Cherry Studio':('cherry studio',),'腾讯元宝':('腾讯元宝','yuanbao'),
        '千问':('千问','通义千问'),'DeepSeek':('deepseek',),'AnythingLLM':('anythingllm',),
        'DeepSeek Harness':('deepseek harness','deep seek harness','deepseek-harness','deepseekharness'),
        'Zed':('zed',),'WorkBuddy':('workbuddy',),'CodeBuddy':('codebuddy',)}
    known={v['name'].casefold() for v in cfg.values()}
    used={Path(s) for k,v in cfg.items() if (s:=detect(k,v))}
    hits={}
    def add(name,path):
        if name.casefold() in known or name in hits or path in used:return
        if len(path.drive)!=2 or not path.is_file():return
        key=hashlib.sha256((name+str(path)).encode()).hexdigest()[:24]
        hits[name]=dict(name=name,exe=str(path),key=key)
    aliases={alias.casefold():name for name,values in catalog.items() for alias in values}
    for alias,name in aliases.items():
        if alias=='claude':continue
        found=shutil.which(alias,path=os.environ.get('PATH',''))
        if found:
            f=Path(found)
            if f.suffix.lower() not in ('.cmd','.exe'):continue
            if f.suffix.lower()=='.cmd':
                for parent in list(f.parents)[:4]:
                    if (parent/(alias+'.exe')).is_file():
                        f=parent/(alias+'.exe')
                        break
            add(name,f)
    menus=[home/'Desktop',home/'OneDrive/Desktop',Path(os.environ.get('PUBLIC','C:/Users/Public'))/'Desktop']
    for env in ('APPDATA','ProgramData'):
        if os.getenv(env):menus.append(Path(os.environ[env])/'Microsoft/Windows/Start Menu/Programs')
    for folder in menus:
        for f in folder.glob('*.lnk' if folder.name=='Desktop' else '**/*.lnk'):
            name=aliases.get(f.stem.casefold())
            if name:add(name,f)
    return list(hits.values())

def platform_api(q):
    a=q['a']
    cfg=profiles()
    k=q.get('id') or secrets.token_hex(8)
    v=cfg.get(k,{})
    if a=='ai-catalog':
        return dict(rows=platform_catalog())
    if a in ('ai-discover','ai-import'):
        rows=discover(cfg)
        if a=='ai-discover':return dict(rows=rows)
        chosen=set(q['url']['ids'])
        selected=[x for x in rows if x['key'] in chosen]
        check(chosen and len(selected)==len(chosen),'检测结果已变化，请重新检测')
        for row in selected:
            cfg[secrets.token_hex(8)]=dict(name=row['name'],exe=row['exe'],root='',url='')
        save(data/'platforms.json',json.dumps(cfg))
        return dict(msg=f'已导入 {len(selected)} 个平台')
    if a=='ai-list':
        return dict(rows=[dict(**x,key=i,found=detect(i,x)) for i,x in cfg.items()],tools={n:bool(shutil.which(n)) for n in ('node','npm','python','git')})
    if a=='ai-start':
        exe=detect(k,v)
        check(exe and Path(exe).suffix.lower() in ('.exe','.lnk','.cmd'),'请配置本机启动程序')
        os.startfile(exe)
        return dict(msg='已请求启动')
    if a in ('ai-save','ai-delete'):
        check(k in cfg or not q.get('id'),'平台已变更，请刷新')
        params=q.get('url') or {}
        if v and (a=='ai-delete' or params.get('root')!=v['root']):
            check(not any((data/(k+'-links')).glob('*.txt')),'请先取消该平台下的关联')
        if a=='ai-delete':
            check(k not in ('codex','doubao','claude','cursor'),'内置平台不可删除')
            del cfg[k]
        else:
            x={n:params[n].strip().strip('"') for n in ('name','root','url','exe')}
            check(x['name'] and x['name']!='其他' and not any(i!=k and row['name'].casefold()==x['name'].casefold() for i,row in cfg.items()),'请输入不重复的平台名')
            check(not x['url'] or re.fullmatch(r'https://[\w.-]+(?:/[^\s]*)?',x['url']),'请使用 HTTPS 网址')
            if x['exe']:
                f=Path(x['exe'])
                check(len(f.drive)==2 and f.is_absolute() and (f.suffix.lower() in ('.exe','.lnk') or x['exe']==v.get('exe')) and f.is_file(),'请选择本地 EXE 或快捷方式')
            if x['root']:
                r=Path(x['root'])
                check(r.is_absolute() and len(r.drive)==2 and r.parent!=r and not linked(r) and r.resolve()==r and (not r.exists() or r.is_dir()),'请使用本地技能目录的绝对路径')
                check(not any(i!=k and Path(row['root'])==r for i,row in cfg.items()),'目录已被其他平台使用')
            cfg[k]=x
        save(data/'platforms.json',json.dumps(cfg))
        return dict(msg='平台设置已更新')
    items=scan()
    rows=[]
    for i,x in items.items():
        if not x['editable']:continue
        p=Path(x['path'])
        try:
            action='info'
            if i in q.get('url',{}).get('ids',[]):action={'ai-add':'connect','ai-drop':'disconnect'}.get(a,'info')
            meta(p)
            status=doubao(p,action,k)
            rows.append(dict(id=i,name=x['name'],path=str(p),state=status['state'],req=x['req']))
        except Exception as e:rows.append(dict(id=i,name=x['name'],path=str(p),state='error',error=str(e)))
    return dict(rows=rows)
def folders():
    return json.loads(read(data/'folders.json') or '[]')
def available(p):
    try:return p.is_dir() and not linked(p) and p.resolve()==p
    except OSError:return False
def change_folder(q):
    entries=folders()
    raw=q['id'].strip().strip('"')
    if q['a']=='forget':
        entries=[e for e in entries if e['path']!=raw]
    else:
        p=Path(raw)
        check(p.is_absolute() and len(p.drive)==2 and p.is_dir() and not linked(p),'请选择存在的本地文件夹')
        p=p.resolve()
        blocked=[home/'.codex',home/'.agents/skills',data,base,Path(os.getenv('WINDIR','C:/Windows'))]
        check(p.parent!=p and p!=home and not any(p.is_relative_to(x.resolve()) or x.resolve().is_relative_to(p) for x in blocked),'请选择独立的技能目录，不能与内置目录或程序目录重叠')
        check(not any(p.is_relative_to(e['path']) or Path(e['path']).is_relative_to(p) for e in entries),'该目录已添加或与已添加目录重叠')
        entries.append(dict(path=str(p),single=(p/'SKILL.md').is_file()))
        if q['a']=='validate':return p
    save(data/'folders.json',json.dumps(entries))
    return dict(msg='已更新管理范围')
def external_target(p):
    return any((p if e['single'] else p.parent)==Path(e['path']) for e in folders()) and available(p.parent) and not linked(p)
def library():
    return data/'skills'
def scan():
    c=home/'.codex'
    try:cfg=tomllib.loads(read(c/'config.toml'))
    except (OSError,tomllib.TOMLDecodeError):cfg={}
    roots=[(library(),'独立库'),(c/'skills','个人'),(home/'.agents/skills','个人'),(c/'skills/.system','系统')]
    for plug in (c/'plugins/cache').glob('*/*'):
        if not plug.is_dir() or plug.name.startswith('plugin-'):continue
        versions=sorted(plug.glob('*/skills'),key=lambda p:p.stat().st_mtime)
        if versions:roots.append((versions[-1],'插件'))
    items={}
    singles=set()
    for e in folders():
        path=Path(e['path'])
        if available(path):
            roots.append((path,'外部'))
            if e['single']:singles.add(path)
    for root,kind in roots:
        for p in ([root] if root in singles else root.glob('*')):
            f=p/'SKILL.md'
            try:
                if kind in ('外部','独立库') and (linked(p) or linked(f) or not f.is_file()):continue
                if not f.is_file() and not linked(p):continue
            except OSError:continue
            try:n,d=meta(p)
            except Exception as e:n,d=p.name,'链接目标不可用或缺少 SKILL.md' if linked(p) else str(e)
            ident=hashlib.sha256(str(p).encode()).hexdigest()[:20]
            state=True
            for r in cfg.get('skills',{}).get('config',[]):
                if r.get('name')==n or Path(r.get('path',''))==f:state=r.get('enabled',True)
            src=read(data/(ident+'.json'))
            items[ident]=dict(id=ident,name=n,desc=d,path=str(p),kind='链接' if linked(p) else kind,editable=kind=='个人' and not linked(p) and not linked(root),enabled=state,source=json.loads(src) if src else None,req=(p/'requirements.txt').exists(),plugin=root.parent.parent.name if kind=='插件' else '')
            if kind in ('外部','独立库'):
                items[ident].update(editable=available(root),enabled=True)
    return items
def backup(p):
    check(not any(linked(x) for x in p.rglob('*')),'含链接，未执行复制')
    b=data/'backups'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
    shutil.copytree(p,b/p.name)
    save(b/'target',str(p))
    return b
def backups():
    return {b.parent.name:read(b) for b in (data/'backups').glob('*/target')
            if re.fullmatch(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{6}',b.parent.name) and not linked(b.parent)}
def discard(b):
    root=data/'backups'
    check(not linked(data) and not linked(root) and not linked(b) and b.resolve().parent==root.resolve()
          and b.name in backups() and not any(linked(x) for x in b.rglob('*')),'备份路径异常，已停止删除')
    shutil.rmtree(b)
def git(*args):
    check(shutil.which('git'),'在线安装和更新需要先安装 Git for Windows')
    try:
        r=subprocess.run(['git','-c','credential.interactive=false',*args],capture_output=True,timeout=30 if args[0]=='ls-remote' else 100,creationflags=0x08000000,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
    except subprocess.TimeoutExpired:
        raise ValueError('连接或下载超时，请检查 GitHub 网络后重试')
    check(not r.returncode,'GitHub 访问失败，请检查网络、公开仓库地址和分支。'+r.stderr.decode(errors='replace')[-240:])
    return r.stdout.decode().strip()
def install_root(value):
    default=library()
    if not value or Path(value)==default:return default
    path=Path(value)
    if path==home/'.codex/skills' and available(path):return path
    check(path.is_absolute() and len(path.drive)==2 and available(path),'安装目录不可用，请重新选择本地文件夹')
    check(not (path/'SKILL.md').exists(),'请选存放多个技能的上级文件夹')
    if not any(not e['single'] and Path(e['path'])==path for e in folders()):
        change_folder(dict(a='validate',id=value))
    return path
def fetch(url,action,item,location=''):
    parent=Path(item['path']).parent if item else install_root(location)
    m=re.fullmatch(r'https://github.com/([\w-]+)/([\w.-]+)(?:/tree/([\w.-]+)/([\w./-]+))?/?',url)
    check(m,'请输入 GitHub 仓库或 /tree/main/技能目录 的完整网址')
    owner,repo,branch,sub=m.groups()
    sub=(sub or '').strip('/')
    check('..' not in sub and not sub.startswith('-') and not (branch or '').startswith('-'),'路径无效')
    remote=f'https://github.com/{owner}/{repo}'
    ref='refs/heads/'+branch if branch else 'HEAD'
    if action=='check':
        sha=git('ls-remote',remote,ref).split()
        check(sha,'找不到分支')
        return '当前已是最新版' if sha[0]==item['source']['sha'] else '远程仓库有新提交，可备份后更新'
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'repo'
        import zipfile
        progress('正在通过 GitHub 官方 ZIP 接口下载')
        archive=Path(tmp)/'source.zip'
        endpoint=f'https://api.github.com/repos/{owner}/{repo.removesuffix(".git")}/zipball/'+(branch or '')
        try:
            subprocess.run(['curl.exe','-q','-fsSL','--proto','=https','--max-time','120','--max-filesize','268435456',endpoint,'-o',str(archive)],check=True,capture_output=True,creationflags=0x08000000)
        except (OSError,subprocess.CalledProcessError):
            progress('ZIP 下载失败，正在改用 Git')
            git('clone','--depth=1',*(['--branch',branch] if branch else []),remote,str(root))
            revision=git('-C',str(root),'rev-parse','HEAD')
        else:
            progress('正在提取并检查技能目录')
            with zipfile.ZipFile(archive) as z:
                revision=z.comment.decode()
                check(re.fullmatch('[0-9a-f]{40}',revision),'无法确认源码版本')
                prefix=z.namelist()[0]
                check(sum(i.file_size for i in z.infolist())<800000000,'解压体积过大')
                for i in z.infolist():
                    if i.is_dir():continue
                    rel=i.filename.removeprefix(prefix)
                    check(all(x not in ('','.','..','.git') and not Path(x).is_reserved() for x in rel.split('/')) and not re.search(r'[:\\\\]',rel) and (i.external_attr>>28)!=10,'压缩包路径不安全')
                    target=root/rel
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(i) as src,target.open('xb') as out:shutil.copyfileobj(src,out)
        if not sub and not (root/'SKILL.md').exists():
            choices=list(root.glob('skills/*/SKILL.md'))
            check(len(choices)==1,'请指定含 SKILL.md 的技能子目录')
            sub=choices[0].parent.relative_to(root).as_posix()
        p=root/sub
        check(p.resolve().is_relative_to(root.resolve()) and not linked(p) and not any(linked(x) for x in p.rglob('*')),'不支持链接')
        progress('正在校验 SKILL.md')
        check((p/'SKILL.md').is_file(),'此目录没有 SKILL.md，请粘贴包含它的 GitHub 子目录链接')
        n,_=meta(p)
        progress('正在写入个人技能目录')
        check(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',n) and not os.path.isreserved(n) if hasattr(os.path,'isreserved') else re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',n),'名称无效')
        check(not re.fullmatch(r'(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])',n),'Windows 保留名称')
        if not item:parent=install_root(location)
        if parent==library():parent.mkdir(parents=True,exist_ok=True)
        check(available(parent),'目录已断开或位于链接下，请重新选择')
        dest=parent/n
        if item:
            dest=Path(item['path'])
            check(n==item['name'],'技能名称不匹配')
        else:
            check(not os.path.lexists(dest),'同名目录已存在')
            if parent not in (library(),home/'.codex/skills') and not external_target(dest):
                change_folder(dict(a='folder',id=str(parent)))
        with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
            new=Path(stage)/'new'
            shutil.copytree(p,new,ignore=shutil.ignore_patterns('.git'))
            old=Path(stage)/'old'
            if item:
                backup(dest)
                dest.rename(old)
            try:new.rename(dest)
            except Exception:
                if old.exists():old.rename(dest)
                raise
        ident=hashlib.sha256(str(dest).encode()).hexdigest()[:20]
        save(data/(ident+'.json'),json.dumps(dict(url=url,sha=revision)))
    check(meta(dest)[0]==n,'安装后校验失败')
    return f'{n} 已安装并校验，位置为 {dest}。附加依赖需另行安装。'
@app.before_request
def secure():
    if request.host!=host or (request.method=='POST' and (request.headers.get('X-Key')!=key or request.headers.get('Origin')!='http://'+host)):abort(403)
@app.get('/')
def page():return read(base/'index.html').replace('TOKEN_VALUE',key),{'Cache-Control':'no-store','X-Frame-Options':'DENY'}
@app.get('/assets/skills-manager.svg')
def brand_icon():
    from flask import send_file
    return send_file(base/'assets/skills-manager.svg',mimetype='image/svg+xml')
@app.post('/api')
def api():
    try:
        q=request.get_json()
        a=q['a']
        if a=='status':
            with job_lock:return dict(job)
        with lock:
            if a not in ('list','open'):
                with job_lock:
                    check(job.get('state')!='running','下载进行中，请稍后再操作')
                    if a in ('install','update','check'):
                        job.clear()
                        job.update(state='running',message='正在准备',started=datetime.datetime.now().timestamp(),url=q.get('url') or '')
                        threading.Thread(target=download,args=(q,),daemon=True).start()
                        return dict(job)
            return run(q)
    except Exception as e:return jsonify(error=str(e)),400
def run(q):
    a=q['a']
    if a.startswith('app-update-'):return app_update_api(q)
    if a.startswith('market-'):return market_api(q)
    if a.startswith('ai-'):return platform_api(q)
    if a=='platform':
        url=q.get('url','').strip()
        check(not url or re.fullmatch(r'https://www\.doubao\.com/thread/[\w-]+',url),'请填写豆包对话的完整网址')
        save(data/'doubao.txt',url)
        return dict(msg='已保存到本机')
    if a=='platforms':
        return dict(url=read(data/'doubao.txt') or 'https://www.doubao.com/',tools={n:bool(shutil.which(n)) for n in ('codex','claude','cursor','node','npm','python','git')})
    if a=='export':
        import zipfile
        from flask import send_file
        item=scan()[q['id']]
        check(item['editable'],'只允许导出个人或外部技能')
        root=Path(item['path'])
        meta(root)
        stream=tempfile.SpooledTemporaryFile(max_size=8000000)
        size=0
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
            for parent,dirs,files in os.walk(root):
                folder=Path(parent)
                dirs[:]=[d for d in dirs if d.lower() not in ('.git','.venv','node_modules','__pycache__','output','.ssh','.aws') and not linked(folder/d)]
                for name in files:
                    f=folder/name
                    if linked(f) or name.lower().startswith(('.env','.npmrc','credentials','id_rsa','secrets')) or f.suffix.lower() in ('.pem','.key','.pfx','.log'):continue
                    size+=f.stat().st_size
                    check(size<500000000,'技能文件超过 500 MB')
                    z.write(f,f.relative_to(root).as_posix())
        stream.seek(0)
        return send_file(stream,mimetype='application/zip',as_attachment=True,download_name=root.name+'.zip')
    if a=='forget':
        folder=Path(q['id'])
        for x in scan().values():
            path=Path(x['path'])
            if x['kind']=='外部' and folder in (path,path.parent):
                check(not linked_any(path),'请先取消平台关联，再移除目录')
    if a=='setup-folder':
        path=install_root(q['id'])
        if path not in (library(),home/'.codex/skills') and not any(Path(e['path'])==path for e in folders()):
            return change_folder(dict(a='folder',id=str(path)))
        return dict(msg='目录已就绪')
    if a in ('folder','forget'):return change_folder(q)
    if a=='browse':
        script="""Add-Type -AssemblyName System.Windows.Forms
$d=New-Object System.Windows.Forms.FolderBrowserDialog
if($d.ShowDialog() -eq 'OK'){[Console]::Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($d.SelectedPath)))}"""
        import base64
        result=subprocess.check_output(['powershell.exe','-NoProfile','-STA','-Command',script],creationflags=0x08000000)
        return dict(path=base64.b64decode(result).decode())
    if a=='quit':
        if desktop_window is not None:
            threading.Thread(target=desktop_window.destroy,daemon=True).start()
        else:
            threading.Thread(target=server.shutdown,daemon=True).start()
        return dict(msg='服务已退出，可关闭此页面')
    items=scan()
    if a=='list':
        records=backups()
        return dict(library=str(library()),codex=str(home/'.codex/skills') if available(home/'.codex/skills') else '',items=list(items.values()),folders=[dict(e,online=available(Path(e['path']))) for e in folders()],backups=records,trash=[k for k in records if (data/'backups'/k/'removed').exists()])
    if a in ('sets-list','sets-save','sets-delete'):
        f=data/'skill-sets.json'
        sets=json.loads(read(f) or '{}')
        if a=='sets-list':return dict(sets=sets)
        name=(q.get('id') or '').strip()
        check(0<len(name)<=80,'组合名称长度应为 1 至 80')
        if a=='sets-delete':sets.pop(name,None)
        else:
            ids=(q.get('url') or {}).get('ids',[])
            check(isinstance(ids,list) and ids and all(isinstance(i,str) and i in items and items[i]['editable'] and items[i]['enabled'] for i in ids),'请选择有效的可管理技能')
            sets[name]=list(dict.fromkeys(ids))
        save(f,json.dumps(sets,ensure_ascii=False))
        return dict(msg='组合已更新')
    if a=='backup-diff':
        k=q['id']
        check(k in backups(),'备份不存在')
        target=Path(backups()[k])
        old=data/'backups'/k/target.name/'SKILL.md'
        check(old.is_file(),'备份说明不存在')
        import difflib
        previous=old.read_text(encoding='utf-8-sig').splitlines()
        current=read(target/'SKILL.md').splitlines() if target.is_dir() and not linked(target) else []
        return dict(diff='\n'.join(difflib.unified_diff(previous,current,fromfile='备份',tofile='当前文件',lineterm=''))[:100000] or '内容一致')
    if a=='purge':
        check(q.get('confirm')==q['id'] and q['id'] in backups(),'请确认要删除的版本')
        discard(data/'backups'/q['id'])
        return dict(msg='已永久删除选中的版本')
    if a=='install':return dict(msg=fetch(q['url'],a,None,q.get('id') or ''))
    if a=='restore':
        p=Path(backups()[q['id']])
        check((p.parent in [library(),home/'.codex/skills',home/'.agents/skills'] and not linked(p.parent)) or external_target(p),'请先重新添加原技能目录或连接磁盘')
        src=data/'backups'/q['id']/p.name
        meta(src)
        if os.path.lexists(p):
            check(any(x['editable'] and x['path']==str(p) for x in items.values()),'目标已被占用')
            backup(p)
        with tempfile.TemporaryDirectory(dir=p.parent) as folder:
            new=Path(folder)/'new'
            old=Path(folder)/'old'
            shutil.copytree(src,new)
            if p.exists():p.rename(old)
            try:new.rename(p)
            except Exception:
                if old.exists():old.rename(p)
                raise
        if (src.parent/'removed').exists():discard(src.parent)
        return dict(msg='已恢复技能文件')
    i=items[q['id']]
    p=Path(i['path'])
    if a=='open':
        os.startfile(str(p))
        return dict(msg='已打开目录')
    check(i['editable'],'只读技能')
    if a in ('info','connect','disconnect'):return doubao(p,a)
    if a=='remove':check(not linked_any(p),'请先在 AI 平台取消关联，再移入回收站')
    if i['kind']=='外部':
        check(external_target(p) and (a in ('remove','backup','edit-read','edit-save') or (a in ('check','update') and i['source'])),'该外部技能不支持此操作')
        check(not (p/'.git').exists(),'此目录含 Git 仓库，请使用移除目录取消管理')
    if a in ('edit-read','edit-save'):
        check(i['kind'] in ('个人','独立库','外部') and not linked(p) and not linked(p/'SKILL.md'),'仅可编辑原始技能')
        f=p/'SKILL.md'
        raw=f.read_text('utf-8-sig')
        digest=hashlib.sha256(raw.encode()).hexdigest()
        if a=='edit-read':return dict(content=raw,etag=digest)
        payload=q.get('url') or {}
        content=payload.get('content')
        check(isinstance(content,str) and len(content.encode())<=200000,'内容过大或格式错误')
        check(payload.get('etag')==digest,'文件已变化，请重新打开编辑器')
        m=re.match(r'^---\s*\n(.*?)\n---\s*(?:\n|$)',content,re.S)
        check(m,'缺少 YAML 头部')
        fields=yaml.safe_load(m[1])
        check(isinstance(fields,dict) and isinstance(fields.get('name'),str) and fields['name'].strip() and isinstance(fields.get('description'),str) and fields['description'].strip(),'名称和说明不能为空')
        if content!=raw:
            backup(p)
            check(f.read_text('utf-8-sig')==raw,'文件已变化，请重新打开编辑器')
            save(f,content)
        return dict(msg='已保存')
    if a=='toggle':
        check(i['kind']=='个人','仅 Codex 个人技能支持此开关')
        f=home/'.codex/config.toml'
        raw=read(f)
        doc=tomlkit.parse(raw)
        if 'skills' not in doc:doc['skills']=tomlkit.table()
        if 'config' not in doc['skills']:doc['skills']['config']=tomlkit.aot()
        rules=doc['skills']['config']
        rule={'path':str(p/'SKILL.md'),'enabled':not i['enabled']}
        if rules and Path(rules[-1].get('path',''))==p/'SKILL.md':rules[-1]['enabled']=rule['enabled']
        else:rules.append(rule)
        out=tomlkit.dumps(doc)
        tomllib.loads(out)
        check(read(f)==raw,'配置已变化，请刷新')
        if f.exists():shutil.copy2(f,f.with_suffix('.toml.manager-bak'))
        save(f,out)
        return dict(msg='配置已保存，重启 Codex 生效')
    if a in ('check','update'):return dict(msg=fetch(i['source']['url'],a,i))
    check(a in ('backup','remove'),'未知操作')
    b=backup(p)
    if a=='remove':
        shutil.rmtree(p)
        save(b/'removed','1')
    return dict(msg='已移入备份中心的回收站' if a=='remove' else '备份已保存')
host='127.0.0.1:18765'
desktop_window=None
if __name__=='__main__':
    import socket
    import webview
    try:
        server=make_server('127.0.0.1',18765,app,threaded=True)
    except OSError:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,'桌面版已运行或端口被占用，请检查已打开的 Skills Manager 窗口。','Skills Manager',0)
        raise SystemExit(1)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        desktop_window=webview.create_window('Skills Manager · 技能管理中心', 'http://'+host, width=1200,height=820,min_size=(800,560))
        webview.start(gui='edgechromium',icon=str(base/'assets/skills-manager.ico'),
                      private_mode=False,storage_path=str(data/'desktop-webview'))
    finally:
        server.shutdown()
        server.server_close()

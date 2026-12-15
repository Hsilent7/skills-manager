from pathlib import Path
import os,re,json,secrets,shutil,subprocess,tempfile,webbrowser,tomllib,tomlkit,yaml,datetime,hashlib,threading
from flask import Flask,request,abort,jsonify
from werkzeug.serving import make_server
base=Path(__file__).parent
home=Path.home()
data=Path(os.getenv('LOCALAPPDATA',home))/'SkillsManager'
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=16384
key=secrets.token_hex(24)
lock=threading.Lock()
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
def scan():
    c=home/'.codex'
    cfg=tomllib.loads(read(c/'config.toml'))
    roots=[(c/'skills','个人'),(home/'.agents/skills','个人'),(c/'skills/.system','系统')]
    for plug in (c/'plugins/cache').glob('*/*'):
        if not plug.is_dir() or plug.name.startswith('plugin-'):continue
        versions=sorted(plug.glob('*/skills'),key=lambda p:p.stat().st_mtime)
        if versions:roots.append((versions[-1],'插件'))
    items={}
    for root,kind in roots:
        for p in root.glob('*'):
            f=p/'SKILL.md'
            if not f.is_file() and not linked(p):continue
            try:n,d=meta(p)
            except Exception as e:n,d=p.name,'链接目标不可用或缺少 SKILL.md' if linked(p) else str(e)
            ident=hashlib.sha256(str(p).encode()).hexdigest()[:20]
            state=True
            for r in cfg.get('skills',{}).get('config',[]):
                if r.get('name')==n or Path(r.get('path',''))==f:state=r.get('enabled',True)
            src=read(data/(ident+'.json'))
            items[ident]=dict(id=ident,name=n,desc=d,path=str(p),kind='链接' if linked(p) else kind,editable=kind=='个人' and not linked(p) and not linked(root),enabled=state,source=json.loads(src) if src else None,req=(p/'requirements.txt').exists(),plugin=root.parent.parent.name if kind=='插件' else '')
    return items
def backup(p):
    check(not any(linked(x) for x in p.rglob('*')),'含链接，未执行复制')
    b=data/'backups'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
    shutil.copytree(p,b/p.name)
    save(b/'target',str(p))
def backups():
    return {b.parent.name:read(b) for b in (data/'backups').glob('*/target')}
def git(*args):
    check(shutil.which('git'),'在线安装和更新需要先安装 Git for Windows')
    r=subprocess.run(['git',*args],capture_output=True,timeout=100,creationflags=0x08000000,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
    check(not r.returncode,'GitHub 访问失败，请检查网络、仓库和分支')
    return r.stdout.decode().strip()
def fetch(url,action,item):
    m=re.fullmatch(r'https://github.com/([\w-]+)/([\w.-]+)(?:/tree/([\w.-]+)/([\w./-]+))?/?',url)
    check(m,'请输入 GitHub 仓库或 /tree/main/技能目录 的完整网址')
    owner,repo,branch,sub=m.groups()
    sub=(sub or '').strip('/')
    check('..' not in sub and not sub.startswith('-') and not (branch or '').startswith('-'),'路径无效')
    remote=f'https://github.com/{owner}/{repo}'
    ref='refs/heads/'+branch if branch else 'HEAD'
    sha=git('ls-remote',remote,ref).split()
    check(sha,'找不到分支')
    if action=='check':return '当前已是最新版' if sha[0]==item['source']['sha'] else '远程仓库有新提交，可备份后更新'
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'repo'
        git('clone','--depth=1','--filter=blob:none','--no-checkout',*(['--branch',branch] if branch else []),remote,str(root))
        git('-C',str(root),'checkout','HEAD','--',sub or '.')
        p=root/sub
        check(p.resolve().is_relative_to(root.resolve()) and not linked(p) and not any(linked(x) for x in p.rglob('*')),'不支持链接')
        n,_=meta(p)
        check(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',n) and not os.path.isreserved(n) if hasattr(os.path,'isreserved') else re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',n),'名称无效')
        check(not re.fullmatch(r'(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])',n),'Windows 保留名称')
        dest=home/'.codex/skills'/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        check(not linked(dest.parent),'不支持链接目录')
        if item:
            dest=Path(item['path'])
            check(n==item['name'],'技能名称不匹配')
        else:check(not os.path.lexists(dest),'同名目录已存在')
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
        save(data/(ident+'.json'),json.dumps(dict(url=url,sha=git('-C',str(root),'rev-parse','HEAD'))))
    return '已完成，未执行第三方脚本或安装附加依赖'
@app.before_request
def secure():
    if request.host!=host or (request.method=='POST' and (request.headers.get('X-Key')!=key or request.headers.get('Origin')!='http://'+host)):abort(403)
@app.get('/')
def page():return read(base/'index.html').replace('TOKEN_VALUE',key),{'Cache-Control':'no-store','X-Frame-Options':'DENY'}
@app.post('/api')
def api():
    with lock:
        try:return run(request.get_json())
        except Exception as e:return jsonify(error=str(e)),400
def run(q):
    a=q['a']
    if a=='quit':
        threading.Thread(target=server.shutdown,daemon=True).start()
        return dict(msg='服务已退出，可关闭此页面')
    items=scan()
    if a=='list':return dict(items=list(items.values()),backups=backups())
    if a=='install':return dict(msg=fetch(q['url'],a,None))
    if a=='restore':
        p=Path(backups()[q['id']])
        check(p.parent in [home/'.codex/skills',home/'.agents/skills'] and not linked(p.parent),'目标无效')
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
        return dict(msg='已恢复技能文件')
    i=items[q['id']]
    p=Path(i['path'])
    if a=='open':
        os.startfile(str(p))
        return dict(msg='已打开目录')
    check(i['editable'],'只读技能')
    if a=='toggle':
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
    backup(p)
    if a=='remove':shutil.rmtree(p)
    return dict(msg='已备份并卸载' if a=='remove' else '备份已保存')
host='127.0.0.1:18764'
if __name__=='__main__':
    import socket
    with socket.socket() as s:busy=s.connect_ex(('127.0.0.1',18764))==0
    if not busy:server=make_server('127.0.0.1',18764,app)
    if not os.getenv('SKILLS_MANAGER_TEST'):webbrowser.open('http://'+host)
    if not busy:server.serve_forever()

import manager as m,tempfile
from pathlib import Path
from unittest.mock import patch
from build_release import check_release_version

package=check_release_version()
release=dict(tag_name='v'+m.APP_VERSION,assets=[dict(name=package,digest='sha256:'+'0'*64)])
with patch.object(m,'github_json',return_value=release):
    result=m.app_update_api(dict(a='app-update-check'))
    assert result['current']==result['latest']==m.APP_VERSION
    assert result['available'] and not result['newer']
    with patch.object(m,'APP_VERSION','1.5.0'):
        assert m.app_update_api(dict(a='app-update-check'))['newer']

with tempfile.TemporaryDirectory() as t:
    m.home=Path(t)
    m.data=m.home/'data'
    p=m.home/'.codex/skills/demo'
    p.mkdir(parents=True)
    skill=p/'SKILL.md'
    skill.write_text('---\nname: demo\ndescription: test\n---\n原文\n',encoding='utf-8-sig')
    f=m.home/'.codex/config.toml'
    f.write_text('# hello\n[other]\nx=1\n')
    client=m.app.test_client()
    icon=client.get('/assets/skills-manager.svg',base_url='http://'+m.host)
    assert icon.status_code==200 and icon.mimetype=='image/svg+xml'
    assert icon.data==(m.base/'assets/skills-manager.svg').read_bytes()
    icon.close()
    def call(a,id='',expected=200,**kwargs):
        r=client.post('/api',base_url='http://'+m.host,headers={'Origin':'http://'+m.host,'X-Key':m.key},json=dict(a=a,id=id,**kwargs))
        assert r.status_code==expected,r.json
        return r.json
    i=call('list')['items'][0]['id']
    for state in [False,True]:
        call('toggle',i)
        assert m.scan()[i]['enabled']==state and '# hello' in f.read_text()
    call('remove',i)
    assert not p.exists()
    removed,=call('list')['trash']
    assert '-原文' in call('backup-diff',removed)['diff']
    call('restore',removed)
    assert m.meta(p)[0]=='demo'
    assert not m.backups()

    d=call('edit-read',i)
    updated=d['content'].replace('原文','新内容')
    call('edit-save',i,url=dict(etag=d['etag'],content=updated))
    assert m.read(skill)==updated
    saved,=m.backups()
    diff=call('backup-diff',saved)['diff'].splitlines()
    assert '-原文' in diff and '+新内容' in diff and '-\ufeff---' not in diff
    conflict=call('edit-save',i,expected=400,url=d)
    assert '文件已变化' in conflict['error'] and m.read(skill)==updated
    call('restore',saved)
    assert m.read(skill)==d['content']
    assert call('backup-diff',saved)['diff']=='内容一致'
    print('OK')

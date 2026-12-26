import manager as m,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as t:
    m.home=Path(t)
    m.data=m.home/'data'
    p=m.home/'.codex/skills/demo'
    p.mkdir(parents=True)
    (p/'SKILL.md').write_text('---\nname: demo\ndescription: test\n---\n')
    f=m.home/'.codex/config.toml'
    f.write_text('# hello\n[other]\nx=1\n')
    client=m.app.test_client()
    def call(a,id=''):
        r=client.post('/api',base_url='http://'+m.host,headers={'Origin':'http://'+m.host,'X-Key':m.key},json=dict(a=a,id=id))
        assert r.status_code==200,r.json
        return r.json
    i=call('list')['items'][0]['id']
    for state in [False,True]:
        call('toggle',i)
        assert m.scan()[i]['enabled']==state and '# hello' in f.read_text()
    call('remove',i)
    assert not p.exists()
    call('restore',next(iter(m.backups())))
    assert m.meta(p)[0]=='demo'
    print('OK')

    d=call('edit-read',i)
    r=client.post('/api',base_url='http://'+m.host,headers={'Origin':'http://'+m.host,'X-Key':m.key},json=dict(a='edit-save',id=i,url=dict(etag=d['etag'],content=d['content']+'\nNew text\n')))
    assert r.status_code==200,r.json
    assert 'New text' in (p/'SKILL.md').read_text('utf8')


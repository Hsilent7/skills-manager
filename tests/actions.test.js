// 用 Node 内置模块执行页面脚本，隔离启动时的请求和桌面窗口。
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { test } = require('node:test')
const vm = require('node:vm')

const html = readFileSync(join(__dirname, '..', 'index.html'), 'utf8')
const script = new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1], { filename: 'index.html' })

function page(accept) {
  const events = []
  const context = vm.createContext({
    document: {
      querySelectorAll: () => [],
      getElementById: () => ({ close: () => events.push('close') }),
    },
    localStorage: {},
    clearTimeout() {},
    fetch: () => new Promise(() => {}), // 挂起启动时的 list 和 status
    confirm: () => { events.push('confirm'); return accept },
  })
  script.runInContext(context)
  context.api = async action => { events.push(action); return { msg: 'ok' } }
  context.monitor = async () => events.push('monitor')
  context.toast = () => {}
  context.load = async () => {}
  return { act: context.act, skillCard: context.skillCard, events }
}

test('同名技能各自显示说明文件的内容并转义 HTML', () => {
  const { skillCard } = page(false)
  const item = { id: 'demo', name: 'pdf', kind: '个人', desc: '自定义 <标签>' }
  assert.match(skillCard(item, true), /自定义 &lt;标签&gt;/)
  assert.match(skillCard({ ...item, id: 'second', desc: '另一份说明' }, true), /另一份说明/)
})

for (const action of ['update', 'remove', 'restore']) {
  test(action + ' 取消时保留弹窗且不调用 API', async () => {
    const { act, events } = page(false)
    await act(action, 'demo')
    assert.deepEqual(events, ['confirm'])
  })
  test(action + ' 确认后仅提交一次', async () => {
    const { act, events } = page(true)
    await act(action, 'demo')
    const expected = ['confirm', 'close', action]
    if (action === 'update') expected.push('monitor')
    assert.deepEqual(events, expected)
  })
}

test('检查技能更新直接启动后台任务', async () => {
  const { act, events } = page(false)
  await act('check', 'demo')
  assert.deepEqual(events, ['close', 'check', 'monitor'])
})

import { expect, test } from 'claude-code/testing'

const BACKDROP = {
  plugin: 'empire-glass',
  component: 'Backdrop',
  requestId: 'backdrop',
  props: { scene: 'empire-glass', plugin: 'empire-glass', glass: { blur: 2, opacity: 0.55 } },
} as const

test('desktop and mobile draw the painting as pure vector within the length limit, and nothing that moves', async ($, on) => {
  for (const surface of ['desktop', 'mobile'] as const) {
    const ui = await $.ui.mount({ ...BACKDROP, surface })
    const svg = await ui.find({ type: 'Svg' })
    const shader = await ui.find({ type: 'Shader' })
    const all = await ui.findAll({ type: 'Svg' })
    await ui.unmount()

    expect(all).toHaveLength(14) // the base mosaic and 13 detail strips
    for (const layer of all) {
      const s = String(layer?.props?.source ?? '')
      expect(s.startsWith('<svg')).toBe(true)
      expect(s.includes('<image')).toBe(false)
      expect(s.length).toBeLessThan(127000)
    }

    expect(shader).toBeUndefined() // a shader keeps the GPU drawing every frame
    expect(all.every(layer => !layer?.props?.isInteractive)).toBe(true) // a frame is a page of its own

    const source = String(svg?.props?.source ?? '')
    expect(source.startsWith('<svg')).toBe(true)
    expect(source).toContain('preserveAspectRatio="xMidYMid slice"')
    expect(source.includes('<image')).toBe(false)
    expect(source.length).toBeLessThan(127000) // cap is 131072 after desktop rewrites each <x/> as <x></x> (~7 chars a tag)
  }
})

test('the terminal gets the engine own backdrop', async ($, on) => {
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  const ui = await $.ui.mount({ ...BACKDROP, surface: 'terminal' } as any)
  expect(await ui.find({ type: 'Svg' })).toBeUndefined()
  await ui.unmount()
})

test('the look is set at start and again when a desktop window attaches', async ($, on) => {
  const sets: any[] = []

  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('theme.set', (_, e: any) => {
    sets.push(e.attributes ?? e)

    return { value: sets.length === 1 ? { isDrawn: false, reason: 'no window yet' } : { isDrawn: true, requestId: 'backdrop' } }
  })
  on('session.attach', (_, e) => ({ clientId: e.clientId }))
  on('ui.status', () => ({ value: undefined }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.session.attach({ surface: 'desktop', clientId: 'desktop:default' })
  await $.session.attach({ surface: 'desktop', clientId: 'desktop:default' })

  expect(sets.length).toBe(2)
  expect(sets[0].backdrop.scene).toBe('empire-glass')
  expect(sets[0].overrideColorScheme).toBe('dark')
  expect(sets[0].style.UserMessage.radius).toBe(18)
})

import type { EngineInterface, Register, ThemeSetArgs, ThemeStyle } from 'claude-code'

import { makeColors } from './make-colors.js'
import { PAINTING } from './painting'
import { DETAIL as TOP } from './detail-top'
import { DETAIL as BOTTOM } from './detail-bottom'
import { LIFE } from './life'

const DETAIL = [...TOP, ...BOTTOM]

// Dark smoky glass over a classical oil painting, after the BennettOS desktop in an
// Instagram reel. The painting is the reel's own: Carle Vernet's The Triumph of Aemilius
// Paulus (1789, The Met), redrawn as a vector mosaic because a look takes no pictures.

const SCENE = 'empire-glass'

// Warm umber greys taken from the painting's shadows, cream text, gilt-gold accent.
const { theme, problems } = makeColors({
  label: 'Empire Glass',
  only: 'dark',
  roles: { accent: '#d9a55b', danger: '#c4553f', success: '#7d9a5a', warning: '#d08a2e', pro: '#9a7fb0' },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#14110e',
        'surface-1': '#1b1713',
        'surface-2': '#221d18',
        'surface-3': '#29231d',
        'text-primary': '#f3ede4',
        'text-secondary': '#cfc6b8',
        'text-muted': '#a39a8c',
      },
    },
  },
})

// The reel's panels: rounded, smoky, a hairline of light on the edge.
const STYLE: ThemeStyle = {
  UserMessage: {
    color: '#f3ede4',
    backgroundColor: '#1d1914f2',
    radius: 18,
    paddingX: 14,
    paddingY: 10,
    borderColor: '#ffffff24',
    borderWidth: 1,
    shadow: { x: 0, y: 6, blur: 24, color: '#00000055' },
  },
  ToolUse: { color: '#d9d0c2', backgroundColor: '#17130ff0', radius: 12, paddingX: 10, paddingY: 4 },
}

// Glass at 0.48: the lightest veil that keeps cream text at 4.5:1 or better over the brightest part of the painting.
const BASE: ThemeSetArgs = {
  colors: theme,
  overrideColorScheme: 'dark',
  backdrop: { scene: SCENE, glass: { blur: 2, tint: '#16120e', opacity: 0.48 } },
}

const LOOK: ThemeSetArgs = { ...BASE, style: STYLE }

let themeDrawn = false

/** Sets the whole look; a build that refuses style gets the look without it. */
const applyTheme = async ($: EngineInterface): Promise<void> => {
  let set

  try {
    set = await $.theme.set(LOOK)
  } catch (error) {
    $.ui.log(`empire-glass: ${String(error)}`)
    set = await $.theme.set(BASE)
  }

  themeDrawn = set.isDrawn
  $.ui.status(set.isDrawn ? undefined : set.reason)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await applyTheme($)

    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))

    if (unpainted !== undefined) {
      $.ui.toast(`empire-glass: ${unpainted}`)
    }

    return next(e)
  })

  // The desktop app starts sessions before a window exists, so set the look again when one attaches.
  on('session.attach', async ($, e, next) => {
    const result = await next(e)

    if ((e.surface === 'desktop' || e.surface === 'mobile') && !themeDrawn) {
      await applyTheme($)
    }

    return result
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if ((e.surface !== 'desktop' && e.surface !== 'mobile') || e.props.scene !== SCENE) {
      return next(e)
    }

    const { Box, Svg } = $.ui.resolve(e)
    const layer = { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0 } as const

    // Bottom: the base mosaic (sky and smoke at full detail, a soft under-painting elsewhere). Over it: the painting at
    // three times the detail in thirteen strips. On top, in the top-right corner: the live layer, birds in a small frame.
    return (
      <Box position="relative" width="100%" height="100%">
        <Box {...layer}>
          <Svg
            source={PAINTING}
            alt="Carle Vernet, The Triumph of Aemilius Paulus: a Roman triumph, a crowd with standards and horses below a round temple, a blue mountain and an amphitheatre"
          />
        </Box>
        {DETAIL.map((source, i) => (
          <Box key={`detail-${i}`} {...layer}>
            <Svg source={source} alt="" />
          </Box>
        ))}
        <Box {...layer} flexDirection="row" justifyContent="flex-end" alignItems="flex-start">
          <Box width="14%">
            <Svg source={LIFE} alt="" isInteractive />
          </Box>
        </Box>
      </Box>
    )
  })
}

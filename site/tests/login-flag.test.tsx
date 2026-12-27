import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import RootLayout from '@/app/layout'
import { loadSiteSettings, siteSettingsSchema } from '@/lib/content'
import type { FeatureFlagEnvironment } from '@/lib/feature-flags'
import { debaterLoginLink } from '@/lib/feature-flags'

/**
 * The Debater login link to the tub (v1-e37-t19, ADR-0021 (8)).
 *
 * It is in the footer of every page, beside the Instagram link, when the build's SITE_DEBATER_LOGIN
 * is `on`, and nowhere at all otherwise, which is the default: no hidden link, and neither its words
 * nor its address in the page. The header holds nine links and has no room for a tenth, so the flag
 * never changes it. tests/export/login-flag.export-test.ts checks the built files.
 */

const { debaterLogin, footerNavigationLabel, instagram } = loadSiteSettings()

const TUB = { dev: 'https://tub.dev.wfbdebate.com/', prod: 'https://tub.wfbdebate.com/' }

afterEach(() => {
  vi.unstubAllEnvs()
})

/** The page frame as `next build` renders it for every route, with these build settings. */
function builtFrame(env: { SITE_ENV: string; SITE_DEBATER_LOGIN: string }): { html: string; page: Document } {
  for (const [variable, value] of Object.entries(env)) {
    vi.stubEnv(variable, value)
  }
  const html = renderToStaticMarkup(RootLayout({ children: null }))
  return { html, page: new DOMParser().parseFromString(html, 'text/html') }
}

const hrefs = (links: Iterable<Element>) => [...links].map((link) => link.getAttribute('href'))

describe('the debaterLogin feature flag', () => {
  const offEnvironments: FeatureFlagEnvironment[] = [
    {},
    { SITE_DEBATER_LOGIN: 'off' },
    { SITE_DEBATER_LOGIN: 'true' },
    { SITE_DEBATER_LOGIN: '' },
    { SITE_DEBATER_LOGIN: 'ON' },
  ]

  it.each(offEnvironments)('is off for %o, so an unset or unrecognised value fails closed', (env) => {
    expect(debaterLoginLink(debaterLogin, env)).toBeNull()
  })

  it("opens the environment's own tub, and dev's when the environment is not named", () => {
    const address = (env: FeatureFlagEnvironment) =>
      debaterLoginLink(debaterLogin, { SITE_DEBATER_LOGIN: 'on', ...env })?.href
    expect(address({ SITE_ENV: 'prod' })).toBe(TUB.prod)
    expect(address({ SITE_ENV: 'dev' })).toBe(TUB.dev)
    expect(address({})).toBe(TUB.dev)
  })
})

describe('the page frame', () => {
  it.each(['dev', 'prod'] as const)('carries one plain link to the %s tub in the footer when the flag is on', (environment) => {
    const { html, page } = builtFrame({ SITE_ENV: environment, SITE_DEBATER_LOGIN: 'on' })
    const links = [...page.querySelectorAll('a')].filter((link) => /debater login/i.test(link.textContent ?? ''))
    expect(hrefs(links)).toEqual([TUB[environment]])

    const link = links[0]!
    expect(link.textContent).toMatch(/team members/i)
    expect(link.closest('footer'), 'the link is not in the footer').not.toBeNull()
    expect(link.closest('nav'), 'the link is inside a navigation').toBeNull()
    expect(link.parentElement?.parentElement?.querySelector(`a[href="${instagram.address}"]`)).not.toBeNull()
    // The address is on that link and nowhere else: nothing the browser would fetch by itself.
    expect(html.split(TUB[environment]).length - 1).toBe(1)
  })

  it('has neither the words nor an address of the link when the flag is off', () => {
    const { html } = builtFrame({ SITE_ENV: 'prod', SITE_DEBATER_LOGIN: '' })
    expect(html).not.toMatch(/debater login/i)
    expect(html).not.toContain('tub.')
  })

  it("has the same header and the same footer navigation either way", () => {
    const parts = (flag: string) => {
      const { page } = builtFrame({ SITE_ENV: 'prod', SITE_DEBATER_LOGIN: flag })
      return [page.querySelector('header'), page.querySelector(`nav[aria-label="${footerNavigationLabel}"]`)].map(
        (part) => hrefs(part!.querySelectorAll('a')),
      )
    }
    expect(parts('on')).toEqual(parts(''))
  })
})

describe('the link in content/site.yaml', () => {
  const refuses = (change: object) =>
    siteSettingsSchema.shape.debaterLogin.safeParse({ ...debaterLogin, ...change }).success === false

  it.each([
    'http://tub.wfbdebate.com/',
    'https://tub.wfbdebate.com.example.org/',
    'https://tub.example.org/',
    'https://tub.wfbdebate.com/search?q=x',
  ])('refuses %s as an address: only a whole host of the team, over https', (address) => {
    expect(refuses({ addresses: { ...TUB, prod: address } })).toBe(true)
  })

  it('refuses a note that does not say the link is for team members', () => {
    expect(refuses({ note: 'opens a separate site' })).toBe(true)
  })
})

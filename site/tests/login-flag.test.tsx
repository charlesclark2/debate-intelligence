import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import RootLayout from '@/app/layout'
import { loadSiteSettings, siteSettingsSchema } from '@/lib/content'
import type { FeatureFlagEnvironment } from '@/lib/feature-flags'
import { debaterLoginLink } from '@/lib/feature-flags'

import { shippedContentWith, siteRootWith } from './content-fixture'

/**
 * The Debater login link to the tub (v1-e37-t19, ADR-0021 (8)).
 *
 * It is in the footer of every page, beside the Instagram link, or nowhere at all: no hidden link, and
 * neither its words nor its address in the page. SITE_DEBATER_LOGIN decides which when it is `on` or
 * `off`, and the switch in content/site.yaml, debaterLogin.showInFooter, when it is unset
 * (v1-e37-t21). The header holds nine links and has no room for a tenth, so neither changes it.
 * tests/export/login-flag.export-test.ts checks the built files.
 *
 * Every test here sets the switch itself, so the coach can change the shipped one with no test edited.
 */

const { debaterLogin, footerNavigationLabel, instagram } = loadSiteSettings()

const TUB = { dev: 'https://tub.dev.wfbdebate.com/', prod: 'https://tub.wfbdebate.com/' }

afterEach(() => {
  vi.unstubAllEnvs()
  vi.restoreAllMocks()
})

/**
 * Writes `value` as the switch's value in site.yaml. The comment it adds makes it an edit even when
 * the shipped switch already has that value, which content-fixture.ts would otherwise refuse.
 */
const switchedTo = (value: string) => (source: string) => {
  const line = /^ {2}showInFooter:.*$/gm
  expect(source.match(line), 'content/site.yaml has one showInFooter line').toHaveLength(1)
  return `${source.replace(line, `  showInFooter:${value === '' ? '' : ` ${value}`}`)}\n# Set by a test.\n`
}

const siteRoots = {
  true: siteRootWith({ 'site.yaml': switchedTo('true') }),
  false: siteRootWith({ 'site.yaml': switchedTo('false') }),
}

interface BuildSettings {
  environment: 'dev' | 'prod'
  /** The switch in content/site.yaml. */
  saved: boolean
  /** SITE_DEBATER_LOGIN on the command, or undefined for a build without it. */
  command: string | undefined
}

/** The page frame as `next build` renders it for every route, with these build settings. */
function builtFrame({ environment, saved, command }: BuildSettings): { html: string; page: Document } {
  vi.stubEnv('SITE_ENV', environment)
  vi.stubEnv('SITE_DEBATER_LOGIN', command)
  vi.spyOn(process, 'cwd').mockReturnValue(siteRoots[`${saved}`])
  const html = renderToStaticMarkup(RootLayout({ children: null }))
  return { html, page: new DOMParser().parseFromString(html, 'text/html') }
}

const hrefs = (links: Iterable<Element>) => [...links].map((link) => link.getAttribute('href'))

describe('the debaterLogin feature flag', () => {
  const isOn = (saved: boolean, env: FeatureFlagEnvironment) =>
    debaterLoginLink({ ...debaterLogin, showInFooter: saved }, env) !== null

  it.each([{}, { SITE_DEBATER_LOGIN: '' }])('follows the switch for %o', (env) => {
    expect(isOn(true, env)).toBe(true)
    expect(isOn(false, env)).toBe(false)
  })

  it.each([true, false])('follows the command, on or off, when the switch is %s', (saved) => {
    expect(isOn(saved, { SITE_DEBATER_LOGIN: 'on' })).toBe(true)
    expect(isOn(saved, { SITE_DEBATER_LOGIN: 'off' })).toBe(false)
  })

  it.each(['true', 'false', 'ON', 'off '])('refuses "%s" on the command, whatever the switch says', (word) => {
    for (const saved of [true, false]) {
      expect(() => isOn(saved, { SITE_DEBATER_LOGIN: word })).toThrow(`SITE_DEBATER_LOGIN is "${word}"`)
    }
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
  it.each<BuildSettings>([
    { environment: 'dev', saved: true, command: undefined },
    { environment: 'prod', saved: true, command: undefined },
    { environment: 'prod', saved: false, command: 'on' },
  ])("carries one plain link to the environment's tub in the footer for %o", (settings) => {
    const { environment } = settings
    const { html, page } = builtFrame(settings)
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

  it.each<BuildSettings>([
    { environment: 'prod', saved: false, command: undefined },
    { environment: 'prod', saved: true, command: 'off' },
  ])('has neither the words nor an address of the link for %o', (settings) => {
    const { html } = builtFrame(settings)
    expect(html).not.toMatch(/debater login/i)
    expect(html).not.toContain('tub.')
  })

  it("has the same header and the same footer navigation either way", () => {
    const parts = (command: string) => {
      const { page } = builtFrame({ environment: 'prod', saved: false, command })
      return [page.querySelector('header'), page.querySelector(`nav[aria-label="${footerNavigationLabel}"]`)].map(
        (part) => hrefs(part!.querySelectorAll('a')),
      )
    }
    expect(parts('on')).toEqual(parts('off'))
  })
})

describe('the link in content/site.yaml', () => {
  it.each(['on', 'yes', "'true'", '1', ''])('refuses a switch written as "%s": only true or false', (value) => {
    const directory = shippedContentWith({ 'site.yaml': switchedTo(value) })
    expect(() => loadSiteSettings(directory)).toThrow(/debaterLogin\.showInFooter: must be true or false/)
  })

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

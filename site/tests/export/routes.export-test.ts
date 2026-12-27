import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

import { loadPages, parsePage } from '@/lib/content'

import { expectBuilt, exportDirectory, exportedFiles, exportedPagePath, readExported } from './built-export'

/**
 * The core pages parents need, as the build wrote them (v1-e36-t04 acceptance criterion 1):
 * every one has a file in site/out/, its own title and description, a link from every other
 * core page, and an entry in the exported sitemap.xml. tests/routes.test.ts checks the sources.
 */

const CORE_PAGES = [
  'home',
  'about',
  'events',
  'schedule',
  'results',
  'join',
  'coaches',
  'faq',
  'contact',
] as const

describe('the static export', () => {
  it.each(CORE_PAGES)('writes %s to site/out/', (slug) => {
    expect(existsSync(exportedPagePath(slug)), exportedPagePath(slug)).toBe(true)
  })

  it('gives every built page its own <title> and meta description', () => {
    const seen = new Map<string, string>()
    for (const slug of CORE_PAGES) {
      const html = readFileSync(exportedPagePath(slug), 'utf8')
      const title = /<title>([^<]*)<\/title>/.exec(html)?.[1]
      const description = /<meta name="description" content="([^"]*)"/.exec(html)?.[1]
      expect(Boolean(title), `${slug} has no <title>`).toBe(true)
      expect(Boolean(description), `${slug} has no meta description`).toBe(true)
      expect(seen.has(title!), `${slug} reuses the title of ${seen.get(title!)}`).toBe(false)
      seen.set(title!, slug)
    }
  })

  it.each(CORE_PAGES)('reaches %s from the navigation on every page', (slug) => {
    const route = loadPages().find((page) => page.slug === slug)!.route
    for (const other of CORE_PAGES) {
      const html = readFileSync(exportedPagePath(other), 'utf8')
      expectBuilt(html, other).toContain(`href="${route}"`)
    }
  })

  it('lists every core page in the exported sitemap.xml', () => {
    const xml = readFileSync(join(exportDirectory, 'sitemap.xml'), 'utf8')
    for (const slug of CORE_PAGES) {
      const route = loadPages().find((page) => page.slug === slug)!.route
      expectBuilt(xml, 'sitemap.xml').toContain(`${route}</loc>`)
    }
  })
})

/**
 * A page with `draft: true` is in the repository and nowhere on the site (v1-e37-t20's page waits
 * this way until it is true). Read from the front matter of every page file, so the check holds for
 * whichever pages are drafts and says the opposite the day the line is taken out.
 */
describe('a draft page', () => {
  const pages = readdirSync(join(process.cwd(), 'content/pages'))
    .filter((entry) => entry.endsWith('.md'))
    .map((entry) => parsePage(entry.replace(/\.md$/, ''), entry, readFileSync(join(process.cwd(), 'content/pages', entry), 'utf8')))

  it('is not exported, and every other page is', () => {
    expect(pages.filter((page) => existsSync(exportedPagePath(page.slug)) === page.draft).map((page) => page.slug)).toEqual([])
  })

  it('is named in no exported file, the footers and the sitemap included', () => {
    for (const page of pages.filter(({ draft }) => draft)) {
      for (const path of exportedFiles()) {
        const text = readExported(path)
        expectBuilt(text, `${path}, for the draft ${page.slug}`).notToContain(page.route.slice(0, -1))
        expectBuilt(text, `${path}, for the draft ${page.slug}`).notToContain(page.title)
      }
    }
  })
})

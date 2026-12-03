import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { loadPages, loadSiteSettings } from '@/lib/content'

import { expectBuilt, exportedFiles, exportedPagePath, readExported } from './built-export'

/**
 * Navigation and footer placement in the built files, which is what a visitor actually gets
 * (v1-e36-t07 acceptance criterion 0). tests/navigation.test.tsx checks the rendered components.
 */

const settings = loadSiteSettings()
const pages = loadPages()

describe('the exported navigation', () => {
  const read = (slug: string) => readFileSync(exportedPagePath(slug), 'utf8')

  const section = (html: string, tag: 'header' | 'footer') =>
    new RegExp(`<${tag}[\\s\\S]*?</${tag}>`).exec(html)?.[0] ?? ''

  it.each(settings.primaryNavigation)('%s marks itself current in the export', (slug) => {
    const route = pages.find((page) => page.slug === slug)!.route
    const header = section(read(slug), 'header')
    expect(header.length, `${slug} has no header in the export`).toBeGreaterThan(0)
    const current = [...header.matchAll(/<a[^>]*aria-current="page"[^>]*>/g)]
    expect(current.length, `${slug} marks no navigation link as the current page`).toBe(1)
    expectBuilt(current[0]?.[0] ?? '', `${slug}'s current navigation link`).toContain(`href="${route}"`)
  })

  it.each(settings.primaryNavigation)('%s keeps the utility links in the footer', (slug) => {
    const html = read(slug)
    expectBuilt(section(html, 'footer'), `${slug}'s footer`).toContain('href="/accessibility/"')
    expectBuilt(section(html, 'header'), `${slug}'s header`).notToContain('href="/accessibility/"')
  })

  // v1-e37-t15: News is in the header and stays in the footer, on every page the export writes,
  // the announcement pages and the 404 page included.
  it.each(exportedFiles().filter((path) => path.endsWith('.html')))(
    '%s links News from the header and the footer',
    (path) => {
      const html = readExported(path)
      expectBuilt(section(html, 'header'), `${path}'s header`).toContain('href="/news/"')
      expectBuilt(section(html, 'footer'), `${path}'s footer`).toContain('href="/news/"')
    },
  )

  it('marks nothing current on a page outside the navigation', () => {
    expectBuilt(section(read('accessibility'), 'header'), "the accessibility page's header").notToContain('aria-current')
  })
})

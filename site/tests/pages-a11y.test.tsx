import { render } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'

import ContentPageRoute from '@/app/[slug]/page'
import DonatePage from '@/app/donate/page'
import EventsPage from '@/app/events/page'
import FaqPage from '@/app/faq/page'
import NewsRoute from '@/app/news/[[...slug]]/page'
import ResultsPage from '@/app/results/page'
import SchedulePage from '@/app/schedule/page'
import HomePage from '@/app/page'
import { Prose } from '@/components/Prose'
import { SiteFrame } from '@/components/SiteFrame'
import {
  DONATE_SLUG,
  EVENTS_SLUG,
  FAQ_SLUG,
  HOME_SLUG,
  NEWS_SLUG,
  RESULTS_SLUG,
  SCHEDULE_SLUG,
  buildNavigation,
  loadNotFoundPage,
  loadPages,
  loadSiteSettings,
} from '@/lib/content'

import { describeViolations, findAccessibilityViolations } from './axe'

/**
 * Every page on this site meets WCAG 2.1 level AA (v1-e36-t04 acceptance criterion 5, and
 * docs/policies/website-publishing.md Accessibility 1, where a violation is a build failure and
 * not a backlog item).
 *
 * Two passes, because each catches what the other cannot:
 *
 *   1. Every content page rendered through the real frame. This always runs, including in CI,
 *      where `pnpm test` comes before `pnpm build` and there is no export yet.
 *   2. The exported HTML in site/out/, in tests/export/pages-a11y.export-test.ts, which runs
 *      after every build. That is the artefact CloudFront serves, so it is the one the criterion
 *      is really about: it includes the head, the lang attribute, Next's own markup and the icon
 *      links, none of which pass 1 sees.
 *
 * axe cannot evaluate colour contrast under jsdom, which has no layout engine. tests/axe.ts
 * disables that rule explicitly and tests/tokens.test.ts asserts the ratios against the design
 * tokens instead.
 */

const settings = loadSiteSettings()
const pages = loadPages()
const navigation = buildNavigation()
/**
 * Landmark rules only hold when banner, main and contentinfo are top level, so the frame goes
 * straight into document.body rather than the wrapper testing-library adds by default.
 */
function renderInFrame(content: ReactNode) {
  return render(
    <SiteFrame
      items={navigation.primary}
      strings={settings}
      utilityLinks={navigation.utility}
    >
      {content}
    </SiteFrame>,
    { container: document.body },
  )
}

/**
 * The real route module for a slug, not an approximation of it.
 *
 * This used to render `<h1>{title}</h1><Prose html={page.html} />` for every page, which was the
 * whole of a page until v1-e36-t07. It is not any more: the home page, the FAQ, the events page
 * and every Markdown page are composed by route modules that add bands, disclosures, a card grid
 * and a summary block, and none of that was being checked here. A sweep over an approximation of
 * every page is worth less than it looks, so the sweep now renders what the site renders.
 */
async function routeFor(slug: string): Promise<ReactNode> {
  if (slug === HOME_SLUG) {
    return <HomePage />
  }
  if (slug === FAQ_SLUG) {
    return <FaqPage />
  }
  if (slug === EVENTS_SLUG) {
    return <EventsPage />
  }
  if (slug === SCHEDULE_SLUG) {
    return <SchedulePage />
  }
  if (slug === RESULTS_SLUG) {
    return <ResultsPage />
  }
  if (slug === NEWS_SLUG) {
    return NewsRoute({ params: Promise.resolve({}) })
  }
  if (slug === DONATE_SLUG) {
    return <DonatePage />
  }
  return ContentPageRoute({ params: Promise.resolve({ slug }) })
}

async function renderPage(slug: string) {
  return renderInFrame(await routeFor(slug))
}

describe('every content page, rendered through the site frame', () => {
  it.each(pages.map((page) => [page.slug, page] as const))(
    '%s has no WCAG 2.1 AA violation',
    async (slug) => {
      await renderPage(slug)
      const violations = await findAccessibilityViolations(document.body)
      expect(violations, describeViolations(violations)).toEqual([])
    },
  )

  it('the 404 page has no WCAG 2.1 AA violation', async () => {
    const page = loadNotFoundPage()
    renderInFrame(
      <>
        <h1>{page.title}</h1>
        <Prose html={page.html} />
      </>,
    )
    const violations = await findAccessibilityViolations(document.body)
    expect(violations, describeViolations(violations)).toEqual([])
  })
})

/**
 * The sweep above renders the real home route, so the academic-case band v1-e36-t09 added is in
 * it: its cards, its source lines and, while one is owed, a TBD badge. Asserted so the band cannot
 * quietly fall out of the page the sweep checks.
 */
describe('the home page sweep covers the academic case band', () => {
  it('renders the band with its source lines and finds no WCAG 2.1 AA violation in it', async () => {
    await renderPage(HOME_SLUG)
    const band = document.getElementById('academic-case')
    expect(band, 'the home page sweep no longer includes the academic case band').not.toBeNull()
    expect(band?.querySelectorAll('.card .source-line').length).toBeGreaterThan(0)
    const violations = await findAccessibilityViolations(band as HTMLElement)
    expect(violations, describeViolations(violations)).toEqual([])
  })
})

describe('every page has exactly one h1 and headings in order', () => {
  it.each(pages.map((page) => [page.slug, page] as const))('%s', async (slug, page) => {
    await renderPage(slug)
    expect(document.querySelectorAll('h1')).toHaveLength(1)

    const levels = [...document.querySelectorAll('h1, h2, h3, h4, h5, h6')].map((heading) =>
      Number.parseInt(heading.tagName.slice(1), 10),
    )
    for (const [index, level] of levels.entries()) {
      if (index > 0) {
        expect(level, `${page.filePath} jumps from h${levels[index - 1]} to h${level}`).toBeLessThanOrEqual(
          levels[index - 1]! + 1,
        )
      }
    }
  })
})

describe('every image carries alt text', () => {
  it.each(pages.map((page) => [page.slug, page] as const))('%s', async (slug, page) => {
    await renderPage(slug)
    for (const image of document.querySelectorAll('img')) {
      expect(image.getAttribute('alt'), `${page.filePath}: ${image.getAttribute('src')}`).not.toBeNull()
    }
  })
})

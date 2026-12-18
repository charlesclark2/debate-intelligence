import { render, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import HomePage from '@/app/page'
import { SiteFrame } from '@/components/SiteFrame'
import { DONATE_SLUG, buildNavigation, loadPage, loadSiteSettings } from '@/lib/content'

/**
 * The home page and the site footer link to /donate/ (v1-e38-t02 acceptance criterion 4).
 *
 * The home page's link is in its prose, content/pages/home.md. The footer's comes from the footer
 * itself: it carries every published page the header does not (content/site.yaml), and the donate
 * page is one, so the link is on every page without a list to keep in step. Both are checked as
 * rendered here, and again in the exported HTML by tests/export/donate.export-test.ts.
 */

const DONATE_ROUTE = '/donate/'
const settings = loadSiteSettings()
const navigation = buildNavigation()

function renderFrame(children = <p>Page body</p>) {
  return render(
    <SiteFrame
      items={navigation.primary}
      strings={settings}
      utilityLinks={navigation.utility}
    >
      {children}
    </SiteFrame>,
    { container: document.body },
  )
}

describe('links to the donate page', () => {
  it('serves the donate page at /donate/', () => {
    expect(loadPage(DONATE_SLUG).route).toBe(DONATE_ROUTE)
  })

  it('puts it in the footer, labelled Donate, and not in the header', () => {
    expect(navigation.utility).toContainEqual({ href: DONATE_ROUTE, label: 'Donate' })
    expect(navigation.primary.map((link) => link.href)).not.toContain(DONATE_ROUTE)
  })

  it('renders the footer link on every page', () => {
    renderFrame()
    const footer = document.querySelector('footer') as HTMLElement
    const link = within(footer).getByRole('link', { name: 'Donate' })
    // next/link drops the trailing slash under jsdom; the export keeps it, and
    // tests/export/donate.export-test.ts reads the export.
    expect(link.getAttribute('href')).toMatch(/^\/donate\/?$/)
  })

  it('links to it from the body of the home page, in words that make sense on their own', () => {
    renderFrame(<HomePage />)
    const main = document.querySelector('main') as HTMLElement
    const links = within(main)
      .getAllByRole('link')
      .filter((link) => link.getAttribute('href') === DONATE_ROUTE)
    expect(links).toHaveLength(1)
    expect(links[0]?.textContent).toBe('support the team with a gift')
  })
})

import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { NEWS_SLUG, loadAnnouncements } from '@/lib/announcements'
import { RESULTS_SLUG, loadSiteSettings } from '@/lib/content'
import { loadMediaConsent, seasonOf } from '@/lib/media-consent'
import { checkPublishingPolicy, withoutScripts } from '@/lib/publishing-policy'
import { loadResults } from '@/lib/results'
import { describePlace, placeAt } from '@/lib/source-position'

import { builtPageFiles } from './built-export'

/**
 * The content guard over the export (v1-e36-t04 acceptance criterion 3). tests/content-policy.test.ts
 * puts the sources through the same guard; these two read the HTML a visitor downloads, which is
 * where a third-party script or an address added outside site/content/ would actually show up.
 */

const settings = loadSiteSettings()
const consent = loadMediaConsent()

/**
 * The seasons whose consent a built page's names may rest on (the coach's ruling of 2026-12-03,
 * v1-e37-t16). The news page and the home page's band show announcements' titles and opening words,
 * each from its own date's season; the results page and the home page's band show the results
 * file's season. Every other page, and every page besides, the current season. The guard maps a
 * season after the current one back to the current one, so a new item still needs current consent.
 */
function consentSeasonsOf(location: string): string[] {
  const announcements = [...new Set(loadAnnouncements().map((announcement) => seasonOf(announcement.date)))]
  const results = [loadResults().season]
  const shown: Record<string, string[]> = {
    '/': [...announcements, ...results],
    [`/${NEWS_SLUG}/`]: announcements,
    [`/${RESULTS_SLUG}/`]: results,
  }
  return [consent.season, ...(shown[location] ?? [])]
}

describe('the built export', () => {
  const builtPages = builtPageFiles().map((entry) => ({
    location: entry.location,
    html: readFileSync(entry.path, 'utf8'),
    consentSeasons: consentSeasonsOf(entry.location),
  }))

  it('loads nothing from another origin and embeds no iframe', () => {
    const { errors } = checkPublishingPolicy({ pages: [], settings, consent, builtPages })
    expect(errors).toEqual([])
  })

  // Phone numbers in the export are checked by the test above, which runs the whole publishing
  // policy (addresses, phone numbers, images, names) over every built page. This one reads the
  // addresses again on its own so that a failure names the page and the address directly.
  it('publishes no address outside the allowlist on any built page', () => {
    const allowed = new Set(settings.contactEmails.map((contact) => contact.address.toLowerCase()))
    for (const page of builtPages) {
      const text = withoutScripts(page.html)
      for (const address of text.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) ?? []) {
        // By its place in the built page, never the address (v1-e37-t18).
        const place = describePlace(placeAt(page.html, page.html.indexOf(address)))
        expect(allowed.has(address.toLowerCase()), `${page.location} publishes an address at ${place}`).toBe(true)
      }
    }
  })
})

import { describe, expect, it } from 'vitest'

import { loadSiteSettings } from '@/lib/content'
import { debaterLoginLink } from '@/lib/feature-flags'

import { expectBuilt, exportedFiles, readExported } from './built-export'

/**
 * The Debater login link in site/out/, the files CloudFront serves (v1-e37-t19). The rendered frame
 * is tests/login-flag.test.tsx's.
 *
 * What is expected follows the build's own setting, which built-export.ts has already checked is
 * this run's setting too. site/scripts/export-checks.sh builds with the flag off, so that is what CI
 * checks. `SITE_DEBATER_LOGIN=on site/scripts/export-checks.sh` checks the other build.
 */
describe('the Debater login link in the export', () => {
  const { debaterLogin } = loadSiteSettings()
  const link = debaterLoginLink(debaterLogin)
  const files = exportedFiles()

  it(link ? 'is in the footer of every page, once, and in no header' : 'is in no file: not its words, not an address', () => {
    if (link === null) {
      for (const path of files) {
        const text = readExported(path)
        expectBuilt(text, path).notToContain(debaterLogin.label)
        for (const address of Object.values(debaterLogin.addresses)) {
          expectBuilt(text, path).notToContain(new URL(address).hostname)
        }
      }
      return
    }
    const pages = files.filter((path) => path.endsWith('.html'))
    expect(pages.length).toBeGreaterThanOrEqual(8)
    for (const path of pages) {
      const page = new DOMParser().parseFromString(readExported(path), 'text/html')
      const holders = [...page.querySelectorAll('body *')].filter((element) =>
        [...element.attributes].some((attribute) => attribute.value.includes(new URL(link.href).hostname)),
      )
      expect(holders.map((element) => element.tagName), `${path}: elements holding the tub's address`).toEqual(['A'])
      expect(holders[0]?.closest('footer') !== null, `${path}: the link is not in the footer`).toBe(true)
      expect(holders[0]?.textContent === link.text, `${path}: the link's words are not site.yaml's`).toBe(true)
    }
  })
})

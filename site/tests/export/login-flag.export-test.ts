import { describe, expect, it } from 'vitest'

import { loadSiteSettings } from '@/lib/content'
import { debaterLoginLink } from '@/lib/feature-flags'

import { expectBuilt, exportedFiles, readExported } from './built-export'

/**
 * The Debater login link in site/out/, the files CloudFront serves (v1-e37-t19). The rendered frame
 * is tests/login-flag.test.tsx's.
 *
 * What is expected follows the build's own SITE_DEBATER_LOGIN, and the switch in content/site.yaml
 * when it is unset (v1-e37-t21); built-export.ts has already checked that both are this run's too. CI
 * sets no SITE_DEBATER_LOGIN, so it checks the build the switch asks for, whichever that is. The rule
 * is written out here instead of asked of the build's own code, so a build that ignored the switch
 * fails. `SITE_DEBATER_LOGIN=on site/scripts/export-checks.sh`, or `=off`, checks the other build.
 */
describe('the Debater login link in the export', () => {
  const { debaterLogin } = loadSiteSettings()
  const asked = process.env.SITE_DEBATER_LOGIN || (debaterLogin.showInFooter ? 'on' : 'off')
  const link = asked === 'on' ? debaterLoginLink(debaterLogin, { ...process.env, SITE_DEBATER_LOGIN: 'on' }) : null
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

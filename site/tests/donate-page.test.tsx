import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'

import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { assertCopyCoversConfig, loadDonateCopy } from '@/app/donate/donate-copy'
import { DonatePageView, HOW_TO_GIVE_ID } from '@/app/donate/DonatePageView'
import DonatePage from '@/app/donate/page'
import { ContentValidationError } from '@/lib/content'
import { loadDonationConfig } from '@/lib/donations'

/**
 * The donate page's copy (v1-e38-t02 acceptance criteria 1 and 4, with the PM's amendment of
 * 2026-12-02): every word comes from content/pages/donate.md, the check instructions from
 * site/config/donations.json, and the page states no dollar figure, nothing about tax, and nothing
 * that suggests the team issues a receipt (docs/policies/donations.md, Receipts and tax
 * acknowledgments; docs/policies/website-publishing.md, Donations 8).
 */

const SITE = process.cwd()
const copy = loadDonateCopy()
const config = loadDonationConfig()
const configWithUrl = loadDonationConfig(join(SITE, 'tests/fixtures/donate/with-url/site'))
const donateSource = readFileSync(join(SITE, 'content/pages/donate.md'), 'utf8')

function renderedText(): string {
  const { container } = render(<DonatePage />)
  return (container.textContent ?? '').replace(/\s+/g, ' ')
}

/** The page's text as sentences, so a rule can read one sentence at a time. */
function sentences(text: string): string[] {
  return text.split(/(?<=[.!?:])\s+/)
}

describe('the donate page copy', () => {
  it('renders the title, the lead and the body from content/pages/donate.md', () => {
    render(<DonatePage />)
    expect(screen.getByRole('heading', { level: 1, name: copy.page.title })).toBeDefined()
    expect(document.querySelector('.page-lead')?.textContent).toBe(copy.page.lead)
    const body = new DOMParser().parseFromString(copy.page.html, 'text/html').body.textContent
    expect(document.querySelector('.prose')?.textContent).toBe(body)
  })

  it('names the needs the coach gave: team travel, tournament costs, travel to nationals and supplies', () => {
    const text = renderedText().toLowerCase()
    for (const need of ['team travel', 'tournament costs', 'entry fees', 'nationals', 'supplies']) {
      expect(text).toContain(need)
    }
  })

  it('shows the district wording, the payee and the memo line, verbatim and labelled', () => {
    render(<DonatePage />)
    const block = document.querySelector('[data-donate-instructions]') as HTMLElement
    const pairs = [...block.querySelectorAll('dt')].map((term) => [
      term.textContent,
      term.nextElementSibling?.textContent,
    ])
    expect(pairs).toContainEqual([copy.howToGive.payeeLabel, 'Whitefish Bay School District'])
    expect(pairs).toContainEqual([copy.howToGive.memoLineLabel, 'Debate'])
    expect(pairs).toContainEqual([
      copy.howToGive.mailToLabel,
      "Whitefish Bay High School's main office1200 East Fairmount Avenue, Whitefish Bay, WI 53217",
    ])
  })

  it('puts the check instructions in their own named band', () => {
    render(<DonatePage />)
    const band = document.getElementById(HOW_TO_GIVE_ID)
    expect(band?.getAttribute('aria-labelledby')).toBe(`${HOW_TO_GIVE_ID}-title`)
    expect(band?.querySelector('[data-donate-instructions]')).not.toBeNull()
  })

  it('states no dollar figure, in the file or on the page', () => {
    const amount = /\$\s?\d|\d\s?(?:dollars|USD)\b/i
    expect(donateSource).not.toMatch(amount)
    expect(renderedText()).not.toMatch(amount)
  })

  it('says nothing about tax', () => {
    expect(donateSource).not.toMatch(/\btax|deductib/i)
    expect(renderedText()).not.toMatch(/\btax|deductib/i)
  })

  it('says receipts come from the district, and never that the team issues one', () => {
    const receiptSentences = sentences(renderedText()).filter((sentence) => /receipt/i.test(sentence))
    expect(receiptSentences.length).toBeGreaterThan(0)
    expect(receiptSentences.some((sentence) => /come from the Whitefish Bay School District/.test(sentence))).toBe(true)
    for (const sentence of receiptSentences) {
      expect(sentence).not.toMatch(
        /\b(?:we|the team|coach(?:es)?|Coach Clark)\b[^.]*\b(?:issues?|sends?|gives?|provides?|writes?)\b[^.]*\breceipts?\b/i,
      )
    }
  })

  it('never offers to set a gift aside for one student', () => {
    expect(renderedText()).toMatch(/not set aside for any one student/)
  })

  it('writes none of its copy into the route or its components', () => {
    const directory = join(SITE, 'src/app/donate')
    const sources = readdirSync(directory).map((file) => readFileSync(join(directory, file), 'utf8'))
    const strings = [
      copy.page.title,
      copy.page.lead ?? '',
      ...Object.values(copy.howToGive),
      'Whitefish Bay School District',
      '1200 East Fairmount Avenue',
    ]
    for (const text of strings) {
      for (const source of sources) {
        expect(source).not.toContain(text)
      }
    }
  })
})

describe('the outbound link, for the day the district has a payment page', () => {
  const onlineGiving = { label: 'Give online', externalLinkNote: "opens the district's payment page" }

  it('is absent today', () => {
    render(<DonatePage />)
    expect(document.querySelectorAll('[data-donate-link]')).toHaveLength(0)
    expect(document.querySelectorAll('a[href^="http"]')).toHaveLength(0)
  })

  it('stays absent without an approved URL, even when the copy has words for it', () => {
    render(<DonatePageView config={config} copy={{ ...copy, onlineGiving }} />)
    expect(document.querySelectorAll('[data-donate-link]')).toHaveLength(0)
  })

  it('is one link to exactly the approved URL, labelled as leaving the team site', () => {
    render(<DonatePageView config={configWithUrl} copy={{ ...copy, onlineGiving }} />)
    const links = document.querySelectorAll('[data-donate-link]')
    expect(links).toHaveLength(1)
    const link = links[0] as HTMLAnchorElement
    expect(link.getAttribute('href')).toBe('https://payments.example.org/give/debate')
    expect(link.getAttribute('rel')).toBe('noopener noreferrer')
    expect(link.textContent).toBe("Give online (opens the district's payment page)")
  })

  it('fails the build when the config has a URL and the copy has no words for its link', () => {
    expect(() => assertCopyCoversConfig(copy, configWithUrl)).toThrow(ContentValidationError)
    expect(() => assertCopyCoversConfig({ ...copy, onlineGiving }, configWithUrl)).not.toThrow()
    expect(() => assertCopyCoversConfig(copy, config)).not.toThrow()
  })
})

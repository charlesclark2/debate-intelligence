import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { render } from '@testing-library/react'
import { createElement } from 'react'
import { afterEach, describe, expect, it } from 'vitest'

import DonatePage from '@/app/donate/page'
import type { DonationConfig } from '@/lib/donations'
import {
  DonationConfigError,
  configDisagreements,
  loadDonationConfig,
  parseDonationConfig,
} from '@/lib/donations'

import { checkDonatePage } from '../scripts/check-donate-page'

/**
 * The donate page's money rules (v1-e38-t02 acceptance criteria 2 and 3, as amended by the PM's
 * ruling 1 on v1-e38-t01, 2026-12-02): the reviewed config agrees with
 * docs/policies/donations.md word for word, and the post-build check refuses anything on the page
 * that could take money or send it anywhere but where the policy says.
 *
 * Both paths are tested: today's config, which has check instructions and no payment URL because
 * the district has no online account, and a fixture config with a URL, for the day it opens one.
 * Every refused fixture is an otherwise valid page with one thing wrong, and must be refused for
 * that one reason alone, so each fixture proves its own rule.
 *
 * The expected values below are written by hand from the policy, never read back from the config
 * (docs/process/working-agreements.md, agreement 6).
 */

const SITE = process.cwd()
const FIXTURES = join(SITE, 'tests/fixtures/donate')
const WITH_URL_SITE = join(FIXTURES, 'with-url/site')

const realPolicy = readFileSync(join(SITE, '../docs/policies/donations.md'), 'utf8')
const policyWithUrl = readFileSync(join(FIXTURES, 'with-url/docs/policies/donations.md'), 'utf8')

const todaysConfig = loadDonationConfig()
const configWithUrl = loadDonationConfig(WITH_URL_SITE)

function fixturePage(name: string): Document {
  const html = readFileSync(join(FIXTURES, 'pages', `${name}.html`), 'utf8')
  return new DOMParser().parseFromString(html, 'text/html')
}

function rulesBroken(document: Document, config: DonationConfig): string[] {
  return [...new Set(checkDonatePage(document, config).map((finding) => finding.rule))]
}

describe('site/config/donations.json', () => {
  it('holds the policy version and the check instructions exactly as docs/policies/donations.md gives them', () => {
    expect(todaysConfig).toEqual({
      policyVersion: '1.0',
      checkInstructions: {
        payee: 'Whitefish Bay School District',
        memoLine: 'Debate',
        deliveryRecipient: "Whitefish Bay High School's main office",
        deliveryAddress: '1200 East Fairmount Avenue, Whitefish Bay, WI 53217',
      },
    })
  })

  it('has no payment URL, because the district has no online account', () => {
    expect(todaysConfig.approvedUrl).toBeUndefined()
    expect(todaysConfig.approvedHost).toBeUndefined()
  })

  it('agrees with the approved policy', () => {
    expect(configDisagreements(todaysConfig, realPolicy)).toEqual([])
  })
})

describe('the config must be the policy, word for word', () => {
  const instructions = todaysConfig.checkInstructions

  it.each([
    ['payee', { ...instructions, payee: 'Whitefish Bay' }],
    ['payee', { ...instructions, payee: 'Whitefish Bay Debate Boosters' }],
    ['memoLine', { ...instructions, memoLine: 'Deb' }],
    ['memoLine', { ...instructions, memoLine: 'debate' }],
    ['memoLine', { ...instructions, memoLine: 'Debate team' }],
    ['deliveryAddress', { ...instructions, deliveryAddress: '1200 E. Fairmount Ave., Whitefish Bay, WI 53217' }],
    ['deliveryAddress', { ...instructions, deliveryAddress: '1200 East Fairmount Avenue' }],
    ['deliveryRecipient', { ...instructions, deliveryRecipient: 'Whitefish Bay High School' }],
    ['deliveryRecipient', { ...instructions, deliveryRecipient: "Whitefish Bay High School's main" }],
    ['deliveryRecipient', { ...instructions, deliveryRecipient: "High School's main office" }],
  ])('refuses a %s the policy does not give verbatim: %o', (field, changed) => {
    const problems = configDisagreements({ ...todaysConfig, checkInstructions: changed }, realPolicy)
    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain(`checkInstructions.${field}`)
  })

  it('refuses a policy version the policy is not at', () => {
    const problems = configDisagreements({ ...todaysConfig, policyVersion: '0.1' }, realPolicy)
    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain('policyVersion')
  })

  it('refuses a payment URL the approved policy does not record', () => {
    const problems = configDisagreements(
      {
        ...todaysConfig,
        approvedUrl: 'https://payments.example.org/give/debate',
        approvedHost: 'payments.example.org',
      },
      realPolicy,
    )
    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain('approvedUrl')
  })

  it('accepts a payment URL recorded in the District process section of the fixture policy', () => {
    expect(configWithUrl.approvedUrl).toBe('https://payments.example.org/give/debate')
    expect(configWithUrl.approvedHost).toBe('payments.example.org')
    expect(configDisagreements(configWithUrl, policyWithUrl)).toEqual([])
  })

  it('refuses a payment URL the policy mentions only outside its District process section', () => {
    const problems = configDisagreements(
      { ...configWithUrl, approvedUrl: 'https://payments.example.org/give/general-fund' },
      policyWithUrl,
    )
    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain('approvedUrl')
  })

  it('refuses a payment URL that is a longer address than the one recorded', () => {
    const problems = configDisagreements(
      { ...configWithUrl, approvedUrl: 'https://payments.example.org/give/debate/other' },
      policyWithUrl,
    )
    expect(problems).toHaveLength(1)
  })
})

describe('the config rules that need no policy', () => {
  const base = {
    policyVersion: '1.1',
    checkInstructions: todaysConfig.checkInstructions,
  }

  it.each([
    ['plain http', { approvedUrl: 'http://payments.example.org/give/debate', approvedHost: 'payments.example.org' }],
    ['credentials in the URL', { approvedUrl: 'https://team:secret@payments.example.org/give/debate', approvedHost: 'payments.example.org' }],
    ['a host that is not the URL\'s', { approvedUrl: 'https://payments.example.org/give/debate', approvedHost: 'example.org' }],
    ['a URL with no host', { approvedUrl: 'https://payments.example.org/give/debate' }],
    ['a host with no URL', { approvedHost: 'payments.example.org' }],
    ['a field the schema does not know', { donateUrl: 'https://payments.example.org/give/debate' }],
  ])('refuses %s', (_case, extra) => {
    expect(() => parseDonationConfig({ ...base, ...extra })).toThrow(DonationConfigError)
  })

  it('refuses check instructions with a field missing', () => {
    const withoutMemo: Partial<typeof todaysConfig.checkInstructions> = { ...todaysConfig.checkInstructions }
    delete withoutMemo.memoLine
    expect(() => parseDonationConfig({ ...base, checkInstructions: withoutMemo })).toThrow(
      DonationConfigError,
    )
  })

  it('accepts a URL whose host is approvedHost', () => {
    expect(
      parseDonationConfig({
        ...base,
        approvedUrl: 'https://payments.example.org/give/debate',
        approvedHost: 'payments.example.org',
      }).approvedUrl,
    ).toBe('https://payments.example.org/give/debate')
  })
})

/**
 * What the build itself does with a config that disagrees: loadDonationConfig is what the donate
 * route and the post-build check both call, so a throw here is a failed `pnpm build`.
 */
describe('loading a config that disagrees with the policy', () => {
  let scratch: string | null = null

  afterEach(() => {
    if (scratch) rmSync(scratch, { recursive: true, force: true })
    scratch = null
  })

  function siteWith(config: unknown): string {
    scratch = mkdtempSync(join(tmpdir(), 'donate-config-'))
    mkdirSync(join(scratch, 'site/config'), { recursive: true })
    mkdirSync(join(scratch, 'docs/policies'), { recursive: true })
    writeFileSync(join(scratch, 'docs/policies/donations.md'), realPolicy)
    writeFileSync(join(scratch, 'site/config/donations.json'), JSON.stringify(config))
    return join(scratch, 'site')
  }

  it('throws, naming the field, when the payee is not the policy\'s', () => {
    const site = siteWith({
      ...todaysConfig,
      checkInstructions: { ...todaysConfig.checkInstructions, payee: 'Whitefish Bay Debate Boosters' },
    })
    expect(() => loadDonationConfig(site)).toThrow(/checkInstructions\.payee/)
  })

  it('throws when the config carries a URL the policy does not record', () => {
    const site = siteWith({
      ...todaysConfig,
      approvedUrl: 'https://payments.example.org/give/debate',
      approvedHost: 'payments.example.org',
    })
    expect(() => loadDonationConfig(site)).toThrow(/approvedUrl/)
  })

  it('loads the same config unchanged', () => {
    expect(loadDonationConfig(siteWith(todaysConfig))).toEqual(todaysConfig)
  })
})

describe('the post-build check on the donate page', () => {
  it('accepts the real donate route, rendered', () => {
    render(createElement(DonatePage))
    expect(checkDonatePage(document, todaysConfig)).toEqual([])
  })

  it("accepts check instructions and no payment link under today's config", () => {
    expect(checkDonatePage(fixturePage('accepted-check-instructions'), todaysConfig)).toEqual([])
  })

  it('accepts the one marked link to exactly the approved URL under a config that has one', () => {
    expect(checkDonatePage(fixturePage('accepted-approved-link'), configWithUrl)).toEqual([])
  })

  it.each([
    ['refused-form', 'forbidden-element'],
    ['refused-input', 'forbidden-element'],
    ['refused-select', 'forbidden-element'],
    ['refused-textarea', 'forbidden-element'],
    ['refused-iframe', 'forbidden-element'],
    ['refused-third-party-script', 'third-party-script'],
    ['refused-card-autocomplete', 'card-autocomplete'],
    ['refused-donate-link-without-approved-url', 'donate-link-without-approved-url'],
    ['refused-payment-provider-link', 'payment-provider-link'],
    ['refused-missing-instructions', 'check-instructions-block'],
    ['refused-instructions-wrong-payee', 'check-instructions-value'],
  ])("refuses %s under today's config, for the rule %s alone", (name, rule) => {
    expect(rulesBroken(fixturePage(name), todaysConfig)).toEqual([rule])
  })

  it.each([
    ['refused-donate-link-not-approved-url', 'donate-link-not-approved-url'],
    ['refused-approved-host-other-link', 'approved-host-link-not-approved-url'],
    ['refused-two-donate-links', 'approved-link-count'],
    ['refused-missing-approved-link', 'approved-link-count'],
    ['refused-provider-link-beside-approved-link', 'payment-provider-link'],
  ])('refuses %s under a config with an approved URL, for the rule %s alone', (name, rule) => {
    expect(rulesBroken(fixturePage(name), configWithUrl)).toEqual([rule])
  })

  it("refuses the approved-link page under today's config: with no approved URL there is no link at all", () => {
    expect(rulesBroken(fixturePage('accepted-approved-link'), todaysConfig)).toEqual([
      'donate-link-without-approved-url',
    ])
  })

  /**
   * The element by its tag and its position among that tag's elements, never its attributes: an
   * address or an input's name is what somebody wrote, and this check prints in the build log
   * (Students 10; v1-e37-t18).
   */
  it('names the element and the rule in each finding', () => {
    const [finding] = checkDonatePage(fixturePage('refused-form'), todaysConfig)
    expect(finding?.rule).toBe('forbidden-element')
    expect(finding?.detail).toContain('the <form> element number 1 on the page')
    expect(finding?.detail).not.toContain('/donate/')
  })
})

import { existsSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

import type * as Donations from '../src/lib/donations'
import type { DonationConfig } from '../src/lib/donations'

/**
 * The post-build check on the donate page (v1-e38-t02).
 *
 *     pnpm --dir site build
 *
 * runs it as `postbuild`, after `next build` has written site/out/: so the deploy script, the
 * site job in CI (through site/scripts/build-export.mjs) and a plain build all run it, and any
 * finding fails the build. It reads out/donate/index.html, the file CloudFront serves, offline,
 * and checks it against site/config/donations.json, which it first checks against
 * docs/policies/donations.md (src/lib/donations.ts).
 *
 * The platform never handles money (docs/policies/website-publishing.md, Donations 1 to 3;
 * docs/policies/donations.md, Platform boundaries). So the page may hold:
 *
 *   - no form, input, select, textarea, iframe, frame, object or embed;
 *   - no script from another origin;
 *   - no cc-* autocomplete attribute, on anything;
 *   - no link to a payment provider, and no link to the approved payment host, other than the
 *     approved URL itself;
 *   - while the config has no approvedUrl, which is today: no link marked data-donate-link at all;
 *   - when it has one: exactly one link marked data-donate-link, to exactly that address;
 *   - and, always, exactly one block marked data-donate-instructions holding every one of the
 *     config's check instructions verbatim.
 *
 * Node runs this file directly, stripping its types, so it imports packages and node: modules
 * only. It loads src/lib/donations.ts by its full file name at run time; the type imports above
 * are erased. The rules are a plain function over a DOM Document, which tests/donate-page-guard.
 * test.ts calls with HTML fixtures, one per rule.
 */

export interface DonatePageFinding {
  /** Which rule, as a stable name the tests assert on. */
  rule: string
  /** What was found, naming the element, for the person fixing it. */
  detail: string
}

/** Elements that take input or embed another page: none belongs on a page that asks for money. */
export const FORBIDDEN_ELEMENTS = [
  'form',
  'input',
  'select',
  'textarea',
  'iframe',
  'frame',
  'object',
  'embed',
] as const

/**
 * Payment, school-payment and fundraising services. A link to one is refused unless it is the
 * approved URL exactly. Each covers its subdomains. The list is not what makes the page safe, the
 * element rules are; it catches the most likely way a payment link would be added by hand.
 */
export const PAYMENT_PROVIDER_DOMAINS = [
  'paypal.com',
  'paypal.me',
  'venmo.com',
  'cash.app',
  'stripe.com',
  'squareup.com',
  'square.link',
  'square.site',
  'zelle.com',
  'braintreegateway.com',
  'authorize.net',
  'gofundme.com',
  'givebutter.com',
  'donorbox.org',
  'zeffy.com',
  'classy.org',
  'givelively.org',
  'fundly.com',
  'kickstarter.com',
  'indiegogo.com',
  'donorschoose.org',
  'snapraise.com',
  '99pledges.com',
  'myschoolbucks.com',
  'revtrak.net',
  'schoolpay.com',
  'payschoolscentral.com',
  'k12paymentcenter.com',
  'schoolcashonline.com',
] as const

/** A stand-in origin for the team site, to resolve a page's relative links against. */
const SITE_ORIGIN = 'https://team-site.invalid'

/**
 * An element as a finding names it: its tag, and which of that tag it is on the page, counted in
 * the order the page has them. Never its attributes: a link's address, an input's name or a
 * script's source is whatever was written, a student's name or handle included, and this check
 * prints in the build log (docs/policies/website-publishing.md, Students 10; v1-e37-t18).
 */
function describeElement(element: Element): string {
  const tag = element.tagName.toLowerCase()
  const position = [...element.ownerDocument.getElementsByTagName(tag)].indexOf(element) + 1
  return `the <${tag}> element number ${position} on the page`
}

function resolvedUrl(value: string): URL | null {
  try {
    return new URL(value, SITE_ORIGIN)
  } catch {
    return null
  }
}

/** True when `host` is `domain` or one of its subdomains. */
function isOnDomain(host: string, domain: string): boolean {
  return host === domain || host.endsWith(`.${domain}`)
}

function normalisedText(element: Element): string {
  return (element.textContent ?? '').replace(/\s+/g, ' ')
}

export function checkDonatePage(document: Document, config: DonationConfig): DonatePageFinding[] {
  const findings: DonatePageFinding[] = []
  const { approvedUrl, approvedHost } = config

  for (const element of document.querySelectorAll(FORBIDDEN_ELEMENTS.join(','))) {
    findings.push({
      rule: 'forbidden-element',
      detail: `${describeElement(element)}: the donate page takes no input and embeds nothing (website-publishing.md, Donations 1).`,
    })
  }

  for (const element of document.querySelectorAll('script[src], link[href][as="script"], link[href][rel~="modulepreload"]')) {
    const source = element.getAttribute('src') ?? element.getAttribute('href') ?? ''
    const url = resolvedUrl(source)
    if (url === null || url.origin !== SITE_ORIGIN) {
      findings.push({
        rule: 'third-party-script',
        detail: `${describeElement(element)}: a script from another origin (website-publishing.md, Donations 1).`,
      })
    }
  }

  for (const element of document.querySelectorAll('[autocomplete]')) {
    const tokens = (element.getAttribute('autocomplete') ?? '').toLowerCase().split(/\s+/)
    if (tokens.some((token) => token.startsWith('cc-'))) {
      findings.push({
        rule: 'card-autocomplete',
        detail: `${describeElement(element)}: a card-number autocomplete hint (website-publishing.md, Donations 1).`,
      })
    }
  }

  const donateLinks = [...document.querySelectorAll('[data-donate-link]')]
  for (const element of donateLinks) {
    const href = element.getAttribute('href')
    if (approvedUrl === undefined) {
      findings.push({
        rule: 'donate-link-without-approved-url',
        detail:
          `${describeElement(element)}: a link marked data-donate-link, but site/config/donations.json ` +
          'has no approved payment URL, so the page has no outbound donation link at all ' +
          '(donations.md, Platform boundaries 1).',
      })
    } else if (href !== approvedUrl) {
      findings.push({
        rule: 'donate-link-not-approved-url',
        detail: `${describeElement(element)}: the donate link must go to exactly ${approvedUrl}.`,
      })
    }
  }

  if (approvedUrl !== undefined && donateLinks.length !== 1) {
    findings.push({
      rule: 'approved-link-count',
      detail:
        `the page has ${donateLinks.length} links marked data-donate-link; with an approved URL it ` +
        'has exactly one, to that URL.',
    })
  }

  for (const element of document.querySelectorAll('a[href], area[href]')) {
    if (element.hasAttribute('data-donate-link')) {
      continue
    }
    const href = element.getAttribute('href') ?? ''
    const url = resolvedUrl(href)
    if (url === null || href === approvedUrl) {
      continue
    }
    const host = url.hostname.toLowerCase()
    if (approvedHost !== undefined && isOnDomain(host, approvedHost.toLowerCase())) {
      findings.push({
        rule: 'approved-host-link-not-approved-url',
        detail: `${describeElement(element)}: a link to ${approvedHost} that is not exactly ${approvedUrl}.`,
      })
      continue
    }
    const provider = PAYMENT_PROVIDER_DOMAINS.find((domain) => isOnDomain(host, domain))
    if (provider !== undefined) {
      findings.push({
        rule: 'payment-provider-link',
        detail:
          `${describeElement(element)}: a link to ${provider}, which is not the approved payment ` +
          'URL (website-publishing.md, Donations 2 and 3).',
      })
    }
  }

  const blocks = [...document.querySelectorAll('[data-donate-instructions]')]
  if (blocks.length !== 1) {
    findings.push({
      rule: 'check-instructions-block',
      detail:
        `the page has ${blocks.length} blocks marked data-donate-instructions; it has exactly one, ` +
        'holding the check instructions from site/config/donations.json.',
    })
  } else {
    const text = normalisedText(blocks[0] as Element)
    const instructions = config.checkInstructions
    for (const [field, value] of Object.entries(instructions)) {
      if (!text.includes(value.replace(/\s+/g, ' '))) {
        findings.push({
          rule: 'check-instructions-value',
          detail: `the check instructions do not show checkInstructions.${field} exactly as the config gives it.`,
        })
      }
    }
  }

  return findings
}

/** The built page and the config, checked; returns the process exit code. */
async function main(): Promise<number> {
  const siteDirectory = fileURLToPath(new URL('..', import.meta.url))
  const donations = (await import(
    new URL('../src/lib/donations.ts', import.meta.url).href
  )) as typeof Donations

  let config: DonationConfig
  try {
    config = donations.loadDonationConfig(siteDirectory)
  } catch (error) {
    console.error(`donate page check: ${(error as Error).message}`)
    return 1
  }

  const pagePath = join(siteDirectory, 'out', 'donate', 'index.html')
  if (!existsSync(pagePath)) {
    console.error(`donate page check: ${pagePath} is missing after the build.`)
    return 1
  }
  const { JSDOM } = await import('jsdom')
  const document = new JSDOM(readFileSync(pagePath, 'utf8')).window.document
  const findings = checkDonatePage(document, config)
  if (findings.length > 0) {
    console.error('donate page check: out/donate/index.html cannot be published:')
    for (const finding of findings) {
      console.error(`  [${finding.rule}] ${finding.detail}`)
    }
    return 1
  }
  const link = config.approvedUrl === undefined ? 'no payment link' : `one link, to ${config.approvedUrl}`
  console.log(
    `donate page check: passed (policy ${config.policyVersion}, check instructions shown verbatim, ${link}).`,
  )
  return 0
}

const invokedPath = process.argv[1]
if (invokedPath !== undefined && import.meta.url === pathToFileURL(resolve(invokedPath)).href) {
  process.exitCode = await main()
}

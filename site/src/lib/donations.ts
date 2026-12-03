import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import { z } from 'zod'

/**
 * Where a gift goes, as the donate page (v1-e38-t02) is allowed to say it.
 *
 * site/config/donations.json is not content. A coach edits the words on the donate page in
 * content/pages/donate.md; nobody edits this file without changing docs/policies/donations.md
 * first, in the same pull request, with Charlie's re-approval (that policy's Review and change
 * control). So editing page copy cannot change where money goes
 * (docs/policies/website-publishing.md, Donations 3).
 *
 * Today the district has no online account for gifts (donations.md, question 1), so the file
 * holds the check instructions and no payment URL. `approvedUrl` and `approvedHost` stay in the
 * schema, optional and absent, for the day the district opens one; the rules for them hold already
 * and are tested against a fixture config.
 *
 * Every rule here fails the build in every environment, not only in prod: the dev preview is
 * public too, and a wrong payee is not a gap to review later.
 *
 * This module is also loaded by site/scripts/check-donate-page.ts, which Node runs directly with
 * its type stripping after `next build`. So it imports packages and node: modules only, never
 * another file of this site, and uses no TypeScript that Node cannot strip.
 */

/**
 * What a config JSON.parse cannot read is told: where the parser stopped, when its message says,
 * never the message itself, which quotes the file (v1-e37-t18). The same rule as
 * src/lib/source-position.ts's placeOfParseError, written here because this module imports no
 * other file of the site.
 */
function unreadableJson(error: unknown, source: string): string {
  const message = error instanceof Error ? error.message : ''
  const lineAndColumn = /\(line (\d+) column (\d+)\)/.exec(message)
  if (lineAndColumn) {
    return `is not valid JSON at line ${lineAndColumn[1]}, column ${lineAndColumn[2]}`
  }
  const position = /at position (\d+)/.exec(message)
  if (position) {
    const before = source.slice(0, Number(position[1]))
    const column = before.length - before.lastIndexOf('\n')
    return `is not valid JSON at line ${before.split('\n').length}, column ${column}`
  }
  return 'is not valid JSON'
}

/** The policy this file must agree with, from the site directory. */
export const DONATIONS_POLICY_PATH = '../docs/policies/donations.md'

/** The reviewed config, from the site directory. */
export const DONATION_CONFIG_PATH = 'config/donations.json'

/** The policy section that is "the only source the donate page's configuration may use". */
const DISTRICT_PROCESS_HEADING = '## District process'

/** An https address with no credentials in it, which is all a payment link may ever be. */
function isCredentialFreeHttps(value: string): boolean {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && url.username === '' && url.password === ''
  } catch {
    return false
  }
}

export const checkInstructionsSchema = z
  .object({
    /** Who the check is made payable to: the district's own words, verbatim. */
    payee: z.string().min(1),
    /** What goes on the memo line so the gift reaches the debate account: verbatim. */
    memoLine: z.string().min(1),
    /** Who the envelope is addressed to, as the policy describes it. */
    deliveryRecipient: z.string().min(1),
    /** The mailing address, as one line, exactly as the policy gives it. */
    deliveryAddress: z.string().min(1),
  })
  .strict()

export const donationConfigSchema = z
  .object({
    /** The version of docs/policies/donations.md this file was written from. */
    policyVersion: z.string().regex(/^\d+\.\d+$/, 'policyVersion must be a version such as "1.0"'),
    checkInstructions: checkInstructionsSchema,
    /** The district's online payment page. Absent while the district has none. */
    approvedUrl: z
      .string()
      .refine(isCredentialFreeHttps, 'approvedUrl must be an https address with no credentials')
      .optional(),
    /** approvedUrl's host, written out so a reviewer sees where the link goes. */
    approvedHost: z.string().min(1).optional(),
  })
  .strict()

export type CheckInstructions = z.infer<typeof checkInstructionsSchema>
export type DonationConfig = z.infer<typeof donationConfigSchema>

/** Thrown when the config is malformed or disagrees with the approved policy. */
export class DonationConfigError extends Error {
  readonly problems: string[]

  constructor(problems: string[]) {
    super(
      `site/${DONATION_CONFIG_PATH} cannot be used (docs/policies/donations.md, District process; ` +
        `docs/policies/website-publishing.md, Donations 3):\n${problems.map((problem) => `  - ${problem}`).join('\n')}`,
    )
    this.name = 'DonationConfigError'
    this.problems = problems
  }
}

/**
 * The config's own rules, before the policy is read: the schema, then the URL and its host. A URL
 * and a host come as a pair, and the host must be the URL's, so the address a reviewer reads in
 * approvedHost is the one the link really goes to.
 */
export function parseDonationConfig(data: unknown): DonationConfig {
  const result = donationConfigSchema.safeParse(data)
  if (!result.success) {
    // A key the schema does not know is not quoted, since Zod's message repeats it: a key is
    // whatever somebody typed (Students 10; v1-e37-t18).
    throw new DonationConfigError(
      result.error.issues.map(
        (issue) =>
          `${issue.path.join('.') || '(root)'}: ` +
          (issue.code === 'unrecognized_keys' ? 'has a field it does not have' : issue.message),
      ),
    )
  }
  const config = result.data
  const { approvedUrl, approvedHost } = config
  if ((approvedUrl === undefined) !== (approvedHost === undefined)) {
    throw new DonationConfigError([
      'approvedUrl and approvedHost come together: give both, or neither while the district has ' +
        'no online account.',
    ])
  }
  if (approvedUrl !== undefined && new URL(approvedUrl).hostname !== approvedHost) {
    throw new DonationConfigError([
      `approvedHost is "${approvedHost}", but approvedUrl goes to "${new URL(approvedUrl).hostname}".`,
    ])
  }
  return config
}

/** The text of one `## ` section of a Markdown document, without its heading, or null. */
function markdownSection(markdown: string, heading: string): string | null {
  const lines = markdown.split('\n')
  const start = lines.findIndex((line) => line.trim() === heading)
  if (start < 0) {
    return null
  }
  const rest = lines.slice(start + 1)
  const end = rest.findIndex((line) => line.startsWith('## '))
  return (end < 0 ? rest : rest.slice(0, end)).join('\n')
}

/** Every inline code span in a piece of Markdown, which is how the policy marks an exact value. */
function codeSpans(markdown: string): Set<string> {
  return new Set([...markdown.matchAll(/`([^`\n]+)`/g)].map((match) => match[1] ?? ''))
}

/** The policy's version, from the first row of its header table. */
export function policyVersionOf(policy: string): string | null {
  return /^\|\s*Policy version\s*\|\s*([^|\s]+)\s*\|/m.exec(policy)?.[1] ?? null
}

/**
 * Every way the config disagrees with docs/policies/donations.md, or an empty list.
 *
 * "Verbatim" is checked strictly enough to mean it. The policy writes each exact value, the payee,
 * the memo line and the address, as a code span in its District process section, and says the page
 * shows them "exactly as written above"; so each config value must be one of those code spans,
 * whole. A substring test would pass a memo line of "Deb", or a payee of "Whitefish Bay", both of
 * which are somewhere in the policy. The recipient is prose in the policy, on the line that gives
 * the address: "Mail to Whitefish Bay High School's main office: `1200 East ...`". So the recipient
 * must be the whole of the text between "Mail to" and an address in code, which a recipient cut
 * short at either end is not. Should the policy reword that line, the build fails until this is
 * updated: it fails closed.
 *
 * A payment URL, when there is one, must be recorded in the same section, as a code span, an
 * autolink or a link target, because that section is where the policy says a URL is recorded
 * before the page may use it (donations.md, Platform boundaries 1).
 */
export function configDisagreements(config: DonationConfig, policy: string): string[] {
  const problems: string[] = []

  const version = policyVersionOf(policy)
  if (version !== config.policyVersion) {
    problems.push(
      `policyVersion is "${config.policyVersion}", but docs/policies/donations.md is version ` +
        `"${version ?? 'unknown'}". Re-read the policy and update the config with it.`,
    )
  }

  const section = markdownSection(policy, DISTRICT_PROCESS_HEADING)
  if (section === null) {
    problems.push(`docs/policies/donations.md has no "${DISTRICT_PROCESS_HEADING}" section to check against.`)
    return problems
  }
  const exactValues = codeSpans(section)
  const instructions = config.checkInstructions

  for (const [field, value] of [
    ['payee', instructions.payee],
    ['memoLine', instructions.memoLine],
    ['deliveryAddress', instructions.deliveryAddress],
  ] as const) {
    // Named by the field, never quoted (v1-e37-t18): the post-build check prints these too, and
    // a message that names what it found is a habit that ends with a name in a build log.
    if (!exactValues.has(value)) {
      problems.push(
        `checkInstructions.${field} is not written, exactly and whole, in the District ` +
          'process section of docs/policies/donations.md.',
      )
    }
  }

  const deliveryLines = [...section.matchAll(/Mail to ([^`|\n]+?):\s*`[^`\n]+`/g)]
  if (!deliveryLines.some((line) => line[1] === instructions.deliveryRecipient)) {
    problems.push(
      'checkInstructions.deliveryRecipient is not the whole ' +
        'of what the District process section of docs/policies/donations.md says to mail the ' +
        'check to ("Mail to <recipient>: `<address>`").',
    )
  }

  if (config.approvedUrl !== undefined) {
    const url = config.approvedUrl
    const recorded = exactValues.has(url) || section.includes(`<${url}>`) || section.includes(`](${url})`)
    if (!recorded) {
      problems.push(
        `approvedUrl "${url}" is not recorded in the District process section of ` +
          'docs/policies/donations.md. A payment URL is used only once the policy records it.',
      )
    }
  }

  return problems
}

/**
 * The config, validated and checked against the approved policy, or a DonationConfigError naming
 * every problem. Read at build time by the donate route and by the post-build check.
 */
export function loadDonationConfig(siteDirectory: string = process.cwd()): DonationConfig {
  const configPath = join(siteDirectory, DONATION_CONFIG_PATH)
  const policyPath = join(siteDirectory, DONATIONS_POLICY_PATH)
  if (!existsSync(configPath)) {
    throw new DonationConfigError(['the file is missing.'])
  }
  if (!existsSync(policyPath)) {
    throw new DonationConfigError(['docs/policies/donations.md is missing, so nothing can be checked.'])
  }
  let data: unknown
  const source = readFileSync(configPath, 'utf8')
  try {
    data = JSON.parse(source)
  } catch (error) {
    // Where the parser stopped, never Node's message, which quotes the file (v1-e37-t18).
    throw new DonationConfigError([`it ${unreadableJson(error, source)}.`])
  }
  const config = parseDonationConfig(data)
  const problems = configDisagreements(config, readFileSync(policyPath, 'utf8'))
  if (problems.length > 0) {
    throw new DonationConfigError(problems)
  }
  return config
}

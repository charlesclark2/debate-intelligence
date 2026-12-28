import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'

import matter from 'gray-matter'
import { marked } from 'marked'
import { z } from 'zod'

import { describePlace, offsetOfText, placeAt, placeOfKey, placeOfParseError, placeOfText } from './source-position'

/**
 * The typed content loader.
 *
 * Every word of copy on this site lives in site/content/ as Markdown with YAML front matter (or,
 * for site-wide strings, as YAML); no page component holds copy of its own. The loader runs at
 * build time only, validates each file against a schema, and throws with the offending file name
 * so `pnpm --dir site build` fails loudly rather than shipping a page with a missing title.
 *
 * It also enforces the two house-style rules the team writes by, because the audience is parents
 * and students new to debate:
 *   - no em dashes in body copy;
 *   - every acronym in ACRONYM_EXPANSIONS is spelled out somewhere on the page that uses it.
 */

/** The page whose copy renders at the site root rather than at /<slug>/. */
export const HOME_SLUG = 'home'

/** The parent FAQ, composed from content/faq.yaml by src/app/faq/page.tsx. */
export const FAQ_SLUG = 'faq'

/** The events page, composed from content/events.yaml by src/app/events/page.tsx. */
export const EVENTS_SLUG = 'events'

/** The tournament schedule, composed from content/tournaments.yaml by src/app/schedule/page.tsx. */
export const SCHEDULE_SLUG = 'schedule'

/** The season's results, composed from content/results.yaml by src/app/results/page.tsx. */
export const RESULTS_SLUG = 'results'

/**
 * The announcements list, composed from content/announcements/ by src/app/news/page.tsx; each
 * announcement has a page of its own under it (v1-e37-t03).
 */
export const NEWS_SLUG = 'news'

/**
 * The donate page (v1-e38-t02), composed by src/app/donate/page.tsx: its words come from
 * content/pages/donate.md and the check instructions from site/config/donations.json, which is
 * reviewed config rather than copy.
 */
export const DONATE_SLUG = 'donate'

/**
 * Pages that are composed by a route module of their own rather than rendered as one run of
 * Markdown by src/app/[slug]/page.tsx.
 *
 * A composed page still has a file in content/pages/, which is what gives it a title, a
 * description, a place in the navigation and a lead paragraph; what it does not have is a body
 * that can simply be poured into a column. Its structure lives in a YAML file beside it and its
 * route module decides where each field goes.
 *
 * The generic [slug] route must not also generate these slugs: a static segment and a dynamic one
 * claiming the same path is a build error, not a silent preference.
 */
export const COMPOSED_SLUGS: readonly string[] = [
  HOME_SLUG,
  FAQ_SLUG,
  EVENTS_SLUG,
  SCHEDULE_SLUG,
  RESULTS_SLUG,
  NEWS_SLUG,
  DONATE_SLUG,
]

/**
 * Acronyms a parent or a new student cannot be expected to know. If a page uses one, the page
 * must also contain the expansion. Checked at build time; see site/README.md.
 */
export const ACRONYM_EXPANSIONS: ReadonlyMap<string, string> = new Map([
  ['NSDA', 'National Speech and Debate Association'],
  ['NCFL', 'National Catholic Forensic League'],
  ['TOC', 'Tournament of Champions'],
  ['LD', 'Lincoln-Douglas'],
  ['PF', 'Public Forum'],
  ['WDCA', 'Wisconsin Debate Coaches Association'],
])

/**
 * A fact only Charlie can supply, written into the copy as `[[TBD]]` or `[[TBD: what is needed]]`.
 *
 * The marker renders as a visible "TBD" so a dev preview shows exactly where the gaps are, and
 * `src/lib/publishing-policy.ts` fails a prod build while any of them remain. That is the build
 * guard the task spec asks for: nobody has to remember that the room number was never filled in.
 */
export const PLACEHOLDER_PATTERN = /\[\[TBD(?::\s*([^\]]*))?\]\]/g

/** The notes attached to every placeholder marker in a string, in the order they appear. */
export function findPlaceholders(text: string): string[] {
  return [...text.matchAll(PLACEHOLDER_PATTERN)].map((match) => match[1]?.trim() ?? '')
}

/**
 * Every placeholder marker in `copy`, described by where it is in `source`, the file the copy was
 * read from: "a [[TBD]] marker at line 12, column 5". Never by the note written beside it. The
 * guard prints these in every build, a marker's note is not published (it renders as the TBD
 * badge), so nothing else reads it, and a note can hold anything, a student's name included: a
 * build log carries none (docs/policies/website-publishing.md, Students 10; v1-e37-t18).
 *
 * Each marker is looked for after the one before it, so two markers with the same words are told
 * apart; one the build cannot find in the source (a YAML value folded mid-marker, say) is "a
 * [[TBD]] marker" with no place, and the file is still named.
 */
export function placeholderPlaces(copy: string, source: string, from = 0): string[] {
  let next = from
  return [...copy.matchAll(PLACEHOLDER_PATTERN)].map((match) => {
    let offset = offsetOfText(source, match[0], next)
    if (offset < 0) {
      offset = offsetOfText(source, match[0])
    }
    if (offset < 0) {
      return 'a [[TBD]] marker'
    }
    next = offset + match[0].length
    return `a [[TBD]] marker at ${describePlace(placeAt(source, offset))}`
  })
}

function renderPlaceholders(text: string): string {
  return text.replace(PLACEHOLDER_PATTERN, '<span class="placeholder">TBD</span>')
}

/**
 * The at-a-glance block: the handful of facts a visitor came for, as labels and values, before
 * any of the prose that explains them.
 *
 * Two to six items. Below two it is not a summary of anything, and past six a reader is back to
 * reading rather than glancing, which is the failure this whole task exists to fix. The loader
 * enforces the range so the rule lives with the content rather than in a reviewer's head.
 *
 * Values are inline Markdown, so an email address or a link inside one behaves as it does
 * anywhere else in content/, and an unfilled [[TBD]] shows as the placeholder badge.
 */
export const atAGlanceSchema = z.object({
  title: z.string().min(1),
  items: z
    .array(z.object({ label: z.string().min(1), value: z.string().min(1) }))
    .min(2, 'an at-a-glance block with one item is not a summary')
    .max(6, 'past six items a reader is reading again rather than glancing'),
})

export const pageFrontMatterSchema = z.object({
  title: z.string().min(1, 'title must not be empty'),
  description: z.string().min(1, 'description must not be empty'),
  /** The one paragraph under the page title, before the at-a-glance block. */
  lead: z.string().min(1).optional(),
  atAGlance: atAGlanceSchema.optional(),
  navLabel: z.string().min(1).optional(),
  navOrder: z.number().int().nonnegative().optional(),
  /**
   * Keeps a page out of the primary navigation whatever content/site.yaml says. The list in
   * site.yaml decides what is in the nav; this is the page's own veto, for a page that should
   * never be put there by a later edit. Listing an opted-out page in primaryNavigation fails the
   * build rather than quietly picking a winner.
   */
  excludeFromNavigation: z.boolean().optional(),
  openGraphImage: z.string().min(1).optional(),
  draft: z.boolean().optional(),
})

/** One coach or team address. The site publishes no other kind of address. */
export const contactEmailSchema = z.object({
  address: z.string().min(1).regex(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, 'must be an email address'),
  name: z.string().min(1),
  role: z.string().min(1),
})

/**
 * The team's Instagram account, linked from the footer of every page and from the contact page
 * (v1-e37-t07). Only an account address on www.instagram.com is accepted: the link is a plain way
 * out to the team's profile, never a post, an embed or another site's copy of it. The note is
 * shown beside the label and has to name Instagram, so the link says where it goes.
 */
export const instagramLinkSchema = z.object({
  address: z
    .string()
    .regex(
      /^https:\/\/www\.instagram\.com\/[A-Za-z0-9._]{1,30}\/$/,
      'must be an Instagram account address, https://www.instagram.com/<handle>/',
    ),
  label: z.string().min(1),
  externalLinkNote: z
    .string()
    .min(1)
    .refine((value) => /instagram/i.test(value), 'must say that the link opens Instagram'),
  /** The heading over the link on the contact page. */
  contactHeading: z.string().min(1),
})

export type InstagramLinkSettings = z.infer<typeof instagramLinkSchema>

/** One of the team's own hosts, whole: https, a name under wfbdebate.com, and nothing after it. */
const teamHostAddress = z
  .string()
  .regex(
    /^https:\/\/(?:[a-z0-9-]+\.)+wfbdebate\.com\/$/,
    "must be the whole address of one of the team's own hosts, https://<name>.wfbdebate.com/",
  )

/**
 * The Debater login link to the tub (v1-e37-t19): whether the footer has it (v1-e37-t21), its words,
 * and its address in each environment. src/lib/feature-flags.ts decides whether a build has it, from
 * the switch and the command. The note is shown beside the label and has to say who the link is for,
 * because everyone else who reads the site has no account.
 *
 * scripts/site_deploy.sh reads the switch too, to say what a deploy will do. It accepts one line,
 * `  showInFooter: true` or `false`, and refuses the deploy on anything else.
 */
export const debaterLoginSchema = z.object({
  showInFooter: z.boolean('must be true or false, with no quotation marks'),
  label: z.string().min(1),
  note: z
    .string()
    .min(1)
    .refine((value) => /team members/i.test(value), 'must say that the link is for team members'),
  addresses: z.object({ dev: teamHostAddress, prod: teamHostAddress }),
})

export type DebaterLoginSettings = z.infer<typeof debaterLoginSchema>

export const siteSettingsSchema = z.object({
  name: z.string().min(1),
  shortName: z.string().min(1),
  tagline: z.string().min(1),
  footerNote: z.string().min(1),
  logoAlternativeText: z.string().min(1),
  navigationLabel: z.string().min(1),
  /** Names the footer's list of utility links for a screen reader moving between landmarks. */
  footerNavigationLabel: z.string().min(1),
  /** The ordered slugs in the header navigation. See the comment in content/site.yaml. */
  primaryNavigation: z
    .array(z.string().min(1))
    .min(1, 'the site needs at least one page in its navigation'),
  /**
   * Slugs the footer carries even when the header carries them too. See the comment in
   * content/site.yaml. Optional, so a site whose footer is only "everything not in the header"
   * says nothing.
   */
  alwaysInFooter: z.array(z.string().min(1)).default([]),
  skipLinkLabel: z.string().min(1),
  contactEmails: z.array(contactEmailSchema).min(1),
  instagram: instagramLinkSchema,
  debaterLogin: debaterLoginSchema,
})

/**
 * The structured parts of the home page, in content/home.yaml.
 *
 * The home page is the one page that is laid out rather than read straight through, so its
 * headings, panel facts, card labels and links are data rather than Markdown. The prose on it is
 * still content/pages/home.md; this schema covers everything around that prose.
 *
 * `.min(3).max(5)` on the entry-point cards is the acceptance criterion for v1-e36-t06 written
 * as a schema: a sixth card fails the build rather than quietly making the row unscannable.
 */

/** A link out of a panel or a card. Internal only: see `internalHref`. */
const internalHref = z
  .string()
  .min(1)
  .refine(
    (value) => value.startsWith('/') || value.startsWith('#'),
    'must point inside this site, so start with "/" or "#"',
  )

/**
 * A link out of this site, which only a source citation may carry. https only: a parent following
 * a citation should never be sent to a page that can be read or rewritten on the way.
 */
const externalHttpsHref = z
  .string()
  .min(1)
  .refine((value) => /^https:\/\/[^\s/]+/.test(value), 'an external source link must start with "https://"')

/** A string that is nothing but a placeholder marker, such as `[[TBD: source]]`. */
const PLACEHOLDER_ONLY_PATTERN = /^\[\[TBD(?::\s*[^\]]*)?\]\]$/

/**
 * The source behind one academic-case claim: who published it, where, when, and what they
 * measured. Every field is shown on the page in the claim's source line, so a parent can see what
 * a figure rests on without leaving the page, and look it up if they want to.
 */
export const claimSourceSchema = z.object({
  authors: z.string().min(1),
  publication: z.string().min(1),
  year: z.number().int().min(1900).max(2100),
  measured: z.string().min(1),
  href: externalHttpsHref.optional(),
})

/**
 * A claim's source, or, while Charlie has not supplied one, the `[[TBD: source]]` marker in its
 * place. The key itself is never optional: a claim with no `source` at all fails the build, and
 * a claim still waiting on one says so out loud, shows as a TBD badge in a dev preview and fails
 * a prod build naming the claim (src/lib/publishing-policy.ts). There is no third state in which
 * a research claim reaches the page with nothing under it.
 */
export const claimSourceOrMarkerSchema = z.union(
  [
    z
      .string()
      .regex(
        PLACEHOLDER_ONLY_PATTERN,
        'a source written as text must be the [[TBD: source]] marker; a real source is an object',
      ),
    claimSourceSchema,
  ],
  {
    error: (issue) => {
      if (issue.input === undefined) {
        return 'every claim needs a source (authors, publication, year, measured), or [[TBD: source]] until one is supplied'
      }
      // An object that is not a whole source: say which fields it is missing, rather than the
      // union's "Invalid input", which would leave Charlie to guess.
      const attempt = claimSourceSchema.safeParse(issue.input)
      const detail = attempt.success ? '' : ` (${formatIssues(attempt.error)})`
      return `a source needs authors, publication, year and measured${detail}`
    },
  },
)

export const academicCaseClaimSchema = z.object({
  title: z.string().min(1),
  body: z.string().min(1),
  source: claimSourceOrMarkerSchema,
})

export const homeActionSchema = z.object({
  label: z.string().min(1),
  href: internalHref,
})

export const homeContentSchema = z.object({
  hero: z.object({
    lead: z.string().min(1),
    action: homeActionSchema,
  }),
  /**
   * The panel directly under the hero: a pointer to the season's tournament schedule. It names no
   * date and no tournament of its own, so it is right whenever the site was last built; the dates
   * live on /schedule/, from content/tournaments.yaml. (Until v1-e37-t02 this panel announced the
   * October 1 parent information session.)
   */
  seasonSchedule: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    action: homeActionSchema,
  }),
  /**
   * The season's three newest results, under the email-updates band, linking to /results/
   * (v1-e37-t06). The results themselves come from content/results.yaml; this is only the words
   * around them. The panel is left out of the page while the season has no result yet.
   */
  recentResults: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    action: homeActionSchema,
  }),
  /**
   * The pinned and newest announcements, linking to /news/ (v1-e37-t03). The announcements are
   * files in content/announcements/; this is only the words around them. The band is left out of
   * the page while no announcement is published.
   */
  announcements: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    action: homeActionSchema,
  }),
  entryPoints: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    cards: z
      .array(
        z.object({
          title: z.string().min(1),
          body: z.string().min(1),
          actionLabel: z.string().min(1),
          href: internalHref,
        }),
      )
      .min(3, 'the home page needs at least three entry points')
      .max(5, 'more than five entry points stops being scannable'),
  }),
  prose: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
  }),
  whatDebateBuilds: z.object({
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    claims: z.array(z.object({ title: z.string().min(1), body: z.string().min(1) })).min(1),
  }),
  /**
   * What published research found, for the parent who asks whether a season is good for a
   * student academically (v1-e36-t09). Three to five claims at most on the page; the approved
   * set is in docs/data/academic-case-sources.md. `externalLinkNote` is required as soon as one
   * source links out, because a link that leaves the team site has to say so.
   */
  academicCase: z
    .object({
      eyebrow: z.string().min(1),
      title: z.string().min(1),
      intro: z.string().min(1),
      sourceLabel: z.string().min(1),
      externalLinkNote: z.string().min(1).optional(),
      claims: z
        .array(academicCaseClaimSchema)
        .min(1, 'the academic case needs at least one claim')
        .max(5, 'more than five claims stops being scannable'),
    })
    .refine(
      (section) =>
        section.externalLinkNote !== undefined ||
        section.claims.every((claim) => typeof claim.source === 'string' || !claim.source.href),
      'a source links to another site, so externalLinkNote must say that the link leaves the team site',
    ),
})

export type HomeAction = z.infer<typeof homeActionSchema>
export type ClaimSource = z.infer<typeof claimSourceSchema>
export type AcademicCaseClaim = z.infer<typeof academicCaseClaimSchema>
export type HomeContent = z.infer<typeof homeContentSchema>

export type PageFrontMatter = z.infer<typeof pageFrontMatterSchema>
export type ContactEmail = z.infer<typeof contactEmailSchema>
export type SiteSettings = z.infer<typeof siteSettingsSchema>

export interface AtAGlanceItem {
  label: string
  /** The value as written in the front matter. */
  value: string
  /** The same value as inline HTML, so a link or an address inside it works. */
  valueHtml: string
}

export interface AtAGlance {
  title: string
  items: AtAGlanceItem[]
}

export interface ContentPage {
  /** File stem, e.g. `join` for content/pages/join.md. */
  slug: string
  /** The exported route, always with a trailing slash: `/` for home, `/join/` otherwise. */
  route: string
  /** Path relative to site/, used in error messages. */
  filePath: string
  /**
   * The text of that file, as it was read, so a finding can say where in it something is, by line
   * and column, without printing it: a build log carries no student name
   * (docs/policies/website-publishing.md, Students 10; v1-e37-t18). For a page whose copy comes
   * from more than one file (a result's line names its tournament from the schedule), the file
   * filePath names; text from another file is reported with no place.
   */
  source: string
  title: string
  description: string
  /** The paragraph under the title, when the page opens with one. */
  lead?: string
  /** The summary block between the lead and the detail, when the page has one. */
  atAGlance?: AtAGlance
  navLabel: string
  navOrder: number
  /** True when the page's own front matter keeps it out of the primary navigation. */
  excludeFromNavigation: boolean
  openGraphImage?: string
  draft: boolean
  /**
   * The season the page's copy is from, for an item that has one: an announcement's by its date, a
   * result's by its file's season. Its names are checked against that season's consent, or the
   * current season's when that is earlier (consentSeasonFor in src/lib/media-consent.ts, the
   * coach's ruling of 2026-12-03). Left out, as for every ordinary page, it is the current season.
   */
  consentSeason?: string
  /** Markdown body rendered to HTML at build time. */
  html: string
  /**
   * Everything published on the page, as HTML: the body, plus the front matter the page publishes
   * outside it: the title (the <h1> and the <title>), the description (the meta description a
   * search result or a shared link shows), the navigation label, the lead and the at-a-glance
   * values.
   *
   * src/lib/publishing-policy.ts reads this rather than `html`. A value in a summary block is
   * published copy exactly as a paragraph is, and the guard cannot have a blind spot wherever a
   * page happens to keep its most important facts.
   */
  guardedHtml: string
  /**
   * One entry per `[[TBD]]` marker left in the file, saying where it is ("a [[TBD]] marker at line
   * 12, column 5", placeholderPlaces), never the note written beside it: the guard prints these in
   * every build (v1-e37-t18). Empty on a page that is ready to publish.
   */
  placeholders: string[]
}

/** Thrown when a content file is missing a required field or breaks a house-style rule. */
export class ContentValidationError extends Error {
  readonly filePath: string

  constructor(filePath: string, detail: string) {
    super(`${filePath}: ${detail}`)
    this.name = 'ContentValidationError'
    this.filePath = filePath
  }
}

/**
 * One value from the front matter, rendered as inline HTML: links and emphasis work, and a
 * placeholder marker becomes the visible badge, but nothing is wrapped in a paragraph, because
 * these land inside a <dd> or a <p> the page has already written.
 */
function renderInlineMarkdown(filePath: string, markdown: string): string {
  const rendered = marked.parseInline(renderPlaceholders(markdown), { async: false })
  if (typeof rendered !== 'string') {
    throw new ContentValidationError(filePath, 'Markdown could not be rendered synchronously')
  }
  return rendered
}

export function defaultContentDirectory(): string {
  return join(process.cwd(), 'content')
}

/** site/public/: the files the site serves at their own paths, /brand/... from public/brand/. */
export function defaultPublicDirectory(): string {
  return join(process.cwd(), 'public')
}

function pagesDirectory(contentDirectory: string): string {
  return join(contentDirectory, 'pages')
}

/**
 * The YAML parser turns an unquoted 2026-02-30 into March 2 without a word. Every bare date in
 * the file is therefore quoted before parsing, so a date reaches the schema exactly as it was
 * typed and an impossible one fails the build instead of moving. content/tournaments.yaml,
 * content/results.yaml and content/media-consent.yaml are all read through it.
 */
export function quoteBareDates(source: string): string {
  return source.replace(/^(\s*(?:-\s+)?[A-Za-z]+:\s*)(\d{4}-\d{2}-\d{2})(\s*(?:#.*)?)$/gm, "$1'$2'$3")
}

/**
 * A schema's complaints, each with the field it is about. A field the file does not have is named
 * by the line its key is on in `source`, never by the key: a key is whatever a person typed, a name
 * included, and zod's own message repeats it (v1-e37-t18).
 */
export function formatIssues(error: z.ZodError, source?: string): string {
  return error.issues
    .flatMap((issue) => {
      const field = issue.path.join('.')
      const messages =
        issue.code === 'unrecognized_keys'
          ? issue.keys.map((key) => {
              const place = source === undefined ? null : placeOfKey(source, key)
              return place === null ? 'a field it does not have' : `a field it does not have, at line ${place.line}`
            })
          : [issue.message]
      return messages.map((message) => (field.length > 0 ? `${field}: ${message}` : message))
    })
    .join('; ')
}

/**
 * What a content file's broken YAML is told: where the parser stopped, by line and column, and
 * what usually causes it. Never the parser's own message, which repeats the offending line
 * (v1-e37-t18). `lineShift` is placeOfParseError's.
 */
export function unreadableYaml(error: unknown, source: string, lineShift: number): string {
  const place = placeOfParseError(error, source, lineShift)
  return (
    `cannot be read: the YAML is not valid${place === null ? '' : ` at ${describePlace(place)}`}. Look at ` +
    'that line and the one above it: the indentation, a colon inside a value (put the whole value ' +
    'in quotes), or a quote left open.'
  )
}

/** True for the error js-yaml throws, through gray-matter, on YAML it cannot read. */
function isYamlError(error: unknown): boolean {
  return error instanceof Error && error.name === 'YAMLException'
}

/**
 * gray-matter's parse of `input`, with broken YAML refused as unreadableYaml says rather than with
 * the parser's own message. `source` is the file as read, for the place.
 */
export function parseFrontMatter(
  filePath: string,
  input: string,
  source: string,
  lineShift: number,
): matter.GrayMatterFile<string> {
  try {
    return matter(input)
  } catch (error) {
    if (isYamlError(error)) {
      throw new ContentValidationError(filePath, unreadableYaml(error, source, lineShift))
    }
    throw error
  }
}

/**
 * A whole YAML file's data, read through gray-matter as the pages' front matter is, with every bare
 * date quoted first when `quoteDates` (quoteBareDates). Broken YAML is refused by its place.
 */
export function parseYamlFile(filePath: string, source: string, quoteDates = false): unknown {
  return parseFrontMatter(filePath, `---\n${quoteDates ? quoteBareDates(source) : source}\n---\n`, source, 0).data
}

/**
 * A JSON file's data, or a ContentValidationError naming the place the parser stopped, never the
 * text around it: Node's message quotes the file (v1-e37-t18).
 */
export function parseJsonFile(filePath: string, source: string): unknown {
  try {
    return JSON.parse(source)
  } catch (error) {
    throw new ContentValidationError(filePath, unreadableJson(error, source))
  }
}

/** What a broken JSON file is told: where the parser stopped, when it says, and what to look for. */
export function unreadableJson(error: unknown, source: string): string {
  const place = placeOfParseError(error, source)
  return (
    `is not valid JSON${place === null ? '' : ` at ${describePlace(place)}`}. Look for a missing comma ` +
    'or quote, or a comma after the last item'
  )
}

export const EM_DASH = '—'
export const HOUSE_STYLE_REWRITE = 'House style: rewrite with a comma, a colon or two sentences.'

/**
 * `lineOffset` is the number of lines the front matter occupies, so the line number in the error
 * is the one the author sees in their editor rather than an offset into the Markdown body.
 */
function assertNoEmDashesInBody(filePath: string, body: string, lineOffset: number): void {
  const offendingIndex = body.split('\n').findIndex((line) => line.includes(EM_DASH))
  if (offendingIndex >= 0) {
    throw new ContentValidationError(
      filePath,
      `line ${offendingIndex + 1 + lineOffset} uses an em dash. ${HOUSE_STYLE_REWRITE}`,
    )
  }
}

function assertNoEmDashesInFrontMatter(filePath: string, frontMatter: PageFrontMatter): void {
  for (const field of ['title', 'description'] as const) {
    if (frontMatter[field].includes(EM_DASH)) {
      throw new ContentValidationError(
        filePath,
        `the ${field} in the front matter uses an em dash. ${HOUSE_STYLE_REWRITE}`,
      )
    }
  }
}

export function assertAcronymsAreExpanded(filePath: string, text: string): void {
  for (const [acronym, expansion] of ACRONYM_EXPANSIONS) {
    const usesAcronym = new RegExp(`\\b${acronym}\\b`).test(text)
    if (usesAcronym && !text.includes(expansion)) {
      throw new ContentValidationError(
        filePath,
        `uses "${acronym}" without spelling it out. Write "${expansion} (${acronym})" the first ` +
          'time it appears.',
      )
    }
  }
}

/**
 * The evidence category the team brand guide rules out for this audience, by name: graduation
 * rates, dropout rates and "at risk" framing. In an affluent district those findings answer a
 * question nobody here is asking, and quoting them reads as condescending, as though these
 * students would otherwise fail. Test scores, grade point average, college readiness and skill
 * acquisition are the categories that are in.
 *
 * Checked over every file in content/, comments included, because a comment is where a sentence
 * waits before somebody promotes it into copy. The error names the file, the line and the words.
 */
export const EXCLUDED_EVIDENCE_PATTERNS: readonly RegExp[] = [
  /\bgraduation[\s-]+rates?\b/i,
  /\bdrop-?outs?\b/i,
  /\bat[\s-]+risk\b/i,
]

function contentFiles(directory: string, relativeTo: string): string[] {
  return readdirSync(directory, { withFileTypes: true })
    .sort((left, right) => left.name.localeCompare(right.name))
    .flatMap((entry) => {
      const path = join(directory, entry.name)
      const relative = `${relativeTo}/${entry.name}`
      if (entry.isDirectory()) {
        return contentFiles(path, relative)
      }
      return /\.(md|ya?ml)$/.test(entry.name) ? [relative] : []
    })
}

/** Fails, naming the file, the line and the offending words, on excluded-evidence wording. */
export function assertNoExcludedEvidence(
  contentDirectory: string = defaultContentDirectory(),
): void {
  for (const filePath of contentFiles(contentDirectory, 'content')) {
    const lines = readFileSync(join(contentDirectory, filePath.slice('content/'.length)), 'utf8')
      .split('\n')
    for (const [index, line] of lines.entries()) {
      for (const pattern of EXCLUDED_EVIDENCE_PATTERNS) {
        const match = pattern.exec(line)
        if (match) {
          throw new ContentValidationError(
            filePath,
            `line ${index + 1} uses "${match[0]}". House style: graduation-rate, dropout and ` +
              '"at risk" research is not used on this site. Use test scores, grade point ' +
              'average, college readiness or skill acquisition, from an approved source.',
          )
        }
      }
    }
  }
}

/** Reads and validates one Markdown page. `filePath` is only used for error messages. */
export function parsePage(slug: string, filePath: string, source: string): ContentPage {
  const parsed = parseFrontMatter(filePath, source, source, 1)
  const result = pageFrontMatterSchema.safeParse(parsed.data)
  if (!result.success) {
    throw new ContentValidationError(filePath, `invalid front matter (${formatIssues(result.error, source)})`)
  }

  const frontMatter = result.data
  const body = parsed.content
  // gray-matter strips the front matter, so the body starts this many lines into the file.
  const lineOffset = source.split('\n').length - body.split('\n').length

  // The lead and the at-a-glance values are copy like any other, so they go through the house
  // style, the acronym rule, the placeholder scan and the publishing guard with the body. Each is
  // named by its field, never quoted: a build log carries no student name (v1-e37-t18).
  const frontMatterFields = [
    { field: 'lead', text: frontMatter.lead ?? '' },
    { field: 'atAGlance title', text: frontMatter.atAGlance?.title ?? '' },
    ...(frontMatter.atAGlance?.items.flatMap((item, index) => [
      { field: `atAGlance item ${index + 1}'s label`, text: item.label },
      { field: `atAGlance item ${index + 1}'s value`, text: item.value },
    ]) ?? []),
  ].filter(({ text }) => text.length > 0)
  const frontMatterCopy = frontMatterFields.map(({ text }) => text)

  assertNoEmDashesInFrontMatter(filePath, frontMatter)
  for (const { field, text } of frontMatterFields) {
    if (text.includes(EM_DASH)) {
      throw new ContentValidationError(
        filePath,
        `the ${field} in the front matter uses an em dash. ${HOUSE_STYLE_REWRITE}`,
      )
    }
  }
  assertNoEmDashesInBody(filePath, body, lineOffset)

  const allCopy = [frontMatter.title, frontMatter.description, ...frontMatterCopy, body].join('\n')
  assertAcronymsAreExpanded(filePath, allCopy)

  const rendered = marked.parse(renderPlaceholders(body), { async: false })
  if (typeof rendered !== 'string') {
    throw new ContentValidationError(filePath, 'Markdown could not be rendered synchronously')
  }

  const atAGlance = frontMatter.atAGlance
    ? {
        title: frontMatter.atAGlance.title,
        items: frontMatter.atAGlance.items.map((item) => ({
          label: item.label,
          value: item.value,
          valueHtml: renderInlineMarkdown(filePath, item.value),
        })),
      }
    : undefined

  return {
    slug,
    route: slug === HOME_SLUG ? '/' : `/${slug}/`,
    filePath,
    source,
    title: frontMatter.title,
    description: frontMatter.description,
    ...(frontMatter.lead ? { lead: frontMatter.lead } : {}),
    ...(atAGlance ? { atAGlance } : {}),
    navLabel: frontMatter.navLabel ?? frontMatter.title,
    navOrder: frontMatter.navOrder ?? Number.MAX_SAFE_INTEGER,
    excludeFromNavigation: frontMatter.excludeFromNavigation ?? false,
    ...(frontMatter.openGraphImage ? { openGraphImage: frontMatter.openGraphImage } : {}),
    draft: frontMatter.draft ?? false,
    html: rendered,
    // What the page publishes, as the page publishes it: the lead and the labels as the plain
    // text the route module prints, each at-a-glance value as the HTML it renders to, and the
    // body. The values go in rendered rather than raw so that an address inside one is the
    // mailto link a visitor actually gets, which is what the guard and tests/contact.test.ts are
    // really asking about.
    guardedHtml: [
      // The title is the page's <h1> and its <title>, the description its meta description and
      // the text a search result or a shared link shows, and a navLabel is printed in the
      // navigation. All three are published. Until v1-e37-t02's review only the export checks
      // read them, and scripts/site_deploy.sh runs no checks, so a name in a title reached prod
      // through a clean prod build.
      `<p>${frontMatter.title}</p>`,
      `<p>${frontMatter.description}</p>`,
      ...(frontMatter.navLabel ? [`<p>${frontMatter.navLabel}</p>`] : []),
      ...(frontMatter.lead ? [`<p>${frontMatter.lead}</p>`] : []),
      ...(atAGlance
        ? [
            `<p>${atAGlance.title}</p>`,
            ...atAGlance.items.flatMap((item) => [
              `<p>${item.label}</p>`,
              `<p>${item.valueHtml}</p>`,
            ]),
          ]
        : []),
      rendered,
    ].join('\n'),
    placeholders: placeholderPlaces(allCopy, source),
  }
}

/**
 * Every published page, ordered by navOrder and then by title. Draft pages are left out of the
 * export entirely, so they never reach the sitemap or the navigation.
 */
export function loadPages(contentDirectory: string = defaultContentDirectory()): ContentPage[] {
  const directory = pagesDirectory(contentDirectory)
  if (!existsSync(directory)) {
    throw new Error(`Content directory not found: ${directory}`)
  }

  const pages = readdirSync(directory)
    .filter((entry) => entry.endsWith('.md'))
    .sort()
    .map((entry) => {
      const slug = entry.replace(/\.md$/, '')
      const filePath = `content/pages/${entry}`
      return parsePage(slug, filePath, readFileSync(join(directory, entry), 'utf8'))
    })
    .filter((page) => !page.draft)

  return pages.sort((left, right) =>
    left.navOrder === right.navOrder
      ? left.title.localeCompare(right.title)
      : left.navOrder - right.navOrder,
  )
}

export function loadPage(
  slug: string,
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const page = loadPages(contentDirectory).find((candidate) => candidate.slug === slug)
  if (!page) {
    throw new Error(`No content page for slug "${slug}" in ${pagesDirectory(contentDirectory)}`)
  }
  return page
}

/**
 * Pages that src/app/[slug]/page.tsx generates a route for: everything except the pages composed
 * by a route module of their own. See COMPOSED_SLUGS.
 */
export function loadRoutedPages(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage[] {
  return loadPages(contentDirectory).filter((page) => !COMPOSED_SLUGS.includes(page.slug))
}

export function loadSiteSettings(
  contentDirectory: string = defaultContentDirectory(),
): SiteSettings {
  const filePath = 'content/site.yaml'
  const absolutePath = join(contentDirectory, 'site.yaml')
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(filePath, 'file is missing')
  }

  // gray-matter parses a bare YAML document when it is fenced as front matter, so the settings
  // file is read through the same YAML parser the pages use rather than a second dependency.
  const source = readFileSync(absolutePath, 'utf8')
  const result = siteSettingsSchema.safeParse(parseYamlFile(filePath, source))
  if (!result.success) {
    throw new ContentValidationError(filePath, `invalid settings (${formatIssues(result.error, source)})`)
  }
  return result.data
}

/**
 * The copy for the 404 page. It lives outside content/pages/ so it never appears in the
 * navigation or the sitemap, but it is validated by exactly the same schema.
 */
export function loadNotFoundPage(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const filePath = 'content/not-found.md'
  const absolutePath = join(contentDirectory, 'not-found.md')
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(filePath, 'file is missing')
  }
  return parsePage('not-found', filePath, readFileSync(absolutePath, 'utf8'))
}

/** Every string in the home content, in reading order, for the checks that scan copy. */
function homeContentStrings(content: HomeContent): string[] {
  const { hero, seasonSchedule, recentResults, announcements, entryPoints, prose, whatDebateBuilds } =
    content
  return [
    hero.lead,
    hero.action.label,
    seasonSchedule.eyebrow,
    seasonSchedule.title,
    seasonSchedule.intro,
    seasonSchedule.action.label,
    recentResults.eyebrow,
    recentResults.title,
    recentResults.intro,
    recentResults.action.label,
    announcements.eyebrow,
    announcements.title,
    announcements.intro,
    announcements.action.label,
    entryPoints.eyebrow,
    entryPoints.title,
    entryPoints.intro,
    ...entryPoints.cards.flatMap((card) => [card.title, card.body, card.actionLabel]),
    prose.eyebrow,
    prose.title,
    whatDebateBuilds.eyebrow,
    whatDebateBuilds.title,
    whatDebateBuilds.intro,
    ...whatDebateBuilds.claims.flatMap((claim) => [claim.title, claim.body]),
    ...academicCaseSectionStrings(content.academicCase),
    ...content.academicCase.claims.flatMap(academicCaseClaimStrings),
  ]
}

function academicCaseSectionStrings(section: HomeContent['academicCase']): string[] {
  return [
    section.eyebrow,
    section.title,
    section.intro,
    section.sourceLabel,
    ...(section.externalLinkNote ? [section.externalLinkNote] : []),
  ]
}

/** Every string one academic-case claim puts on the page, its source line included. */
function academicCaseClaimStrings(claim: AcademicCaseClaim): string[] {
  const { source } = claim
  return [
    claim.title,
    claim.body,
    ...(typeof source === 'string'
      ? [source]
      : [source.authors, source.publication, String(source.year), source.measured]),
  ]
}

/**
 * The placeholder notes left in content/home.yaml, each one saying where it is.
 *
 * A marker in a claim's source is named by the claim it belongs to, because "still has an
 * unfilled placeholder: source" on a file with several claims in it leaves Charlie to work out
 * which one. Every other marker in the file is reported with its own note, as on any page.
 */
function homeContentPlaceholders(content: HomeContent, source: string): string[] {
  const { academicCase } = content
  const elsewhere = homeContentStrings({
    ...content,
    academicCase: { ...academicCase, claims: [] },
  })
  return [
    ...placeholderPlaces(elsewhere.join('\n'), source),
    // Each claim's markers are looked for from where its title is, so the same [[TBD: source]] in
    // two claims is placed at each; the claim is named by its position, never its title.
    ...academicCase.claims.flatMap((claim, index) =>
      placeholderPlaces(academicCaseClaimStrings(claim).join('\n'), source, Math.max(0, offsetOfText(source, claim.title))).map(
        (place) => `${place}, in academic-case claim ${index + 1}`,
      ),
    ),
  ]
}

/**
 * Each entry-point card is labelled with the title of the page it opens, and opens a page that
 * exists (v1-e36-t09 acceptance criterion 5). A parent who presses "Coaches" should land on a
 * heading that says Coaches; a card whose label had drifted from its destination, or whose page
 * had been renamed or unpublished, fails the build naming the card.
 */
function assertEntryPointsMatchPages(
  filePath: string,
  cards: HomeContent['entryPoints']['cards'],
  pages: ContentPage[],
): void {
  const byRoute = new Map(pages.map((page) => [page.route, page]))
  // A card is named by its position, never by its title or its address: both are what a person
  // typed, and a build log carries no student name (v1-e37-t18).
  for (const [index, card] of cards.entries()) {
    const page = byRoute.get(card.href)
    if (!page) {
      throw new ContentValidationError(
        filePath,
        `entry-point card ${index + 1} links to an address that is not a published page in ` +
          'content/pages/. Point it at a page, with the trailing slash, such as "/join/".',
      )
    }
    if (card.title !== page.title) {
      throw new ContentValidationError(
        filePath,
        `entry-point card ${index + 1} has a title that is not the title of the page it opens ` +
          `(${page.filePath}). Label the card with that page's title, word for word.`,
      )
    }
  }
}

/**
 * The structured home-page content, validated and held to the same house style as the Markdown
 * pages: no em dashes, and no acronym left unexpanded. Both rules exist because the audience is
 * parents and students new to debate, and a heading in a panel is read by exactly the same people
 * as a sentence in a paragraph.
 */
export function loadHomeContent(
  contentDirectory: string = defaultContentDirectory(),
): HomeContent {
  const filePath = 'content/home.yaml'
  const absolutePath = join(contentDirectory, 'home.yaml')
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(filePath, 'file is missing')
  }

  // Read through gray-matter, the same YAML parser the pages and site.yaml use.
  const source = readFileSync(absolutePath, 'utf8')
  const result = homeContentSchema.safeParse(parseYamlFile(filePath, source))
  if (!result.success) {
    throw new ContentValidationError(filePath, `invalid home content (${formatIssues(result.error, source)})`)
  }

  const content = result.data
  const text = homeContentStrings(content).join('\n')
  if (text.includes(EM_DASH)) {
    throw new ContentValidationError(filePath, `uses an em dash. ${HOUSE_STYLE_REWRITE}`)
  }
  assertAcronymsAreExpanded(filePath, text)
  assertEntryPointsMatchPages(filePath, content.entryPoints.cards, loadPages(contentDirectory))
  return content
}

/**
 * A fact a published announcement promises its readers, and whether anyone has supplied it yet.
 *
 * The guard reads copy, and copy cannot tell it that a fact is missing: a panel with no room in it
 * is a perfectly well-formed panel. This is the shape that can, one entry per fact in the
 * announcement, carrying the note the preview shows while the fact is still owed.
 * src/lib/publishing-policy.ts turns every one of those notes into an error, so a prod build
 * fails while a required announcement field is unset.
 */
export interface AnnouncementField {
  /** The content file the fact lives in. */
  location: string
  /** The announcement it belongs to, worded as the page heads it. */
  announcement: string
  /** The fact's label in the panel: Date, Time, Place, Room. */
  label: string
  /** Why it is still unset, as the preview shows it, or null once it carries a value. */
  unsetNote: string | null
}

/**
 * Every fact the site's announcements promise. None today: the October 1 parent-session panel
 * in content/home.yaml, the one announcement with facts of this kind, was replaced by a pointer
 * to the tournament schedule in v1-e37-t02 once the session had happened.
 *
 * v1-e37-t03's announcements, the Markdown files in content/announcements/, add none either,
 * because they have no field that can be left unset: a missing title or date is a schema error
 * that fails the build, and a fact still owed inside a body is a [[TBD]] marker, which the guard
 * reports as it does on any page (src/lib/announcements.ts). The guard and its wiring in
 * src/app/layout.tsx stay for the next panel built from fields.
 */
export function announcementFields(): AnnouncementField[] {
  return []
}

/**
 * content/home.yaml as the publishing-policy guard sees it.
 *
 * The guard reads pages, so copy that lives in a YAML file would otherwise be the one place on
 * the site where an email address, a phone number, an unreviewed name or an unfilled placeholder
 * is not checked. Giving it a ContentPage shape costs one function and closes that hole: the
 * root layout passes this alongside loadPages(), and tests/content-policy.test.ts checks it with
 * the rest of the content.
 */
export function homeContentAsPage(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const content = loadHomeContent(contentDirectory)
  const text = homeContentStrings(content).join('\n\n')
  const source = readFileSync(join(contentDirectory, 'home.yaml'), 'utf8')
  return {
    slug: 'home-content',
    route: '/',
    filePath: 'content/home.yaml',
    source,
    title: content.seasonSchedule.title,
    description: content.hero.lead,
    navLabel: content.seasonSchedule.title,
    navOrder: Number.MAX_SAFE_INTEGER,
    excludeFromNavigation: true,
    draft: false,
    html: text,
    guardedHtml: text,
    placeholders: homeContentPlaceholders(content, source),
  }
}

/*
 * ---------------------------------------------------------------------------------------------
 * The composed pages: content/faq.yaml and content/events.yaml.
 *
 * Both follow the pattern content/home.yaml set. The Markdown file in content/pages/ owns the
 * page's identity (title, description, navigation label and order) and its lead paragraph; the
 * YAML file beside it owns the structure the route module renders. Splitting them is what lets a
 * parent scan the FAQ by topic and the events side by side without any page component holding a
 * word of copy: Charlie edits YAML, not TypeScript.
 *
 * Every string in both files goes through the same house-style rules as content/pages/, because
 * a question inside a <summary> is read by exactly the same people as a sentence in a paragraph.
 * ---------------------------------------------------------------------------------------------
 */

/** An anchor target a link in an in-page index can point at. */
const anchorId = z
  .string()
  .min(1)
  .regex(/^[a-z][a-z0-9-]*$/, 'must be a lower-case anchor id such as "cost-and-travel"')

/**
 * Markdown rendered to HTML at build time, with any placeholder marker made visible. The one
 * Markdown path every content file goes through; src/lib/announcements.ts renders a body with it.
 */
export function renderMarkdown(filePath: string, markdown: string): string {
  const rendered = marked.parse(renderPlaceholders(markdown), { async: false })
  if (typeof rendered !== 'string') {
    throw new ContentValidationError(filePath, 'Markdown could not be rendered synchronously')
  }
  return rendered
}

/**
 * Reads one YAML file from content/ and validates it, naming the file on any failure.
 *
 * gray-matter parses a bare YAML document when it is fenced as front matter, so every YAML file
 * on this site goes through the same parser the Markdown pages use rather than a second
 * dependency.
 */
function loadYamlFile<Schema extends z.ZodType>(
  fileName: string,
  schema: Schema,
  describe: string,
  contentDirectory: string,
): z.infer<Schema> {
  const filePath = `content/${fileName}`
  const absolutePath = join(contentDirectory, fileName)
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(filePath, 'file is missing')
  }
  const source = readFileSync(absolutePath, 'utf8')
  const result = schema.safeParse(parseYamlFile(filePath, source))
  if (!result.success) {
    throw new ContentValidationError(filePath, `invalid ${describe} (${formatIssues(result.error, source)})`)
  }
  return result.data
}

/** The house-style rules, applied to every string a YAML content file contributes to a page. */
function assertYamlHouseStyle(filePath: string, strings: string[]): void {
  const text = strings.join('\n')
  if (text.includes(EM_DASH)) {
    throw new ContentValidationError(filePath, `uses an em dash. ${HOUSE_STYLE_REWRITE}`)
  }
  assertAcronymsAreExpanded(filePath, text)
}

/**
 * The most-asked questions, which render with the `open` attribute so their answers are visible
 * without a click.
 *
 * The range is the point of the page written as a rule. Below two, a parent who came with the
 * cost question still has to hunt for it; above three, everything is open again and the page is
 * the wall of prose this task replaced. A build that breaks the rule fails naming the file.
 */
export const MOST_ASKED_QUESTION_RANGE = { minimum: 2, maximum: 3 } as const

export const faqQuestionSchema = z.object({
  question: z.string().min(1),
  answer: z.string().min(1),
  openByDefault: z.boolean().optional(),
})

export const faqGroupSchema = z.object({
  id: anchorId,
  label: z.string().min(1),
  questions: z.array(faqQuestionSchema).min(1, 'a topic with no questions is not a topic'),
})

export const faqContentSchema = z
  .object({
    indexTitle: z.string().min(1),
    /** The block that closes the page: how to ask a question the page does not answer. */
    closing: z.object({ title: z.string().min(1), body: z.string().min(1) }),
    groups: z
      .array(faqGroupSchema)
      .min(2, 'grouping the questions needs at least two topics to group them into'),
  })
  .refine(
    (content) => new Set(content.groups.map((group) => group.id)).size === content.groups.length,
    'two topics share an id, so the index would link both to the same place',
  )
  .refine((content) => {
    const open = content.groups
      .flatMap((group) => group.questions)
      .filter((question) => question.openByDefault).length
    return open >= MOST_ASKED_QUESTION_RANGE.minimum && open <= MOST_ASKED_QUESTION_RANGE.maximum
  }, `openByDefault must be set on ${MOST_ASKED_QUESTION_RANGE.minimum} or ${MOST_ASKED_QUESTION_RANGE.maximum} questions: the most-asked ones, which open without a click`)

export interface FaqQuestion {
  question: string
  /** The answer as Markdown, exactly as content/faq.yaml holds it. */
  answer: string
  /** The answer rendered to HTML at build time. */
  answerHtml: string
  /** True for a most-asked question, which renders as <details open>. */
  openByDefault: boolean
}

export interface FaqGroup {
  /** The anchor the in-page topic index links to. */
  id: string
  label: string
  questions: FaqQuestion[]
}

export interface FaqClosing {
  title: string
  body: string
  bodyHtml: string
}

export interface FaqContent {
  /** The heading above the in-page topic index, which also names it for a screen reader. */
  indexTitle: string
  groups: FaqGroup[]
  /** The block at the foot of the page, for a question none of the topics answered. */
  closing: FaqClosing
}

/** Every string content/faq.yaml puts on the page, in reading order. */
function faqContentStrings(content: FaqContent): string[] {
  return [
    content.indexTitle,
    ...content.groups.flatMap((group) => [
      group.label,
      ...group.questions.flatMap((question) => [question.question, question.answer]),
    ]),
    content.closing.title,
    content.closing.body,
  ]
}

export function loadFaqContent(contentDirectory: string = defaultContentDirectory()): FaqContent {
  const filePath = 'content/faq.yaml'
  const parsed = loadYamlFile('faq.yaml', faqContentSchema, 'FAQ content', contentDirectory)
  const content: FaqContent = {
    indexTitle: parsed.indexTitle,
    groups: parsed.groups.map((group) => ({
      id: group.id,
      label: group.label,
      questions: group.questions.map((question) => ({
        question: question.question,
        answer: question.answer,
        answerHtml: renderMarkdown(filePath, question.answer),
        openByDefault: question.openByDefault ?? false,
      })),
    })),
    closing: {
      ...parsed.closing,
      bodyHtml: renderMarkdown(filePath, parsed.closing.body),
    },
  }
  assertYamlHouseStyle(filePath, faqContentStrings(content))
  return content
}

export const eventComparisonSchema = z.object({
  teamSize: z.string().min(1),
  speechPattern: z.string().min(1),
  topicCadence: z.string().min(1),
  bestFor: z.string().min(1),
})

export const debateEventSchema = z.object({
  id: anchorId,
  name: z.string().min(1),
  summary: z.string().min(1),
  detailActionLabel: z.string().min(1),
  /**
   * What this event is arguing right now. Every event has to declare one, because a comparison
   * with a hole in it is what this page replaced; an event whose topic nobody has supplied yet
   * says so with a [[TBD]] marker, which the publishing-policy guard turns into a failed prod
   * build rather than a blank space on the page.
   */
  currentTopic: z.string().min(1),
  comparison: eventComparisonSchema,
  detail: z.string().min(1),
})

export const eventsContentSchema = z
  .object({
    comparisonLabels: eventComparisonSchema,
    currentTopicLabel: z.string().min(1),
    sharedTruths: z.object({
      title: z.string().min(1),
      items: z.array(z.object({ title: z.string().min(1), body: z.string().min(1) })).min(1),
    }),
    comparisonTitle: z.string().min(1),
    comparisonIntro: z.string().min(1),
    events: z
      .array(debateEventSchema)
      .min(3, 'the comparison needs the three events the team competes in'),
    closingSections: z
      .array(z.object({ id: anchorId, title: z.string().min(1), body: z.string().min(1) }))
      .min(1),
  })
  .refine(
    (content) => new Set(content.events.map((event) => event.id)).size === content.events.length,
    'two events share an id, so the comparison would link both to the same detail section',
  )

export type EventComparison = z.infer<typeof eventComparisonSchema>

/** The four comparison fields, in the order they are read. The page never invents a fifth. */
export const EVENT_COMPARISON_FIELDS = [
  'teamSize',
  'speechPattern',
  'topicCadence',
  'bestFor',
] as const satisfies ReadonlyArray<keyof EventComparison>

export interface DebateEvent {
  /** The anchor the comparison card links to, and the id of the detail section below it. */
  id: string
  name: string
  /** One line saying what the event asks, so three cards can be told apart at a glance. */
  summary: string
  /** The label on the link from this event's comparison card down to its detail section. */
  detailActionLabel: string
  /** The topic this event is arguing right now, as Markdown. */
  currentTopic: string
  /** The same topic rendered to HTML, so an unfilled [[TBD]] shows as the placeholder badge. */
  currentTopicHtml: string
  comparison: EventComparison
  /** The full explanation as Markdown, exactly as content/events.yaml holds it. */
  detail: string
  /** The same explanation rendered to HTML at build time. */
  detailHtml: string
}

export interface EventsClosingSection {
  id: string
  title: string
  body: string
  bodyHtml: string
}

export interface EventsContent {
  comparisonLabels: EventComparison
  /** The label above each card's current topic. Shared, so the three read as one row. */
  currentTopicLabel: string
  sharedTruths: { title: string; items: Array<{ title: string; body: string }> }
  comparisonTitle: string
  comparisonIntro: string
  events: DebateEvent[]
  closingSections: EventsClosingSection[]
}

/** Every string content/events.yaml puts on the page, in reading order. */
function eventsContentStrings(content: EventsContent): string[] {
  return [
    ...EVENT_COMPARISON_FIELDS.map((field) => content.comparisonLabels[field]),
    content.currentTopicLabel,
    content.sharedTruths.title,
    ...content.sharedTruths.items.flatMap((item) => [item.title, item.body]),
    content.comparisonTitle,
    content.comparisonIntro,
    ...content.events.flatMap((event) => [
      event.name,
      event.summary,
      event.detailActionLabel,
      event.currentTopic,
      ...EVENT_COMPARISON_FIELDS.map((field) => event.comparison[field]),
      event.detail,
    ]),
    ...content.closingSections.flatMap((section) => [section.title, section.body]),
  ]
}

export function loadEventsContent(
  contentDirectory: string = defaultContentDirectory(),
): EventsContent {
  const filePath = 'content/events.yaml'
  const parsed = loadYamlFile(
    'events.yaml',
    eventsContentSchema,
    'events content',
    contentDirectory,
  )
  const content: EventsContent = {
    ...parsed,
    events: parsed.events.map((event) => ({
      ...event,
      currentTopicHtml: renderMarkdown(filePath, event.currentTopic),
      detailHtml: renderMarkdown(filePath, event.detail),
    })),
    closingSections: parsed.closingSections.map((section) => ({
      ...section,
      bodyHtml: renderMarkdown(filePath, section.body),
    })),
  }
  assertYamlHouseStyle(filePath, eventsContentStrings(content))
  return content
}

/**
 * content/faq.yaml and content/events.yaml as the publishing-policy guard sees them.
 *
 * Same reason homeContentAsPage exists: the guard reads pages, so copy that has moved into a YAML
 * file would otherwise be the part of the site where an address, a phone number, an unreviewed
 * name or an unfilled placeholder is never checked. These two files now carry most of the words on
 * the site, so they are the last place that hole could be allowed to open.
 */
function yamlContentAsPage(
  slug: string,
  filePath: string,
  source: string,
  route: string,
  title: string,
  strings: string[],
): ContentPage {
  const text = strings.join('\n\n')
  return {
    slug,
    route,
    filePath,
    source,
    title,
    description: title,
    navLabel: title,
    navOrder: Number.MAX_SAFE_INTEGER,
    excludeFromNavigation: true,
    draft: false,
    html: text,
    guardedHtml: text,
    placeholders: placeholderPlaces(text, source),
  }
}

export function faqContentAsPage(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const content = loadFaqContent(contentDirectory)
  return yamlContentAsPage(
    'faq-content',
    'content/faq.yaml',
    readFileSync(join(contentDirectory, 'faq.yaml'), 'utf8'),
    `/${FAQ_SLUG}/`,
    content.indexTitle,
    faqContentStrings(content),
  )
}

export function eventsContentAsPage(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const content = loadEventsContent(contentDirectory)
  return yamlContentAsPage(
    'events-content',
    'content/events.yaml',
    readFileSync(join(contentDirectory, 'events.yaml'), 'utf8'),
    `/${EVENTS_SLUG}/`,
    content.comparisonTitle,
    eventsContentStrings(content),
  )
}

/*
 * ---------------------------------------------------------------------------------------------
 * The parent email-updates section: content/email-updates.json (v1-e37-t05).
 *
 * The one place a visitor hands data to another company (docs/policies/website-publishing.md,
 * Analytics and third parties). The site's whole part in it is a plain link to the mailing
 * service's hosted signup page: no form, no input, no provider script. The address a parent types
 * goes from their browser to the provider and never passes through this site, this repository or
 * AWS, because there is nothing here that could receive it.
 *
 * Which provider that is was still provisional when this was written: the district's own parent
 * messaging tool was preferred if the activities director allows team use. So the provider lives
 * in two fields, `providerName` and `signupUrl`, and every sentence that names it says
 * `{provider}` instead. Changing provider is an edit to those two fields and a deploy.
 * ---------------------------------------------------------------------------------------------
 */

export const EMAIL_UPDATES_FILE = 'email-updates.json'

/** The anchor the section carries on every page it appears on, e.g. /#email-updates. */
export const EMAIL_UPDATES_ID = 'email-updates'

/** The only token a sentence in content/email-updates.json may use. */
const PROVIDER_TOKEN = '{provider}'

/**
 * Where the signup link goes: the provider's hosted signup page, over https, or the
 * `[[TBD: ...]]` marker until the operator has created the list and supplied its address. The
 * marker shows as a gap badge in a dev preview and fails a prod build, like every other one.
 *
 * No credentials in the URL, because the only thing the site is ever given is the public page.
 */
const signupUrlSchema = z.union([
  z.string().regex(PLACEHOLDER_ONLY_PATTERN),
  z
    .string()
    .refine((value) => {
      try {
        const url = new URL(value)
        return url.protocol === 'https:' && url.username === '' && url.password === ''
      } catch {
        return false
      }
    }, 'signupUrl must be the provider\'s https signup page (no credentials), or a [[TBD: ...]] marker'),
])

export const emailUpdatesContentSchema = z
  .object({
    providerName: z.string().min(1),
    signupUrl: signupUrlSchema,
    eyebrow: z.string().min(1),
    title: z.string().min(1),
    intro: z.string().min(1),
    points: z.array(z.string().min(1)).min(1).max(4),
    action: z
      .object({ label: z.string().min(1), externalLinkNote: z.string().min(1) })
      .strict(),
  })
  .strict()

type EmailUpdatesSource = z.infer<typeof emailUpdatesContentSchema>

/** The section as a page renders it, with `{provider}` already filled in. */
export interface EmailUpdatesContent {
  providerName: string
  /** The provider's signup page, or null while it is still a [[TBD]] marker. */
  signupUrl: string | null
  eyebrow: string
  title: string
  intro: string
  points: string[]
  action: { label: string; externalLinkNote: string }
  /** The notes on any placeholder left in the file, for the publishing-policy guard. */
  placeholders: string[]
}

function emailUpdatesStrings(content: Omit<EmailUpdatesContent, 'placeholders'>): string[] {
  return [
    content.eyebrow,
    content.title,
    content.intro,
    ...content.points,
    content.action.label,
    content.action.externalLinkNote,
  ]
}

export function loadEmailUpdatesContent(
  contentDirectory: string = defaultContentDirectory(),
): EmailUpdatesContent {
  const filePath = `content/${EMAIL_UPDATES_FILE}`
  const absolutePath = join(contentDirectory, EMAIL_UPDATES_FILE)
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(filePath, 'file is missing')
  }
  const raw = readFileSync(absolutePath, 'utf8')
  const data = parseJsonFile(filePath, raw)
  const result = emailUpdatesContentSchema.safeParse(data)
  if (!result.success) {
    throw new ContentValidationError(
      filePath,
      `invalid email-updates content (${formatIssues(result.error, raw)})`,
    )
  }

  const source: EmailUpdatesSource = result.data
  for (const text of emailUpdatesStrings(source)) {
    const unknownToken = text.replaceAll(PROVIDER_TOKEN, '').match(/\{[^}]*\}/)
    if (unknownToken) {
      // Placed, never quoted: the braces hold whatever a person typed (v1-e37-t18).
      const place = placeOfText(raw, unknownToken[0])
      throw new ContentValidationError(
        filePath,
        `uses a token other than ${PROVIDER_TOKEN}${place === null ? '' : ` at ${describePlace(place)}`}; ` +
          `${PROVIDER_TOKEN} is the only token a sentence may use`,
      )
    }
  }
  const fill = (text: string) => text.replaceAll(PROVIDER_TOKEN, source.providerName)
  const signupIsPlaceholder = PLACEHOLDER_ONLY_PATTERN.test(source.signupUrl)
  const content = {
    providerName: source.providerName,
    signupUrl: signupIsPlaceholder ? null : source.signupUrl,
    eyebrow: fill(source.eyebrow),
    title: fill(source.title),
    intro: fill(source.intro),
    points: source.points.map(fill),
    action: {
      label: fill(source.action.label),
      externalLinkNote: fill(source.action.externalLinkNote),
    },
  }
  assertYamlHouseStyle(filePath, emailUpdatesStrings(content))

  const placeholders = placeholderPlaces(
    [source.providerName, ...emailUpdatesStrings(content)].join('\n'),
    raw,
  )
  if (signupIsPlaceholder) {
    placeholders.push(...placeholderPlaces(source.signupUrl, raw).map((place) => `${place} (signupUrl)`))
  }
  return { ...content, placeholders }
}

/**
 * content/email-updates.json as the publishing-policy guard sees it, for the same reason
 * homeContentAsPage exists. Its placeholders include an unset signupUrl, so a prod build cannot
 * ship a signup section with nowhere to sign up.
 */
export function emailUpdatesContentAsPage(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage {
  const content = loadEmailUpdatesContent(contentDirectory)
  const text = emailUpdatesStrings(content).join('\n\n')
  return {
    slug: 'email-updates-content',
    route: `/#${EMAIL_UPDATES_ID}`,
    filePath: `content/${EMAIL_UPDATES_FILE}`,
    source: readFileSync(join(contentDirectory, EMAIL_UPDATES_FILE), 'utf8'),
    title: content.title,
    description: content.title,
    navLabel: content.title,
    navOrder: Number.MAX_SAFE_INTEGER,
    excludeFromNavigation: true,
    draft: false,
    html: text,
    guardedHtml: text,
    placeholders: content.placeholders,
  }
}

/**
 * Every content file that carries copy, as the publishing-policy guard sees it: the Markdown
 * pages plus the YAML and JSON files that hold the rest of the words. src/app/layout.tsx passes
 * exactly this at build time, and tests/content-policy.test.ts checks exactly this.
 */
export function loadGuardedContent(
  contentDirectory: string = defaultContentDirectory(),
): ContentPage[] {
  assertNoExcludedEvidence(contentDirectory)
  return [
    ...loadPages(contentDirectory),
    homeContentAsPage(contentDirectory),
    faqContentAsPage(contentDirectory),
    eventsContentAsPage(contentDirectory),
    emailUpdatesContentAsPage(contentDirectory),
  ]
}

/*
 * ---------------------------------------------------------------------------------------------
 * NAVIGATION
 *
 * The header nav used to be every file in content/pages/, ordered by navOrder. That is how the
 * accessibility statement came to sit in the nav beside Contact: not because a parent needs it
 * there, but because it was a file. The rule is now the other way round. content/site.yaml names
 * the pages a parent goes looking for, in the order they need them, and everything else
 * published is a utility page linked from the footer.
 *
 * Nothing published can fall out of both lists, which is the property that makes an explicit nav
 * safe: a page left off primaryNavigation moves to the footer rather than becoming unreachable.
 *
 * A page can be in both (v1-e37-t15). content/site.yaml's alwaysInFooter names the pages the
 * footer keeps when the header carries them as well: News, which the coach wants in the header
 * and where a visitor looking along the footer already found it. The list only adds pages back to
 * the footer, in the footer's own order, so it moves no other page.
 * ---------------------------------------------------------------------------------------------
 */

export interface NavigationLink {
  href: string
  label: string
}

export interface SiteNavigation {
  /** The header navigation, in the order content/site.yaml lists it. */
  primary: NavigationLink[]
  /**
   * Everything else published, plus the header pages content/site.yaml's alwaysInFooter names,
   * for the footer, in navOrder then title order.
   */
  utility: NavigationLink[]
}

function toLink(page: ContentPage): NavigationLink {
  return { href: page.route, label: page.navLabel }
}

/**
 * The two navigation lists, built from content/site.yaml and the published pages.
 *
 * Three ways this fails the build rather than shipping a broken nav, each naming the offender:
 *   - a slug in primaryNavigation that is not a published page, which is what a rename or an
 *     unpublished draft would otherwise turn into a nav item leading nowhere;
 *   - the same slug listed twice, which would render the same link twice;
 *   - a page whose front matter opts it out of the nav being listed anyway, because a page and
 *     the site config disagreeing is a question nobody should have to answer by reading code.
 *
 * alwaysInFooter fails the same way on a slug that is not a published page or is listed twice.
 */
export function buildNavigation(
  contentDirectory: string = defaultContentDirectory(),
): SiteNavigation {
  const filePath = 'content/site.yaml'
  const settings = loadSiteSettings(contentDirectory)
  const pages = loadPages(contentDirectory)
  const bySlug = new Map(pages.map((page) => [page.slug, page]))

  // An entry is named by its position in the list, never by what it says: an entry that is not a
  // page is whatever a person typed, and a build log carries no student name (v1-e37-t18).
  const seen = new Set<string>()
  const primary = settings.primaryNavigation.map((slug, index) => {
    if (seen.has(slug)) {
      throw new ContentValidationError(
        filePath,
        `primaryNavigation entry ${index + 1} repeats an earlier entry, so the navigation would show it twice.`,
      )
    }
    seen.add(slug)

    const page = bySlug.get(slug)
    if (!page) {
      throw new ContentValidationError(
        filePath,
        `primaryNavigation entry ${index + 1} is not a published page in content/pages/. ` +
          'Add the page, publish it, or take the entry out of the list.',
      )
    }
    if (page.excludeFromNavigation) {
      throw new ContentValidationError(
        filePath,
        `primaryNavigation entry ${index + 1} is ${page.filePath}, which sets excludeFromNavigation. ` +
          'Remove one of the two: a page and the site config must not disagree.',
      )
    }
    return toLink(page)
  })

  const keptInFooter = new Set<string>()
  for (const [index, slug] of settings.alwaysInFooter.entries()) {
    if (keptInFooter.has(slug)) {
      throw new ContentValidationError(
        filePath,
        `alwaysInFooter entry ${index + 1} repeats an earlier entry. Each page appears in the footer once.`,
      )
    }
    keptInFooter.add(slug)
    if (!bySlug.has(slug)) {
      throw new ContentValidationError(
        filePath,
        `alwaysInFooter entry ${index + 1} is not a published page in content/pages/. ` +
          'Add the page, publish it, or take the entry out of the list.',
      )
    }
  }

  // Everything published that the nav does not carry, and the nav pages the footer keeps.
  // Nothing published is left off both lists.
  const utility = pages
    .filter((page) => !seen.has(page.slug) || keptInFooter.has(page.slug))
    .map(toLink)

  return { primary, utility }
}

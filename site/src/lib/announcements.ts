import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

import matter from 'gray-matter'
import { marked } from 'marked'
import type { Token, Tokens } from 'marked'
import { z } from 'zod'

import {
  ContentValidationError,
  EM_DASH,
  HOUSE_STYLE_REWRITE,
  NEWS_SLUG,
  assertAcronymsAreExpanded,
  defaultContentDirectory,
  defaultPublicDirectory,
  formatIssues,
  loadSiteSettings,
  placeholderPlaces,
  quoteBareDates,
  renderMarkdown,
  unreadableYaml,
} from './content'
import type { ContentPage } from './content'
import { identifierNamesStudent, loadMediaConsent, seasonOf, slugOf } from './media-consent'
import type { MediaConsent } from './media-consent'
import { checkPublishingPolicy, describeFinding, referencedImages, visibleText } from './publishing-policy'
import type { PolicyFinding } from './publishing-policy'
import { describePlace, offsetOfText, placeAt, placeOfKey, placeOfText } from './source-position'
import { isCalendarDate, readYamlFile } from './tournaments'

export { NEWS_SLUG }

/*
 * ---------------------------------------------------------------------------------------------
 * ANNOUNCEMENTS: content/announcements/*.md (v1-e37-t03, ADR-0015 point 2).
 *
 * One Markdown file per announcement, with front matter. Three things are built from them: the
 * home page's announcements band (every pinned one, then the three newest), the /news/ list
 * (every published one, newest first), and a page of its own for each at /news/<slug>/.
 *
 *   - The slug is the file's name, lower case, with every run of other characters made one
 *     hyphen: `2026-11-03-novice-orientation.md` publishes at /news/2026-11-03-novice-orientation/.
 *     Two files whose names come to the same slug are both refused, each named.
 *   - Published means dated on or before the build date and not yet expired: an item expiring on
 *     a date is shown through that date and gone from the first build after it. The build date is
 *     the day in America/Chicago (readBuildDate). Nothing is hidden by a visitor's browser: the
 *     pages are static, so an expiry takes effect at the next deploy, not on its date.
 *   - Every file is checked, published or not, so a problem in an item dated next week fails the
 *     build the day it is written rather than the day it would appear.
 *
 * The checks, each failing the build in every environment with the file and the rule (the dev
 * preview is public too):
 *   - the front matter: a missing or misspelt field, a date that does not exist, an expiry before
 *     the date, an image with no alt text;
 *   - the body is Markdown only. Raw HTML is refused rather than stripped, so what publishes is
 *     what the file says: a script, an iframe or any other tag fails the build, as do a link that
 *     runs code (javascript:) and an image from another site;
 *   - the house style the rest of content/ follows: no em dashes, every acronym spelled out;
 *   - the publishing-policy guard, src/lib/publishing-policy.ts, exactly as for a page: an email
 *     address, a phone number, a capitalised name nobody has reviewed (in the title, the body, the
 *     alt text or a caption), and an image without a current media-consent entry. A file name
 *     carrying a consented student's name is refused too, without repeating it, since the file
 *     name is the item's web address. It is refused before anything else is checked, so no other
 *     message about that file prints its name either (v1-e37-t18).
 *
 * No message repeats what a file says (v1-e37-t18): a tag, a link, a picture's path, a field it
 * does not know or a YAML mistake is named by its line and column, because a build log carries no
 * student name (docs/policies/website-publishing.md, Students 10).
 * A [[TBD]] marker shows as the gap badge and fails a prod build, as on any page: that is the
 * layout's guard, reading announcementsGuardedContent().
 * ---------------------------------------------------------------------------------------------
 */

export const ANNOUNCEMENTS_DIRECTORY = 'content/announcements'
export const NEWS_CONTENT_FILE = 'content/news.yaml'

/** The file in the folder that explains it, for whoever opens it. Never an announcement. */
export const ANNOUNCEMENTS_README = 'README.md'

/** The setting tests and previews use to build as of another day. Unset, the build uses today. */
export const BUILD_DATE_VARIABLE = 'SITE_BUILD_DATE'

/** The team's time zone. "Today" for an expiry is the day here, whatever the build machine says. */
export const SITE_TIME_ZONE = 'America/Chicago'

/** How long a summary may be: about the length a search result shows of a description. */
const SUMMARY_LENGTH = 160

const calendarDate = z
  .string({ error: 'must be a date written as 2026-11-03' })
  .refine(isCalendarDate, 'must be a real date written as 2026-11-03')

const text = z.string({ error: 'must be text' }).trim().min(1, 'must not be empty')

/**
 * The front matter. `.strict()`, so a misspelt field (`expiry:`, `pin:`) fails the build instead
 * of quietly doing nothing.
 */
export const announcementFrontMatterSchema = z
  .object({
    title: text,
    date: calendarDate,
    expires: calendarDate.optional(),
    pinned: z.boolean({ error: 'must be true or false' }).optional(),
    image: z
      .string({ error: 'must be a path' })
      .regex(
        /^\/(?!\/)\S+$/,
        'must be a path on this site starting with "/", such as /photos/novice-orientation.jpg; an image is never loaded from another site',
      )
      .optional(),
    alt: text.optional(),
  })
  .strict()
  .superRefine((value, ctx) => {
    if (value.expires !== undefined && value.expires < value.date) {
      ctx.addIssue({ code: 'custom', path: ['expires'], message: `is before date (${value.date})` })
    }
    if (value.image !== undefined && value.alt === undefined) {
      ctx.addIssue({
        code: 'custom',
        path: ['alt'],
        message: 'is required with image: say what the picture shows, naming nobody unless their consent allows it',
      })
    }
    if (value.alt !== undefined && value.image === undefined) {
      ctx.addIssue({ code: 'custom', path: ['alt'], message: 'goes with image, and there is no image' })
    }
  })

const newsContentSchema = z
  .object({
    labels: z.object({ pinned: text, empty: text, backToNews: text }).strict(),
  })
  .strict()

export type NewsLabels = z.infer<typeof newsContentSchema>['labels']

export interface Announcement {
  /** The file's name, as the address publishes it: lower case words joined by hyphens. */
  slug: string
  /** `/news/<slug>/`. */
  route: string
  /** Path relative to site/, used in every message. */
  filePath: string
  /** The file's text, as read, so a finding can give a line and column instead of quoting it. */
  source: string
  title: string
  /** The publish date, 2026-11-03. */
  date: string
  /** The last day it is shown, or null for one that stays up until it is removed. */
  expires: string | null
  pinned: boolean
  image: { path: string; alt: string } | null
  /** The body rendered to HTML at build time, through the site's one Markdown path. */
  html: string
  /** The body's opening, as plain text: the list's summary and the page's meta description. */
  summary: string
  /** One entry per [[TBD]] marker left in the file. */
  placeholders: string[]
}

export interface AnnouncementsCheck {
  /** Every file that passed every check, newest first. */
  announcements: Announcement[]
  /** Every problem found, each naming its file and, where there is one, the policy rule. */
  problems: PolicyFinding[]
}

/*
 * The build date.
 */

/** The calendar day an instant falls on in a time zone, as 2026-11-03. */
export function calendarDateIn(timeZone: string, instant: Date): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(instant)
  const part = (type: string) => parts.find((candidate) => candidate.type === type)?.value ?? ''
  return `${part('year')}-${part('month')}-${part('day')}`
}

/**
 * The day the build is for: SITE_BUILD_DATE when it is set, which is how the tests pin it and how
 * a dev preview can show next week's page, and otherwise today in America/Chicago. Nothing refuses a
 * deploy run with it still set, so it is set on one command and never exported.
 */
export function readBuildDate(env: NodeJS.ProcessEnv = process.env, now: () => Date = () => new Date()): string {
  const set = env[BUILD_DATE_VARIABLE]
  if (set !== undefined && set !== '') {
    if (!isCalendarDate(set)) {
      throw new Error(`${BUILD_DATE_VARIABLE} is "${set}", which is not a date written as 2026-11-03`)
    }
    return set
  }
  return calendarDateIn(SITE_TIME_ZONE, now())
}

/** Shown on the build date: dated on or before it, and expiring on or after it. */
export function isPublished(announcement: Pick<Announcement, 'date' | 'expires'>, buildDate: string): boolean {
  return announcement.date <= buildDate && (announcement.expires === null || buildDate <= announcement.expires)
}

/** Newest first: by date, then by title, then by slug, so the order never depends on the disk. */
function compareNewestFirst(left: Announcement, right: Announcement): number {
  return (
    right.date.localeCompare(left.date) ||
    left.title.localeCompare(right.title) ||
    left.slug.localeCompare(right.slug)
  )
}

/** What /news/ lists: every announcement published on the build date, newest first. */
export function publishedAnnouncements(announcements: readonly Announcement[], buildDate: string): Announcement[] {
  return announcements.filter((announcement) => isPublished(announcement, buildDate)).sort(compareNewestFirst)
}

/**
 * What the home page shows (the PM's ruling of 2026-11-02): every pinned announcement, newest
 * first, then the `count` newest that are not pinned. A pinned one does not count toward them.
 * Expects published announcements; an expired pinned one is not among them.
 */
export function homeAnnouncements(published: readonly Announcement[], count = 3): Announcement[] {
  const ordered = [...published].sort(compareNewestFirst)
  return [
    ...ordered.filter((announcement) => announcement.pinned),
    ...ordered.filter((announcement) => !announcement.pinned).slice(0, count),
  ]
}

/*
 * Reading and checking the files.
 */

/** A file name as the address publishes it. */
export function slugFor(fileName: string): string {
  return slugOf(fileName.replace(/\.md$/i, ''))
}

function finding(location: string, message: string, rule?: string): PolicyFinding {
  return rule === undefined ? { location, message } : { location, message, rule }
}

/** A link target that is a place, not a program: this site, another page, or an address. */
const SAFE_LINK = /^(?:\/(?!\/)|#|https?:\/\/|mailto:)/i

/**
 * Everything in a body the Markdown-only rule refuses, by walking the tokens the renderer itself
 * reads, so nothing is judged on a reading of the text that differs from what would render. Each
 * problem is named by where it is in `source`, the whole file, never by its text: a tag's
 * attributes, a link's target and a picture's address are whatever a person typed (v1-e37-t18).
 * Each token is looked for after the one before it, so two alike are each placed.
 */
function bodyProblems(location: string, tokens: Token[], source: string, bodyStart: number): PolicyFinding[] {
  const problems: PolicyFinding[] = []
  let next = bodyStart
  const at = (text: string): string => {
    let offset = offsetOfText(source, text.trim(), next)
    if (offset < 0) {
      offset = offsetOfText(source, text.trim())
    }
    if (offset < 0) {
      return 'somewhere in the file'
    }
    next = offset + text.trim().length
    return `at ${describePlace(placeAt(source, offset))}`
  }
  marked.walkTokens(tokens, (token) => {
    if (token.type === 'html') {
      const raw = (token as Tokens.HTML).raw
      if (/<\s*script\b/i.test(raw)) {
        problems.push(
          finding(
            location,
            `contains a script ${at(raw)}. An announcement is Markdown only, and the site runs no code from a content file`,
            'Analytics and third parties 1 and 5',
          ),
        )
      } else if (/<\s*(?:iframe|frame|embed|object)\b/i.test(raw)) {
        problems.push(
          finding(
            location,
            `contains an embed ${at(raw)}. Nothing is embedded from another site: link to it instead, ` +
              'with an ordinary Markdown link',
            'Analytics and third parties 4 and 6',
          ),
        )
      } else {
        problems.push(
          finding(
            location,
            `contains raw HTML ${at(raw)}. An announcement is Markdown only: HTML is refused rather ` +
              'than stripped, so what publishes is what the file says. Write it in Markdown: ' +
              '**bold**, *italic*, [a link](/schedule/), a list',
            'Analytics and third parties 5 and 6',
          ),
        )
      }
    } else if (token.type === 'link' && !SAFE_LINK.test((token as Tokens.Link).href)) {
      problems.push(
        finding(
          location,
          `links, ${at((token as Tokens.Link).href)}, to something that is not a page here, an ` +
            'https:// address or a mailto: address. A link goes to one of those; anything else can ' +
            'run code in the browser',
          'Analytics and third parties 1 and 5',
        ),
      )
    } else if (token.type === 'image' && !/^\/(?!\/)/.test((token as Tokens.Image).href)) {
      problems.push(
        finding(
          location,
          `shows an image from another site ${at((token as Tokens.Image).href)}. Every image is ` +
            'served from this site, from a path starting with "/", with its media-consent entry',
          'Analytics and third parties 5',
        ),
      )
    }
  })
  return problems
}

/** The body's opening paragraph as plain text, cut at a word near SUMMARY_LENGTH. */
function summaryOf(html: string): string {
  // Alt text and captions are left out: the summary is the opening words, not a picture's.
  const opening =
    visibleText(html.replace(/\s(?:alt|title)\s*=\s*(?:"[^"]*"|'[^']*')/gi, ''))
      .split(/\n\s*\n/)
      .map((block) => block.replace(/\s+/g, ' ').trim())
      .find((block) => block.length > 0) ?? ''
  if (opening.length <= SUMMARY_LENGTH) {
    return opening
  }
  const cut = opening.slice(0, SUMMARY_LENGTH)
  return `${cut.slice(0, Math.max(cut.lastIndexOf(' '), 1)).replace(/[\s,;:.]+$/, '')}...`
}

function escapeAttribute(value: string): string {
  return value.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;')
}

/**
 * What an announcement publishes, as the guard reads a page: its title (the <h1> and the <title>),
 * its summary (the meta description and the list's line), its image with the alt text the page
 * gives it, and its body.
 */
function guardedHtml(announcement: Announcement): string {
  return [
    `<p>${announcement.title}</p>`,
    `<p>${announcement.summary}</p>`,
    ...(announcement.image
      ? [`<figure><img src="${announcement.image.path}" alt="${escapeAttribute(announcement.image.alt)}"></figure>`]
      : []),
    announcement.html,
  ].join('\n')
}

/**
 * One announcement as a content page: how the publishing-policy guard reads it, and what its own
 * page's metadata is built from (its summary is the meta description).
 */
export function announcementAsPage(announcement: Announcement): ContentPage {
  return {
    slug: `announcement-${announcement.slug}`,
    route: announcement.route,
    filePath: announcement.filePath,
    source: announcement.source,
    title: announcement.title,
    description: announcement.summary,
    navLabel: announcement.title,
    navOrder: Number.MAX_SAFE_INTEGER,
    excludeFromNavigation: true,
    draft: false,
    // Its names are checked against consent as of its own date (the coach's ruling of 2026-12-03).
    consentSeason: seasonOf(announcement.date),
    html: announcement.html,
    guardedHtml: guardedHtml(announcement),
    placeholders: announcement.placeholders,
  }
}

/**
 * Reads one file into an announcement, or the problems that stop it publishing. The house style,
 * the Markdown-only rule and the schema; the publishing-policy guard runs over the result in
 * checkAnnouncements, with the site's settings and consent manifest.
 */
function readAnnouncement(fileName: string, source: string): Announcement | PolicyFinding[] {
  const filePath = `${ANNOUNCEMENTS_DIRECTORY}/${fileName}`
  const slug = slugFor(fileName)
  if (slug === '') {
    return [finding(filePath, 'has a name with no letters or digits in it, so it has no web address. Rename it, for example 2026-11-03-novice-orientation.md')]
  }

  let frontMatter: unknown
  let body: string
  try {
    // An options object, even an empty one, keeps gray-matter from answering out of its cache: its
    // copy of a file it has read before has no `matter`, so the second read of an announcement in
    // one build failed (found by this task's first build with an announcement in it).
    const document = matter(source, {})
    body = document.content
    // The front matter is parsed again with its bare dates quoted, so `date: 2026-11-03` reaches
    // the schema as typed rather than as a moment in UTC, and an impossible date fails instead of
    // moving (quoteBareDates in src/lib/content.ts). The body is left exactly as written.
    frontMatter = matter(`---\n${quoteBareDates(document.matter)}\n---\n`, {}).data
  } catch (error) {
    // By place, never the parser's message, which repeats the line (v1-e37-t18).
    return [finding(filePath, `has front matter that ${unreadableYaml(error, source, 1)}`)]
  }
  const result = announcementFrontMatterSchema.safeParse(frontMatter)
  if (!result.success) {
    const issue = result.error.issues[0]!
    if (issue.code === 'unrecognized_keys') {
      // By the line its key is on, never the key, which is whatever a person typed (v1-e37-t18).
      const lines = issue.keys.map((key) => placeOfKey(source, key)?.line)
      const placed = lines.every((line) => line !== undefined)
      return [
        finding(
          filePath,
          (lines.length === 1
            ? `a front matter field${placed ? ` at line ${lines[0]}` : ''} is not a field an announcement has`
            : `front matter fields${placed ? ` at lines ${lines.join(' and ')}` : ''} are not fields an announcement has`) +
            '. The fields are title, date, expires, pinned, image and alt',
        ),
      ]
    }
    return [finding(filePath, `front matter ${formatIssues(result.error, source)}`)]
  }
  const front = result.data
  if (body.trim() === '') {
    return [finding(filePath, 'has no body. Write the announcement under the front matter')]
  }

  const problems: PolicyFinding[] = []
  // gray-matter strips the front matter, so the body starts this many lines into the file.
  const lineOffset = source.split('\n').length - body.split('\n').length
  for (const [field, value] of [
    ['title', front.title],
    ['alt', front.alt ?? ''],
  ] as const) {
    if (value.includes(EM_DASH)) {
      problems.push(finding(filePath, `the ${field} uses an em dash. ${HOUSE_STYLE_REWRITE}`))
    }
  }
  const dashedLine = body.split('\n').findIndex((line) => line.includes(EM_DASH))
  if (dashedLine >= 0) {
    problems.push(finding(filePath, `line ${dashedLine + 1 + lineOffset} uses an em dash. ${HOUSE_STYLE_REWRITE}`))
  }
  try {
    assertAcronymsAreExpanded(filePath, [front.title, front.alt ?? '', body].join('\n'))
  } catch (error) {
    if (!(error instanceof ContentValidationError)) {
      throw error
    }
    problems.push(finding(filePath, error.message.slice(`${filePath}: `.length)))
  }
  problems.push(...bodyProblems(filePath, marked.lexer(body), source, Math.max(0, source.length - body.length)))
  if (problems.length > 0) {
    return problems
  }

  const html = renderMarkdown(filePath, body)
  return {
    slug,
    route: `/${NEWS_SLUG}/${slug}/`,
    filePath,
    source,
    title: front.title,
    date: front.date,
    expires: front.expires ?? null,
    pinned: front.pinned ?? false,
    image: front.image !== undefined && front.alt !== undefined ? { path: front.image, alt: front.alt } : null,
    html,
    summary: summaryOf(html),
    placeholders: placeholderPlaces([front.title, front.alt ?? '', body].join('\n'), source),
  }
}

/**
 * The announcement files in the folder, sorted, with anything that is not one refused. A file whose
 * name carries a consented student's name is refused first, by its position in the folder, before
 * any other check could print its name: the name is the item's web address, and a build log
 * carries none (docs/policies/website-publishing.md, Students 10; v1-e37-t18). The position counts
 * every file in the folder in alphabetical order, README.md and hidden files left out.
 */
function announcementFiles(directory: string, consent: MediaConsent): { files: string[]; problems: PolicyFinding[] } {
  if (!existsSync(directory)) {
    return { files: [], problems: [] }
  }
  const files: string[] = []
  const problems: PolicyFinding[] = []
  const entries = readdirSync(directory, { withFileTypes: true })
    .filter((entry) => entry.name !== ANNOUNCEMENTS_README && !entry.name.startsWith('.'))
    .sort((left, right) => left.name.localeCompare(right.name))
  for (const [index, entry] of entries.entries()) {
    if (identifierNamesStudent(entry.name.replace(/\.md$/i, ''), consent)) {
      problems.push(
        finding(
          `${ANNOUNCEMENTS_DIRECTORY}, file ${index + 1} in alphabetical order`,
          "has a file name containing a student's name from content/media-consent.yaml. The file " +
            "name is the announcement's web address, and carries no name: rename it for what it " +
            'announces',
          'Students 10',
        ),
      )
      continue
    }
    if (!entry.isFile() || !entry.name.endsWith('.md')) {
      problems.push(
        finding(
          `${ANNOUNCEMENTS_DIRECTORY}/${entry.name}`,
          'is not an announcement file. Each announcement is one Markdown file directly in this ' +
            'folder, with a name ending in .md',
        ),
      )
      continue
    }
    files.push(entry.name)
  }
  return { files, problems }
}

/**
 * True when a site path such as /brand/mark.png is a file in the public folder, spelled exactly as
 * the file is named. The bucket and the CDN match a path letter for letter, so /Brand/mark.png is a
 * broken image in prod even where a Mac's disk, which ignores case, finds the file; each part of
 * the path is therefore looked up among its folder's names rather than opened. A folder's names
 * never include "." or "..", so a path that steps out of the folder is never one either, and nor
 * is a path that names a folder.
 */
export function isPublicFile(publicDirectory: string, sitePath: string): boolean {
  let parts: string[]
  try {
    parts = sitePath
      .split('/')
      .filter((part) => part !== '')
      .map((part) => decodeURIComponent(part))
  } catch {
    return false
  }
  let path = publicDirectory
  for (const part of parts) {
    if (!existsSync(path) || !statSync(path).isDirectory() || !readdirSync(path).includes(part)) {
      return false
    }
    path = join(path, part)
  }
  return statSync(path).isFile()
}

/**
 * The pictures an announcement shows that are not files the site serves (v1-e37-t16). The guard
 * finds an image's media-consent entry by its path, so a path mistyped alike in the file and in
 * the entry passed it and published a broken image; this looks for the file itself.
 */
function missingPictures(location: string, announcement: Announcement, publicDirectory: string): PolicyFinding[] {
  return [...new Set(referencedImages(guardedHtml(announcement)))]
    .filter((path) => !isPublicFile(publicDirectory, path))
    .map((path) => {
      // By its place, never its path, which a person named (v1-e37-t18).
      const place = placeOfText(announcement.source, path)
      return finding(
        location,
        `shows an image ${place === null ? 'somewhere in the file' : `at ${describePlace(place)}`}, which ` +
          'is not a file in site/public/. Correct the path, letter case included, in this file and ' +
          'in its entry in content/media-consent.yaml',
        'Photos and media consent 4',
      )
    })
}

/**
 * Every announcement file checked, without throwing: the ones that pass, newest first, and every
 * problem with the others. loadAnnouncements is the build's use of it; tests read both halves.
 * Pictures are looked for in `publicDirectory`, site/public/ unless a test gives another.
 */
export function checkAnnouncements(
  contentDirectory: string = defaultContentDirectory(),
  publicDirectory: string = defaultPublicDirectory(),
): AnnouncementsCheck {
  const directory = join(contentDirectory, 'announcements')
  const settings = loadSiteSettings(contentDirectory)
  const consent = loadMediaConsent(contentDirectory)
  const { files, problems } = announcementFiles(directory, consent)

  const read: Announcement[] = []
  files.forEach((fileName) => {
    const outcome = readAnnouncement(fileName, readFileSync(join(directory, fileName), 'utf8'))
    if (Array.isArray(outcome)) {
      problems.push(...outcome)
      return
    }
    // The guard every page goes through, with this file's own copy. [[TBD]] markers are left to
    // the layout's guard, which fails a prod build on them and lets a dev preview show the badge.
    const { errors } = checkPublishingPolicy({
      pages: [{ ...announcementAsPage(outcome), placeholders: [] }],
      settings,
      consent,
    })
    if (errors.length > 0) {
      // Once each: the summary repeats the body's opening, and a linked address is in the link
      // text and its target, so the guard meets the same problem more than once in one file.
      const seen = new Set<string>()
      for (const error of errors) {
        if (!seen.has(describeFinding(error))) {
          seen.add(describeFinding(error))
          problems.push(error)
        }
      }
      return
    }
    // Once the guard has found the picture's consent entry, the file has to be there too.
    const missing = missingPictures(outcome.filePath, outcome, publicDirectory)
    if (missing.length > 0) {
      problems.push(...missing)
      return
    }
    read.push(outcome)
  })

  const bySlug = new Map<string, Announcement[]>()
  for (const announcement of read) {
    bySlug.set(announcement.slug, [...(bySlug.get(announcement.slug) ?? []), announcement])
  }
  for (const [slug, sharing] of bySlug) {
    if (sharing.length > 1) {
      problems.push(
        finding(
          ANNOUNCEMENTS_DIRECTORY,
          `${sharing.map((announcement) => announcement.filePath).join(' and ')} would both publish ` +
            `at /${NEWS_SLUG}/${slug}/, because a file's name is its address. Rename one of them`,
        ),
      )
    }
  }

  return {
    announcements: read
      .filter((announcement) => bySlug.get(announcement.slug)!.length === 1)
      .sort(compareNewestFirst),
    problems,
  }
}

/** Thrown by the build when an announcement file cannot be published. */
export class AnnouncementsError extends ContentValidationError {
  readonly problems: PolicyFinding[]

  constructor(problems: PolicyFinding[]) {
    super(
      ANNOUNCEMENTS_DIRECTORY,
      'cannot be published:\n' + problems.map((problem) => `  ${describeFinding(problem)}`).join('\n'),
    )
    this.name = 'AnnouncementsError'
    this.problems = problems
  }
}

/**
 * Every announcement file, checked. Any problem with any file fails the build, in every
 * environment, naming each file and rule; published or not, every file is held to the same rules.
 */
export function loadAnnouncements(
  contentDirectory: string = defaultContentDirectory(),
  publicDirectory: string = defaultPublicDirectory(),
): Announcement[] {
  const { announcements, problems } = checkAnnouncements(contentDirectory, publicDirectory)
  if (problems.length > 0) {
    throw new AnnouncementsError(problems)
  }
  return announcements
}

export function loadNewsLabels(contentDirectory: string = defaultContentDirectory()): NewsLabels {
  const { data, source } = readYamlFile(contentDirectory, 'news.yaml', NEWS_CONTENT_FILE)
  const result = newsContentSchema.safeParse(data)
  if (!result.success) {
    throw new ContentValidationError(NEWS_CONTENT_FILE, `invalid news labels (${formatIssues(result.error, source)})`)
  }
  const { labels } = result.data
  const strings = Object.values(labels)
  if (strings.some((value) => value.includes(EM_DASH))) {
    throw new ContentValidationError(NEWS_CONTENT_FILE, `uses an em dash. ${HOUSE_STYLE_REWRITE}`)
  }
  assertAcronymsAreExpanded(NEWS_CONTENT_FILE, strings.join('\n'))
  return labels
}

/** The announcements published on the build date, newest first, for the pages and the sitemap. */
export function loadPublishedAnnouncements(
  contentDirectory: string = defaultContentDirectory(),
  buildDate: string = readBuildDate(),
): Announcement[] {
  return publishedAnnouncements(loadAnnouncements(contentDirectory), buildDate)
}

/**
 * The announcements and content/news.yaml as the layout's publishing-policy guard reads them:
 * every file, published or not, so a [[TBD]] marker fails a prod build and shows in a dev preview,
 * and the guard's list is still everything with copy in it. loadAnnouncements() has already
 * refused any other problem, in every environment.
 */
export function announcementsGuardedContent(contentDirectory: string = defaultContentDirectory()): ContentPage[] {
  const labels = Object.values(loadNewsLabels(contentDirectory)).join('\n\n')
  const source = readFileSync(join(contentDirectory, 'news.yaml'), 'utf8')
  return [
    {
      slug: 'news-labels',
      route: `/${NEWS_SLUG}/`,
      filePath: NEWS_CONTENT_FILE,
      source,
      title: NEWS_CONTENT_FILE,
      description: NEWS_CONTENT_FILE,
      navLabel: NEWS_CONTENT_FILE,
      navOrder: Number.MAX_SAFE_INTEGER,
      excludeFromNavigation: true,
      draft: false,
      html: labels,
      guardedHtml: labels,
      placeholders: placeholderPlaces(labels, source),
    },
    ...loadAnnouncements(contentDirectory).map(announcementAsPage),
  ]
}

import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import { z } from 'zod'

import {
  ContentValidationError,
  PLACEHOLDER_PATTERN,
  defaultContentDirectory,
  parseYamlFile,
} from './content'
import type { ContentPage } from './content'

/**
 * The media-consent manifest: who the site may name, and which images it may publish.
 *
 * It implements the consent rules in docs/policies/website-publishing.md (Students 1-2, Photos
 * and media consent 4, Consent renewal and the start-of-season check). Consent expires at the end
 * of each season, so every entry carries the season it was granted for and the date a coach last
 * confirmed it with the activities office. Nothing here identifies a student beyond the name the
 * site already prints: `consentReference` is opaque and the mapping lives with the activities
 * office, never in this repository.
 */

export const MEDIA_CONSENT_FILE = 'content/media-consent.yaml'

/** A season runs 1 August to 31 July and is written `2026-27`. */
export const SEASON_PATTERN = /^\d{4}-\d{2}$/

const isoDate = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/, 'must be an ISO date, for example 2026-09-18')

const season = z.string().regex(SEASON_PATTERN, 'must look like 2026-27')

/**
 * The consent that stood for a season before the entry's own: kept so that season's items keep the
 * names they were published with (the coach's ruling of 2026-12-03, v1-e37-t16). A record points
 * at a form the office confirmed, so a reference still to come is no record at all.
 */
export const earlierSeasonSchema = z.object({
  season,
  consentReference: z.string().min(1),
  dateChecked: isoDate,
})

/**
 * The full published form is "Jordan Rivera (2028)", so an entry that chooses it carries the year
 * it prints; without one the build would have nothing to put in the brackets (v1-e37-t06).
 *
 * `season`, `consentReference` and `dateChecked` are the latest consent on file. `earlierSeasons`
 * holds the records of seasons before it (v1-e37-t16). One entry per student holds them all, so
 * deleting it, or changing its publishedForm, takes the name off every season's items at once:
 * Removal on request always wins.
 */
export const consentedStudentSchema = z
  .object({
    publishedName: z.string().min(1),
    publishedForm: z.enum(['full-name-and-class-year', 'first-name-only']),
    graduationYear: z.number().int().optional(),
    consentReference: z.string().min(1),
    season,
    dateChecked: isoDate,
    earlierSeasons: z.array(earlierSeasonSchema).optional(),
  })
  .refine(
    (student) => student.publishedForm !== 'full-name-and-class-year' || student.graduationYear !== undefined,
    { path: ['graduationYear'], message: 'is required when publishedForm is full-name-and-class-year' },
  )
  .superRefine((student, ctx) => {
    const seen = new Set<string>()
    for (const [index, record] of (student.earlierSeasons ?? []).entries()) {
      if (record.season >= student.season) {
        ctx.addIssue({
          code: 'custom',
          path: ['earlierSeasons', index, 'season'],
          message: `must be a season before the entry's own (${student.season})`,
        })
      }
      if (seen.has(record.season)) {
        ctx.addIssue({
          code: 'custom',
          path: ['earlierSeasons', index, 'season'],
          message: `${record.season} is recorded twice`,
        })
      }
      seen.add(record.season)
      if (isReferenceToCome(record.consentReference)) {
        ctx.addIssue({
          code: 'custom',
          path: ['earlierSeasons', index, 'consentReference'],
          message: "an earlier season's record points at a form the office confirmed, never a reference still to come",
        })
      }
    }
  })

export const consentedImageSchema = z.object({
  path: z.string().min(1),
  consentReference: z.string().min(1),
  depicts: z.string().min(1),
  season,
  dateChecked: isoDate,
})

export const nonPersonImageSchema = z.object({
  path: z.string().min(1),
  reason: z.string().min(1),
})

/**
 * The ordinary single words permittedNamePhrases may hold (v1-e37-t03 acceptance criterion 7).
 *
 * A one-word entry covers that word wherever it appears in a run of capitals, so a list that grew
 * a word at a time would come to cover a student's name a word at a time: the bare-word guard the
 * v1-e36-t07 review replaced with phrases. These earn their place because they begin a sentence or
 * a heading, or sit beside a date, immediately before a reviewed phrase, and are nobody's name in
 * the copy: articles and sentence openers, the one product name the schedule's subscribe
 * instructions use, and the days and months. Any other one-word entry fails the build. Adding a
 * word here is a code change, so it is reviewed as one; it is never a student's name or part of one.
 */
export const REVIEWED_SINGLE_WORDS: readonly string[] = [
  'The',
  'In',
  'Email',
  'Joining',
  'Outlook',
  'Monday',
  'Mondays',
  'Tuesday',
  'Tuesdays',
  'Wednesday',
  'Wednesdays',
  'Thursday',
  'Thursdays',
  'Friday',
  'Fridays',
  'Saturday',
  'Saturdays',
  'Sunday',
  'Sundays',
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
]

const REVIEWED_SINGLE_WORD_SET: ReadonlySet<string> = new Set(
  REVIEWED_SINGLE_WORDS.map((word) => word.toLowerCase()),
)

export const mediaConsentSchema = z.object({
  season,
  students: z.array(consentedStudentSchema),
  images: z.array(consentedImageSchema),
  nonPersonImages: z.array(nonPersonImageSchema),
  /**
   * Capitalised phrases the site is allowed to print: school names, organisations, places and the
   * ordinary words that sit beside them. Phrases, not words, so that reviewing "Blue Valley West
   * High School" does not leave Blue, Valley and West permitted on their own for ever
   * (the v1-e36-t07 review). See `unreviewedNames` in src/lib/publishing-policy.ts.
   */
  permittedNamePhrases: z.array(z.string().min(1)).superRefine((phrases, ctx) => {
    for (const [index, phrase] of phrases.entries()) {
      const words = phrase.trim().split(/\s+/)
      if (words.length === 1 && !REVIEWED_SINGLE_WORD_SET.has(phrase.trim().toLowerCase())) {
        // Named by its position in the list, never quoted: a single word here is most likely a
        // student's first name, and a build log carries none (Students 10; v1-e37-t18).
        ctx.addIssue({
          code: 'custom',
          path: [index],
          message:
            `is a single word. The list holds reviewed phrases, written as the ` +
            'site prints them, such as "Whitefish Bay High School", so that reviewing a name ' +
            'never permits its words on their own. Add the whole phrase. A one-word entry is ' +
            'allowed only from REVIEWED_SINGLE_WORDS in src/lib/media-consent.ts, and a student ' +
            "is never added here: a student's name goes in `students`",
        })
      }
    }
  }),
})

export type ConsentedStudent = z.infer<typeof consentedStudentSchema>
export type ConsentedImage = z.infer<typeof consentedImageSchema>
export type MediaConsent = z.infer<typeof mediaConsentSchema>

/** 1 August of the first year in the label, the day the season's consent forms start. */
export function seasonStart(label: string): Date {
  const startYear = Number.parseInt(label.slice(0, 4), 10)
  return new Date(Date.UTC(startYear, 7, 1))
}

/** 31 July of the second year in the label, the season's last day, a year on from seasonStart. */
export function seasonEnd(label: string): Date {
  return new Date(Date.UTC(seasonStart(label).getUTCFullYear() + 1, 6, 31))
}

/**
 * True when the entry's consent is for another season, or a coach last confirmed it outside the
 * current season: before it began, which means the start-of-season check has not been run on it
 * yet, or after its last day, which no check made in the season can be (v1-e37-t13). An entry
 * like this is a warning in itself, since it may well still be good but nobody has looked; a
 * name or an image a page actually publishes against it is an error (src/lib/publishing-policy.ts).
 */
export function isStale(entry: { season: string; dateChecked: string }, currentSeason: string): boolean {
  return (
    entry.season !== currentSeason ||
    new Date(entry.dateChecked) < seasonStart(currentSeason) ||
    isCheckedAfterSeason(entry, currentSeason)
  )
}

/**
 * True when the entry's dateChecked is after the season's last day, which no check made in the
 * season can be: usually a mistyped year, 2027-09-18 for 2026-09-18. isStale counts it, and the
 * warning for such an entry says so (src/lib/publishing-policy.ts, v1-e37-t14).
 */
export function isCheckedAfterSeason(entry: { dateChecked: string }, season: string): boolean {
  return new Date(entry.dateChecked) > seasonEnd(season)
}

/** The season a date falls in: 2026-11-02 is in 2026-27, and 2027-07-31 is its last day. */
export function seasonOf(date: string): string {
  const year = Number.parseInt(date.slice(0, 4), 10)
  const startYear = date.slice(5) >= '08-01' ? year : year - 1
  return `${startYear}-${String((startYear + 1) % 100).padStart(2, '0')}`
}

/**
 * The season whose consent an item's names are checked against: the item's own season, or the
 * current one when that is earlier (the coach's ruling of 2026-12-03, v1-e37-t16). An item from
 * an earlier season keeps the names that season's consent allowed; any other item, new or dated
 * ahead, needs current consent.
 */
export function consentSeasonFor(itemSeason: string, currentSeason: string): string {
  return itemSeason < currentSeason ? itemSeason : currentSeason
}

/**
 * True when the entry records consent for the season, confirmed inside it: its latest record, or
 * one of its earlierSeasons. The same test isStale applies to the latest record.
 */
export function hasConsentFor(entry: ConsentedStudent, forSeason: string): boolean {
  return [entry, ...(entry.earlierSeasons ?? [])].some(
    (record) => record.season === forSeason && !isStale(record, forSeason),
  )
}

/**
 * True when the student had graduated before the season began: the class of 2027 by 2027-28. Such
 * an entry is kept only for earlier seasons' items, since no form is to come.
 */
export function hasGraduated(entry: ConsentedStudent, currentSeason: string): boolean {
  return entry.graduationYear !== undefined && entry.graduationYear <= seasonStart(currentSeason).getUTCFullYear()
}

/**
 * A student's name as the site prints it, "Jordan Rivera (2028)", for an item whose names are
 * checked against `forSeason` (consentSeasonFor), or null when the entry allows no full name:
 * no consent recorded for that season (hasConsentFor), or a family's request for the first name
 * only (docs/policies/website-publishing.md, Students 1, 2 and 4). The one definition of the
 * published form: a result's line is built from it (src/lib/results.ts), and the guard holds every
 * other page and announcement to it (src/lib/publishing-policy.ts, v1-e37-t16), so the two can
 * never disagree.
 */
export function publishedNameOf(entry: ConsentedStudent, forSeason: string): string | null {
  if (
    !hasConsentFor(entry, forSeason) ||
    entry.publishedForm !== 'full-name-and-class-year' ||
    entry.graduationYear === undefined
  ) {
    return null
  }
  return `${entry.publishedName} (${entry.graduationYear})`
}

export function loadMediaConsent(contentDirectory: string = defaultContentDirectory()): MediaConsent {
  const absolutePath = join(contentDirectory, 'media-consent.yaml')
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(MEDIA_CONSENT_FILE, 'file is missing')
  }
  // Read through gray-matter's YAML parser, the same one the pages and site.yaml use, with every
  // bare date quoted first. Without that, `dateChecked: 2026-09-18` as the comments in the file
  // show it parsed as a Date and failed the string schema, so the first real entry written the
  // documented way would have failed the build (found in v1-e37-t06).
  const result = mediaConsentSchema.safeParse(
    parseYamlFile(MEDIA_CONSENT_FILE, readFileSync(absolutePath, 'utf8'), true),
  )
  if (!result.success) {
    const detail = result.error.issues
      .map((issue) => `${issue.path.join('.')}: ${issue.message}`)
      .join('; ')
    throw new ContentValidationError(MEDIA_CONSENT_FILE, `invalid manifest (${detail})`)
  }
  return result.data
}

/** True when a consent reference is still a `[[TBD]]` marker: the office has not supplied it yet. */
export function isReferenceToCome(reference: string): boolean {
  return new RegExp(PLACEHOLDER_PATTERN.source).test(reference)
}

/**
 * The facts the manifest is still waiting for: a consent reference written as a `[[TBD: ...]]`
 * marker because the activities office has not supplied it yet. Each is named by its position
 * in the list, never by the student's name, the image's path or the marker's note, because the
 * guard prints these in every build (docs/policies/website-publishing.md, Students 10; v1-e37-t18).
 */
export function consentPlaceholders(consent: MediaConsent): string[] {
  return [
    ...consent.students.flatMap((student, index) =>
      isReferenceToCome(student.consentReference)
        ? [`a [[TBD]] marker in the consentReference of student entry ${index + 1}`]
        : [],
    ),
    ...consent.images.flatMap((image, index) =>
      isReferenceToCome(image.consentReference)
        ? [`a [[TBD]] marker in the consentReference of image entry ${index + 1}`]
        : [],
    ),
  ]
}

/** A name or a file name as a web address writes it: lower case words joined by hyphens. */
export function slugOf(text: string): string {
  return text
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

/**
 * True when a lower-case identifier (an announcement's file name, a tournament's id) carries a
 * consented student's whole name, hyphenated as a slug writes it. Only names the manifest knows
 * can be recognised, and only full names: a first name alone is too often an ordinary word. A
 * message prints such an identifier never, naming its entry by position instead (v1-e37-t18).
 */
export function identifierNamesStudent(identifier: string, consent: MediaConsent): boolean {
  const slug = `-${slugOf(identifier)}-`
  return consent.students
    .map((student) => student.publishedName)
    .filter((name) => name.trim().split(/\s+/).length > 1)
    .some((name) => slug.includes(`-${slugOf(name)}-`))
}

/**
 * content/media-consent.yaml as the publishing-policy guard sees it: no copy, only the gaps. An
 * unfilled consent reference is then reported like any other [[TBD]] marker: printed by a dev
 * build, so the preview still comes up for review, and fatal to a prod build, so nothing reaches
 * the public site on a consent nobody can point to (v1-e37-t06). src/app/layout.tsx passes it.
 */
export function consentGuardedContent(contentDirectory: string = defaultContentDirectory()): ContentPage[] {
  return [
    {
      slug: 'media-consent',
      route: '/',
      filePath: MEDIA_CONSENT_FILE,
      source: '',
      title: MEDIA_CONSENT_FILE,
      description: MEDIA_CONSENT_FILE,
      navLabel: MEDIA_CONSENT_FILE,
      navOrder: Number.MAX_SAFE_INTEGER,
      excludeFromNavigation: true,
      draft: false,
      html: '',
      guardedHtml: '',
      placeholders: consentPlaceholders(loadMediaConsent(contentDirectory)),
    },
  ]
}

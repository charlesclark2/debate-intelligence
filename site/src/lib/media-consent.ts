import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import matter from 'gray-matter'
import { z } from 'zod'

import {
  ContentValidationError,
  PLACEHOLDER_PATTERN,
  defaultContentDirectory,
  findPlaceholders,
  quoteBareDates,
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
 * The full published form is "Jordan Rivera (2028)", so an entry that chooses it carries the year
 * it prints; without one the build would have nothing to put in the brackets (v1-e37-t06).
 */
export const consentedStudentSchema = z
  .object({
    publishedName: z.string().min(1),
    publishedForm: z.enum(['full-name-and-class-year', 'first-name-only']),
    graduationYear: z.number().int().optional(),
    consentReference: z.string().min(1),
    season,
    dateChecked: isoDate,
  })
  .refine(
    (student) => student.publishedForm !== 'full-name-and-class-year' || student.graduationYear !== undefined,
    { path: ['graduationYear'], message: 'is required when publishedForm is full-name-and-class-year' },
  )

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
    for (const phrase of phrases) {
      const words = phrase.trim().split(/\s+/)
      if (words.length === 1 && !REVIEWED_SINGLE_WORD_SET.has(phrase.trim().toLowerCase())) {
        ctx.addIssue({
          code: 'custom',
          message:
            `"${phrase.trim()}" is a single word. The list holds reviewed phrases, written as the ` +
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
  const checked = new Date(entry.dateChecked)
  return (
    entry.season !== currentSeason || checked < seasonStart(currentSeason) || checked > seasonEnd(currentSeason)
  )
}

/**
 * A student's name as the site prints it this season, "Jordan Rivera (2028)", or null when the
 * entry allows no full name: consent for another season or not confirmed in this one (isStale), or
 * a family's request for the first name only (docs/policies/website-publishing.md, Students 1, 2
 * and 4). The one definition of the published form: a result's line is built from it
 * (src/lib/results.ts), and the guard holds every other page and announcement to it
 * (src/lib/publishing-policy.ts, v1-e37-t16), so the two can never disagree.
 */
export function publishedNameOf(entry: ConsentedStudent, currentSeason: string): string | null {
  if (
    isStale(entry, currentSeason) ||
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
  const parsed = matter(`---\n${quoteBareDates(readFileSync(absolutePath, 'utf8'))}\n---\n`)
  const result = mediaConsentSchema.safeParse(parsed.data)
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
 * in the list, never by the student's name, because the guard prints these in every build
 * (docs/policies/website-publishing.md, Students 10).
 */
export function consentPlaceholders(consent: MediaConsent): string[] {
  return [
    ...consent.students.flatMap((student, index) =>
      isReferenceToCome(student.consentReference)
        ? [`${findPlaceholders(student.consentReference)[0] || 'TBD'} (consentReference of student entry ${index + 1})`]
        : [],
    ),
    ...consent.images.flatMap((image) =>
      isReferenceToCome(image.consentReference)
        ? [`${findPlaceholders(image.consentReference)[0] || 'TBD'} (consentReference of image ${image.path})`]
        : [],
    ),
  ]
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

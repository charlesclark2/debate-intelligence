import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { AnnouncementField, ContentPage, SiteSettings } from '@/lib/content'
import {
  announcementFields,
  loadGuardedContent,
  loadPages,
  loadSiteSettings,
  PLACEHOLDER_PATTERN,
  parsePage,
} from '@/lib/content'
import type { MediaConsent } from '@/lib/media-consent'
import {
  consentGuardedContent,
  consentPlaceholders,
  REVIEWED_SINGLE_WORDS,
  consentSeasonFor,
  consentedStudentSchema,
  hasConsentFor,
  hasGraduated,
  isStale,
  loadMediaConsent,
  seasonEnd,
  seasonOf,
  seasonStart,
} from '@/lib/media-consent'
import {
  PublishingPolicyError,
  checkPublishingPolicy,
  describeFinding,
  enforcePublishingPolicy,
  referencedImages,
  resetPolicyReporting,
  unreviewedNames,
} from '@/lib/publishing-policy'
import { announcementsGuardedContent, checkAnnouncements } from '@/lib/announcements'
import { resultsGuardedContent } from '@/lib/results'
import { loadSchedule, scheduleGuardedContent } from '@/lib/tournaments'

import { announcementsContent } from './announcements-fixture'
import { ROLLED_OVER, STUDENTS, contentWith, replaceOnce, rolledOver, shippedContentWith, withConsent } from './content-fixture'

/**
 * The content guard (v1-e36-t04 acceptance criterion 3).
 *
 * docs/policies/website-publishing.md is the rule book; this suite is the part of it a build can
 * check by itself, so that an address, a phone number, an unconsented photograph, a half-written
 * page or a third-party embed cannot reach prod because nobody happened to look. The consent
 * entries carry a season and a date checked, because the district's media-consent form renews
 * annually: a prod build fails on a missing entry and warns on one that predates the current
 * season, which makes a skipped start-of-season check visible without anyone remembering it.
 */

const PROD: NodeJS.ProcessEnv = { ...process.env, SITE_ENV: 'prod' }
const DEV: NodeJS.ProcessEnv = { ...process.env, SITE_ENV: 'dev' }

/**
 * The season the guard's own cases are written for, set on the manifest they check, so they hold
 * whatever season the shipped manifest is in: at a season change only the content files change
 * (v1-e37-t11).
 */
const CASE_SEASON = '2026-27'

const settings = loadSiteSettings()
const consent = loadMediaConsent()

/** Builds a one-page site from inline Markdown, through the real loader. */
function pageFrom(markdown: string, slug = 'example'): ContentPage {
  return parsePage(
    slug,
    `content/pages/${slug}.md`,
    `---\ntitle: Example page\ndescription: An example.\n---\n\n${markdown}\n`,
  )
}

function check(markdown: string, overrides: Partial<MediaConsent> = {}) {
  return checkPublishingPolicy({
    pages: [pageFrom(markdown)],
    settings,
    consent: { ...consent, ...overrides },
  })
}

function messages(markdown: string, overrides: Partial<MediaConsent> = {}): string {
  return check(markdown, overrides)
    .errors.map((finding) => finding.message)
    .join('\n')
}

/**
 * What must hold of every image entry in a content directory's consent manifest, whichever
 * photographs it lists: a consent reference that has been filled in, and consent for the
 * manifest's season, confirmed inside it. The manifest's loader already refuses an entry with no
 * reference or no season (src/lib/media-consent.ts); this adds that they are this season's, as
 * the student entries' check below does. A problem names the image by its path, never by who it
 * shows (v1-e37-t11).
 */
function imageEntryProblems(directory?: string): string[] {
  const manifest = loadMediaConsent(directory)
  const lastDay = `${Number(manifest.season.slice(0, 4)) + 1}-07-31`
  return manifest.images.flatMap((image) => [
    ...(new RegExp(PLACEHOLDER_PATTERN.source).test(image.consentReference)
      ? [`image ${image.path}: its consent reference is still to come`]
      : []),
    ...(image.season !== manifest.season
      ? [`image ${image.path}: its consent is for season ${image.season}, not ${manifest.season}`]
      : isStale(image, manifest.season) || image.dateChecked > lastDay
        ? [`image ${image.path}: its consent was last checked ${image.dateChecked}, outside season ${manifest.season}`]
        : []),
  ])
}

/** An image entry for the current season, consented, with invented values. */
function consentedImage(seasonYear: number): Record<string, string | undefined> {
  return {
    path: '/photos/planted-orientation.jpg',
    consentReference: 'MC-PLANT-001',
    depicts: '2 team members, both covered',
    season: `'${seasonYear}-${String(seasonYear + 1).slice(2)}'`,
    dateChecked: `${seasonYear}-09-18`,
  }
}

/**
 * Adds an image entry at the head of the manifest's `images:` list, whether it holds entries or
 * is `[]`. A field set to undefined is left out.
 */
function withImage(fields: Record<string, string | undefined>): (source: string) => string {
  return (source) => {
    const entry = Object.entries(fields)
      .filter(([, value]) => value !== undefined)
      .map(([key, value], index) => `${index === 0 ? '  - ' : '    '}${key}: ${value}`)
      .join('\n')
    const opened = source.replace(/^images: \[\]$/m, 'images:')
    if (!/^images:$/m.test(opened)) {
      throw new Error('withImage: no `images:` list in content/media-consent.yaml')
    }
    return opened.replace(/^images:$/m, `images:\n${entry}`)
  }
}

/** Every publishing-policy error in a content directory, as the build's guard reports them. */
function guardErrors(directory: string): string[] {
  return checkPublishingPolicy({
    pages: [
      ...loadGuardedContent(directory),
      ...scheduleGuardedContent(directory),
      ...resultsGuardedContent(directory),
      ...announcementsGuardedContent(directory),
      ...consentGuardedContent(directory),
    ],
    settings: loadSiteSettings(directory),
    consent: loadMediaConsent(directory),
  }).errors.map((error) => `${error.location}: ${error.message}`)
}

beforeEach(() => {
  resetPolicyReporting()
})

describe('email addresses', () => {
  it('accepts an address that is in the allowlist in content/site.yaml', () => {
    expect(check('Write to <charles.clark@wfbschools.com>.').errors).toEqual([])
  })

  it('rejects any other address, however plausible', () => {
    const message = messages('Write to <debate@wfbschools.com>.')
    expect(message).toMatch(/publishes an email address at line 6, column 11, which is not in the allowlist/)
    expect(message).not.toMatch(/debate@/)
  })

  it('rejects a student address, which no consent can ever permit', () => {
    expect(messages('Ask <jordan.rivera@students.wfbschools.com>.')).toMatch(
      /not in the allowlist/,
    )
  })

  it('ignores a Remind group code, which is not an address', () => {
    expect(check('Join the Remind group with the code @debatewfb.').errors).toEqual([])
  })
})

describe('phone numbers', () => {
  it.each([
    ['414-963-3921'],
    ['(414) 963-3921'],
    ['414.963.3921'],
    ['+1 414 963 3921'],
  ])('rejects %s, because the site publishes none', (number) => {
    expect(messages(`Call ${number}.`)).toMatch(/looks like a phone number/)
  })

  it('does not mistake a season label, a year range or a time for a phone number', () => {
    expect(check('The 2026-27 season runs 2026-2027, and practice is at 8:00 AM.').errors).toEqual([])
  })
})

describe('images and media consent', () => {
  it('accepts an image listed as having nobody in it', () => {
    expect(check('![The team mark](/brand/wfb-mark-navy-transparent.png)').errors).toEqual([])
  })

  it('rejects an image with no entry in the manifest at all', () => {
    const message = messages('![The team at state](/photos/state-2026.jpg)')
    expect(message).toMatch(
      /references an image at line 6, column 22, which has no entry in content\/media-consent\.yaml/,
    )
    expect(message).not.toMatch(/state-2026/)
  })

  it('accepts an image with a current-season consent entry', () => {
    const images = [
      {
        path: '/photos/orientation.jpg',
        consentReference: 'MC-2026-014',
        depicts: '2 team members, both covered',
        season: CASE_SEASON,
        dateChecked: '2026-09-18',
      },
    ]
    expect(check('![Two debaters](/photos/orientation.jpg)', { season: CASE_SEASON, images }).errors).toEqual([])
  })

  it('finds an image referenced from HTML as well as from Markdown', () => {
    expect(referencedImages('<img src="/photos/a.jpg" alt="">')).toEqual(['/photos/a.jpg'])
    expect(referencedImages('![alt](/photos/b.jpg?v=2)')).toEqual(['/photos/b.jpg'])
  })
})

/**
 * A photograph publishes only against a current-season consent form (docs/policies/
 * website-publishing.md, Photos and media consent 4), so an image a page shows whose entry has
 * lapsed is an error, as a named student's lapsed entry is: it fails a prod build, and a dev build
 * prints it with the guard's other problems. Until v1-e37-t12 it was only a warning in both. The
 * image path and reference are invented.
 */
describe('an image whose consent has lapsed', () => {
  const PATH = '/photos/planted-orientation.jpg'
  const consented = {
    path: PATH,
    consentReference: 'MC-PLANT-001',
    depicts: '2 team members, both covered',
    season: CASE_SEASON,
    dateChecked: '2026-09-18',
  }
  const lapses = [
    [
      'consent for another season',
      { season: '2025-26', dateChecked: '2025-09-18' },
      /references an image at line 6, column 36, whose consent entry, MC-PLANT-001, is for season 2025-26, checked 2025-09-18/,
    ],
    [
      'consent not checked this season',
      { dateChecked: '2026-07-04' },
      /references an image at line 6, column 36, whose consent entry, MC-PLANT-001, is for season 2026-27, checked 2026-07-04/,
    ],
    [
      'a consent reference still to come',
      { consentReference: '[[TBD: form reference from the office]]' },
      /references an image at line 6, column 36, whose consent reference is still to come \(image entry 1 in content\/media-consent\.yaml\)/,
    ],
  ] as const

  function input(entry: typeof consented | Record<string, string>) {
    return {
      pages: [pageFrom(`![Two team members at orientation](${PATH})`)],
      settings,
      consent: { ...consent, season: CASE_SEASON, images: [{ ...consented, ...entry }] },
    }
  }

  it.each(lapses)('fails a prod build on %s', (_case, entry, reason) => {
    expect(() => enforcePublishingPolicy(input(entry), PROD)).toThrow(PublishingPolicyError)
    expect(() => enforcePublishingPolicy(input(entry), PROD)).toThrow(reason)
  })

  it.each(lapses)('lets a dev build come up, printing %s with the problems', (_case, entry, reason) => {
    const printed = vi.spyOn(console, 'warn').mockImplementation(() => {})
    try {
      const report = enforcePublishingPolicy(input(entry), DEV)
      expect(report.errors.map((error) => error.message).join('\n')).toMatch(reason)
      const problems = printed.mock.calls
        .map(([block]) => String(block))
        .filter((block) => block.startsWith('Publishing policy problems, which will fail a prod build:'))
      expect(problems.join('\n')).toMatch(reason)
    } finally {
      printed.mockRestore()
    }
  })

  it('builds a consented, current-season image in prod and in dev', () => {
    expect(enforcePublishingPolicy(input(consented), PROD).errors).toEqual([])
    expect(enforcePublishingPolicy(input(consented), DEV).errors).toEqual([])
  })
})

describe('named students', () => {
  it('stays quiet about capitalised phrases whose words have all been reviewed', () => {
    expect(unreviewedNames('Email Coach Clark at Whitefish Bay High School.', consent.permittedNamePhrases))
      .toEqual([])
    expect(unreviewedNames('Martin Luther King Jr weekend', consent.permittedNamePhrases)).toEqual([])
  })

  it('flags a name made of words nobody has reviewed', () => {
    expect(unreviewedNames('Jordan Rivera won.', consent.permittedNamePhrases)).toEqual(['Jordan Rivera'])
  })

  /**
   * The v1-e36-t07 review's point, as a test. When the guard checked words, reviewing the schools
   * Coach Clark has coached at left Blue, Valley, West, North and Central permitted on their own,
   * anywhere on the site. A student with any of those as a name would have passed.
   */
  it('does not leave the words of a reviewed school permitted on their own', () => {
    expect(consent.permittedNamePhrases).toContain('Blue Valley West High School')
    expect(unreviewedNames('Blue Valley West High School hosted it.', consent.permittedNamePhrases))
      .toEqual([])
    for (const invented of ['Blue Rivera', 'West Valley', 'Olathe Jordan', 'Kansas Rivera']) {
      expect(
        unreviewedNames(`${invented} spoke second.`, consent.permittedNamePhrases),
        `${invented} should not be covered by the phrases behind it`,
      ).toEqual([invented])
    }
  })

  it('covers one run of capitals with several reviewed phrases end to end', () => {
    expect(unreviewedNames('Head Coach Charlie Clark answered.', consent.permittedNamePhrases))
      .toEqual([])
    expect(
      unreviewedNames('The Whitefish Bay High School Debate Team travels.', consent.permittedNamePhrases),
    ).toEqual([])
  })

  it('permits nothing from a one-word entry, because one word is never a run', () => {
    expect(consent.permittedNamePhrases).toContain('The')
    expect(unreviewedNames('The Rivera family came.', consent.permittedNamePhrases)).toEqual([
      'The Rivera',
    ])
  })

  it('reads a typographic apostrophe as the plain one the manifest is written with', () => {
    expect(unreviewedNames('Coach Clark’s room', ["Coach Clark's"])).toEqual([])
    expect(unreviewedNames('Coach Clark’s room', ['Coach Clark'])).toEqual(['Coach Clark’s'])
  })

  it('does not run a heading into the paragraph under it', () => {
    expect(unreviewedNames('## Joining\n\nDebate is open.', consent.permittedNamePhrases)).toEqual([])
  })

  it('fails the build when a named student has no consent entry', () => {
    const message = messages('Jordan Rivera reached quarterfinals.')
    expect(message).toMatch(
      /names something at line 6, column 1 \(13 characters of capitalised words\) that has no entry in content\/media-consent\.yaml/,
    )
    expect(message).not.toMatch(/Jordan|Rivera/)
  })

  const current = {
    publishedName: 'Jordan Rivera',
    publishedForm: 'full-name-and-class-year' as const,
    graduationYear: 2028,
    consentReference: 'MC-2026-014',
    season: CASE_SEASON,
    dateChecked: '2026-09-18',
  }

  it('passes when the student has a current-season consent entry and is named in the published form', () => {
    expect(check('Jordan Rivera (2028) reached quarterfinals.', { season: CASE_SEASON, students: [current] }).errors).toEqual([])
  })

  /**
   * The published form on every page, not only in results (Students 1; v1-e37-t16). Until then a
   * consented name passed here with its year left off. The finding names the consent entry, never
   * the student, as the warnings do (Students 10).
   */
  it.each([
    ['without the graduation year', 'Jordan Rivera reached quarterfinals.'],
    ['with another graduation year', 'Jordan Rivera (2027) reached quarterfinals.'],
    ['in the published form once and without it once', 'Jordan Rivera (2028) reached quarterfinals. Jordan Rivera spoke first.'],
  ])('fails when a current-season student is named %s, naming the entry and the rule', (_case, markdown) => {
    const { errors } = check(markdown, { season: CASE_SEASON, students: [current] })
    expect(errors).toEqual([
      {
        location: 'content/pages/example.md',
        message:
          'names the student of consent entry MC-2026-014 without the published form of the name: ' +
          'the name exactly as content/media-consent.yaml writes it, then " (2028)", every time it appears',
        rule: 'Students 1',
      },
    ])
  })

  const reduced = {
    publishedName: 'Casey Park',
    publishedForm: 'first-name-only' as const,
    consentReference: 'MC-2026-052',
    season: CASE_SEASON,
    dateChecked: '2026-09-18',
  }
  const firstNameOnly = {
    location: 'content/pages/example.md',
    message:
      'names the student of consent entry MC-2026-052 in full, and the entry allows the first ' +
      'name only. Write the first name alone, or name nobody',
    rule: 'Students 1 and 4',
  }

  it('fails when a student whose entry allows the first name only is named in full', () => {
    expect(check('Casey Park helped.', { season: CASE_SEASON, students: [reduced] }).errors).toEqual([firstNameOnly])
  })

  /** The year on its own cannot keep the name off: the form's own rule has to (a planted break). */
  it('fails the same way when that entry carries a graduation year, even written in the full form', () => {
    const withYear = { ...reduced, graduationYear: 2028 }
    expect(check('Casey Park (2028) helped.', { season: CASE_SEASON, students: [withYear] }).errors).toEqual([
      firstNameOnly,
    ])
  })

  it('fails when the only consent entry is from a previous season', () => {
    const students = [
      {
        publishedName: 'Jordan Rivera',
        publishedForm: 'full-name-and-class-year' as const,
        graduationYear: 2028,
        consentReference: 'MC-2025-003',
        season: '2025-26',
        dateChecked: '2025-09-12',
      },
    ]
    const message = messages('Jordan Rivera reached quarterfinals.', { students })
    expect(message).toMatch(
      /names the student of consent entry MC-2025-003 at line 6, column 1, whose consent entry is for season 2025-26/,
    )
    expect(message).not.toMatch(/Jordan|Rivera/)
  })
})

/**
 * Consent as of an item's own season: the coach's ruling of 2026-12-03 (v1-e37-t16, option A). A
 * page that says which season it is from (an announcement, by its date; a result, by its file's
 * season) has its names checked against that season's consent, or the current season's when that
 * is earlier: a new item needs current consent. A page that says nothing is checked against the
 * current season, as every page was before. The manifest is ROLLED_OVER, moved to 2027-28.
 */
describe("consent as of an item's own season", () => {
  const rolled = loadMediaConsent(contentWith({ 'media-consent.yaml': rolledOver() }))
  const NAMED = 'Sam Okafor (2027) reached quarterfinals.'
  const STALE =
    /names the student of consent entry MC-2026-021 at line \d+, column \d+(?: of the built page)?, whose consent entry is for season 2026-27, checked 2026-09-18\. Consent does not carry over between seasons/
  const guard = (input: Partial<Parameters<typeof checkPublishingPolicy>[0]>) =>
    checkPublishingPolicy({ pages: [], settings, consent: rolled, ...input })
  const errorText = (input: Partial<Parameters<typeof checkPublishingPolicy>[0]>) =>
    guard(input).errors.map((error) => error.message).join('\n')

  it("checks a page from last season against last season's consent", () => {
    expect(guard({ pages: [{ ...pageFrom(NAMED), consentSeason: '2026-27' }] }).errors).toEqual([])
  })

  it('checks a page that names no season against the current one', () => {
    expect(errorText({ pages: [pageFrom(NAMED)] })).toMatch(STALE)
  })

  it('holds a page from a season after the current one to current consent', () => {
    const renewedNamed = { ...pageFrom('Jordan Rivera (2028) reached quarterfinals.'), consentSeason: '2028-29' }
    expect(guard({ pages: [renewedNamed] }).errors).toEqual([])
    expect(errorText({ pages: [{ ...pageFrom(NAMED), consentSeason: '2028-29' }] })).toMatch(STALE)
  })

  it('reads the season of a date from 1 August to 31 July', () => {
    expect(seasonOf('2026-07-31')).toBe('2025-26')
    expect(seasonOf('2026-08-01')).toBe('2026-27')
    expect(seasonOf('2026-12-31')).toBe('2026-27')
    expect(seasonOf('2027-01-01')).toBe('2026-27')
    expect(seasonOf('2099-08-01')).toBe('2099-00')
  })

  it('accepts a name on a built page against any season the page shows, and only those', () => {
    const html = `<main><p>${NAMED}</p></main>`
    expect(guard({ builtPages: [{ location: '/news/', html, consentSeasons: ['2026-27', '2027-28'] }] }).errors).toEqual([])
    expect(errorText({ builtPages: [{ location: '/news/', html, consentSeasons: ['2027-28'] }] })).toMatch(STALE)
    expect(errorText({ builtPages: [{ location: '/news/', html }] })).toMatch(STALE)
  })

  it('still holds a page from last season to the published form', () => {
    const page = { ...pageFrom('Sam Okafor reached quarterfinals.'), consentSeason: '2026-27' }
    expect(errorText({ pages: [page] })).toMatch(/names the student of consent entry MC-2026-021 without the published form/)
  })

  /**
   * A graduate's entry is kept only for the earlier seasons' items: no form is to come, so the
   * start-of-season warning would be noise all season. A returning student's lapsed entry still
   * warns, because the start-of-season check is still owed on it.
   */
  it('prints no start-of-season warning for a graduate kept for earlier items, and still warns for a student not renewed', () => {
    const warnings = guard({}).warnings.map((warning) => warning.message).join('\n')
    expect(warnings).toMatch(/consent MC-2026-033 was last checked 2026-09-18 for season 2026-27/)
    expect(warnings).not.toMatch(/MC-2026-021/)
    expect(warnings).not.toMatch(/MC-2027-0/)
  })
})

/**
 * A student entry keeps the consent records of earlier seasons beside the current one, so that a
 * renewed student's earlier items keep their names (v1-e37-t16). One entry per student, so a
 * removal or a reduced-name request edits every season at once.
 */
describe("earlier seasons in a student entry", () => {
  const { renewed } = ROLLED_OVER
  const manifest = (earlierSeasons: Array<{ season: string; consentReference: string; dateChecked: string }>) =>
    contentWith({ 'media-consent.yaml': rolledOver([{ ...renewed, earlierSeasons }]) })

  it('reads them', () => {
    const entry = loadMediaConsent(contentWith({ 'media-consent.yaml': rolledOver() })).students.find(
      (student) => student.consentReference === renewed.consentReference,
    )
    expect(entry?.earlierSeasons).toEqual([{ season: '2026-27', consentReference: 'MC-2026-014', dateChecked: '2026-09-18' }])
  })

  it.each([
    ["the entry's own season", [{ season: '2027-28', consentReference: 'MC-2027-099', dateChecked: '2027-08-20' }], /students\.0\.earlierSeasons\.0\.season: must be a season before the entry's own \(2027-28\)/],
    ['a later season', [{ season: '2028-29', consentReference: 'MC-2028-099', dateChecked: '2028-08-20' }], /students\.0\.earlierSeasons\.0\.season: must be a season before the entry's own \(2027-28\)/],
    [
      'one season twice',
      [
        { season: '2026-27', consentReference: 'MC-2026-014', dateChecked: '2026-09-18' },
        { season: '2026-27', consentReference: 'MC-2026-015', dateChecked: '2026-10-18' },
      ],
      /students\.0\.earlierSeasons\.1\.season: 2026-27 is recorded twice/,
    ],
    ['a reference still to come', [{ season: '2026-27', consentReference: "'[[TBD: reference]]'", dateChecked: '2026-09-18' }], /students\.0\.earlierSeasons\.0\.consentReference: an earlier season's record points at a form the office confirmed/],
  ])('refuses a record for %s', (_case, earlierSeasons, reason) => {
    expect(() => loadMediaConsent(manifest(earlierSeasons))).toThrow(reason)
  })
})

/**
 * A check dated after the season's last day, 31 July of its second year, is not a check made in
 * that season, any more than one dated before 1 August is. Until v1-e37-t13 the build accepted
 * one, and only v1-e37-t11's tests of the shipped manifest refused it, so a prod build alone
 * would have published a name or an image on it. The name, the image and the reference are
 * invented.
 */
describe('a consent entry checked after its season ends', () => {
  const NAME = 'Jordan Rivera'
  const PATH = '/photos/planted-orientation.jpg'
  const student = {
    publishedName: NAME,
    publishedForm: 'full-name-and-class-year' as const,
    graduationYear: 2028,
    consentReference: 'MC-PLANT-001',
    season: CASE_SEASON,
  }
  const image = {
    path: PATH,
    consentReference: 'MC-PLANT-002',
    depicts: '2 team members, both covered',
    season: CASE_SEASON,
  }

  function input(markdown: string, dateChecked: string) {
    return {
      pages: [pageFrom(markdown)],
      settings,
      consent: {
        ...consent,
        season: CASE_SEASON,
        students: [{ ...student, dateChecked }],
        images: [{ ...image, dateChecked }],
      },
    }
  }

  const published = [
    [
      'a name',
      `${NAME} (2028) reached quarterfinals.`,
      /names the student of consent entry MC-PLANT-001 at line 6, column 1, whose consent entry is for season 2026-27, checked 2027-08-02/,
    ],
    [
      'an image',
      `![Two team members at orientation](${PATH})`,
      /references an image at line 6, column 36, whose consent entry, MC-PLANT-002, is for season 2026-27, checked 2027-08-02/,
    ],
  ] as const

  it.each(published)('fails a prod build on %s', (_case, markdown, reason) => {
    expect(() => enforcePublishingPolicy(input(markdown, '2027-08-02'), PROD)).toThrow(PublishingPolicyError)
    expect(() => enforcePublishingPolicy(input(markdown, '2027-08-02'), PROD)).toThrow(reason)
  })

  it.each(published)('lets a dev build come up, printing %s with the problems', (_case, markdown, reason) => {
    const printed = vi.spyOn(console, 'warn').mockImplementation(() => {})
    try {
      const report = enforcePublishingPolicy(input(markdown, '2027-08-02'), DEV)
      expect(report.errors.map((error) => error.message).join('\n')).toMatch(reason)
      const problems = printed.mock.calls
        .map(([block]) => String(block))
        .filter((block) => block.startsWith('Publishing policy problems, which will fail a prod build:'))
      expect(problems.join('\n')).toMatch(reason)
    } finally {
      printed.mockRestore()
    }
  })

  it.each(published)('builds %s checked on 31 July, the season\'s last day, in prod and in dev', (_case, markdown) => {
    expect(enforcePublishingPolicy(input(markdown, '2027-07-31'), PROD).errors).toEqual([])
    expect(enforcePublishingPolicy(input(markdown, '2027-07-31'), DEV).errors).toEqual([])
  })
})

/**
 * The front matter a page publishes outside its body (v1-e37-t02 review, change 1). A title is
 * the page's <h1> and its <title>, a description is the meta description a search result or a
 * shared link shows, and a navLabel is printed in the navigation. Until the review only the export
 * checks read them, and scripts/site_deploy.sh runs no checks, so a student named in a title went
 * through a clean prod build.
 */
describe("a page's title, description and navigation label", () => {
  function pageWith(frontMatter: string): ContentPage {
    return parsePage('example', 'content/pages/example.md', `---\n${frontMatter}\n---\n\nBody.\n`)
  }

  function errorsFor(page: ContentPage): string {
    return checkPublishingPolicy({ pages: [page], settings, consent })
      .errors.map((error) => `${error.location}: ${error.message}`)
      .join('\n')
  }

  it('fails on a student named in the title', () => {
    const errors = errorsFor(pageWith('title: Results for Jordan Rivera\ndescription: An example.'))
    expect(errors).toMatch(/content\/pages\/example\.md: names something at line 2, column 20 \(13 characters/)
    expect(errors).not.toMatch(/Jordan|Rivera/)
  })

  it('fails on a student named in the description', () => {
    const errors = errorsFor(pageWith('title: Example page\ndescription: A team with Avery Chen reached quarterfinals.'))
    expect(errors).toMatch(/names something at line 3, column 26 \(10 characters/)
    expect(errors).not.toMatch(/Avery|Chen/)
  })

  it('fails on a student named in the navigation label', () => {
    const errors = errorsFor(pageWith('title: Example page\ndescription: An example.\nnavLabel: Sam Okafor'))
    expect(errors).toMatch(/names something at line 4, column 11 \(10 characters/)
    expect(errors).not.toMatch(/Sam|Okafor/)
  })

  it('fails on an address or a phone number in the description', () => {
    const errors = errorsFor(
      pageWith('title: Example page\ndescription: Write to a.parent@example.com or call 414-555-0142.'),
    )
    expect(errors).toMatch(/publishes an email address at line 3, column 23,/)
    expect(errors).toMatch(/publishes what looks like a phone number at line 3, column \d+\./)
    expect(errors).not.toMatch(/parent|0142/)
  })

  /**
   * The titles that are written in title case pass because each one is a reviewed phrase in
   * content/media-consent.yaml, not because the guard skips titles. Take the phrase away and the
   * real page fails.
   */
  it.each([
    ['schedule', 'Tournament Schedule'],
    ['events', 'Debate Events Offered'],
  ])('passes the real %s page only because "%s" is a reviewed phrase', (slug, phrase) => {
    const page = loadPages().find((candidate) => candidate.slug === slug)!
    expect(errorsFor(page)).toBe('')
    const withoutPhrase = {
      ...consent,
      permittedNamePhrases: consent.permittedNamePhrases.filter((entry) => entry !== phrase),
    }
    const errors = checkPublishingPolicy({ pages: [page], settings, consent: withoutPhrase }).errors
    expect(errors.map((error) => error.message).join('\n')).toMatch(
      new RegExp(`names something at line \\d+, column \\d+ \\(${phrase.length} characters`),
    )
  })
})

describe('the start-of-season check', () => {
  it('treats a season as beginning on 1 August', () => {
    expect(seasonStart('2026-27').toISOString()).toBe('2026-08-01T00:00:00.000Z')
  })

  it('treats a season as ending on 31 July of its second year', () => {
    expect(seasonEnd('2026-27').toISOString()).toBe('2027-07-31T00:00:00.000Z')
  })

  it('calls an entry stale when it was last checked before the season began', () => {
    expect(isStale({ season: '2026-27', dateChecked: '2026-07-31' }, '2026-27')).toBe(true)
    expect(isStale({ season: '2026-27', dateChecked: '2026-08-01' }, '2026-27')).toBe(false)
    expect(isStale({ season: '2025-26', dateChecked: '2026-09-18' }, '2026-27')).toBe(true)
  })

  it('calls an entry stale when it was last checked after the season ended, on 31 July', () => {
    expect(isStale({ season: '2026-27', dateChecked: '2027-07-31' }, '2026-27')).toBe(false)
    expect(isStale({ season: '2026-27', dateChecked: '2027-08-01' }, '2026-27')).toBe(true)
    expect(isStale({ season: '2026-27', dateChecked: '2027-08-02' }, '2026-27')).toBe(true)
  })

  /**
   * An entry no page shows. One a page shows is refused instead, as a lapsed name is
   * ("an image whose consent has lapsed", below, v1-e37-t12).
   */
  it('warns, rather than failing, when an entry nothing shows predates the current season', () => {
    const images = [
      {
        path: '/photos/orientation.jpg',
        consentReference: 'MC-2026-014',
        depicts: '2 team members, both covered',
        season: CASE_SEASON,
        dateChecked: '2026-07-04',
      },
    ]
    const report = check('Nobody is pictured here.', { season: CASE_SEASON, images })
    expect(report.errors).toEqual([])
    expect(report.warnings.map((warning) => warning.message).join('\n')).toMatch(
      /the start-of-season check for 2026-27 has not been recorded/,
    )
  })

  /**
   * Warnings print in every build, so a lapsed student entry is named by its opaque consent
   * reference: a build log carries no student name (Students 10). Until v1-e37-t06 the warning
   * printed the name, which nothing noticed while the manifest held no student.
   */
  it('names a lapsed student entry by its consent reference, never by the name', () => {
    const students = [
      {
        publishedName: 'Jordan Rivera',
        publishedForm: 'full-name-and-class-year' as const,
        graduationYear: 2028,
        consentReference: 'MC-2025-003',
        season: '2025-26',
        dateChecked: '2025-09-12',
      },
    ]
    const warnings = check('Nobody is named here.', { students })
      .warnings.map((warning) => warning.message)
      .join('\n')
    expect(warnings).toMatch(/consent MC-2025-003 was last checked 2025-09-12 for season 2025-26/)
    expect(warnings).not.toMatch(/Jordan|Rivera/)
  })

  /**
   * Since v1-e37-t13 an entry checked after the season's last day is stale, and a date like that
   * is usually a mistyped year: 2027-09-18 for 2026-09-18. The warning says so, rather than only
   * that the check has not been recorded, which would send a coach to look for a check they ran
   * (v1-e37-t14). An entry checked before the season began gets no such sentence.
   */
  it('says when an entry nothing shows is dated after the season ends, usually a mistyped year', () => {
    const students = [
      {
        publishedName: 'Jordan Rivera',
        publishedForm: 'full-name-and-class-year' as const,
        graduationYear: 2028,
        consentReference: 'MC-2026-014',
        season: CASE_SEASON,
        dateChecked: '2027-09-18',
      },
      {
        publishedName: 'Riley Moss',
        publishedForm: 'full-name-and-class-year' as const,
        graduationYear: 2029,
        consentReference: 'MC-2025-003',
        season: '2025-26',
        dateChecked: '2025-09-12',
      },
    ]
    const images = [
      {
        path: '/photos/orientation.jpg',
        consentReference: 'MC-2026-015',
        depicts: '2 team members, both covered',
        season: CASE_SEASON,
        dateChecked: '2027-08-01',
      },
      {
        path: '/photos/practice-room.jpg',
        consentReference: 'MC-2026-016',
        depicts: '1 team member',
        season: CASE_SEASON,
        dateChecked: '2027-07-31',
      },
    ]
    const report = check('Nobody is named or pictured here.', { season: CASE_SEASON, students, images })
    expect(report.errors).toEqual([])
    expect(report.warnings.map((warning) => warning.message)).toEqual([
      'consent MC-2026-014 was last checked 2027-09-18 for season 2026-27; the start-of-season check for ' +
        '2026-27 has not been recorded. That date is after the 2026-27 season ends on 2027-07-31, which is ' +
        'usually a mistyped year. Confirm it with the activities office and update dateChecked.',
      'consent MC-2025-003 was last checked 2025-09-12 for season 2025-26; the start-of-season check for ' +
        '2026-27 has not been recorded. Confirm it with the activities office and update dateChecked.',
      'consent MC-2026-015, for image entry 1, was last checked 2027-08-01 for season 2026-27; the ' +
        'start-of-season check for 2026-27 has not been recorded. That date is after the 2026-27 season ' +
        'ends on 2027-07-31, which is usually a mistyped year. Confirm it with the activities office and ' +
        'update dateChecked.',
    ])
  })
})

/**
 * The manifest's own example writes `dateChecked: 2026-09-18` unquoted. The YAML parser reads
 * that as a Date, which the schema refused, so the first entry written as documented would have
 * failed the build; and it moves an impossible date such as 2026-09-31 to October 1 without a
 * word. Bare dates are now quoted before parsing, as content/tournaments.yaml's are (v1-e37-t06).
 */
describe('dates in the media-consent manifest', () => {
  it('reads an unquoted dateChecked as the date that was typed', () => {
    const directory = contentWith({ 'media-consent.yaml': withConsent([STUDENTS.jordan]) })
    const entry = loadMediaConsent(directory).students.find(
      (student) => student.consentReference === STUDENTS.jordan.consentReference,
    )
    expect(entry?.dateChecked).toBe('2026-09-18')
  })

  it('refuses a full-name entry with no graduation year to print', () => {
    const withoutYear = {
      publishedName: STUDENTS.jordan.publishedName,
      consentReference: STUDENTS.jordan.consentReference,
    }
    const directory = contentWith({ 'media-consent.yaml': withConsent([withoutYear]) })
    expect(() => loadMediaConsent(directory)).toThrow(
      /graduationYear: is required when publishedForm is full-name-and-class-year/,
    )
  })
})

/**
 * A consent reference the activities office has not supplied yet is written as a [[TBD]] marker,
 * like any other fact still owed (v1-e37-t06). A dev build prints it so the preview can be
 * reviewed with the name on it; a prod build fails until the reference is filled in. The finding
 * names the entry by position, never the student, because it prints in every build log.
 */
describe('a consent reference still to come', () => {
  const owed = { ...STUDENTS.jordan, consentReference: "'[[TBD: form reference from the office]]'" }

  it('is reported by its position, with no name and not the note beside it', () => {
    const directory = contentWith({ 'media-consent.yaml': withConsent([owed]) })
    const notes = consentPlaceholders(loadMediaConsent(directory))
    expect(notes).toEqual(['a [[TBD]] marker in the consentReference of student entry 1'])
    expect(notes.join('\n')).not.toMatch(/Jordan|Rivera/)
  })

  it('fails a prod build and lets a dev preview come up', () => {
    const directory = contentWith({ 'media-consent.yaml': withConsent([owed]) })
    const input = { pages: consentGuardedContent(directory), settings, consent: loadMediaConsent(directory) }
    expect(() => enforcePublishingPolicy(input, PROD)).toThrow(
      /content\/media-consent\.yaml: still has an unfilled placeholder: a \[\[TBD\]\] marker in the consentReference of student entry 1/,
    )
    expect(enforcePublishingPolicy(input, DEV).errors).toHaveLength(1)
  })

  it('is quiet once the reference is filled in', () => {
    const directory = contentWith({ 'media-consent.yaml': withConsent([STUDENTS.jordan]) })
    expect(consentPlaceholders(loadMediaConsent(directory))).toEqual([])
  })
})

describe('placeholder markers', () => {
  /**
   * By its place, never its note: the note renders as nothing but the badge, so the name guard
   * never reads it, and it could hold anything (v1-e37-t18).
   */
  it('reports every unfilled placeholder by its place', () => {
    const message = messages('The room is [[TBD: room for the information session]].')
    expect(message).toMatch(/still has an unfilled placeholder: a \[\[TBD\]\] marker at line 6, column 13/)
    expect(message).not.toMatch(/information session/)
  })

  it('renders as a visible TBD badge so a dev preview shows the gap', () => {
    expect(pageFrom('The room is [[TBD: the room]].').html).toContain(
      '<span class="placeholder">TBD</span>',
    )
  })
})

/**
 * The announcement guard (the v1-e36-t07 review's ruling, implemented in v1-e36-t08).
 *
 * v1-e36-t06 moved the October 1 panel out of prose and into fields, and in doing so replaced the
 * [[TBD]] marker on the room with an ordinary sentence. Nothing then flagged it: a panel with no
 * room in it is a well-formed panel, and the guard reads copy, not absences. These are the checks
 * that make an unset field speak.
 */
describe('required announcement fields', () => {
  const field = (overrides: Partial<AnnouncementField> = {}): AnnouncementField => ({
    location: 'content/home.yaml',
    announcement: 'Parent information session',
    label: 'Room',
    unsetNote: 'The room is not set yet.',
    ...overrides,
  })

  function announcementErrors(announcements: AnnouncementField[]): string {
    return checkPublishingPolicy({ pages: [], settings, consent, announcements })
      .errors.map((error) => error.message)
      .join('\n')
  }

  /** By its label, never the announcement's heading or the note, which are a person's words. */
  it('fails the build while a field is unset, naming the field', () => {
    const errors = announcementErrors([field()])
    expect(errors).toMatch(/the Room of an announcement is still unset/)
    expect(errors).not.toMatch(/Parent information session|not set yet/)
  })

  it('is quiet once the field carries a value', () => {
    expect(announcementErrors([field({ unsetNote: null })])).toBe('')
  })

  it('reports a prod build failure rather than a printed note', () => {
    expect(() =>
      enforcePublishingPolicy({ pages: [], settings, consent, announcements: [field()] }, PROD),
    ).toThrowError(PublishingPolicyError)
  })

  it('lets a dev preview come up, so the gap can be reviewed on the page', () => {
    expect(() =>
      enforcePublishingPolicy({ pages: [], settings, consent, announcements: [field()] }, DEV),
    ).not.toThrow()
  })

  it('checks nothing when it is given nothing, which is what a one-page check wants', () => {
    expect(checkPublishingPolicy({ pages: [], settings, consent }).errors).toEqual([])
  })

  /**
   * The October 1 panel was the one announcement with required facts, and v1-e37-t02 replaced it
   * with a pointer to the tournament schedule once the session had happened. The guard above
   * stays for v1-e37-t03's announcements; until they exist there is nothing to feed it.
   */
  it('has no announcement facts to carry since the October 1 panel was replaced', () => {
    expect(announcementFields()).toEqual([])
  })
})

describe('third-party content in the built pages', () => {
  const builtPage = (html: string) => ({
    pages: [] as ContentPage[],
    settings: settings as SiteSettings,
    consent,
    builtPages: [{ location: '/example/', html }],
  })

  it('rejects a script loaded from another origin', () => {
    const report = checkPublishingPolicy(
      builtPage('<script src="https://www.googletagmanager.com/gtag/js"></script>'),
    )
    expect(report.errors.map((error) => error.message).join('\n')).toMatch(/another origin/)
  })

  it('rejects an iframe, embedded calendar or form service', () => {
    const report = checkPublishingPolicy(
      builtPage('<iframe src="https://calendar.example.com/embed"></iframe>'),
    )
    expect(report.errors.length).toBeGreaterThan(0)
    expect(report.errors.map((error) => error.message).join('\n')).toMatch(/iframe/)
  })

  it('accepts the site’s own scripts', () => {
    expect(checkPublishingPolicy(builtPage('<script src="/_next/static/chunks/a.js"></script>')).errors)
      .toEqual([])
  })
})

describe('the build guard', () => {
  it('throws in a prod build', () => {
    expect(() =>
      enforcePublishingPolicy({ pages: [pageFrom('Call 414-963-3921.')], settings, consent }, PROD),
    ).toThrowError(PublishingPolicyError)
  })

  it('does not throw in a dev build, so a preview still comes up with the gaps visible', () => {
    expect(() =>
      enforcePublishingPolicy({ pages: [pageFrom('The room is [[TBD]].')], settings, consent }, DEV),
    ).not.toThrow()
  })
})

describe('the content this site actually ships', () => {
  // content/home.yaml, content/faq.yaml and content/events.yaml hold copy as well, so they go
  // through the guard with the Markdown pages. src/app/layout.tsx passes exactly this list at
  // build time, which is what loadGuardedContent() is for: one definition of "everything with
  // copy in it", so a new YAML content file cannot be added and quietly left unguarded. The
  // schedule's files join it through scheduleGuardedContent(), and the results through
  // resultsGuardedContent(), which the layout passes too.
  const pages = [
    ...loadGuardedContent(),
    ...scheduleGuardedContent(),
    ...resultsGuardedContent(),
    ...announcementsGuardedContent(),
    ...consentGuardedContent(),
  ]

  /**
   * The facts still waiting on Charlie, written out so that each one is a decision to change this
   * test rather than a gap that goes quiet. None: the one there was, the first named student's
   * consent reference, was assigned by Charlie on 2026-10-23 (the PM's ruling for v1-e37-t06: the
   * reference is opaque and its mapping is his). A [[TBD]] in the manifest fails every prod build,
   * so the PM ruled that one never reaches dev.
   */
  const STILL_WAITING_ON_CHARLIE: string[] = []

  it('breaks no rule except the facts still waiting on Charlie', () => {
    const { errors } = checkPublishingPolicy({
      pages,
      settings,
      consent,
      announcements: announcementFields(),
    })
    expect(errors.map((error) => `${error.location}: ${error.message}`)).toEqual(
      STILL_WAITING_ON_CHARLIE,
    )
  })

  /**
   * This began life as a tripwire asserting the room was still missing, on the reasoning that it
   * should fail the day Charlie supplied it. It has now fired and been turned around: the room
   * carries "To be announced", a decision rather than a gap, and the gate this test guards is that
   * no announcement fact goes back to being silently unset.
   */
  it('leaves no announcement fact unset', () => {
    const { errors } = checkPublishingPolicy({
      pages,
      settings,
      consent,
      announcements: announcementFields(),
    })
    expect(errors.map((error) => error.message).join('\n')).not.toMatch(/still unset/)
  })

  it('puts every content file that carries copy through the guard', () => {
    const guarded = pages.map((page) => page.filePath)
    for (const filePath of [
      'content/home.yaml',
      'content/faq.yaml',
      'content/events.yaml',
      'content/schedule.yaml',
      'content/results.yaml, labels',
      'content/news.yaml',
    ]) {
      expect(guarded, `${filePath} is not checked by the publishing-policy guard`).toContain(
        filePath,
      )
    }
    // Every tournament is guarded field by field, so a finding names the entry and the field:
    // each tournament's name at least, whichever tournaments the coach has put in the file.
    for (const tournament of loadSchedule().tournaments) {
      expect(guarded).toContain(
        `content/tournaments.yaml, tournament "${tournament.id}" (entry ${tournament.position}), field name`,
      )
    }
  })

  it('has a media-consent manifest for the current season', () => {
    expect(consent.season).toMatch(/^\d{4}-\d{2}$/)
  })

  /**
   * Every image entry, checked for what must always hold of it rather than for how many there
   * are: until v1-e37-t11 this test pinned `images: []`, which the first consented photograph
   * would have failed, a content edit needing a test edit. Each case plants an entry in a copy
   * of the shipped content, at the head of the list, so it runs the same whatever the manifest
   * lists. Every image path and reference in it is invented.
   */
  describe('every image entry', () => {
    const seasonYear = Number(consent.season.slice(0, 4))
    const PLANTED_PATH = '/photos/planted-orientation.jpg'

    it('in the shipped manifest has a filled-in consent reference for the current season', () => {
      expect(imageEntryProblems()).toEqual([])
    })

    it('passes for a consented image, in the manifest and on a page', () => {
      const copy = shippedContentWith({
        'media-consent.yaml': withImage(consentedImage(seasonYear)),
        'pages/about.md': (source) => `${source.trimEnd()}\n\n![Two team members at orientation](${PLANTED_PATH})\n`,
      })
      expect(imageEntryProblems(copy)).toEqual([])
      expect(guardErrors(copy)).toEqual([])
    })

    it.each([
      [
        'consent from last season',
        { season: `'${seasonYear - 1}-${String(seasonYear).slice(2)}'`, dateChecked: `${seasonYear - 1}-09-18` },
        new RegExp(`image ${PLANTED_PATH}: its consent is for season ${seasonYear - 1}-`),
      ],
      [
        'consent not yet checked this season',
        { dateChecked: `${seasonYear}-07-04` },
        new RegExp(`image ${PLANTED_PATH}: its consent was last checked ${seasonYear}-07-04, outside season`),
      ],
      [
        'consent checked after the season ended',
        { dateChecked: `${seasonYear + 1}-08-02` },
        new RegExp(`image ${PLANTED_PATH}: its consent was last checked ${seasonYear + 1}-08-02, outside season`),
      ],
      [
        'a consent reference still to come',
        { consentReference: "'[[TBD: form reference from the office]]'" },
        new RegExp(`image ${PLANTED_PATH}: its consent reference is still to come`),
      ],
    ])('refuses an image with %s', (_case, fields, reason) => {
      const copy = shippedContentWith({ 'media-consent.yaml': withImage({ ...consentedImage(seasonYear), ...fields }) })
      expect(imageEntryProblems(copy).join('\n')).toMatch(reason)
    })

    // The build agrees with the check above once a page shows the image (v1-e37-t12).
    it.each([
      ['consent from last season', { season: `'${seasonYear - 1}-${String(seasonYear).slice(2)}'`, dateChecked: `${seasonYear - 1}-09-18` }],
      ['consent not yet checked this season', { dateChecked: `${seasonYear}-07-04` }],
      ['a consent reference still to come', { consentReference: "'[[TBD: form reference from the office]]'" }],
    ])('and the guard refuses a page showing an image with %s', (_case, fields) => {
      const copy = shippedContentWith({
        'media-consent.yaml': withImage({ ...consentedImage(seasonYear), ...fields }),
        'pages/about.md': (source) => `${source.trimEnd()}\n\n![Two team members at orientation](${PLANTED_PATH})\n`,
      })
      expect(guardErrors(copy).join('\n')).toMatch(
        /content\/pages\/about\.md: references an image at line \d+, column \d+, whose consent/,
      )
    })

    it('refuses an image entry with no consent reference at all', () => {
      const copy = shippedContentWith({
        'media-consent.yaml': withImage({ ...consentedImage(seasonYear), consentReference: undefined }),
      })
      expect(() => imageEntryProblems(copy)).toThrow(/images\.0\.consentReference/)
    })

    it('refuses an image on a page with no entry in the manifest', () => {
      const copy = shippedContentWith({
        'pages/about.md': (source) => `${source.trimEnd()}\n\n![Two team members at orientation](${PLANTED_PATH})\n`,
      })
      expect(guardErrors(copy).join('\n')).toMatch(
        /references an image at line \d+, column \d+, which has no entry in content\/media-consent\.yaml/,
      )
    })
  })

  /**
   * Every student entry, checked for its shape and its season and never by who it is: the
   * names live in content/ and nowhere else, so no test names a real student (the PM's ruling
   * for v1-e37-t06, and docs/policies/website-publishing.md, Students 10 and 11). Each entry is
   * identified below by its position, never by its name, so a failure prints no name either.
   */
  describe('every student entry', () => {
    const firstDay = seasonStart(consent.season)
    const lastDay = new Date(Date.UTC(firstDay.getUTCFullYear() + 1, 6, 31))

    /**
     * A graduate's entry may stay after the season rolls over, kept for the items of the seasons
     * its consent stood in (the coach's rulings of 2026-10-30 and 2026-12-03; v1-e37-t16 loosens
     * this check for it, as the first ruling said the task keeping such entries would). Any other
     * entry is the current season's.
     */
    it.each(consent.students.map((student, index) => [index + 1, student] as const))(
      "entry %i has the manifest shape, for the current season, checked inside it, or is a graduate's kept for earlier seasons",
      (_position, student) => {
        expect(consentedStudentSchema.safeParse(student).success).toBe(true)
        if (hasGraduated(student, consent.season)) {
          expect(student.season < consent.season).toBe(true)
          expect(hasConsentFor(student, student.season)).toBe(true)
          return
        }
        expect(student.season).toBe(consent.season)
        expect(isStale(student, consent.season)).toBe(false)
        expect(new Date(student.dateChecked) <= lastDay).toBe(true)
      },
    )

    it.each(consent.students.map((student, index) => [index + 1, student] as const))(
      'entry %i publishes a whole name with a plausible graduation year, and an opaque reference',
      (_position, student) => {
        expect(student.publishedName.trim().split(/\s+/).length).toBeGreaterThanOrEqual(
          student.publishedForm === 'full-name-and-class-year' ? 2 : 1,
        )
        if (student.graduationYear !== undefined) {
          // Plausible for the entry's own season, so a graduate's kept entry is held to its season.
          const seasonEndYear = seasonStart(student.season).getUTCFullYear() + 1
          expect(student.graduationYear).toBeGreaterThanOrEqual(seasonEndYear)
          expect(student.graduationYear).toBeLessThanOrEqual(seasonEndYear + 4)
        }
        // The reference points at a form; it must not carry any part of the name it stands for.
        for (const word of student.publishedName.toLowerCase().split(/\s+/)) {
          expect(student.consentReference.toLowerCase().includes(word)).toBe(false)
        }
      },
    )

    it('uses each consent reference once', () => {
      const references = consent.students.map((student) => student.consentReference)
      expect(new Set(references).size).toBe(references.length)
    })
  })

  it("names nobody but students with consent for the page's season, the current one unless it is an earlier season's item", () => {
    const consented = new Map(
      consent.students.map((student) => [student.publishedName.toLowerCase(), student]),
    )
    for (const page of pages) {
      const season = consentSeasonFor(page.consentSeason ?? consent.season, consent.season)
      for (const name of unreviewedNames(page.guardedHtml, consent.permittedNamePhrases)) {
        const entry = consented.get(name.toLowerCase())
        // The message names the file, not the name, so a failure prints no student's name.
        expect(entry, `${page.filePath} prints a name with no consent entry`).toBeDefined()
        expect(hasConsentFor(entry!, season), `${page.filePath} prints a lapsed name`).toBe(true)
      }
    }
  })
})

/**
 * The name rules read what a page publishes outside its body text too (v1-e37-t03 acceptance
 * criterion 6, from the v1-e36-t08 review). An image's alt text is read aloud by a screen reader
 * and shown when the image does not load, and a Markdown image's title is the caption a browser
 * shows on it: both are published copy, so a name in either fails the build with the message it
 * would get in a paragraph. Until v1-e37-t03 the rules read the text between tags only, so a name
 * in an attribute passed. Rowan Ellery is invented.
 */
describe('names in alt text and captions', () => {
  const IMAGE = '/brand/wfb-mark-navy-transparent.png'
  /**
   * The message with its place taken out: the place is where the name is in each case's own source,
   * and the rest of the message is what has to match (v1-e37-t18).
   */
  const withoutPlace = (message: string) => message.replace(/at line \d+, column \d+( of the built page)?/g, 'at PLACE')
  const bodyMessage = () => withoutPlace(messages('Rowan Ellery spoke second.'))

  it('names a student in body copy, which is the message the others must match', () => {
    expect(messages('Rowan Ellery spoke second.')).toMatch(
      /names something at line 6, column 1 \(12 characters of capitalised words\) that has no entry in content\/media-consent\.yaml/,
    )
    expect(bodyMessage()).not.toMatch(/Rowan|Ellery/)
  })

  it.each([
    ['the alt text of a Markdown image', `![Rowan Ellery at the podium](${IMAGE})`],
    ['the alt text of an HTML image', `<img src="${IMAGE}" alt="Rowan Ellery">`],
    ['the alt text of an HTML image in single quotes', `<img src='${IMAGE}' alt='Rowan Ellery'>`],
    ['the caption of a Markdown image', `![A debater at the podium](${IMAGE} "Rowan Ellery")`],
    ['a figure caption', `<figure><img src="${IMAGE}" alt="A debater"><figcaption>Rowan Ellery</figcaption></figure>`],
  ])('fails on a name in %s, with the message it gets in body copy', (_where, markdown) => {
    expect(withoutPlace(messages(markdown))).toBe(bodyMessage())
  })

  it('reads an alt attribute in a built page, as the export checks see it', () => {
    const report = checkPublishingPolicy({
      pages: [],
      settings,
      consent,
      builtPages: [{ location: '/news/example/', html: `<main><img src="${IMAGE}" alt="Rowan Ellery"></main>` }],
    })
    expect(withoutPlace(report.errors.map((error) => error.message).join('\n'))).toBe(bodyMessage())
  })

  it("reads a name with an apostrophe, which the Markdown renderer writes as an entity", () => {
    expect(messages(`![Rowan O'Neill at the podium](${IMAGE})`)).toMatch(/names something at line 6, column 3 \(13 characters/)
    expect(messages("Rowan O'Neill spoke second.")).toMatch(/names something at line 6, column 1 \(13 characters/)
  })

  it('reads a name whose first word is in bold as one name', () => {
    expect(withoutPlace(messages('**Rowan** Ellery spoke second.'))).toBe(bodyMessage())
  })

  it('stays quiet about alt text and captions that name nobody', () => {
    expect(check(`![The team mark](${IMAGE} "Whitefish Bay Debate")`).errors).toEqual([])
    expect(check(`<img src="${IMAGE}" alt="">`).errors).toEqual([])
  })
})

/**
 * permittedNamePhrases holds reviewed phrases, not bare words (the v1-e36-t07 ruling, and v1-e37-t03
 * acceptance criterion 7). A one-word entry covers that word inside any run of capitals, so a list
 * that grew a word at a time would cover a student's name a word at a time, which is the guard the
 * ruling replaced. A one-word entry is allowed only from the short list of ordinary words reviewed
 * in src/lib/media-consent.ts; any other fails the build naming the entry. Ellery is invented.
 */
describe('the reviewed-phrase allowlist', () => {
  const withPhrase = (phrase: string) => ({
    'media-consent.yaml': replaceOnce('permittedNamePhrases:\n', `permittedNamePhrases:\n  - ${phrase}\n`),
  })

  it('refuses a new bare word, naming the entry and the rule', () => {
    expect(() => loadMediaConsent(contentWith(withPhrase('Ellery')))).toThrow(
      /permittedNamePhrases\.0: is a single word/,
    )
  })

  it('accepts a new multi-word phrase', () => {
    expect(loadMediaConsent(contentWith(withPhrase('Ellery Middle School'))).permittedNamePhrases).toContain(
      'Ellery Middle School',
    )
  })

  it('accepts a single word from the reviewed list, as the days of the week are', () => {
    expect(REVIEWED_SINGLE_WORDS).toContain('Tuesday')
    expect(() => loadMediaConsent(contentWith(withPhrase('Tuesday')))).not.toThrow()
  })

  it('keeps the reviewed list short, and free of any word of a consented name', () => {
    expect(REVIEWED_SINGLE_WORDS.length).toBeLessThanOrEqual(40)
    const nameWords = new Set(
      consent.students.flatMap((student) => student.publishedName.toLowerCase().split(/\s+/)),
    )
    // Asserted as one boolean, so a failure prints no student's name.
    expect(REVIEWED_SINGLE_WORDS.some((word) => nameWords.has(word.toLowerCase()))).toBe(false)
    for (const word of REVIEWED_SINGLE_WORDS) {
      expect(word.trim().split(/\s+/)).toHaveLength(1)
    }
  })
})

/**
 * The consent messages name no student (v1-e37-t18). This repository is public, so CI's site job
 * logs are public, and docs/policies/website-publishing.md, Students 10, says a build log carries
 * no student name. A name with no consent entry is named by where it starts in its file and how
 * long it is; a name whose entry is for another season, by the entry's consent reference and the
 * same place. Each is checked for a page, an announcement and a result, and every name here is
 * invented: Quinn Halvorsen has no entry, and Riley Moss (STUDENTS.lapsed) has one for 2025-26.
 */
describe('the consent messages name no student, for a page, an announcement and a result', () => {
  const NO_ENTRY = 'Quinn Halvorsen'
  const { lapsed } = STUDENTS

  /** No word of the name appears in the message, in any letter case or as a slug writes it. */
  function expectNoWordOf(name: string, message: string): void {
    for (const word of name.split(/\s+/)) {
      expect(message, 'the message names the student').not.toMatch(new RegExp(`(?<![a-z])${word}(?![a-z])`, 'i'))
    }
  }

  const noEntryMessage = (place: string) =>
    `names something at ${place} (15 characters of capitalised words) that has no entry in ` +
    'content/media-consent.yaml. If it is a student, add a consent entry confirmed with the activities ' +
    'office for season 2026-27. If it is not a person, add the whole phrase to permittedNamePhrases.'

  const staleMessage = (place: string) =>
    `names the student of consent entry MC-2025-003 at ${place}, whose consent entry is for season ` +
    '2025-26, checked 2025-09-12. Consent does not carry over between seasons.'

  const fixtureConsent = () => loadMediaConsent(contentWith())

  function pageErrors(markdown: string) {
    return checkPublishingPolicy({ pages: [pageFrom(markdown)], settings, consent: fixtureConsent() }).errors
  }

  function announcementErrors(body: string) {
    const item = ['---', 'title: Practice is on as usual', 'date: 2026-10-20', '---', '', body, ''].join('\n')
    return checkAnnouncements(announcementsContent({ 'item.md': item })).problems
  }

  function resultErrors(emptyLabel: string) {
    const directory = contentWith({
      'results.yaml': replaceOnce(
        '  empty: No results have been posted for this season yet.',
        `  empty: ${emptyLabel}`,
      ),
    })
    return checkPublishingPolicy({
      pages: resultsGuardedContent(directory),
      settings,
      consent: loadMediaConsent(directory),
    }).errors
  }

  describe('a name with no consent entry names the file, the line and column, and the length', () => {
    it('on a page', () => {
      const errors = pageErrors(`Congratulations to ${NO_ENTRY}.`)
      expect(errors.map(describeFinding)).toEqual([
        `content/pages/example.md: ${noEntryMessage('line 6, column 20')} (docs/policies/website-publishing.md, Students 1 and 2)`,
      ])
      expectNoWordOf(NO_ENTRY, errors.map(describeFinding).join('\n'))
    })

    it('in an announcement', () => {
      const errors = announcementErrors(`Congratulations to ${NO_ENTRY}.`)
      expect(errors.map(describeFinding)).toEqual([
        `content/announcements/item.md: ${noEntryMessage('line 6, column 20')} (docs/policies/website-publishing.md, Students 1 and 2)`,
      ])
      expectNoWordOf(NO_ENTRY, errors.map(describeFinding).join('\n'))
    })

    it('in a result', () => {
      const errors = resultErrors(`No results from ${NO_ENTRY} yet.`)
      expect(errors.map(describeFinding)).toEqual([
        `content/results.yaml, labels: ${noEntryMessage('line 18, column 26')} (docs/policies/website-publishing.md, Students 1 and 2)`,
      ])
      expectNoWordOf(NO_ENTRY, errors.map(describeFinding).join('\n'))
    })
  })

  describe("a name whose consent is for another season names the entry's consent reference and the place", () => {
    it('on a page', () => {
      const errors = pageErrors(`Congratulations to ${lapsed.publishedName} (2027).`)
      expect(errors.map((error) => error.message)).toEqual([staleMessage('line 6, column 20')])
      expectNoWordOf(lapsed.publishedName, errors.map(describeFinding).join('\n'))
    })

    it('in an announcement', () => {
      const errors = announcementErrors(`Congratulations to ${lapsed.publishedName} (2027).`)
      expect(errors.map((error) => error.message)).toEqual([staleMessage('line 6, column 20')])
      expectNoWordOf(lapsed.publishedName, errors.map(describeFinding).join('\n'))
    })

    it('in a result', () => {
      const errors = resultErrors(`No results from ${lapsed.publishedName} (2027) yet.`)
      expect(errors.map((error) => error.message)).toEqual([staleMessage('line 18, column 26')])
      expectNoWordOf(lapsed.publishedName, errors.map(describeFinding).join('\n'))
    })
  })

  it('places a name the renderer has changed: split over two lines, in bold, or with an apostrophe written as an entity', () => {
    const lines = (markdown: string) => pageErrors(markdown).map((error) => error.message).join('\n')
    expect(lines(`Our thanks go\nto Quinn\nHalvorsen.`)).toContain('at line 7, column 4 (15 characters')
    expect(lines(`Thanks to **Quinn** Halvorsen.`)).toContain('at line 6, column 13 (15 characters')
    expect(lines(`Thanks to Rowan O&#39;Neill.`)).toContain('at line 6, column 11 (13 characters')
  })

  it('names a built page by the line and column of its HTML', () => {
    const { errors } = checkPublishingPolicy({
      pages: [],
      settings,
      consent: fixtureConsent(),
      builtPages: [{ location: '/news/example/', html: `<main>\n<p>Thanks to <strong>${NO_ENTRY}</strong>.</p>\n</main>` }],
    })
    expect(errors.map((error) => error.message)).toEqual([
      noEntryMessage('line 2, column 22 of the built page'),
    ])
  })
})

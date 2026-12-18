import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { JSDOM } from 'jsdom'
import { describe, expect, it } from 'vitest'

import { loadDonateCopy } from '@/app/donate/donate-copy'
import { checkAnnouncements } from '@/lib/announcements'
import {
  buildNavigation,
  homeContentAsPage,
  loadEmailUpdatesContent,
  loadHomeContent,
  loadSiteSettings,
  parsePage,
} from '@/lib/content'
import type { DonationConfig } from '@/lib/donations'
import { loadDonationConfig, parseDonationConfig } from '@/lib/donations'
import { consentPlaceholders, loadMediaConsent } from '@/lib/media-consent'
import type { MediaConsent } from '@/lib/media-consent'
import { checkPublishingPolicy, describeFinding } from '@/lib/publishing-policy'
import { loadResults } from '@/lib/results'
import { placeOfParseError, placeOfText, placeOfWords } from '@/lib/source-position'
import { loadSchedule } from '@/lib/tournaments'

import { checkDonatePage } from '../scripts/check-donate-page'
import { announcementsContent, validAnnouncement } from './announcements-fixture'
import { describeViolations, findAccessibilityViolations } from './axe'
import { STUDENTS, contentWith, replaceOnce } from './content-fixture'
import { oneResult, resultsContent } from './results-fixture'

/**
 * Every message the site's build, guards and scripts print names no student (v1-e37-t18).
 *
 * This repository is public, so CI's site job logs are public, and
 * docs/policies/website-publishing.md, Students 10, says a build log carries no student name; a
 * student's address or phone number in one is as bad (Students 6). So no message repeats text a
 * person typed into a content file: it says where the text is (the file, the line and column, the
 * entry or the field) and the coach goes there. Each case below plants an invented name, address or
 * number where a message once repeated it, and checks that no trace of it is printed, and that the
 * place is. The consent messages themselves are in tests/content-policy.test.ts.
 *
 * Every name here is invented (Students 11). Quinn Halvorsen has no consent entry; Jordan Rivera
 * is tests/content-fixture.ts's consented student.
 */

const NAME = 'Quinn Halvorsen'
const ADDRESS = 'quinn.halvorsen@example.com'
const PHONE = '414-555-0199'
const { jordan } = STUDENTS

/**
 * No trace of a planted value: no word of the name, the address or the number appears anywhere in
 * the message, in any letter case, alone or run into other letters (a slug, a camel-cased handle).
 */
function expectNoTrace(message: string, planted: string = NAME): void {
  expect(message.length, 'there is no message to check').toBeGreaterThan(0)
  for (const word of planted.split(/[\s.@-]+/).filter((part) => part.length >= 3 && !/^(?:com|example)$/.test(part))) {
    expect(message.toLowerCase().includes(word.toLowerCase()), `the message repeats "${word.slice(0, 1)}…"`).toBe(false)
  }
}

function thrown(action: () => unknown): string {
  try {
    action()
  } catch (error) {
    return (error as Error).message
  }
  throw new Error('expected the action to throw')
}

const settings = loadSiteSettings()
const fixtureConsent = (): MediaConsent => loadMediaConsent(contentWith())

/** A page from inline Markdown: its first line is line 6 of the file. */
function pageFrom(markdown: string, frontMatter = 'title: Example page\ndescription: An example.') {
  return parsePage('example', 'content/pages/example.md', `---\n${frontMatter}\n---\n\n${markdown}\n`)
}

function guardMessages(markdown: string, consent: MediaConsent = fixtureConsent()): string[] {
  return checkPublishingPolicy({ pages: [pageFrom(markdown)], settings, consent }).errors.map(describeFinding)
}

describe('the content guard (src/lib/publishing-policy.ts)', () => {
  it('names an email address by its place, never the address', () => {
    const messages = guardMessages(`Write to ${ADDRESS} today, or ${ADDRESS} again.`)
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!, ADDRESS)
    expect(messages[0]).toContain('publishes an email address at line 6, column 10, which is not in the allowlist')
  })

  it('names a phone number by its place, never the number', () => {
    const messages = guardMessages(`Call ${PHONE} tonight.`)
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!, PHONE)
    expect(messages[0]).toContain('publishes what looks like a phone number at line 6, column 6')
  })

  it('names an image with no consent entry by its place, never its path', () => {
    const messages = guardMessages('![The team](/photos/quinn-halvorsen-state.jpg)')
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!)
    expect(messages[0]).toContain('references an image at line 6, column 13, which has no entry in content/media-consent.yaml')
  })

  it('names an image whose consent is stale or still to come by its entry and place, never its path', () => {
    const image = { path: '/photos/quinn-halvorsen.jpg', depicts: '1 team member, covered', season: '2025-26', dateChecked: '2025-09-18' }
    const stale = guardMessages(`![A debater](${image.path})`, {
      ...fixtureConsent(),
      images: [{ ...image, consentReference: 'MC-PLANT-001' }],
    })
    expect(stale).toHaveLength(1)
    expectNoTrace(stale[0]!)
    expect(stale[0]).toContain('references an image at line 6, column 14, whose consent entry, MC-PLANT-001, is for season 2025-26')
    const toCome = guardMessages(`![A debater](${image.path})`, {
      ...fixtureConsent(),
      images: [{ ...image, season: '2026-27', dateChecked: '2026-09-18', consentReference: `[[TBD: ${NAME}'s form]]` }],
    })
    expect(toCome).toHaveLength(1)
    expectNoTrace(toCome[0]!)
    expect(toCome[0]).toContain('references an image at line 6, column 14, whose consent reference is still to come (image entry 1 in content/media-consent.yaml)')
  })

  it("names a student entry whose consent reference is still to come by its position, never the reference's note", () => {
    const consent = fixtureConsent()
    const students = consent.students.map((student, index) =>
      index === 0 ? { ...student, consentReference: `[[TBD: ${NAME}'s form]]` } : student,
    )
    const placeholders = consentPlaceholders({ ...consent, students })
    expect(placeholders).toEqual(['a [[TBD]] marker in the consentReference of student entry 1'])
  })

  it("names a script or a frame from another origin by its place in the built page, never its attributes", () => {
    const html = `<main>\n<script data-for="${NAME}" src="https://cdn.example.com/a.js"></script>\n<iframe name="${NAME}" src="https://cdn.example.com/b"></iframe>\n</main>`
    const { errors } = checkPublishingPolicy({ pages: [], settings, consent: fixtureConsent(), builtPages: [{ location: '/example/', html }] })
    expect(errors.map((error) => error.message)).toEqual([
      'loads something from another origin at line 2, column 1 of the built page',
      'loads something from another origin at line 3, column 1 of the built page',
      'contains an iframe, which this site does not use, at line 3, column 1 of the built page',
    ])
    for (const error of errors) {
      expectNoTrace(describeFinding(error))
    }
  })

  it("names an unfilled placeholder by its place, never the note beside it", () => {
    const { errors } = checkPublishingPolicy({ pages: [pageFrom(`Room [[TBD: ask ${NAME}]] is booked.`)], settings, consent: fixtureConsent() })
    expect(errors.map(describeFinding)).toEqual([
      'content/pages/example.md: still has an unfilled placeholder: a [[TBD]] marker at line 6, column 6',
    ])
  })

  it("names an announcement panel's unset fact by its label, never the announcement or the note", () => {
    const { errors } = checkPublishingPolicy({
      pages: [],
      settings,
      consent: fixtureConsent(),
      announcements: [{ location: 'content/home.yaml', announcement: `${NAME}'s night`, label: 'Room', unsetNote: `ask ${NAME}` }],
    })
    expect(errors).toHaveLength(1)
    expectNoTrace(describeFinding(errors[0]!))
    expect(errors[0]!.message).toMatch(/^the Room of an announcement is still unset/)
  })
})

describe('the pages and the other content files (src/lib/content.ts)', () => {
  it("names a front matter that YAML cannot read by its line and column, never the line's words", () => {
    const message = thrown(() => pageFrom('Text.', `title: Example page\ndescription: ${NAME}: our captain`))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/pages\/example\.md: cannot be read: the YAML is not valid at line 3, column \d+\./)
  })

  it('names a front matter field with an em dash by the field, never its words', () => {
    const message = thrown(() => pageFrom('Text.', `title: Example page\ndescription: An example.\nlead: ${NAME} — our captain`))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/pages\/example\.md: the lead in the front matter uses an em dash\./)
  })

  it('names a claim waiting on its source by its position, never its title', () => {
    const directory = contentWith({
      'home.yaml': (source) =>
        source
          .replace('    - title: Students already doing well still gain', `    - title: ${NAME} still gains`)
          .replace(/\n {6}source:\n(?: {8}.*\n)+/, `\n      source: '[[TBD: ask ${NAME}]]'\n`),
    })
    const placeholders = homeContentAsPage(directory).placeholders
    expect(placeholders).toHaveLength(1)
    expectNoTrace(placeholders[0]!)
    expect(placeholders[0]).toMatch(/^a \[\[TBD\]\] marker at line \d+, column \d+, in academic-case claim 1$/)
  })

  it("names an entry-point card by its position, never its title or its address", () => {
    const home = readFileSync(join(process.cwd(), 'content/home.yaml'), 'utf8')
    const title = /entryPoints:[\s\S]*?- title: (.+)/.exec(home)![1]!
    const directory = contentWith({ 'home.yaml': replaceOnce(`- title: ${title}`, `- title: ${NAME}`) })
    const message = thrown(() => loadHomeContent(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/home\.yaml: entry-point card 1 /)
  })

  it('names a primaryNavigation entry by its position, never the slug', () => {
    const directory = contentWith({ 'site.yaml': replaceOnce('primaryNavigation:\n  - home\n', 'primaryNavigation:\n  - home\n  - quinn-halvorsen\n') })
    const message = thrown(() => buildNavigation(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/site\.yaml: primaryNavigation entry 2 is not a published page/)
  })

  it("names a YAML file that cannot be read by its line and column, never the line's words", () => {
    const directory = contentWith({ 'site.yaml': (source) => `${source}\nfooterTitle: ${NAME}: our captain\n` })
    const message = thrown(() => loadSiteSettings(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/site\.yaml: cannot be read: the YAML is not valid at line \d+, column \d+\./)
  })

  it('names a JSON file that cannot be read without quoting it', () => {
    const directory = contentWith({ 'email-updates.json': (source) => source.replace('"Stay in touch"', NAME) })
    const message = thrown(() => loadEmailUpdatesContent(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/email-updates\.json: is not valid JSON/)
  })

  /** Where Node's message gives the place, without quoting the file, the message gives it too. */
  it('names a JSON file that cannot be read by the line and column the parser gives', () => {
    const directory = contentWith({
      'email-updates.json': replaceOnce('"Stay in touch",', `"Stay in touch, ${NAME}"`),
    })
    const message = thrown(() => loadEmailUpdatesContent(directory))
    expectNoTrace(message)
    expect(message).toMatch(
      /^content\/email-updates\.json: is not valid JSON at line \d+, column 3\. Look for a missing comma or quote, or a comma after the last item$/,
    )
  })

  it('names a field the file does not have by its line, never the key', () => {
    const directory = contentWith({ 'email-updates.json': replaceOnce('  "eyebrow"', `  "${NAME}": "x",\n  "eyebrow"`) })
    const message = thrown(() => loadEmailUpdatesContent(directory))
    expectNoTrace(message)
    expect(message).toContain('a field it does not have, at line 4')
  })

  it('names a token it does not know without repeating it', () => {
    const directory = contentWith({ 'email-updates.json': (source) => source.replace('"Stay in touch"', '"Stay in touch with {quinn}"') })
    const message = thrown(() => loadEmailUpdatesContent(directory))
    expectNoTrace(message)
    expect(message).toMatch(/uses a token other than \{provider\}/)
  })
})

describe('the consent manifest (src/lib/media-consent.ts)', () => {
  it('names a single-word phrase by its position, never the word', () => {
    const directory = contentWith({ 'media-consent.yaml': replaceOnce('permittedNamePhrases:\n', 'permittedNamePhrases:\n  - Halvorsen\n') })
    const message = thrown(() => loadMediaConsent(directory))
    expectNoTrace(message)
    expect(message).toMatch(/permittedNamePhrases\.0: is a single word/)
  })

  /**
   * The start-of-season warnings print in every build, prod included. An image's entry is named by
   * its consent reference and position, never its path, which a person named; an entry whose
   * reference is still to come by its position, never the note in the marker.
   */
  it('warns of a lapsed entry by its consent reference or its position, never a path or a note', () => {
    const consent = loadMediaConsent()
    const lapsed = { season: '2025-26', dateChecked: '2025-09-12' }
    const warnings = checkPublishingPolicy({
      pages: [],
      settings: loadSiteSettings(),
      consent: {
        ...consent,
        season: '2026-27',
        students: [
          { ...jordan, publishedForm: 'full-name-and-class-year', consentReference: `[[TBD: form from ${NAME}'s family]]`, ...lapsed },
        ],
        images: [
          { path: '/photos/quinn-halvorsen-at-state.jpg', consentReference: 'MC-PLANT-001', depicts: '1 team member', ...lapsed },
          { path: '/photos/orientation.jpg', consentReference: `[[TBD: ask ${NAME}]]`, depicts: '1 team member', ...lapsed },
        ],
      },
    }).warnings.map((warning) => warning.message)
    expect(warnings).toEqual([
      'consent for student entry 1, whose reference is still to come, was last checked 2025-09-12 for season ' +
        '2025-26; the start-of-season check for 2026-27 has not been recorded. Confirm it with the activities ' +
        'office and update dateChecked.',
      'consent MC-PLANT-001, for image entry 1, was last checked 2025-09-12 for season 2025-26; the ' +
        'start-of-season check for 2026-27 has not been recorded. Confirm it with the activities office and ' +
        'update dateChecked.',
      'consent for image entry 2, whose reference is still to come, was last checked 2025-09-12 for season ' +
        '2025-26; the start-of-season check for 2026-27 has not been recorded. Confirm it with the activities ' +
        'office and update dateChecked.',
    ])
    for (const warning of warnings) {
      expectNoTrace(warning)
    }
  })

  it("names a manifest YAML cannot read by its line and column, never the line's words", () => {
    const directory = contentWith({ 'media-consent.yaml': (source) => `${source}\nnote: ${NAME}: our captain\n` })
    const message = thrown(() => loadMediaConsent(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/media-consent\.yaml: cannot be read: the YAML is not valid at line \d+, column \d+\./)
  })
})

describe('announcements (src/lib/announcements.ts)', () => {
  const problemsFor = (files: Record<string, string>, edits: Record<string, (source: string) => string> = {}) =>
    checkAnnouncements(announcementsContent(files, edits)).problems.map(describeFinding)

  it.each([
    ['raw HTML', `Practice is on.\n\n<div title="${NAME}">Ask at the door.</div>`, 'contains raw HTML at line 8, column 1'],
    ['a script', `Practice is on.\n\n<script data-for="${NAME}"></script>`, 'contains a script at line 8, column 1'],
    ['an embed', `Practice is on.\n\n<iframe src="https://example.com/${NAME}"></iframe>`, 'contains an embed at line 8, column 1'],
    ['a link that runs code', "See [the note](javascript:alert('Quinn%20Halvorsen')).", 'links, at line 6, column 16, to something that is not a page here'],
    ['an image from another site', `![A debater](https://images.example.com/quinn-halvorsen.jpg)`, 'shows an image from another site at line 6, column 14'],
    ['a placeholder with a note', `Room [[TBD: ask ${NAME}]] is booked.`, null],
  ])('names %s by its place, never its text', (_what, body, expected) => {
    const messages = problemsFor({ 'item.md': validAnnouncement({}, body) })
    if (expected === null) {
      const page = checkAnnouncements(announcementsContent({ 'item.md': validAnnouncement({}, body) })).announcements[0]!
      expect(page.placeholders).toEqual(['a [[TBD]] marker at line 6, column 6'])
      return
    }
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!)
    expect(messages[0]).toContain(expected)
  })

  it('names a front matter field it does not know by its line, never the key', () => {
    const messages = problemsFor({ 'item.md': validAnnouncement({ [NAME]: 'yes' }) })
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!)
    expect(messages[0]).toContain('a front matter field at line 4 is not a field an announcement has')
  })

  it("names a front matter YAML cannot read by its line and column, never the line's words", () => {
    const messages = problemsFor({ 'item.md': validAnnouncement({ alt: `${NAME}: our captain`, image: '/brand/wfb-mark-navy-transparent.png' }) })
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!)
    expect(messages[0]).toMatch(/has front matter that cannot be read: the YAML is not valid at line 4, column \d+/)
  })

  it('names a picture that is not a file by its place, never its path', () => {
    const path = '/photos/quinn-halvorsen.jpg'
    const messages = problemsFor(
      { 'item.md': validAnnouncement({}, `![The team, from behind](${path})`) },
      {
        'media-consent.yaml': replaceOnce(
          'nonPersonImages:\n',
          `nonPersonImages:\n  - path: ${path}\n    reason: The team from behind. No face in the frame.\n`,
        ),
      },
    )
    expect(messages).toHaveLength(1)
    expectNoTrace(messages[0]!)
    expect(messages[0]).toContain('shows an image at line 6, column 26, which is not a file in site/public/')
  })

  it("names a file whose name carries a consented student's name by its position, whatever else is wrong with it", () => {
    const messages = problemsFor({
      '2026-10-20-jordan-rivera-wins.md': validAnnouncement({ date: '2026-02-30' }),
      'jordan-rivera.txt': 'A note.',
    })
    expect(messages.length).toBeGreaterThan(0)
    for (const message of messages) {
      expectNoTrace(message, jordan.publishedName)
    }
  })
})

describe('results (src/lib/results.ts)', () => {
  const resultsError = (yaml: string, more: Record<string, (source: string) => string> = {}) =>
    thrown(() => loadResults(resultsContent(yaml, Object.values(STUDENTS), more)))

  it("names an entry off the schedule by its position and date, never its tournament's words", () => {
    const message = resultsError(oneResult({ tournament: `${NAME} Invitational` }))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/results\.yaml: result 1 \(off the schedule, 2026-10-17\), field tournament: holds a name/)
  })

  it('names a placing it refuses by the field, never its words', () => {
    const message = resultsError(oneResult({ placing: 'quinn halvorsen took first place' }))
    expectNoTrace(message)
    expect(message).toMatch(/result 1 \(off the schedule, 2026-10-17\), field placing: is not a placing this site publishes/)
  })

  it('names a scheduleId that is not on the schedule by the field, never the id', () => {
    const message = resultsError('  - scheduleId: quinn-halvorsen-2026\n    event: lincoln-douglas\n    division: varsity\n    placing: first place')
    expectNoTrace(message)
    expect(message).toMatch(/^content\/results\.yaml: result 1, field scheduleId: is not a tournament in content\/tournaments\.yaml/)
  })

  it('names an event it does not know by the field, never the value', () => {
    const message = resultsError(oneResult({ event: 'quinn-halvorsen' }))
    expectNoTrace(message)
    expect(message).toMatch(/field event: is not an event in content\/events\.yaml/)
  })

  /** The ids in content/events.yaml are text somebody typed too: the message points at the file. */
  it("names an event it does not know without listing content/events.yaml's ids", () => {
    const message = resultsError(oneResult({ event: 'lincoln-douglas' }), {
      'events.yaml': replaceOnce('  - id: lincoln-douglas\n', '  - id: quinn-halvorsen-lincoln-douglas\n'),
      'tournaments.yaml': (source) => source.replace(/(events: \[[^\]]*)\blincoln-douglas\b/g, '$1quinn-halvorsen-lincoln-douglas'),
    })
    expectNoTrace(message)
    expect(message).toMatch(/field event: is not an event in content\/events\.yaml\. Use an event's id exactly as that file writes it/)
  })

  it('names a field a result does not have by its line, never the key', () => {
    const message = resultsError(`${oneResult({})}\n    ${NAME}: first`)
    expectNoTrace(message)
    expect(message).toMatch(/result 1 \(off the schedule, 2026-10-17\), a field at line \d+: is not a field a result has/)
  })

  it("names a results file YAML cannot read by its line and column, never the line's words", () => {
    const message = resultsError(oneResult({ placing: `first place: ${NAME}` }))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/results\.yaml: cannot be read: the YAML is not valid at line \d+, column \d+\./)
  })

  it("names a result at a scheduled tournament whose id carries a consented student's name by its position alone", () => {
    const message = resultsError(
      '  - scheduleId: jordan-rivera-cup-2026\n    event: lincoln-douglas\n    division: varsity\n    placing: went 5-1',
      { 'tournaments.yaml': replaceOnce('  - id: lakeshore-2026\n', '  - id: jordan-rivera-cup-2026\n') },
    )
    expectNoTrace(message, jordan.publishedName)
    expect(message).toMatch(/^content\/results\.yaml: result 1, field placing: is a record, not a placing/)
  })
})

describe('the schedule (src/lib/tournaments.ts)', () => {
  const scheduleError = (edit: (source: string) => string) =>
    thrown(() => loadSchedule(contentWith({ 'tournaments.yaml': edit })))

  it("names an event it does not know without listing content/events.yaml's ids", () => {
    const message = thrown(() =>
      loadSchedule(
        contentWith({ 'events.yaml': replaceOnce('  - id: lincoln-douglas\n', '  - id: quinn-halvorsen-lincoln-douglas\n') }),
      ),
    )
    expectNoTrace(message)
    expect(message).toMatch(/field events: names an event that is not in content\/events\.yaml\. Use an event's id exactly as that file writes it/)
  })

  it('names an entry whose id is not an id by its position, never the id', () => {
    const message = scheduleError(replaceOnce('  - id: lakeshore-2026\n', `  - id: ${NAME} 2026\n`))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/tournaments\.yaml: tournament entry \d+, field id: must be lower case words/)
  })

  it("names an entry whose id carries a consented student's name by its position, never the id", () => {
    const message = scheduleError((source) =>
      replaceOnce('  - id: lakeshore-2026\n', '  - id: jordan-rivera-cup-2026\n')(source).replace(
        /(id: jordan-rivera-cup-2026\n(?: {4}.*\n)*? {4}events: \[)/,
        '$1quinn-halvorsen, ',
      ),
    )
    expectNoTrace(message, jordan.publishedName)
    expectNoTrace(message)
    expect(message).toMatch(/tournament entry \d+, field events: names an event that is not in content\/events\.yaml/)
  })

  it('names a field a tournament does not have by its line, never the key', () => {
    const message = scheduleError(replaceOnce('  - id: lakeshore-2026\n', `  - id: lakeshore-2026\n    ${NAME}: yes\n`))
    expectNoTrace(message)
    expect(message).toMatch(/tournament "lakeshore-2026" \(entry \d+\), a field at line \d+: is not a field a tournament has/)
  })

  it('names an address in a published field by its place, never the address', () => {
    const message = scheduleError((source) =>
      source.replace(/(id: lakeshore-2026\n(?: {4}.*\n)*? {4}where: )(.*)/, `$1Ask ${ADDRESS}`),
    )
    expectNoTrace(message, ADDRESS)
    expect(message).toMatch(/tournament "lakeshore-2026" \(entry \d+\), field where: publishes an email address at line \d+, column \d+/)
  })
})

describe('the donate page (src/lib/donations.ts, scripts/check-donate-page.ts)', () => {
  it('names an element it refuses by its tag and position, never its attributes', () => {
    const document = new JSDOM(
      `<main><a href="/">Home</a><a href="https://www.paypal.com/paypalme/QuinnHalvorsen">Give</a><input name="${NAME}"></main>`,
    ).window.document
    const config: DonationConfig = loadDonationConfig()
    const details = checkDonatePage(document, config).map((finding) => finding.detail)
    expect(details.some((detail) => detail.startsWith('the <input> element number 1 on the page:'))).toBe(true)
    expect(details.some((detail) => detail.startsWith('the <a> element number 2 on the page:'))).toBe(true)
    for (const detail of details) {
      expectNoTrace(detail)
    }
  })

  it("names a check instruction the page does not show by its field, never the config's words", () => {
    const document = new JSDOM('<main><div data-donate-instructions>Nothing here.</div></main>').window.document
    const config: DonationConfig = { ...loadDonationConfig(), checkInstructions: { ...loadDonationConfig().checkInstructions, memoLine: NAME } }
    const details = checkDonatePage(document, config).map((finding) => finding.detail)
    expect(details).toContain('the check instructions do not show checkInstructions.memoLine exactly as the config gives it.')
    for (const detail of details) {
      expectNoTrace(detail)
    }
  })

  it("names a donate page front matter YAML cannot read by its line and column, never the line's words", () => {
    const directory = contentWith({ 'pages/donate.md': (source) => source.replace('---\n', `---\nnote: ${NAME}: our treasurer\n`) })
    const message = thrown(() => loadDonateCopy(directory))
    expectNoTrace(message)
    expect(message).toMatch(/^content\/pages\/donate\.md: cannot be read: the YAML is not valid at line 2, column \d+\./)
  })

  it('names a config field it does not have without the key', () => {
    const config = loadDonationConfig()
    const message = thrown(() =>
      parseDonationConfig({ ...config, checkInstructions: { ...config.checkInstructions, [NAME]: 'x' } }),
    )
    expectNoTrace(message)
    expect(message).toMatch(/  - checkInstructions: has a field it does not have$/m)
  })

  /**
   * Node quotes the file when the mistake is a stray word, and gives the place without quoting it
   * when the mistake is a missing comma: the first is named without a place, the second at it.
   */
  it.each([
    ['a stray word', `{"memoLine": ${NAME}}`, /it is not valid JSON\.$/],
    ['a missing comma', `{\n  "memoLine": "${NAME}"\n  "payee": "x"\n}`, /it is not valid JSON at line 3, column 3\.$/],
  ])('names a config JSON cannot read without quoting it: %s', (_case, json, expected) => {
    const root = mkdtempSync(join(tmpdir(), 'donate-site-'))
    try {
      const site = join(root, 'site')
      mkdirSync(join(site, 'config'), { recursive: true })
      mkdirSync(join(root, 'docs', 'policies'), { recursive: true })
      writeFileSync(join(site, 'config', 'donations.json'), json)
      writeFileSync(join(root, 'docs', 'policies', 'donations.md'), '# Donations\n')
      const message = thrown(() => loadDonationConfig(site))
      expectNoTrace(message)
      expect(message).toMatch(expected)
    } finally {
      rmSync(root, { recursive: true, force: true })
    }
  })
})

describe('placing text in its source file (src/lib/source-position.ts)', () => {
  it('finds a run of words through emphasis, a line break, a tag and an entity, and nothing that runs on', () => {
    expect(placeOfWords('One\nand **Quinn**\n  Halvorsen.', NAME)).toEqual({ line: 2, column: 7 })
    expect(placeOfWords('<p>Hi <b>Quinn</b> Halvorsen</p>', NAME)).toEqual({ line: 1, column: 10 })
    expect(placeOfWords("Rowan O&#39;Neill and Rowan O''Neill", "Rowan O'Neill")).toEqual({ line: 1, column: 1 })
    expect(placeOfWords('Quinn Halvorsens. Quinn Halvorsen.', NAME)).toEqual({ line: 1, column: 19 })
    expect(placeOfWords('MacQuinn Halvorsen', NAME)).toBeNull()
  })

  it('finds text exactly, then across a fold, then in any letter case', () => {
    expect(placeOfText('a\nbb Write to A@B.C', 'A@B.C')).toEqual({ line: 2, column: 13 })
    expect(placeOfText('see the\n  big hall', 'the big hall')).toEqual({ line: 1, column: 5 })
    expect(placeOfText('THE HALL', 'the hall')).toEqual({ line: 1, column: 1 })
    expect(placeOfText('nothing', 'else')).toBeNull()
  })

  it("reads a parser's place without its excerpt", () => {
    expect(placeOfParseError({ mark: { line: 3, column: 28 } }, '', 0)).toEqual({ line: 3, column: 29 })
    expect(placeOfParseError(new SyntaxError('Unexpected token in JSON at position 5'), '{\n "a"', 0)).toEqual({ line: 2, column: 4 })
    expect(placeOfParseError(new SyntaxError("Expected ',' (line 3 column 3)"), '', 0)).toEqual({ line: 3, column: 3 })
    expect(placeOfParseError(new SyntaxError('Unexpected token \'Q\', "Quinn" is not valid JSON'), '', 0)).toBeNull()
  })
})

/**
 * A failing accessibility check prints the violations it was given, and axe-core's own result
 * quotes each element's HTML and text. tests/axe.ts hands back the rule and the selector only
 * (v1-e37-t18), so a failure over a page that names a student prints no name.
 */
describe('accessibility results (tests/axe.ts)', () => {
  it('carry the rule and the selector, never the HTML or the text of the element', async () => {
    const container = document.createElement('div')
    container.innerHTML = `<p>${NAME}</p><img src="/photos/${NAME.toLowerCase().replace(' ', '-')}.jpg"><a href="/x/"></a>`
    document.body.append(container)
    try {
      const violations = await findAccessibilityViolations(container)
      expect(violations.map((violation) => violation.id).sort()).toEqual(['image-alt', 'link-name'])
      expectNoTrace(JSON.stringify(violations))
      expectNoTrace(describeViolations(violations))
    } finally {
      container.remove()
    }
  })
})

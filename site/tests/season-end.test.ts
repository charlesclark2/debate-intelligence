import { afterEach, describe, expect, it, vi } from 'vitest'

import * as mediaConsent from '@/lib/media-consent'
import { loadResults } from '@/lib/results'
import { loadSchedule } from '@/lib/tournaments'

import { FIXTURE_SEASON, contentWith } from './content-fixture'
import { oneResult, resultsContent } from './results-fixture'

/**
 * One season end (v1-e37-t14). The schedule's and the results' range checks take a season's last
 * day from seasonEnd in src/lib/media-consent.ts, the definition isStale uses, rather than each
 * writing its own 31 July. The two agree today, so nothing a loader returns can show which one it
 * read: here seasonEnd is replaced by a stand-in, and each range check must follow it.
 *
 * Every other export of the module is the real one, and the stand-in answers as the real seasonEnd
 * does until a test moves the season's end.
 */
vi.mock('@/lib/media-consent', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/lib/media-consent')>()
  return { ...actual, seasonEnd: vi.fn(actual.seasonEnd) }
})

const seasonEnd = vi.mocked(mediaConsent.seasonEnd)
const { seasonEnd: realSeasonEnd } = await vi.importActual<typeof import('@/lib/media-consent')>('@/lib/media-consent')

/** Makes the fixture season end on `lastDay`, and leaves any other season's end as it is. */
function endFixtureSeasonOn(lastDay: string): void {
  seasonEnd.mockImplementation((label) =>
    label === FIXTURE_SEASON ? new Date(`${lastDay}T00:00:00.000Z`) : realSeasonEnd(label),
  )
}

function loadError(load: () => unknown): string {
  try {
    load()
  } catch (error) {
    return error instanceof Error ? error.message : String(error)
  }
  throw new Error('expected the content to be refused, and it loaded')
}

afterEach(() => {
  seasonEnd.mockImplementation(realSeasonEnd)
  seasonEnd.mockClear()
})

describe("the season's last day", () => {
  it("is seasonEnd's in the schedule's range check", () => {
    // The synthetic schedule's NSDA nationals run 2027-06-13 to 2027-06-18 (entry 4).
    endFixtureSeasonOn('2027-06-01')
    expect(loadError(() => loadSchedule(contentWith()))).toMatch(
      /field start: 2027-06-13 is outside the 2026-27 season \(2026-08-01 to 2027-06-01\)/,
    )
    expect(seasonEnd).toHaveBeenCalledWith(FIXTURE_SEASON)
  })

  it("is seasonEnd's in the results' range check", () => {
    // Late enough for the whole synthetic schedule, which the results load first, and before the
    // result's date.
    endFixtureSeasonOn('2027-06-30')
    expect(loadError(() => loadResults(resultsContent(oneResult({ date: '2027-07-10' }))))).toMatch(
      /field date: 2027-07-10 is outside the 2026-27 season \(2026-08-01 to 2027-06-30\)/,
    )
  })

  it('is 31 July with the real seasonEnd, so a date on it loads and the day after does not', () => {
    expect(loadResults(resultsContent(oneResult({ date: '2027-07-31' }))).groups).toHaveLength(1)
    expect(loadError(() => loadResults(resultsContent(oneResult({ date: '2027-08-01' }))))).toMatch(
      /field date: 2027-08-01 is outside the 2026-27 season \(2026-08-01 to 2027-07-31\)/,
    )
  })
})

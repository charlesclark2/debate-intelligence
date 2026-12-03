import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import { z } from 'zod'

import type { ContentPage } from '@/lib/content'
import {
  ContentValidationError,
  DONATE_SLUG,
  EM_DASH,
  HOUSE_STYLE_REWRITE,
  assertAcronymsAreExpanded,
  defaultContentDirectory,
  formatIssues,
  loadPage,
  parseFrontMatter,
} from '@/lib/content'
import type { DonationConfig } from '@/lib/donations'

/**
 * The words on the donate page, from content/pages/donate.md.
 *
 * The page's title, description, lead and body are an ordinary content page, read by
 * src/lib/content.ts like every other one, so the house style and the publishing-policy guard
 * cover them at build time. This adds the few labels the check-instructions block needs, from the
 * same file's front matter. They are labels only: what the check says and where it goes come from
 * site/config/donations.json (src/lib/donations.ts), never from here.
 */

const howToGiveSchema = z
  .object({
    title: z.string().min(1),
    intro: z.string().min(1),
    payeeLabel: z.string().min(1),
    memoLineLabel: z.string().min(1),
    mailToLabel: z.string().min(1),
  })
  .strict()

/**
 * The words for the link to the district's payment page. Only used when the config has an
 * approvedUrl, which it does not while the district has no online account.
 */
const onlineGivingSchema = z
  .object({
    label: z.string().min(1),
    /** Shown in the link itself, because every link that leaves the team site says so. */
    externalLinkNote: z.string().min(1),
  })
  .strict()

/** Only these two fields: the rest of the front matter is the page schema's in src/lib/content.ts. */
const donateCopySchema = z.object({
  howToGive: howToGiveSchema,
  onlineGiving: onlineGivingSchema.optional(),
})

export type HowToGiveCopy = z.infer<typeof howToGiveSchema>
export type OnlineGivingCopy = z.infer<typeof onlineGivingSchema>

export interface DonateCopy {
  page: ContentPage
  howToGive: HowToGiveCopy
  onlineGiving?: OnlineGivingCopy
}

const DONATE_FILE = `content/pages/${DONATE_SLUG}.md`

export function loadDonateCopy(contentDirectory: string = defaultContentDirectory()): DonateCopy {
  const absolutePath = join(contentDirectory, 'pages', `${DONATE_SLUG}.md`)
  if (!existsSync(absolutePath)) {
    throw new ContentValidationError(DONATE_FILE, 'file is missing')
  }
  // Through the loader's reader, so YAML it cannot read is named by its line and column, never by
  // the parser's message, which repeats the line (v1-e37-t18).
  const source = readFileSync(absolutePath, 'utf8')
  const result = donateCopySchema.safeParse(parseFrontMatter(DONATE_FILE, source, source, 1).data)
  if (!result.success) {
    throw new ContentValidationError(
      DONATE_FILE,
      `invalid donate-page labels (${formatIssues(result.error, source)})`,
    )
  }
  const { howToGive, onlineGiving } = result.data
  const labels = [...Object.values(howToGive), ...Object.values(onlineGiving ?? {})].join('\n')
  if (labels.includes(EM_DASH)) {
    throw new ContentValidationError(DONATE_FILE, `a donate-page label uses an em dash. ${HOUSE_STYLE_REWRITE}`)
  }
  assertAcronymsAreExpanded(DONATE_FILE, labels)

  return {
    page: loadPage(DONATE_SLUG, contentDirectory),
    howToGive,
    ...(onlineGiving ? { onlineGiving } : {}),
  }
}

/**
 * A payment URL in the config needs the words for its link, or the page would have a link with
 * no label saying it leaves the site. Fails the build naming the missing field.
 */
export function assertCopyCoversConfig(copy: DonateCopy, config: DonationConfig): void {
  if (config.approvedUrl !== undefined && copy.onlineGiving === undefined) {
    throw new ContentValidationError(
      DONATE_FILE,
      'site/config/donations.json has an approvedUrl, so the front matter needs onlineGiving ' +
        '(label and externalLinkNote) for the link to it.',
    )
  }
}

import type { Metadata } from 'next'

import { DONATE_SLUG, loadPage } from '@/lib/content'
import { loadDonationConfig } from '@/lib/donations'
import { buildPageMetadata } from '@/lib/page-metadata'

import { assertCopyCoversConfig, loadDonateCopy } from './donate-copy'
import { DonatePageView } from './DonatePageView'

export function generateMetadata(): Metadata {
  return buildPageMetadata(loadPage(DONATE_SLUG))
}

/**
 * /donate/ (v1-e38-t02): why the team needs support, and how to give, exactly as
 * docs/policies/donations.md records it.
 *
 * Not one string is written here or in DonatePageView. The words come from
 * content/pages/donate.md; the check instructions from site/config/donations.json, which
 * loadDonationConfig refuses, failing the build in every environment, unless each value is
 * written verbatim in the policy. tests/donate-page.test.tsx fails if a word of the copy appears
 * in these files.
 */
export default function DonatePage() {
  const config = loadDonationConfig()
  const copy = loadDonateCopy()
  assertCopyCoversConfig(copy, config)
  return <DonatePageView config={config} copy={copy} />
}

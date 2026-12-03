import { Prose } from '@/components/Prose'
import { Section } from '@/components/Section'
import type { DonationConfig } from '@/lib/donations'

import type { DonateCopy } from './donate-copy'

/** Names the check-instructions band, and is where a link to it would point. */
export const HOW_TO_GIVE_ID = 'how-to-give'

/**
 * The donate page, given its words and its config (v1-e38-t02).
 *
 * Three bands. The title and its lead; then how to give, the facts a donor came for, before the
 * prose that explains them, as the other pages' at-a-glance blocks do; then why the team needs
 * support, what a gift covers, receipts and who to ask.
 *
 * The check instructions are the config's values, printed exactly, in the one block marked
 * data-donate-instructions. site/scripts/check-donate-page.ts finds that block in the built page
 * and fails the build unless each value is in it.
 *
 * There is no link to a payment site, because the district has none (docs/policies/donations.md,
 * question 1). If the config ever carries an approvedUrl, the page gains exactly one link, marked
 * data-donate-link, to exactly that address, saying in its own text that it leaves the team site.
 * It opens in the same tab and sends no referrer, like the site's other outbound links.
 *
 * No form, no input, no script and no embed: the platform never handles money
 * (docs/policies/website-publishing.md, Donations 1). The post-build check enforces that too.
 */
export function DonatePageView({ config, copy }: { config: DonationConfig; copy: DonateCopy }) {
  const { page, howToGive, onlineGiving } = copy
  const instructions = config.checkInstructions

  return (
    <>
      <Section headingLevel={1} title={page.title}>
        {page.lead ? <p className="page-lead">{page.lead}</p> : null}
      </Section>

      <Section id={HOW_TO_GIVE_ID} intro={howToGive.intro} title={howToGive.title} tone="tinted">
        <dl className="at-a-glance" data-donate-instructions="">
          <dt className="at-a-glance__label">{howToGive.payeeLabel}</dt>
          <dd className="at-a-glance__value">{instructions.payee}</dd>
          <dt className="at-a-glance__label">{howToGive.memoLineLabel}</dt>
          <dd className="at-a-glance__value">{instructions.memoLine}</dd>
          <dt className="at-a-glance__label">{howToGive.mailToLabel}</dt>
          <dd className="at-a-glance__value">
            {instructions.deliveryRecipient}
            <br />
            {instructions.deliveryAddress}
          </dd>
        </dl>
        {config.approvedUrl !== undefined && onlineGiving !== undefined ? (
          <p>
            <a
              className="button button--primary"
              data-donate-link=""
              href={config.approvedUrl}
              rel="noopener noreferrer"
            >
              {`${onlineGiving.label} (${onlineGiving.externalLinkNote})`}
            </a>
          </p>
        ) : null}
      </Section>

      <Section>
        <Prose html={page.html} />
      </Section>
    </>
  )
}

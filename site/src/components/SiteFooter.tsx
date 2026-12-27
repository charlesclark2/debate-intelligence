import Image from 'next/image'
import Link from 'next/link'

import type { InstagramLinkSettings } from '@/lib/content'
import type { DebaterLoginLink } from '@/lib/feature-flags'

import { InstagramLink } from './InstagramLink'
import type { NavigationItem } from './SiteNav'

/**
 * The contentinfo landmark.
 *
 * The footer sits on brand navy, so it uses the white knockout version of the "W BAY" mark. It is
 * a transparent PNG, which is why the mark can go here at all: the opaque assets the scaffold
 * shipped with would have shown a white box, and the footer used a text wordmark instead.
 *
 * The mark is decorative here. It repeats the header's link home and carries no information of
 * its own, so its alt text is empty and a screen reader skips it, and the team name is still in
 * the note beside it.
 *
 * It also carries the utility links (v1-e36-t07). The accessibility statement used to sit in the
 * header nav beside Contact, because the nav was every file in content/pages/ and that statement
 * is a file. It belongs here: a parent deciding whether their child joins is not looking for it,
 * and someone who needs it knows to look in a footer. Anything published and not named in
 * content/site.yaml's primaryNavigation arrives here, so leaving a page out of the nav moves it
 * rather than hiding it. The pages site.yaml's alwaysInFooter names stay here as well when the
 * header carries them too: News, since v1-e37-t15.
 *
 * Under the note sits the link to the team's Instagram account (v1-e37-t07). It is outside the
 * utility navigation on purpose: that list is the published pages of this site, and the Instagram
 * link leaves it.
 *
 * Beside it, in a build whose SITE_DEBATER_LOGIN is on, is the Debater login link to the tub
 * (v1-e37-t19). It is an ordinary anchor and nothing else: following it is the only way a visitor
 * reaches the tub, and no page of this site asks the tub for anything. It opens in the same tab, and
 * `noreferrer` keeps the page a visitor came from out of the request, as for the Instagram link.
 */
export function SiteFooter({
  debaterLogin = null,
  instagram,
  navigationLabel,
  note,
  utilityLinks,
  wordmark,
}: {
  /** The link to the tub, or null in a build without it, which is the default. */
  debaterLogin?: DebaterLoginLink | null
  instagram: InstagramLinkSettings
  navigationLabel: string
  note: string
  utilityLinks: NavigationItem[]
  wordmark: string
}) {
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <Image
          alt=""
          className="site-footer__mark"
          height={264}
          src="/brand/wfb-mark-white-knockout.png"
          width={441}
        />
        <p className="site-footer__wordmark">{wordmark}</p>
        <p className="site-footer__note">{note}</p>
        <div className="site-footer__outbound">
          <p>
            <InstagramLink className="site-footer__link" instagram={instagram} />
          </p>
          {debaterLogin ? (
            <p>
              <a className="site-footer__link" href={debaterLogin.href} rel="noopener noreferrer">
                {debaterLogin.text}
              </a>
            </p>
          ) : null}
        </div>
        {utilityLinks.length > 0 ? (
          <nav aria-label={navigationLabel} className="site-footer__nav">
            <ul className="site-footer__links">
              {utilityLinks.map((link) => (
                <li key={link.href}>
                  <Link className="site-footer__link" href={link.href} prefetch={false}>
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        ) : null}
      </div>
    </footer>
  )
}

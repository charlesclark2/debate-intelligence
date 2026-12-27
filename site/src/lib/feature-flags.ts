import type { DebaterLoginSettings } from './content'
import { readSiteEnvironment } from './site-settings'

/**
 * Build-time feature flags for the static export. Like SITE_ENV and SITE_URL they are read when
 * `next build` runs and never reach the browser, so a flag that is off leaves no trace in the
 * exported HTML: there is nothing for a visitor to toggle and nothing for a crawler to find.
 *
 *   SITE_DEBATER_LOGIN   'on' puts the Debater login link in the footer of every page. Anything
 *                        else, including unset, leaves it out. Default: off.
 *
 * The link opens the tub, the team's own site for its debaters (ADR-0021 (8), v1-e37-t19). Its words
 * and its address in each environment are content/site.yaml's `debaterLogin`, and SITE_ENV chooses the
 * address, so a preview never sends anybody to the prod tub. It is turned on in prod by the
 * operator, on the day of the first debater's grant (docs/runbooks/team-website.md).
 */

/**
 * Just the variables this module reads. `process.env` satisfies it, and a test can pass a plain
 * object literal without having to fake NODE_ENV and the rest of a real environment.
 */
export interface FeatureFlagEnvironment {
  SITE_DEBATER_LOGIN?: string | undefined
  SITE_ENV?: string | undefined
  // Keeps process.env assignable: without it TypeScript treats an all-optional interface as a
  // weak type and rejects an environment that happens to set neither variable.
  [variable: string]: string | undefined
}

export interface DebaterLoginLink {
  href: string
  text: string
}

/** The footer's Debater login link, or null when the flag is off, which is the default. */
export function debaterLoginLink(
  settings: DebaterLoginSettings,
  env: FeatureFlagEnvironment = process.env,
): DebaterLoginLink | null {
  if (env.SITE_DEBATER_LOGIN !== 'on') {
    return null
  }
  return {
    href: settings.addresses[readSiteEnvironment(env)],
    text: `${settings.label} (${settings.note})`,
  }
}

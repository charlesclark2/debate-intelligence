import axe from 'axe-core'

/**
 * One accessibility violation as a test prints it: the rule, its impact, what it asks for, and the
 * CSS selector of each element that breaks it. Never the element's HTML or axe's summary of it,
 * which quote the page's text: an assertion that fails prints its value whole, a page can name a
 * consented student, and CI's logs are public (docs/policies/website-publishing.md, Students 10;
 * v1-e37-t18). The selector is enough to find the element in the page.
 */
export interface Violation {
  id: string
  impact: string
  help: string
  targets: string[]
}

/**
 * Runs axe-core over a container and returns the WCAG 2.1 level A and AA violations.
 *
 * jsdom has no layout engine, so axe cannot evaluate the colour-contrast rule here; it is
 * disabled explicitly rather than left to fail silently, and contrast is asserted against the
 * design tokens in tests/tokens.test.ts instead.
 */
export async function findAccessibilityViolations(container: Element): Promise<Violation[]> {
  const results = await axe.run(container, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    rules: { 'color-contrast': { enabled: false } },
  })
  return results.violations.map((violation) => ({
    id: violation.id,
    impact: violation.impact ?? 'unknown',
    help: violation.help,
    targets: violation.nodes.map((node) => node.target.join(' ')),
  }))
}

export function describeViolations(violations: Violation[]): string {
  return violations
    .map((violation) => `${violation.id} (${violation.impact}): ${violation.help}\n  ${violation.targets.join('\n  ')}`)
    .join('\n')
}

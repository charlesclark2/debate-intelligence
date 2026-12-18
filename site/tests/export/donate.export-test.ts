import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { loadDonationConfig } from '@/lib/donations'

import { checkDonatePage } from '../../scripts/check-donate-page'
import { expectBuilt, exportedFiles, exportedPagePath, readExported } from './built-export'

/**
 * The donate page as CloudFront would serve it (v1-e38-t02 acceptance criteria 1, 3 and 4).
 *
 * The build already ran site/scripts/check-donate-page.ts over this file as its postbuild step;
 * this runs the same rules again from the export checks, so the property is asserted by a test
 * that reads the export, and not only by a build step that prints a line.
 */

const config = loadDonationConfig()
const donateHtml = readFileSync(exportedPagePath('donate'), 'utf8')

function parse(html: string): Document {
  return new DOMParser().parseFromString(html, 'text/html')
}

const section = (html: string, tag: 'main' | 'footer') =>
  new RegExp(`<${tag}[\\s\\S]*?</${tag}>`).exec(html)?.[0] ?? ''

describe('the exported donate page', () => {
  it('passes the post-build check', () => {
    expect(checkDonatePage(parse(donateHtml), config)).toEqual([])
  })

  it('shows the check instructions in the marked block, and links to no payment site', () => {
    const document = parse(donateHtml)
    const block = document.querySelector('[data-donate-instructions]')
    const instructions = expectBuilt(block?.textContent ?? '', 'the check instructions block')
    instructions.toContain('Whitefish Bay School District')
    instructions.toContain('Debate')
    instructions.toContain("Whitefish Bay High School's main office")
    instructions.toContain('1200 East Fairmount Avenue, Whitefish Bay, WI 53217')
    expect(document.querySelectorAll('[data-donate-link]').length).toBe(0)
  })

  it('states no dollar amount', () => {
    const text = parse(section(donateHtml, 'main')).body.textContent ?? ''
    expectBuilt(text, "the donate page's <main>").notToContain(/\$\s?\d|\d\s?(?:dollars|USD)\b/i)
  })
})

describe('links to the donate page in the export', () => {
  it('links to it from the body of the home page', () => {
    expectBuilt(section(readFileSync(exportedPagePath('home'), 'utf8'), 'main'), "the home page's <main>").toContain(
      'href="/donate/"',
    )
  })

  it.each(exportedFiles().filter((path) => path.endsWith('.html')))(
    '%s links to it from the footer',
    (path) => {
      expectBuilt(section(readExported(path), 'footer'), `${path}'s footer`).toContain('href="/donate/"')
    },
  )
})

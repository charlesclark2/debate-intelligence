/**
 * The one piece of jsdom that site/scripts/check-donate-page.ts uses when Node runs it after the
 * build. jsdom is already a devDependency (vitest's environment), but it ships no types and
 * @types/jsdom is not installed, so this declares that piece rather than adding a dependency.
 */
declare module 'jsdom' {
  export class JSDOM {
    constructor(html?: string)
    readonly window: { readonly document: Document }
  }
}

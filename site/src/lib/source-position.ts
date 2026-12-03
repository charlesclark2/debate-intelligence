/**
 * Where something is in a content file, by line and column, so that a message can point at it
 * without printing it (v1-e37-t18).
 *
 * This repository is public, so CI's site job logs are public, and
 * docs/policies/website-publishing.md, Students 10, says a build log carries no student name. A
 * message about a name, an address, a phone number or anything else a person typed into a content
 * file therefore says where it is, never what it is: the coach opens the file at that line and
 * column and sees it there.
 *
 * Nothing here reads a file. Each function takes the file's text, as the loader read it.
 */

/** A place in a file: its line and column, both counted from 1, as an editor shows them. */
export interface SourcePlace {
  line: number
  column: number
}

/** The line and column of a character offset into `source`. */
export function placeAt(source: string, offset: number): SourcePlace {
  const before = source.slice(0, offset)
  const lineStart = before.lastIndexOf('\n') + 1
  return { line: before.split('\n').length, column: offset - lineStart + 1 }
}

/** "line 4, column 9", the words every message uses for a place. */
export function describePlace(place: SourcePlace): string {
  return `line ${place.line}, column ${place.column}`
}

function escapeForPattern(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/**
 * Where `text` first appears in `source` at or after `from`, as a character offset, or -1: exactly,
 * then with any run of whitespace in it matched by any other (a YAML value folded over two lines,
 * a Markdown paragraph wrapped), then the same ignoring letter case.
 */
export function offsetOfText(source: string, text: string, from = 0): number {
  if (text.trim().length === 0) {
    return -1
  }
  const exact = source.indexOf(text, from)
  if (exact >= 0) {
    return exact
  }
  const pattern = text.trim().split(/\s+/).map(escapeForPattern).join(String.raw`\s+`)
  for (const flags of ['gu', 'giu']) {
    const search = new RegExp(pattern, flags)
    search.lastIndex = from
    const found = search.exec(source)
    if (found) {
      return found.index
    }
  }
  return -1
}

/** The first place `text` appears in `source` (offsetOfText), or null when it is not there. */
export function placeOfText(source: string, text: string): SourcePlace | null {
  const offset = offsetOfText(source, text)
  return offset < 0 ? null : placeAt(source, offset)
}

/**
 * What may stand between two words of a name in a source file and still be read as one run of
 * words on the page: whitespace (a line break or a YAML fold included), Markdown emphasis, an HTML
 * tag such as <strong>, and a non-breaking space written as an entity.
 */
const BETWEEN_WORDS = String.raw`(?:\s|\*{1,3}|_{1,3}|~~|<[^>\n]*>|&nbsp;|&#160;|&#xa0;)+`

/**
 * An apostrophe as a source file can write it: as typed, typographic, doubled inside a
 * single-quoted YAML string, or as the entity or the escape a renderer or a JSON file writes.
 */
const APOSTROPHE = String.raw`(?:['’]|''|&#39;|&#x27;|&apos;|&rsquo;|&#8217;|\\u2019)`

/**
 * The first place a run of capitalised words, as the guard read it from the page's visible text,
 * starts in the source file the page was built from. Null when the words cannot be found there.
 *
 * The guard reads the rendered page (src/lib/publishing-policy.ts, visibleText), and rendering
 * moves things: Markdown emphasis and links go, entities are decoded, a YAML value is unfolded.
 * So the run is looked for word by word, with markup, whitespace and an apostrophe's other
 * spellings allowed between and inside the words, and a word may not run on into more letters.
 * It finds the first place the same words appear, which is the place the guard found them unless
 * the same words also appear earlier in a part of the file the page does not show (a comment, a
 * field the page does not print). Either way they are the same words, so what the coach decides
 * about them, a person or a phrase for permittedNamePhrases, is the same.
 */
export function placeOfWords(source: string, words: string): SourcePlace | null {
  const parts = words.trim().split(/\s+/).filter((word) => word.length > 0)
  if (parts.length === 0) {
    return null
  }
  const pattern =
    String.raw`(?<!\p{L})` +
    parts.map((word) => word.split(/['’]/).map(escapeForPattern).join(APOSTROPHE)).join(BETWEEN_WORDS) +
    String.raw`(?!\p{Ll})`
  const found = new RegExp(pattern, 'u').exec(source)
  return found ? placeAt(source, found.index) : null
}

/**
 * Where a YAML or JSON parser says it stopped, from the error it threw, without the excerpt of the
 * file its message carries. js-yaml (through gray-matter) prints the offending line itself, and
 * Node's JSON.parse quotes the text around the mistake, so either can put a student's name in a
 * build log; the place is kept and the words are dropped.
 *
 * `lineShift` turns the parser's line, counted from 0 in the text gray-matter handed it, into the
 * file's: 0 for a YAML file read whole (the loaders wrap it in `---` lines, which takes up the
 * difference), 1 for a page's or an announcement's front matter. A JSON error's position is the
 * file's own.
 */
export function placeOfParseError(error: unknown, source: string, lineShift = 0): SourcePlace | null {
  const mark = (error as { mark?: { line?: unknown; column?: unknown } } | null)?.mark
  if (mark && typeof mark.line === 'number' && typeof mark.column === 'number') {
    return { line: mark.line + lineShift, column: mark.column + 1 }
  }
  const message = error instanceof Error ? error.message : ''
  const lineAndColumn = /\(line (\d+) column (\d+)\)/.exec(message)
  if (lineAndColumn) {
    return { line: Number(lineAndColumn[1]), column: Number(lineAndColumn[2]) }
  }
  const position = /at position (\d+)/.exec(message)
  if (position) {
    return placeAt(source, Number(position[1]))
  }
  return null
}

/**
 * The line a mapping key is written on, such as a misspelt field, so a message can point at it
 * without printing it: a key is whatever the person typed, a name included.
 */
export function placeOfKey(source: string, key: string): SourcePlace | null {
  const pattern = new RegExp(String.raw`^([ \t]*(?:-[ \t]+)?)(["']?)${escapeForPattern(key)}\2[ \t]*:`, 'mu')
  const found = pattern.exec(source)
  return found ? placeAt(source, found.index + found[1]!.length) : null
}

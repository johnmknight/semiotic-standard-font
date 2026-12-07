/**
 * build-font-extended.js
 * Builds "semiotic-standard-extended": the Cobb originals (svg/mono/base,
 * made by scripts/build_base_mono.py), the Food & Dining set
 * (svg/mono/extended) and the two Semiotic-inspired icon packs
 * (svg/mono/pack, made by scripts/build_pack_mono.py), at the codepoints in
 * docs/WEBFONT-SPEC.md.
 *
 *   U+E000-E01E  Cobb 000-030           (codepoint = U+E000 + Cobb number)
 *   U+E020-E023  Cobb 020A-C, 029A      (direction variants and combined)
 *   U+E0A0-E0AF  Food & Dining set      (reserved-for-expansion range; E030-E09F
 *                                        stay free for the Isolation, hexagonal
 *                                        and ArtemisOps sets)
 *   U+E0B0-E0D5  Icon packs v1 + v2     (same reserved range)
 *
 * The original font (fonts/semiotic-standard.*, built by build-font-direct.js)
 * is left untouched; it keeps the Food & Dining set at U+E001-E010.
 * Same direct pipeline: svgicons2svgfont -> svg2ttf -> woff / woff2 / eot.
 */
const svgicons2svgfont = require('svgicons2svgfont');
const svg2ttf           = require('svg2ttf');
const ttf2woff          = require('ttf2woff');
const ttf2woff2         = require('ttf2woff2');
const ttf2eot           = require('ttf2eot');
const fs                = require('fs');
const path              = require('path');

const ROOT      = path.resolve(__dirname, '..');
const BASE_DIR  = path.join(ROOT, 'svg/mono/base');
const EXT_DIR   = path.join(ROOT, 'svg/mono/extended');
const PACK_DIR  = path.join(ROOT, 'svg/mono/pack');
const FONTS_DIR = path.join(ROOT, 'fonts');
const CSS_DIR   = path.join(ROOT, 'css');
const FONT_NAME = 'semiotic-standard-extended';
const FOOD_START = 0xE0A0;

// Collect glyphs: [{ name, file, codePoint }]
const glyphs = [];

const manifest = JSON.parse(fs.readFileSync(path.join(BASE_DIR, 'manifest.json'), 'utf8'));
for (const [name, info] of Object.entries(manifest)) {
    glyphs.push({ name, file: path.join(BASE_DIR, `${name}.svg`), codePoint: info.codepoint });
}

const packManifest = JSON.parse(fs.readFileSync(path.join(PACK_DIR, 'manifest.json'), 'utf8'));
for (const [name, info] of Object.entries(packManifest)) {
    glyphs.push({ name, file: path.join(PACK_DIR, `${name}.svg`), codePoint: info.codepoint });
}

fs.readdirSync(EXT_DIR)
    .filter(f => f.startsWith('ss-') && f.endsWith('.svg'))
    .sort()
    .forEach((f, i) => {
        glyphs.push({ name: path.basename(f, '.svg'), file: path.join(EXT_DIR, f), codePoint: FOOD_START + i });
    });

// Guard against name or codepoint collisions between the two sets.
const seenName = new Set(), seenCp = new Set();
for (const g of glyphs) {
    if (seenName.has(g.name)) throw new Error(`duplicate glyph name ${g.name}`);
    if (seenCp.has(g.codePoint)) throw new Error(`duplicate codepoint U+${g.codePoint.toString(16)}`);
    seenName.add(g.name); seenCp.add(g.codePoint);
}
glyphs.sort((a, b) => a.codePoint - b.codePoint);

fs.mkdirSync(FONTS_DIR, { recursive: true });
fs.mkdirSync(CSS_DIR, { recursive: true });
console.log(`Building ${FONT_NAME} from ${glyphs.length} SVGs...`);

const fontStream = new svgicons2svgfont({
    fontName: FONT_NAME,
    fontHeight: 1000,
    normalize: true,
    centerHorizontally: true,
    centerVertically: true,
    log: () => {}
});

let svgFontData = '';
fontStream.on('data', chunk => svgFontData += chunk);
fontStream.on('error', err => { console.error('Font stream error:', err); process.exit(1); });

fontStream.on('finish', () => {
    const out = ext => path.join(FONTS_DIR, `${FONT_NAME}.${ext}`);
    fs.writeFileSync(out('svg'), svgFontData);

    const ttfBuf = Buffer.from(svg2ttf(svgFontData, {
        copyright: 'John M. Knight. Cobb originals after louh/semiotic-standard (CC BY 4.0).'
    }).buffer);
    fs.writeFileSync(out('ttf'), ttfBuf);
    fs.writeFileSync(out('woff'), Buffer.from(ttf2woff(new Uint8Array(ttfBuf)).buffer));
    fs.writeFileSync(out('woff2'), ttf2woff2(ttfBuf));
    fs.writeFileSync(out('eot'), Buffer.from(ttf2eot(new Uint8Array(ttfBuf)).buffer));
    console.log(`✅ fonts/${FONT_NAME}.{svg,ttf,woff,woff2,eot}`);

    const hex = cp => cp.toString(16).toUpperCase();
    const css = [
        `@font-face {`,
        `  font-family: '${FONT_NAME}';`,
        `  src: url('../fonts/${FONT_NAME}.woff2') format('woff2'),`,
        `       url('../fonts/${FONT_NAME}.woff') format('woff'),`,
        `       url('../fonts/${FONT_NAME}.ttf') format('truetype');`,
        `  font-weight: normal;`,
        `  font-style: normal;`,
        `}`,
        ``,
        `[class^="ss-"], [class*=" ss-"] {`,
        `  font-family: '${FONT_NAME}' !important;`,
        `  speak: never;`,
        `  font-style: normal;`,
        `  font-weight: normal;`,
        `  font-variant: normal;`,
        `  text-transform: none;`,
        `  line-height: 1;`,
        `  -webkit-font-smoothing: antialiased;`,
        `}`,
        ``,
        ...glyphs.map(g => `.${g.name}::before { content: "\\${hex(g.codePoint)}"; }`),
        ``
    ];
    fs.writeFileSync(path.join(CSS_DIR, `${FONT_NAME}.css`), css.join('\n'));
    console.log(`✅ css/${FONT_NAME}.css`);

    const map = {};
    glyphs.forEach(g => map[g.name] = g.codePoint);
    fs.writeFileSync(out('json'), JSON.stringify(map, null, 2));
    console.log(`✅ fonts/${FONT_NAME}.json`);

    // Refresh the data in the specimen page (preview/extended.html).
    const specPath = path.join(ROOT, 'preview/extended.html');
    if (fs.existsSync(specPath)) {
        const sources = {};
        for (const [name, info] of Object.entries(manifest)) sources[name] = 'louh-semiotic-standard/' + info.source.replace(/\.svg$/, '.png');
        for (const [name, info] of Object.entries(packManifest)) sources[name] = 'semiotic-icons-pack/' + info.source;
        const html = fs.readFileSync(specPath, 'utf8')
            .replace(/const MAP = .*;/, `const MAP = ${JSON.stringify(map)};`)
            .replace(/const SOURCES = .*;/, `const SOURCES = ${JSON.stringify(sources)};`);
        fs.writeFileSync(specPath, html);
        console.log(`✅ preview/extended.html`);
    }
    console.log(`\n🎉 ${glyphs.length} glyphs.`);
});

for (const g of glyphs) {
    const stream = fs.createReadStream(g.file);
    stream.metadata = { unicode: [String.fromCodePoint(g.codePoint)], name: g.name };
    fontStream.write(stream);
    console.log(`  ${g.name.padEnd(30)} U+${g.codePoint.toString(16).toUpperCase()}`);
}
fontStream.end();

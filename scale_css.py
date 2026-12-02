"""Make a page scale like a fixed canvas: every px length in the stylesheet becomes N * --u, where --u is
(viewport width / 1440) on desktop and (viewport width / 390) on phones (<= 820px). The layout therefore keeps
exactly the same proportions at any window size. Hairlines (<= 2px), media-query conditions and SVG text/stroke
rules (which already scale with their viewBox) are left alone."""
import re

SVG_SEL = re.compile(r'(^|[\s,>+~])text\b|\.metro\s+\.(st|sc|bt)\b|\.curve\s+\.ph\s+text|\bsvg\s+text\b')
SKIP_PROPS = {'stroke-width', 'stroke-dasharray', 'stroke-dashoffset', 'r', 'cx', 'cy'}
NUM = re.compile(r'(?<![\w.#-])(-?\d*\.?\d+)px\b')

def _conv_value(v):
    def r(m):
        n = float(m.group(1))
        if abs(n) <= 2:
            return m.group(0)
        s = ('%g' % n)
        return 'calc(%s*var(--u))' % s
    return NUM.sub(r, v)

def _conv_body(body):
    out = []
    for decl in re.split(r';(?![^(]*\))', body):
        if ':' not in decl:
            out.append(decl); continue
        prop, val = decl.split(':', 1)
        if prop.strip().lower() in SKIP_PROPS:
            out.append(decl)
        else:
            out.append(prop + ':' + _conv_value(val))
    return ';'.join(out)

def scale_css(css):
    i, n, out = 0, len(css), []
    while i < n:
        j = css.find('{', i)
        if j < 0:
            out.append(css[i:]); break
        prelude = css[i:j]
        # strip comments from the prelude test only
        p = re.sub(r'/\*.*?\*/', '', prelude, flags=re.S).strip()
        if p.startswith('@media') or p.startswith('@supports'):
            out.append(prelude + '{'); i = j + 1; continue
        k = css.find('}', j)
        body = css[j + 1:k]
        if p.startswith('@keyframes') or p.startswith('@-webkit-keyframes'):
            # nested frames: find matching close
            depth, k = 1, j + 1
            while depth and k < n:
                c = css[k]; depth += (c == '{') - (c == '}'); k += 1
            inner = css[j + 1:k - 1]
            out.append(prelude + '{' + re.sub(r'\{([^{}]*)\}', lambda m: '{' + _conv_body(m.group(1)) + '}', inner) + '}')
            i = k; continue
        if SVG_SEL.search(p):
            out.append(prelude + '{' + body + '}')
        else:
            out.append(prelude + '{' + _conv_body(body) + '}')
        i = k + 1
    return ''.join(out)

HEAD_JS = ("<script>(function(){var d=document.documentElement;function f(){var w=d.clientWidth||innerWidth;"
           "d.style.setProperty('--u',(w/(innerWidth>820?1440:390))+'px')}f();addEventListener('resize',f);"
           "addEventListener('orientationchange',f)})()</script>")

def apply(html):
    def sub(m):
        return m.group(1) + scale_css(m.group(2)) + m.group(3)
    html = re.sub(r'(<style[^>]*>)(.*?)(</style>)', sub, html, flags=re.S)
    html = html.replace('</title>', '</title>\n' + HEAD_JS, 1)
    html = html.replace('<style>', '<style>:root{--u:calc(100vw/1440)}@media(max-width:820px){:root{--u:calc(100vw/390)}}', 1)
    return html

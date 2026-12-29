"""블로그 빌드.

posts/<글>/index.md 를 같은 폴더의 index.html로 바꾸고(그림은 figs/ 파일을 그대로 참조),
루트 index.html에 글 목록을 만든다. 목록은 폴더 이름 역순이다.
글 폴더 이름은 날짜 8자리로 시작한다(예: posts/20261229-qwen35-0.8b-stage1). 그래서 최신 글이 위에 온다.

사용: python tools/build.py
필요: pip install markdown
"""
import re, sys
from pathlib import Path
import markdown

CSS = """
:root { --text:#191919; --text2:#555; --line:#e5e5e5; --accent:#257de0; --bg:#ffffff; --soft:#f6f8fb; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--text);
  font-family: -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif;
  font-size:16px; line-height:1.7; }
.wrap { max-width: 920px; margin: 0 auto; padding: 48px 28px 96px; }
h1 { font-size: 28px; line-height:1.35; margin: 0 0 8px; }
h2 { font-size: 22px; margin: 56px 0 12px; padding-top: 12px; border-top: 1px solid var(--line); }
h3 { font-size: 18px; margin: 32px 0 8px; }
p, li { color: var(--text); }
strong { font-weight: 700; }
a { color: var(--accent); }
hr { display: none; }  /* h2에 구분선이 있으므로 중복 방지 */
.toc .toc { background: none; padding: 0; margin: 0; }
img { display:block; max-width:100%; height:auto; margin: 20px auto; border:1px solid var(--line); border-radius:8px; }
table { border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14.5px; }
th, td { border-bottom: 1px solid var(--line); padding: 8px 10px; text-align: left; vertical-align: top; }
th { background: var(--soft); font-weight: 600; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.9em;
  background: var(--soft); padding: 1px 5px; border-radius: 4px; }
pre { background: var(--soft); padding: 14px 16px; border-radius: 8px; overflow-x: auto; }
pre code { background: none; padding: 0; }
blockquote { margin: 16px 0; padding: 4px 16px; border-left: 3px solid var(--accent); color: var(--text2); }
.toc { background: var(--soft); border-radius: 8px; padding: 12px 20px; margin: 24px 0; font-size: 14.5px; }
.toc ul { margin: 4px 0; padding-left: 18px; }
.meta { color: var(--text2); font-size: 14px; }
@media print { .wrap { max-width: none; padding: 0; } h2 { break-before: auto; } img { break-inside: avoid; } }
"""

LIST_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s")


def normalize_lists(text: str) -> str:
    """GitHub식 마크다운을 python-markdown이 읽도록 맞춘다.

    - 문단 바로 뒤에 붙은 목록 앞에 빈 줄을 넣는다.
    - 하위 목록의 2칸 들여쓰기를 4칸으로 바꾼다.
    코드 블록 안은 건드리지 않는다.
    """
    out, in_code = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        m = None if in_code else LIST_RE.match(line)
        if m:
            indent = len(m.group(1))
            line = " " * (indent * 2) + line.lstrip()
            prev = out[-1] if out else ""
            if prev.strip() and not LIST_RE.match(prev) and not prev.startswith((" ", "|")):
                out.append("")
        elif not in_code and line.startswith("  ") and out and LIST_RE.match(out[-1]) and not line.strip().startswith("|"):
            line = "  " + line  # 목록 항목의 이어지는 줄도 들여쓰기를 맞춘다
        out.append(line)
    return "\n".join(out) + "\n"



SITE = Path(__file__).resolve().parents[1]
NAV_CSS = ".nav{font-size:14px;margin-bottom:28px}.nav a{text-decoration:none}.post{margin:22px 0}.post a{font-size:19px;font-weight:600;text-decoration:none}.post p{margin:4px 0;color:var(--text2);font-size:15px}"

def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{CSS}{NAV_CSS}</style></head>
<body><div class="wrap">
{body}
</div></body></html>
"""

posts = []
for md_path in sorted(SITE.glob('posts/*/index.md')):
    text = normalize_lists(md_path.read_text(encoding='utf-8'))
    title = next(l[2:].strip() for l in text.splitlines() if l.startswith('# '))
    meta = next(l for l in text.splitlines()[1:] if l.strip())
    first = next(l for l in text.split('## ')[0].splitlines()[2:] if l.strip() and l != meta)
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc', 'sane_lists'],
                           extension_configs={'toc': {'toc_depth': '2-2'}})
    body = md.convert(text)
    body = re.sub(r'(</h1>\s*<p>)(.*?)(</p>)', r'\1<span class="meta">\2</span>\3' + f'<div class="toc"><b>목차</b>{md.toc}</div>',
                  body, count=1, flags=re.S)
    body = '<div class="nav"><a href="../../">← 목록</a></div>\n' + body
    (md_path.parent / 'index.html').write_text(page(title, body), encoding='utf-8')
    posts.append((md_path.parent.name, title, meta, first))

items = '\n'.join(f'<div class="post"><a href="posts/{d}/">{t}</a><p class="meta">{m}</p><p>{f}</p></div>' for d, t, m, f in reversed(posts))
home = f"""<h1>소형 LLM 양자화 노트</h1>
<p class="meta">공개 모델과 공개 데이터로 소형 LLM의 양자화 특성을 측정하고 정리합니다.</p>
{items}"""
(SITE / 'index.html').write_text(page('소형 LLM 양자화 노트', home), encoding='utf-8')
print('built', len(posts), 'posts')

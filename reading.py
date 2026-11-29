import argparse
from datetime import date, datetime, time, timedelta, timezone
from html import escape
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent
SEOUL = timezone(timedelta(hours=9))
TITLE = "아침 30분 독서"


def publication_date(now):
    local = now.astimezone(SEOUL)
    return local.date() - timedelta(days=local.time() < time(7))


def layout(title, body, prefix=""):
    return f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="서로 다른 다섯 분야를 매일 6분씩 읽습니다.">
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
  <header class="masthead"><a href="{prefix}./">{TITLE}</a><a href="{prefix}archive.html">지난 글</a></header>
  <main>{body}</main>
</body>
</html>
'''


def reading_cards(books, day_number):
    cycle, offset = divmod(day_number, len(books))
    ordered = books[offset:] + books[:offset]
    cards = []
    for position, book in enumerate(ordered):
        readings = book["readings"]
        part, url, note, question = readings[day_number % len(readings)]
        if cycle >= 2 and cycle % 2 == 0:
            question = f"{question} 오늘 읽은 다른 책에서 이 질문에 답할 단서를 하나 찾아 보세요."
        cards.append(f'''<section class="reading" aria-labelledby="reading-{position}">
  <p class="label">{escape(book['field'])} · 6분</p>
  <h2 id="reading-{position}">{escape(part)}</h2>
  <p class="book">《{escape(book['title'])}》 · {escape(book['author'])}</p>
  <p>{escape(note)}</p>
  <p class="prompt">{escape(question)}</p>
  <a class="source" href="{escape(url or book['url'], quote=True)}">{escape(book['language'])} 원문 읽기</a>
</section>''')
    return "\n".join(cards)


def issue(books, day, start, prefix="", home=False):
    stamp = f"{day.year}년 {day.month}월 {day.day}일"
    day_number = (day - start).days
    heading = "오늘의 독서" if home else f"{stamp}의 독서"
    permalink = f'<p><a href="{day.isoformat()}/">이 글의 고유 주소</a></p>' if home else ""
    body = f'''<article>
  <header class="intro">
    <time datetime="{day.isoformat()}">{stamp}</time>
    <h1>{heading}</h1>
    <p>다섯 분야를 6분씩 읽습니다. 각 대목의 안내를 읽고 원문으로 이어가거나, 영어 원문은 한국어로 풀어 쓴 내용부터 읽어 보세요.</p>
  </header>
  <div class="readings">{reading_cards(books, day_number)}</div>
  {permalink}
</article>'''
    return layout(f"{heading} | {TITLE}", body, prefix)


def build(start, end, output):
    if end < start:
        raise ValueError("The publication date precedes the first issue.")
    books = json.loads((ROOT / "books.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "style.css", output / "style.css")
    archives = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        folder = output / day.isoformat()
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(issue(books, day, start, "../"), encoding="utf-8")
        archives.append(f'<li><a href="{day.isoformat()}/">{day.year}년 {day.month}월 {day.day}일</a></li>')
    archive = '<h1>지난 글</h1><ol class="archive">' + "".join(reversed(archives)) + '</ol>'
    (output / "archive.html").write_text(layout(f"지난 글 | {TITLE}", archive), encoding="utf-8")
    (output / "index.html").write_text(issue(books, end, start, home=True), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    start = date.fromisoformat((ROOT / "start-date.txt").read_text(encoding="utf-8").strip())
    end = args.date or max(start, publication_date(datetime.now(timezone.utc)))
    build(start, end, args.output)
    print(end.isoformat())


if __name__ == "__main__":
    main()

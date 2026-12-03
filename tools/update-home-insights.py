#!/usr/bin/env python3
"""Sync the homepage carousel with the seven newest dated articles in blogs.html.

Run after adding an article to the blog catalog. The SEO refresher also runs
this automatically. Only the marked card lists on the standard and Christmas
homepages are updated; no other homepage content is rewritten.
"""
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MAX_HOME_STORIES = 7
START = '<!-- HOME INSIGHTS POSTS:START -->'
END = '<!-- HOME INSIGHTS POSTS:END -->'


class Stories(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stories = []
        self.story = None
        self.capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'article' and 'bc-story-card' in classes:
            self.story = {}
        if self.story is None:
            return
        if tag == 'a' and 'bc-story-image' in classes:
            self.story['href'] = attrs['href']
        elif tag == 'img' and 'image' not in self.story:
            self.story['image'] = attrs
        elif tag == 'time':
            self.story['date'] = attrs['datetime'][:10]
        if tag == 'h2':
            self.capture = ('h2', 'title')
        elif tag == 'p':
            self.capture = ('p', 'excerpt')
        elif tag == 'a' and 'bc-story-category' in classes:
            self.story['category_href'] = attrs['href']
            self.capture = ('a', 'category')

    def handle_data(self, data):
        if self.story is not None and self.capture:
            key = self.capture[1]
            self.story[key] = self.story.get(key, '') + data

    def handle_endtag(self, tag):
        if self.capture and self.capture[0] == tag:
            self.capture = None
        if tag == 'article' and self.story is not None:
            for key in ('title', 'excerpt', 'category'):
                self.story[key] = ' '.join(self.story[key].split())
            date.fromisoformat(self.story['date'])
            self.stories.append(self.story)
            self.story = None
            self.capture = None


def read_stories():
    parser = Stories()
    parser.feed((ROOT / 'blogs.html').read_text())
    stories = sorted(parser.stories, key=lambda story: story['date'], reverse=True)
    if not stories:
        raise ValueError('The blog catalog contains no dated articles')
    if len({story['href'] for story in stories}) != len(stories):
        raise ValueError('The blog catalog contains duplicate articles')
    return stories


def render(story):
    text = lambda key: escape(story[key], quote=True)
    image = story['image']
    attrs = {key: image[key] for key in ('src', 'alt', 'width', 'height', 'srcset') if key in image}
    attrs.update(loading='lazy', decoding='async')
    if 'srcset' in attrs:
        attrs['sizes'] = '(max-width: 760px) 90vw, (max-width: 1100px) 45vw, 420px'
    image_tag = '<img ' + ' '.join(f'{key}="{escape(value, quote=True)}"' for key, value in attrs.items()) + ' />'
    published = date.fromisoformat(story['date']).strftime('%d %b %Y').lstrip('0')
    return f'''              <article class="home-insight-card" role="listitem">
                <a href="{text('href')}" class="home-insight-image" tabindex="-1" aria-hidden="true">{image_tag}</a>
                <div class="home-insight-content">
                  <div class="home-insight-meta"><a class="home-insight-category" href="{text('category_href')}">{text('category')}</a><time datetime="{text('date')}">{published}</time></div>
                  <h3><a href="{text('href')}">{text('title')}</a></h3>
                  <p>{text('excerpt')}</p>
                  <a href="{text('href')}" class="home-text-link" aria-label="Read blog: {text('title')}">Read Blog <span aria-hidden="true">↗</span></a>
                </div>
              </article>'''


def main():
    stories = read_stories()[:MAX_HOME_STORIES]
    cards = '\n'.join(render(story) for story in stories)
    pattern = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)
    for filename in ('index.html', 'index-xmas.html'):
        path = ROOT / filename
        if not path.is_file():
            continue
        original = path.read_text()
        updated, count = pattern.subn(lambda match: START + '\n' + cards + '\n              ' + END, original)
        if count != 1:
            raise ValueError(f'{filename} needs exactly one homepage insights card list')
        if updated != original:
            path.write_text(updated)
    print(f'Updated homepage insights: {len(stories)} articles, newest {stories[0]["date"]}.')


if __name__ == '__main__':
    main()

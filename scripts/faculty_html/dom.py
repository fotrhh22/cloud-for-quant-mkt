"""Dependency-free DOM helpers for bounded, public faculty HTML pages."""
import re
from html.parser import HTMLParser

VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
HIDDEN = {'script', 'style', 'noscript', 'svg', 'template'}

class Node:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []
    def walk(self):
        yield self
        for c in self.children:
            if isinstance(c, Node): yield from c.walk()
    def text(self):
        if self.tag in HIDDEN: return ''
        return re.sub(r'\s+', ' ', ' '.join(c.text() if isinstance(c, Node) else c for c in self.children)).strip()
    def matches(self, selector):
        if selector.startswith('#'): return self.attrs.get('id') == selector[1:]
        if selector.startswith('.'): return selector[1:] in (self.attrs.get('class') or '').split()
        if '.' in selector:
            tag, cls=selector.split('.',1)
            return self.tag==tag and cls in (self.attrs.get('class') or '').split()
        return self.tag == selector
    def select(self, selector):
        parts=selector.split()
        result=[]
        for n in self.walk():
            if not n.matches(parts[-1]): continue
            parent=n.parent; idx=len(parts)-2
            while idx>=0 and parent:
                if parent.matches(parts[idx]): idx-=1
                parent=parent.parent
            if idx<0:result.append(n)
        return result
    def describe(self):
        return self.tag + ('#'+self.attrs['id'] if self.attrs.get('id') else '') + ('.'+'.'.join((self.attrs.get('class') or '').split()) if self.attrs.get('class') else '')

class DOM(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node('document'); self.current = self.root
        self.feed(html); self.close()
    def handle_starttag(self, tag, attrs):
        if tag in {'li','p','dt','dd'} and self.current.tag == tag: self.current = self.current.parent
        n = Node(tag, attrs, self.current); self.current.children.append(n)
        if tag not in VOID: self.current = n
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID: self.handle_endtag(tag)
    def handle_endtag(self, tag):
        n = self.current
        while n.parent:
            if n.tag == tag:
                self.current = n.parent; return
            n = n.parent
    def handle_data(self, data): self.current.children.append(data)

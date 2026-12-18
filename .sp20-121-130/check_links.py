import re,sys
from pathlib import Path
from urllib.parse import unquote,urlsplit
root,v=map(Path,sys.argv[1:])
pages=[]
counts={'pdf':0,'image':0,'note':0,'anchor':0}
errors=[]
for f in root.glob('*.md'):
 t=f.read_text(encoding='utf-8')
 pages.extend(map(int,re.findall(r'^\[Страница (\d+) исходного PDF\]',t,re.M)))
 for u in re.findall(r'\]\(([^)\n]+)\)',t):
  if u.startswith('file:'):
   parts=urlsplit(u)
   target=Path(unquote(parts.path).lstrip('/'))
   if not target.is_file() or not re.fullmatch(r'page=(?:[1-9]|[1-9]\d|1[0-2]\d|13[01])',parts.fragment):
    errors.append((f.name,u))
   counts['pdf']+=1
  elif u.startswith('images/'):
   if not (v/unquote(u)).is_file(): errors.append((f.name,u))
   counts['image']+=1
  elif u.startswith('#') or '.md' in u:
   name,sep,frag=u.partition('#')
   target=root/unquote(name) if name else f
   if not target.is_file(): errors.append((f.name,u))
   elif frag:
    headings=re.findall(r'^#{1,6} (.+)$',target.read_text(encoding='utf-8'),re.M)
    if unquote(frag) not in headings: errors.append((f.name,u))
    counts['anchor']+=1
   counts['note']+=1
assert sorted(pages)==list(range(1,132))
print(counts,'errors',len(errors))
for e in errors[:20]:print(e)
assert not errors

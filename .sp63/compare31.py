from pathlib import Path
from pypdf import PdfReader
import re,sys,difflib
p=Path('.sp63')
r=PdfReader(sys.argv[1])
s=(p/'draft-031-040.md').read_text(encoding='utf-8')
chunks=re.split(r'(?m)^\[Страница (\d+) исходного PDF\]\([^\n]+\)\n',s)
def words(s):
 return re.findall(r'[\w]+',s.lower().replace('ё','е'))
for i in range(1,len(chunks),2):
 n=int(chunks[i])
 raw=r.pages[n-1].extract_text()
 raw=re.sub(r'СП\s*63\.13330\.2018','',raw)
 a,b=words(raw),words(chunks[i+1])
 print('PAGE',n,len(a),len(b))
 for op,j,k,l,m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
  if op!='equal':print(op,' '.join(a[j:k])[:160],'=>',' '.join(b[l:m])[:160])

"""Пословная сверка всех страничных файлов документа с текстовым слоем PDF (слова от 3 букв и числа).
pdftotext -layout -enc UTF-8 <pdf> layer.txt
python -X utf8 -I tools/audit/cmp_layer_doc.py "<папка документа>" layer.txt "<обозначение в колонтитуле>"
Перестановки внутри таблиц и обрывки формул — норма; смотреть слова и числа, которых нет на другой стороне.
Страница без слоя выводится целиком как MD: её сверять по растру."""
import re, sys, difflib, glob
D=sys.argv[1]
L=open(sys.argv[2],encoding='utf-8').read().split('\f')
def w(s): return re.findall(r'[А-Яа-яЁё]{3,}|\d+(?:[.,]\d+)*(?:-\d+(?:[.,]\d+)*)*',s)
for f in sorted(glob.glob(D+'/* стр. *.md')):
    t=open(f,encoding='utf-8').read().split('---',2)[2]
    t=re.sub(r'(?m)^> .*$|^!\[.*$|^# .*$','',t)
    P=re.split(r'(?m)^\[Страница (\d+) исходного PDF\]\([^)]*\)',t)
    for p,b in zip(P[1::2],P[2::2]):
        p=int(p); x='\n'.join(l for l in L[p-1].split('\n') if not re.match(r'\s*('+re.escape(sys.argv[3])+r'|\d{1,3}|[IVX]+)\s*$',l))
        x=re.sub(r'(?<=[а-яё])-\s*\n(?=\s*[а-яё])\s*','-',x)
        x=x.replace('–','-').replace('−','-')
        b=b.replace('{,}',',').replace('–','-').replace('−','-')
        b=re.sub(r'\tag\*?\{([^}]*)\}',r' \1 ',b)
        b=re.sub(r'\[A-Za-z]+',' ',b)
        b=re.sub(r'<br>|<[^>]*>|[*|\{}$]',' ',b)
        A,B=w(x),w(b)
        o=[]
        for op,i,j,k,l in difflib.SequenceMatcher(None,A,B,autojunk=False).get_opcodes():
            if op=='equal': continue
            a,c=A[i:j],B[k:l]
            # только цифровые обрывки формул (короткие) пропускаем
            if all(re.fullmatch(r'\d{1,2}',z) for z in a+c): continue
            if ''.join(a).replace('-','')==''.join(c).replace('-',''): continue
            o.append(f"  PDF: {' '.join(A[max(0,i-2):i])} [{' '.join(a)}] {' '.join(A[j:j+1])}  | MD: [{' '.join(c)}]")
        if o: print(f'== {p}'); print('\n'.join(o))

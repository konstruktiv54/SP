import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
for i, l in enumerate(t.splitlines(), 1):
    s = re.sub(r"\$[^$]*\$", "", l)
    s = re.sub(r"\(file:[^)]*\)|\([^)]*\.png\)", "", s)
    for m in re.finditer(r"[А-Яа-яЁё]+[A-Za-z]+[А-Яа-яЁё]*|[A-Za-z]+[А-Яа-яЁё]+", s):
        print(i, "MIX", m.group())
    if re.search(r"РИСУНОК|ФОРМУЛА|\ufffd|[\x00-\x09\x0b-\x1f]|_____", l):
        print(i, "ARTIFACT")
    s2 = s.replace("\\*", "").replace("**", "")
    if "*" in s2:
        print(i, "STAR", l[:80])
    for m in re.finditer(r"\$[^$]+\$", l):
        x = re.sub(r"\\text\{[^}]*\}", "", m.group())
        if re.search("[А-Яа-яЁё]", x):
            print(i, "CYR-IN-MATH", m.group())
print("pages:", re.findall(r"#page=(\d+)\)\n", t)[:0], len(re.findall(r"^\[Страница \d+", t, re.M)))
print("ctrl:", sum(c < " " and c != "\n" for c in t))

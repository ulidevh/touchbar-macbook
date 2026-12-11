#!/usr/bin/env python3
# Muestra el atajo EFECTIVO en LibreOffice en español de cada comando, por programa.
# Uso: python3 atajos-libreoffice-es.py Bold Save CenterPara ...
# (lee main.xcd + res/registry_es.xcd + touchbar.xcd; registry_es cambia muchos atajos)
import re, sys, xml.etree.ElementTree as ET
NS='{http://openoffice.org/2001/registry}'
import glob
FILES=sorted(glob.glob('/usr/lib/libreoffice/share/registry/*.xcd'))+sorted(glob.glob('/usr/lib/libreoffice/share/registry/res/*.xcd'))
FILES=[f for f in FILES if 'touchbar' not in f]+['/usr/lib/libreoffice/share/registry/touchbar.xcd']
eff={}   # (scope, key) -> {lang: cmd}
for f in FILES:
    s=open(f,encoding='utf-8').read()
    for m in re.finditer(r'<oor:component-data[^>]*oor:name="Accelerators"[^>]*>', s):
        blk=s[m.start():s.find('</oor:component-data>',m.start())+len('</oor:component-data>')]
        blk=re.sub(r'<oor:component-data[^>]*>','<oor:component-data xmlns:oor="http://openoffice.org/2001/registry" xmlns:install="http://openoffice.org/2004/installation">',blk,count=1).replace('xml:lang=','lang=')
        root=ET.fromstring(blk)
        def walk(n,path):
            for c in n:
                if c.tag=='node': walk(c,path+[c.get(NS+'name')])
                elif c.tag=='prop' and c.get(NS+'name')=='Command':
                    scope='/'.join(path[1:-1]); key=path[-1]
                    d=eff.setdefault((scope,key),{})
                    for v in c:
                        d[v.get('lang') or '*']=(v.text or '')
        walk(root,[])
def cmd_for(scope,key,lang='es'):
    d=eff.get((scope,key))
    if d is None: return None
    for l in (lang,'en-US','*'):
        if l in d: return d[l]
    return None
mods={'writer':'Modules/com.sun.star.text.TextDocument','calc':'Modules/com.sun.star.sheet.SpreadsheetDocument','impress':'Modules/com.sun.star.presentation.PresentationDocument'}
allkeys={k for (_,k) in eff}
def key_of(mod,cmd):
    res=[]
    for k in sorted(allkeys):
        c=cmd_for(mods[mod],k)
        if c is None: c=cmd_for('Global',k)
        if c=='.uno:'+cmd: res.append(k)
    return res
cmds=sys.argv[1:]
for mod in mods:
    print(mod+': '+' | '.join(f'{c}={",".join(key_of(mod,c)) or "—"}' for c in cmds))


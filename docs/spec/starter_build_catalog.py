"""Сборка мастер-каталога: VehiclesDB (CC BY 4.0) + TechAPI (CC BY-SA 4.0) + ваш Excel.
Запуск: python build_catalog.py vehicles.csv techapi/data ваш.xlsx"""
import sys,json,glob,re,collections
import pandas as pd
from openpyxl import Workbook
vcsv,tdir,xl=sys.argv[1:4]
norm=lambda s:re.sub(r'[\W_]+','',str(s).lower())
rows={}
def family(m,b):
    """Семейство модели: без кодов, регионов, памяти и сетевых версий (они считаются вариантами)."""
    t=re.sub(r'\([^)]*\)','',m).strip()
    if t.lower().startswith(b.lower()+' '): t=t[len(b):].strip()
    t=re.sub(r'^(?=\S*\d)(?=\S*[-/])[A-Z0-9][A-Z0-9/\-]{4,}\s+(?=[A-Z][a-z])','',t)
    t=re.split(r'\s+(?:Global|Premium Edition|Standard Edition|Top Edition|Dual SIM|TD-LTE|LTE-A|LTE|UW|5G|4G|Wi-?Fi|\d+\s?[GT]B)(?![\w])',t,flags=re.I)[0]
    return t.strip(' /-') or m
def add(cat,brand,model,year,source,lic,status,url=''):
    if not brand or not model: return
    b,m=str(brand).strip(),str(model).strip()
    if cat in ('Смартфоны','Планшеты'): m=family(m,b)
    mm=m[len(b):].strip() if m.lower().startswith(b.lower()+' ') else m
    k=(cat,norm(b),norm(mm))
    if k not in rows: rows[k]=dict(category=cat,brand=b,model=mm,year=year,source=source,license=lic,status=status,source_url=url,variants=1)
    else:
        r=rows[k];r['variants']+=1
        if year and (not r['year'] or year<r['year']): r['year']=year
        if status=='verified_by_source': r['status']=status
V={'car':'Автомобили','motorcycle':'Мотоциклы','moped':'Мопеды и скутеры','truck':'Грузовики','van':'Фургоны','bus':'Автобусы'}
for r in pd.read_csv(vcsv,dtype=str,keep_default_na=False).itertuples():
    add(V.get(r.kind,r.kind),r.make_name,r.model_name,r.year_start[:4],'VehiclesDB','CC BY 4.0','verified_by_source','https://github.com/vehiclesdb/vehiclesdb')
brands={}
for f in glob.glob(f'{tdir}/brand/**/*.json',recursive=True):
    d=json.load(open(f))
    for r in d if isinstance(d,list) else [d]:
        if r.get('slug'): brands[r['slug']]=r.get('name',r['slug'])
C={'smartphone':'Смартфоны','tablet':'Планшеты','watch':'Умные часы','pda':'КПК','laptop':'Ноутбуки','monitor':'Мониторы','cpu':'Процессоры','gpu':'Видеокарты','soc':'Мобильные чипы (SoC)'}
for c,name in C.items():
    for f in sorted(glob.glob(f'{tdir}/{c}/**/*.json',recursive=True)):
        d=json.load(open(f))
        for r in d if isinstance(d,list) else [d]:
            b=r.get('brand') or r.get('manufacturer');b=brands.get(b,b)
            n=r.get('name','')
            base=r.get('base_model_slug')
            if base and base!=r.get('slug'): n=re.sub(r'\s*\([^)]*\)$','',n)
            u=r.get('source_urls') or ['']
            add(name,b,n,str(r.get('release_date') or '')[:4],'TechAPI','CC BY-SA 4.0','verified_by_source' if r.get('verified') else 'unverified',u[0])
base_n=len(rows)
m=pd.read_excel(xl,sheet_name='ModelCatalog',dtype=str).dropna(how='all')
known={(k[1],k[2]) for k in rows}
matched=0;mixed=[];new=0
for r in m.itertuples(index=False):
    cat,sub,brand,model,src,url=r[0],r[1],r[2],r[3],r[6],r[7]
    if ' / ' in str(brand): mixed.append((cat,sub,brand,model));continue
    bb=re.sub(r'\s+(SSD|RAM|HDD)$','',str(brand))
    mm=model[len(bb):].strip() if str(model).lower().startswith(bb.lower()+' ') else model
    if (norm(bb),norm(mm)) in known: matched+=1;continue
    add(sub,brand,model,'','Excel (GPT): '+str(src),'не проверено','needs_check',url);new+=1
out=list(rows.values())
out.sort(key=lambda r:(r['category'],r['brand'].lower(),r['model'].lower()))
cols=['category','brand','model','year','status','variants','source','license','source_url']
wb=Workbook(write_only=True)
s=wb.create_sheet('Сводка');s.append(['Категория','Моделей','Проверено источником','Не проверено / нужна проверка','Марок'])
g=collections.defaultdict(list)
for r in out:g[r['category']].append(r)
for k,v in sorted(g.items(),key=lambda x:-len(x[1])):
    ok=sum(r['status']=='verified_by_source' for r in v);s.append([k,len(v),ok,len(v)-ok,len({norm(r['brand']) for r in v})])
def sheet(title,head,data):
    w=wb.create_sheet(title);w.freeze_panes='A2';w.append(head)
    clean=lambda x:re.sub(r'[\x00-\x08\x0b-\x1f]','',x) if isinstance(x,str) else x
    for d in data:
        vals=[clean(x) for x in d]
        w.append([("'"+x) if isinstance(x,str) and x.startswith('=') else x for x in vals])
sheet('Каталог',cols,([r[c] for c in cols] for r in out))
sheet('Разобрать_склеенные_марки',['Категория','Подкатегория','Марки (склеены)','Модель'],mixed)
sheet('Источники',['Источник','Лицензия','Обязательство'],[['VehiclesDB','CC BY 4.0','Указывать авторство и файл ATTRIBUTION.md'],['TechAPI','CC BY-SA 4.0','Указывать "Data from TechAPI"; производную базу отдавать под той же лицензией'],['Excel (GPT)','—','Проверить по официальным источникам до публикации']])
wb.save('/mnt/user-data/outputs/master_catalog_v1.xlsx')
st=collections.Counter(r['status'] for r in out)
print('total',len(out),dict(st),'from_open',base_n,'excel_total',len(m),'matched',matched,'added',new,'mixed',len(mixed),'brands',len({norm(r['brand']) for r in out}))
for k,v in sorted(g.items(),key=lambda x:-len(x[1]))[:16]:print(k,len(v),sum(r['status']=='verified_by_source' for r in v))

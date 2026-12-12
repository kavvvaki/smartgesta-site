"""Выгрузка настоящих данных из базы для кликабельного прототипа (web/prototype/data.json)."""
import json, collections, psycopg, sys
db=psycopg.connect("postgresql://atlas:atlas@localhost:5432/atlas")
q=lambda s,*a: db.execute(s,a).fetchall()
LIM={"phones":900,"tablets":220,"smartwatches":120,"laptops":320,"cpus":420,"gpus":320,"monitors":110,"mobile-chips":110}
out={"categories":[],"specs":{},"models":[],"totals":{}}
for cid,slug,en,ru,parent,cnt,pub in q("""select c.id,c.slug,c.name_en,c.name_ru,p.slug,count(m.id),count(m.id) filter (where r.publishable)
  from category c left join category p on p.id=c.parent_id left join model m on m.category_id=c.id left join model_readiness r on r.id=m.id group by 1,2,3,4,5 order by 1"""):
    out["categories"].append(dict(slug=slug,en=en,ru=ru,parent=parent,models=cnt,publishable=pub))
out["totals"]=dict(models=q("select count(*) from model")[0][0],claims=q("select count(*) from claim where superseded_by is null")[0][0],
  brands=q("select count(distinct brand_id) from model")[0][0],
  status=dict(q("select check_status,count(*) from claim where superseded_by is null group by 1")),
  sources=q("select count(distinct source_id) from claim")[0][0],publishable=q("select count(*) from model_readiness where publishable")[0][0])
for slug,key,unit,grp,iskey,vt,en,ru in q("select c.slug,s.key,s.unit,s.grp,s.is_key,s.value_type,s.name_en,s.name_ru from spec_def s join category c on c.id=s.category_id order by s.id"):
    out["specs"].setdefault(slug,[]).append(dict(key=key,unit=unit,grp=grp,key_=iskey,type=vt,en=en,ru=ru))
def pick(cat,lim):
    rows=q("""select m.id,m.slug,m.name,b.name,m.year_start,m.lifecycle,r.ok_specs from model m join brand b on b.id=m.brand_id
      join category c on c.id=m.category_id join model_readiness r on r.id=m.id
      where c.slug=%s and r.publishable order by coalesce(m.year_start,0) desc, r.ok_specs desc limit %s""",cat,lim)
    ids=[r[0] for r in rows]
    cl=collections.defaultdict(lambda: collections.defaultdict(list))
    for mid,key,val,src,lic,trust in q("""select c.model_id,s.key,c.value,so.code,c.license_code,c.trust from claim c join spec_def s on s.id=c.spec_id
        join source so on so.id=c.source_id where c.model_id = any(%s) and c.superseded_by is null and c.check_status='ok'""",ids):
        cl[mid][key].append((json.dumps(val,ensure_ascii=False),src,lic,trust))
    var=collections.defaultdict(list)
    for mid,name in q("select model_id,name from variant where model_id=any(%s) order by name",ids): var[mid].append(name)
    for mid,slug,name,brand,y,life,ok in rows:
        specs={}; msrc=set(); mlic=set(); mtr=[]
        for key,vals in cl[mid].items():
            c=collections.Counter(v[0] for v in vals); best,n=c.most_common(1)[0]
            srcs=sorted({v[1] for v in vals}); lic=sorted({v[2] for v in vals})
            specs[key]=[json.loads(best),n,len(vals)]; msrc.update(srcs); mlic.update(lic); mtr.append(min(v[3] for v in vals))
        if y is None and "release_date" in specs and isinstance(specs["release_date"][0],str): y=int(specs["release_date"][0][:4])
        out["models"].append(dict(id=mid,cat=cat,name=name,brand=brand,year=y,specs=specs,src=sorted(msrc),lic=sorted(mlic),trust=min(mtr) if mtr else None,variants=var[mid][:6],nvar=len(var[mid])))
for cat,lim in LIM.items(): pick(cat,lim)
cap=collections.Counter()
# транспорт: только названия и годы (характеристик мало — честно показываем «в работе»)
for mid,slug,name,brand,y,cat in q("""select m.id,m.slug,m.name,b.name,m.year_start,c.slug from model m join brand b on b.id=m.brand_id join category c on c.id=m.category_id
   where c.slug in ('cars','motorcycles','trucks') and b.name in ('Toyota','BMW','Mercedes-Benz','Tesla','Porsche','Audi','Ford','Hyundai','Volkswagen','Ducati','Kawasaki','Yamaha','Volvo','Scania','Ferrari','BYD')
   order by b.name,m.year_start desc nulls last,m.name"""):
    cap[(brand,cat)]+=1
    if cap[(brand,cat)]>45: continue
    out["models"].append(dict(id=mid,cat=cat,name=name,brand=brand,year=y,pending=True))
br=collections.Counter()
for cat,b,n in q("select c.slug,b.name,count(*) from model m join brand b on b.id=m.brand_id join category c on c.id=m.category_id group by 1,2"): br[(cat,b)]=n
out["brands"]=[dict(cat=c,name=b,models=n) for (c,b),n in br.most_common() if n>=3]
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else "data.json","w"),ensure_ascii=False,separators=(",",":"))
print(len(out["models"]),"models")

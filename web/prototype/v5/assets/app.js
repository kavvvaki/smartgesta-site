const pressSrc=(p,id,k)=>(p.u&&p.u[k]&&!/^(localhost|127\.)/.test(location.hostname))?p.u[k]:(p.s?`data/press/${id}-${k}.webp`:`data/press/${id}.webp`);
{
/* Smartgesta — прототип 2.0. Данные: data/meta.json, data/search.json, data/c/<cat>.json, data/d/<cat>-<n>.json */
const $=s=>document.querySelector(s), app=$('#app');
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
/* язык: сохранённый выбор → язык браузера (если он у нас есть) → английский */
const detectLang=()=>{try{for(const l of (navigator.languages||[navigator.language])){const c=String(l).toLowerCase().split('-')[0];if(c==='ru')return 'ru';if(c==='en')return 'en'}}catch(e){}return 'en'};
let M=null, S=null, lang=store.get('sg-lang',detectLang());
let cmp=store.get('sg-cmp2',[]), saved=store.get('sg-saved',[]);
const CAT={}, DET={};
let VIDS={},OWN={},REL={};
const TIER=n=>{n=' '+String(n).toLowerCase()+' ';return /ultra|pro max|duo|fold/.test(n)?6:/ pro\+? /.test(n)?5:/ plus | air |\+ /.test(n)?4:/ fe | lite | mini |e /.test(n)?2:3};
const relk=r=>(REL[r[0]]||((r[3]||r[4]||0)*100+6));  /* OWN — фото, загруженные владельцем в режиме редактора (этот браузер) */
const YEAR=new Date().getFullYear();  /* «Новинка» — по текущему году, а не по зашитой константе */

/* ---------- загрузка с прогрессом ---------- */
let pending=0;
function bar(on){pending+=on?1:-1;const b=$('#bar');b.style.width=pending>0?'70%':'100%';if(pending<=0)setTimeout(()=>{if(pending<=0)b.style.width='0'},300)}
async function getJSON(u){bar(true);try{
  if(u.startsWith('data/')){const r=await fetch(u.replace(/\.json$/,'.txt'));if(!r.ok)throw new Error(u);const b=Uint8Array.from(atob((await r.text()).trim()),c=>c.charCodeAt(0));
    const st=new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'));return JSON.parse(await new Response(st).text())}
  const r=await fetch(u);if(!r.ok)throw new Error(u);return await r.json()}finally{bar(false)}}
const getCat=async c=>CAT[c]||(CAT[c]=await getJSON(`data/c/${c}.json`));
const getShard=async(c,n)=>DET[c]||(DET[c]=await getJSON(`data/d/${c}.json`));
let sP=null;const getSearch=()=>sP||(sP=getJSON('data/search.json').then(d=>{S=d;d.rows.forEach(r=>r[6]=norm(d.brands[r[2]]+' '+r[3]));return d}));

/* ---------- справочники ---------- */
const WORLD={
 mobile:{c:'#3B6BFF',c2:'#2EE6FF',ico:'phones',d:'Смартфоны, планшеты, часы и всё, что носят с собой'},
 computing:{c:'#7B5CFF',c2:'#C05CFF',ico:'laptops',d:'Ноутбуки, процессоры, видеокарты и мониторы'},
 transport:{c:'#FF7A3D',c2:'#FF3D6E',ico:'cars',d:'Автомобили, мотоциклы, грузовики и автобусы'},
 aviation:{c:'#14B8E6',c2:'#3B6BFF',ico:'aircraft',d:'Самолёты, вертолёты, дроны и двигатели'},
 marine:{c:'#0EA5A4',c2:'#2EE6FF',ico:'boats-yachts',d:'Яхты, катера и суда'},
 electronics:{c:'#E0459B',c2:'#FF7A3D',ico:'cameras',d:'Камеры, наушники, телевизоры'},
 appliances:{c:'#10B981',c2:'#2EE6FF',ico:'home-appliances',d:'Бытовая техника для дома'},
 industrial:{c:'#F59E0B',c2:'#FF7A3D',ico:'excavators',d:'Стройка, сельское хозяйство, роботы'}};
const BGW={mobile:'mobile',computing:'computers',transport:'transport',aviation:'aviation',marine:'water',electronics:'electronics',industrial:'industry'};
const WORDER=['mobile','computing','transport','aviation','marine','electronics','industrial'];
const LOWER=new Set(['weight_g','mass_kg','tdp_w','process_nm','consumption_l100km','co2_gkm','response_ms','noise_db','price_usd','msrp_usd','power_draw_w','fuel_consumption']);
/* без «лучше/хуже»: габариты и прочие величины, где больше не значит лучше */
const NEUTRAL=new Set(['length_mm','width_mm','height_mm','wheelbase_mm','depth_mm','thickness_mm','engine_cc','cylinders','seats','doors','capacity_people','year','display_ppi_x']);
const BETTER={weight_g:['легче','тяжелее'],tdp_w:['экономнее','прожорливее'],process_nm:['тоньше','толще']};
const GRP={display:'Экран',performance:'Производительность',camera:'Камера',memory:'Память',battery:'Батарея и зарядка',power:'Питание',body:'Корпус',software:'Программы',general:'Основное'};
const GORD=['display','performance','camera','memory','battery','power','body','software','general'];
const GEN={phones:'телефонов',tablets:'планшетов',smartwatches:'часов',laptops:'ноутбуков',cpus:'процессоров',gpus:'видеокарт','mobile-chips':'мобильных чипов',monitors:'мониторов',cars:'автомобилей',motorcycles:'мотоциклов',trucks:'грузовиков'};
const gen=c=>GEN[c]||'моделей';
const LANGS=[['en','English'],['ru','Русский'],['es','Español'],['pt','Português'],['fr','Français'],['de','Deutsch'],['it','Italiano'],['nl','Nederlands'],['pl','Polski'],['uk','Українська'],['kk','Қазақша'],['uz','Oʻzbekcha'],['az','Azərbaycan'],['ky','Кыргызча'],['tr','Türkçe'],['ar','العربية'],['he','עברית'],['fa','فارسی'],['ur','اردو'],['hi','हिन्दी'],['bn','বাংলা'],['ta','தமிழ்'],['te','తెలుగు'],['mr','मराठी'],['zh','中文(简体)'],['zh-TW','中文(繁體)'],['ja','日本語'],['ko','한국어'],['vi','Tiếng Việt'],['th','ไทย'],['id','Bahasa Indonesia'],['ms','Bahasa Melayu'],['fil','Filipino'],['sv','Svenska'],['no','Norsk'],['da','Dansk'],['fi','Suomi'],['cs','Čeština'],['sk','Slovenčina'],['hu','Magyar'],['ro','Română'],['bg','Български'],['sr','Српски'],['hr','Hrvatski'],['el','Ελληνικά'],['lt','Lietuvių'],['lv','Latviešu'],['et','Eesti'],['ka','ქართული'],['hy','Հայերեն'],['sw','Kiswahili']];
const RTL=['ar','he','fa','ur'];
const T={en:{worlds:'Catalog',searchPh:'Search',finder:'Finder',new:'New',compare:'Compare'}};
const t=(k,ru)=>(T[lang]&&T[lang][k])||ru;
const catM=s=>M.categories.find(c=>c.slug===s);
const cname=s=>{const c=catM(s);if(lang!=='ru'&&I18.categories&&I18.categories[s])return I18.categories[s];return c?(lang==='ru'&&c.ru?c.ru:c.en):s};
const fmtN=n=>Number(n).toLocaleString(lang==='ru'?'ru-RU':'en-US');
const norm=s=>String(s).toLowerCase().replace(/ё/g,'е').replace(/[^\p{L}\p{N}+]+/gu,' ').trim();
/* Поиск на любом языке: народные названия брендов/линеек → латиница, плюс транслитерация кириллицы */
const QSYN={'айфон':'iphone','ифон':'iphone','айпад':'ipad','макбук':'macbook','аймак':'imac','эпл':'apple','эппл':'apple','апл':'apple','яблоко':'apple',
 'самсунг':'samsung','самсон':'samsung','галакси':'galaxy','гэлэкси':'galaxy','сяоми':'xiaomi','ксиаоми':'xiaomi','шаоми':'xiaomi','редми':'redmi','поко':'poco',
 'хуавей':'huawei','хуавэй':'huawei','хонор':'honor','реалми':'realme','оппо':'oppo','виво':'vivo','ванплас':'oneplus','ван плас':'oneplus','пиксель':'pixel','гугл':'google',
 'нокиа':'nokia','моторола':'motorola','сони':'sony','асус':'asus','леново':'lenovo','делл':'dell','эйсер':'acer','асер':'acer','интел':'intel','амд':'amd','нвидиа':'nvidia','нвидия':'nvidia','джифорс':'geforce','радеон':'radeon','райзен':'ryzen','снапдрагон':'snapdragon',
 'тесла':'tesla','тойота':'toyota','бмв':'bmw','мерседес':'mercedes','ауди':'audi','фольксваген':'volkswagen','порше':'porsche','феррари':'ferrari','ламборгини':'lamborghini','бугатти':'bugatti','хендай':'hyundai','хундай':'hyundai','киа':'kia','лада':'lada','шкода':'skoda','рено':'renault','ниссан':'nissan','хонда':'honda','мазда':'mazda','субару':'subaru','лексус':'lexus','вольво':'volvo','форд':'ford','шевроле':'chevrolet','джили':'geely','чери':'chery','хавал':'haval','бид':'byd','ли авто':'li auto','зикр':'zeekr',
 'дукати':'ducati','ямаха':'yamaha','кавасаки':'kawasaki','сузуки':'suzuki','харлей':'harley','катерпиллер':'caterpillar','кат':'cat','джон дир':'john deere','либхер':'liebherr','боинг':'boeing','эйрбас':'airbus','аэробус':'airbus','диджиай':'dji','гопро':'gopro','кэнон':'canon','кенон':'canon','никон':'nikon','фуджи':'fujifilm','гармин':'garmin',
 'про':'pro','макс':'max','ультра':'ultra','плюс':'plus','мини':'mini','эйр':'air','фолд':'fold','флип':'flip','ноут':'note','дуо':'duo'};
const TR={'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya','і':'i','ї':'yi','є':'e','ә':'a','ғ':'g','қ':'k','ң':'n','ө':'o','ұ':'u','ү':'u','һ':'h'};
function qx(q){const n=norm(q);const out=new Set([n]);
  let a=' '+n+' ';for(const [k,v] of Object.entries(QSYN).sort((x,y)=>y[0].length-x[0].length))a=a.split(' '+k+' ').join(' '+v+' ');out.add(a.trim());
  out.add([...a.trim()].map(c=>TR[c]??c).join(''));return [...out].filter(Boolean)}
const toast=m=>{const e=$('#toast');e.textContent=m;e.style.display='block';clearTimeout(e._t);e._t=setTimeout(()=>e.style.display='none',2800)};
const hue=s=>{let h=0;for(const ch of String(s))h=(h*31+ch.charCodeAt(0))%360;return h};

function fmtVal(def,v){
  if(v===undefined||v===null||v==='') return '';
  if(def.type==='date'&&typeof v==='string'){const d=new Date(v+'T12:00:00');if(isNaN(d))return v;return /-01-01$/.test(v)?String(d.getFullYear()):d.toLocaleDateString(lang==='ru'?'ru-RU':'en-US',{year:'numeric',month:'long',day:'numeric'})}
  const u=def.unit||'';
  const one=x=>{if(typeof x!=='number')return String(x);
    if(u==='GB'&&x>=1024)return fmtN(+(x/1024).toFixed(1))+' ТБ';
    if(u==='GB'&&x<1)return fmtN(Math.round(x*1024))+' МБ';
    if(u==='GB')return fmtN(+x.toFixed(1))+' ГБ';
    if(u==='g'&&x>=1000)return fmtN(+(x/1000).toFixed(2))+' кг';
    if(u==='in')return fmtN(+x.toFixed(2))+'″';
    if(u==='kg'&&x>=10000)return fmtN(+(x/1000).toFixed(1))+' т';if(u==='mm'&&x>=10000)return fmtN(+(x/1000).toFixed(2))+' м';
    const U={g:'г',mAh:'мА·ч',h:'ч',MP:'Мп',ppi:'пикс./дюйм',W:'Вт',GHz:'ГГц',MHz:'МГц',MB:'МБ',Hz:'Гц',nm:'нм',kW:'кВт','km/h':'км/ч',kg:'кг',mm:'мм',m:'м',km:'км'}[u]??u;
    if(u==='kW')return fmtN(+x.toFixed(0))+' кВт ('+fmtN(Math.round(x*1.36))+' л.с.)';
    return fmtN(+x.toFixed(2))+(U?' '+U:'')};
  if(Array.isArray(v))return v.map(one).join(' / ');
  return one(v);
}
const sname=d=>lang!=='ru'&&I18.specs&&I18.specs[d.key]?I18.specs[d.key]:(lang==='ru'&&d.ru?d.ru:d.en);

/* ---------- иллюстрации (наша графика, не фото) ---------- */
function illo(cat,seed){
  const h=hue(seed||cat),id='g'+Math.random().toString(36).slice(2,8);
  const g=`<defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="hsl(${h} 85% 62%)"/><stop offset="1" stop-color="hsl(${(h+50)%360} 80% 38%)"/></linearGradient><linearGradient id="${id}m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9ecf8"/><stop offset="1" stop-color="#9aa3c7"/></linearGradient></defs>`;
  const G=`url(#${id})`,D='#0d1130',L='#3a4380';
  const A={
   phones:`<rect x="66" y="8" width="68" height="136" rx="16" fill="${G}"/><rect x="66" y="8" width="68" height="136" rx="16" fill="none" stroke="#ffffff55" stroke-width="1.5"/><rect x="73" y="16" width="30" height="40" rx="11" fill="${D}" opacity=".9"/><circle cx="88" cy="27" r="6" fill="#1d2350" stroke="#5a64a8" stroke-width="2"/><circle cx="88" cy="45" r="6" fill="#1d2350" stroke="#5a64a8" stroke-width="2"/><path d="M118 20v112" stroke="#ffffff33" stroke-width="4" stroke-linecap="round"/>`,
   tablets:`<rect x="26" y="20" width="148" height="110" rx="14" fill="${D}" stroke="${L}" stroke-width="2"/><rect x="33" y="27" width="134" height="96" rx="8" fill="${G}"/><path d="M40 112 L90 40" stroke="#ffffff22" stroke-width="18"/>`,
   smartwatches:`<rect x="82" y="2" width="36" height="146" rx="12" fill="#1f2657"/><rect x="64" y="38" width="72" height="74" rx="22" fill="${D}" stroke="${L}" stroke-width="2"/><rect x="71" y="45" width="58" height="60" rx="16" fill="${G}"/><rect x="136" y="64" width="7" height="18" rx="3" fill="#5a64a8"/><text x="100" y="82" text-anchor="middle" font-family="Onest,sans-serif" font-size="16" font-weight="700" fill="#fff">10:09</text>`,
   laptops:`<rect x="38" y="16" width="124" height="84" rx="7" fill="${D}" stroke="${L}" stroke-width="2"/><rect x="44" y="22" width="112" height="72" rx="3" fill="${G}"/><path d="M20 102H180L190 116Q191 121 185 121H15Q9 121 10 116Z" fill="url(#${id}m)"/><rect x="86" y="102" width="28" height="4" rx="2" fill="#7a83ad"/>`,
   monitors:`<rect x="20" y="12" width="160" height="100" rx="7" fill="${D}" stroke="${L}" stroke-width="2"/><rect x="26" y="18" width="148" height="86" rx="3" fill="${G}"/><path d="M90 112h20l6 22H84z" fill="url(#${id}m)"/><rect x="66" y="132" width="68" height="7" rx="3.5" fill="url(#${id}m)"/>`,
   cpus:`${Array.from({length:9},(_,i)=>`<rect x="${46+i*12}" y="18" width="4" height="10" fill="#c8a24a"/><rect x="${46+i*12}" y="122" width="4" height="10" fill="#c8a24a"/>`).join('')}<rect x="38" y="26" width="124" height="98" rx="10" fill="#1c6b3a"/><rect x="52" y="34" width="96" height="82" rx="8" fill="url(#${id}m)"/><rect x="52" y="34" width="96" height="82" rx="8" fill="${G}" opacity=".35"/><text x="100" y="82" text-anchor="middle" font-family="Unbounded,Onest,sans-serif" font-size="13" font-weight="600" fill="#1b2150">${esc(String(seed||'').split(' ')[0].slice(0,9).toUpperCase())}</text>`,
   'mobile-chips':`<rect x="52" y="26" width="96" height="96" rx="20" fill="${D}" stroke="${G}" stroke-width="4"/>${[0,1,2].map(i=>[0,1,2].map(j=>`<rect x="${68+i*22}" y="${42+j*22}" width="18" height="18" rx="4" fill="${G}" opacity="${.5+((i+j)%3)*.25}"/>`).join('')).join('')}`,
   gpus:`<rect x="10" y="40" width="180" height="70" rx="12" fill="${D}" stroke="${L}" stroke-width="2"/><rect x="10" y="40" width="180" height="8" rx="4" fill="${G}"/>${[62,138].map(x=>`<circle cx="${x}" cy="77" r="27" fill="#161c45" stroke="#4a54a0" stroke-width="2"/>${[0,1,2,3,4,5,6].map(k=>`<path d="M${x} 77 L${x+24*Math.cos(k*0.9)} ${77+24*Math.sin(k*0.9)}" stroke="${G}" stroke-width="5" stroke-linecap="round"/>`).join('')}<circle cx="${x}" cy="77" r="7" fill="#0b0f2e"/>`).join('')}<rect x="40" y="110" width="80" height="8" fill="#c8a24a"/>`,
   cars:`<path d="M14 104 L18 86 Q22 76 38 73 L66 68 Q84 50 106 48 L134 48 Q150 50 164 66 L180 70 Q190 73 190 86 L190 104 Z" fill="${G}"/><path d="M76 68 Q90 56 106 55 L130 55 Q142 56 152 68 Z" fill="${D}" opacity=".75"/><path d="M114 55v13" stroke="${G}" stroke-width="3"/><circle cx="56" cy="104" r="18" fill="${D}"/><circle cx="56" cy="104" r="8" fill="#9aa3c7"/><circle cx="154" cy="104" r="18" fill="${D}"/><circle cx="154" cy="104" r="8" fill="#9aa3c7"/><rect x="176" y="80" width="10" height="6" rx="3" fill="#fff" opacity=".8"/>`,
   motorcycles:`<circle cx="48" cy="104" r="26" fill="none" stroke="${D}" stroke-width="9"/><circle cx="154" cy="104" r="26" fill="none" stroke="${D}" stroke-width="9"/><path d="M48 104 L82 64 L128 64 L154 104 M128 64 L136 44 L152 42" fill="none" stroke="${G}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><path d="M78 64 Q96 46 122 56 L128 64 Z" fill="${G}"/><rect x="74" y="70" width="40" height="22" rx="6" fill="${D}"/>`,
   trucks:`<rect x="10" y="30" width="122" height="76" rx="6" fill="${G}"/><path d="M134 50h30l24 28v28h-54z" fill="${D}"/><path d="M142 56h20l16 20h-36z" fill="#9aa3c7" opacity=".7"/>${[38,74,162].map(x=>`<circle cx="${x}" cy="110" r="15" fill="${D}"/><circle cx="${x}" cy="110" r="6" fill="#9aa3c7"/>`).join('')}`,
   aircraft:`<path d="M100 14 Q108 14 108 30 L108 66 L178 98 L178 108 L108 90 L108 120 L126 132 L126 140 L100 134 L74 140 L74 132 L92 120 L92 90 L22 108 L22 98 L92 66 L92 30 Q92 14 100 14Z" fill="${G}"/>`,
  };
  const al={vans:'trucks',buses:'trucks','mopeds-scooters':'motorcycles','e-bikes':'motorcycles',tvs:'monitors',desktops:'monitors',servers:'cpus','pc-components':'cpus',networking:'mobile-chips','e-readers':'tablets','fitness-trackers':'smartwatches',helicopters:'aircraft','aircraft-engines':'aircraft',drones:'aircraft'};
  return g+(A[cat]||A[al[cat]]||`<rect x="50" y="25" width="100" height="100" rx="24" fill="${G}"/><path d="M50 60h100M85 25v100" stroke="#ffffff33" stroke-width="3"/>`);
}
const TIC={"jet-skis":"<path d=\"M10 5h1.4a1 1 0 0 1 .882 .53l1.718 3.22\" /> <path d=\"M3.485 16.94l.136 .545a2 2 0 0 0 1.94 1.515h7.439a10 10 0 0 0 8 -4c0 -6 -5 -8 -5 -8c-1.889 2.518 -5.852 4 -9 4h-2a2 2 0 0 0 -2 2c0 1.328 .163 2.652 .485 3.94\" /> <path d=\"M3.25 15h17.75\" />","boats-yachts":"<path d=\"M2 17h14.4a3 3 0 0 0 2.5 -1.34l3.1 -4.66h-6.23a4 4 0 0 0 -1.49 .29l-3.56 1.42a4 4 0 0 1 -1.49 .29h-5.73l-1.5 4\" /> <path d=\"M6 13l1.5 -5\" /> <path d=\"M6 8h8l2 3\" />","phones": "<path d=\"M6 5a2 2 0 0 1 2 -2h8a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-8a2 2 0 0 1 -2 -2v-14\" /> <path d=\"M11 4h2\" /> <path d=\"M12 17v.01\" />", "tablets": "<path d=\"M3 6a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v12a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-12\" /> <path d=\"M9 17h6\" />", "laptops": "<path d=\"M3 19l18 0\" /> <path d=\"M5 7a1 1 0 0 1 1 -1h12a1 1 0 0 1 1 1v8a1 1 0 0 1 -1 1h-12a1 1 0 0 1 -1 -1l0 -8\" />", "desktops": "<path d=\"M3 5a1 1 0 0 1 1 -1h16a1 1 0 0 1 1 1v10a1 1 0 0 1 -1 1h-16a1 1 0 0 1 -1 -1v-10\" /> <path d=\"M7 20h10\" /> <path d=\"M9 16v4\" /> <path d=\"M15 16v4\" />", "monitors": "<path d=\"M3 5a1 1 0 0 1 1 -1h16a1 1 0 0 1 1 1v10a1 1 0 0 1 -1 1h-16a1 1 0 0 1 -1 -1v-10\" /> <path d=\"M7 20h10\" /> <path d=\"M9 16v4\" /> <path d=\"M15 16v4\" />", "tvs": "<path d=\"M3 9a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v9a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2l0 -9\" /> <path d=\"M16 3l-4 4l-4 -4\" />", "cpus": "<path d=\"M5 6a1 1 0 0 1 1 -1h12a1 1 0 0 1 1 1v12a1 1 0 0 1 -1 1h-12a1 1 0 0 1 -1 -1l0 -12\" /> <path d=\"M9 9h6v6h-6l0 -6\" /> <path d=\"M3 10h2\" /> <path d=\"M3 14h2\" /> <path d=\"M10 3v2\" /> <path d=\"M14 3v2\" /> <path d=\"M21 10h-2\" /> <path d=\"M21 14h-2\" /> <path d=\"M14 21v-2\" /> <path d=\"M10 21v-2\" />", "gpus": "<path d=\"M3 12l3 3l3 -3l-3 -3l-3 3\" /> <path d=\"M15 12l3 3l3 -3l-3 -3l-3 3\" /> <path d=\"M9 6l3 3l3 -3l-3 -3l-3 3\" /> <path d=\"M9 18l3 3l3 -3l-3 -3l-3 3\" />", "mobile-chips": "<path d=\"M5 6a1 1 0 0 1 1 -1h12a1 1 0 0 1 1 1v12a1 1 0 0 1 -1 1h-12a1 1 0 0 1 -1 -1l0 -12\" /> <path d=\"M8 10v-2h2m6 6v2h-2m-4 0h-2v-2m8 -4v-2h-2\" /> <path d=\"M3 10h2\" /> <path d=\"M3 14h2\" /> <path d=\"M10 3v2\" /> <path d=\"M14 3v2\" /> <path d=\"M21 10h-2\" /> <path d=\"M21 14h-2\" /> <path d=\"M14 21v-2\" /> <path d=\"M10 21v-2\" />", "pc-components": "<path d=\"M12 11v2\" /> <path d=\"M16 11v2\" /> <path d=\"M3 7h18a1 1 0 0 1 1 1v1a1 1 0 0 1 -1 1a1 1 0 0 0 -1 1v1a1 1 0 0 0 1 1a1 1 0 0 1 1 1v2a1 1 0 0 1 -1 1h-18a1 1 0 0 1 -1 -1v-2a1 1 0 0 1 1 -1a1 1 0 0 0 1 -1v-1a1 1 0 0 0 -1 -1a1 1 0 0 1 -1 -1v-1a1 1 0 0 1 1 -1\" /> <path d=\"M8 11v2\" /> <path d=\"M4 17v2\" /> <path d=\"M7 17v2\" /> <path d=\"M10 17v2\" /> <path d=\"M20 17v2\" /> <path d=\"M17 17v2\" /> <path d=\"M13 17v2\" />", "servers": "<path d=\"M3 7a3 3 0 0 1 3 -3h12a3 3 0 0 1 3 3v2a3 3 0 0 1 -3 3h-12a3 3 0 0 1 -3 -3v-2\" /> <path d=\"M3 15a3 3 0 0 1 3 -3h12a3 3 0 0 1 3 3v2a3 3 0 0 1 -3 3h-12a3 3 0 0 1 -3 -3l0 -2\" /> <path d=\"M7 8l0 .01\" /> <path d=\"M7 16l0 .01\" />", "networking": "<path d=\"M3 15a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v4a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2l0 -4\" /> <path d=\"M17 17l0 .01\" /> <path d=\"M13 17l0 .01\" /> <path d=\"M15 13l0 -2\" /> <path d=\"M11.75 8.75a4 4 0 0 1 6.5 0\" /> <path d=\"M8.5 6.5a8 8 0 0 1 13 0\" />", "smartwatches": "<path d=\"M6 9a3 3 0 0 1 3 -3h6a3 3 0 0 1 3 3v6a3 3 0 0 1 -3 3h-6a3 3 0 0 1 -3 -3v-6\" /> <path d=\"M9 18v3h6v-3\" /> <path d=\"M9 6v-3h6v3\" />", "fitness-trackers": "<path d=\"M3 12h4.5l1.5 -6l4 12l2 -9l1.5 3h4.5\" />", "e-readers": "<path d=\"M19 4v16h-12a2 2 0 0 1 -2 -2v-12a2 2 0 0 1 2 -2h12\" /> <path d=\"M19 16h-12a2 2 0 0 0 -2 2\" /> <path d=\"M9 8h6\" />", "pdas": "<path d=\"M6 5a2 2 0 0 1 2 -2h8a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-8a2 2 0 0 1 -2 -2v-14\" /> <path d=\"M11 4h2\" /> <path d=\"M12 17v.01\" />", "headphones": "<path d=\"M4 15a2 2 0 0 1 2 -2h1a2 2 0 0 1 2 2v3a2 2 0 0 1 -2 2h-1a2 2 0 0 1 -2 -2l0 -3\" /> <path d=\"M15 15a2 2 0 0 1 2 -2h1a2 2 0 0 1 2 2v3a2 2 0 0 1 -2 2h-1a2 2 0 0 1 -2 -2l0 -3\" /> <path d=\"M4 15v-3a8 8 0 0 1 16 0v3\" />", "cameras": "<path d=\"M5 7h1a2 2 0 0 0 2 -2a1 1 0 0 1 1 -1h6a1 1 0 0 1 1 1a2 2 0 0 0 2 2h1a2 2 0 0 1 2 2v9a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-9a2 2 0 0 1 2 -2\" /> <path d=\"M9 13a3 3 0 1 0 6 0a3 3 0 0 0 -6 0\" />", "drones": "<path d=\"M10 10h4v4h-4l0 -4\" /> <path d=\"M10 10l-3.5 -3.5\" /> <path d=\"M9.96 6a3.5 3.5 0 1 0 -3.96 3.96\" /> <path d=\"M14 10l3.5 -3.5\" /> <path d=\"M18 9.96a3.5 3.5 0 1 0 -3.96 -3.96\" /> <path d=\"M14 14l3.5 3.5\" /> <path d=\"M14.04 18a3.5 3.5 0 1 0 3.96 -3.96\" /> <path d=\"M10 14l-3.5 3.5\" /> <path d=\"M6 14.04a3.5 3.5 0 1 0 3.96 3.96\" />", "3d-printers": "<path d=\"M17 17h2a2 2 0 0 0 2 -2v-4a2 2 0 0 0 -2 -2h-14a2 2 0 0 0 -2 2v4a2 2 0 0 0 2 2h2\" /> <path d=\"M17 9v-4a2 2 0 0 0 -2 -2h-6a2 2 0 0 0 -2 2v4\" /> <path d=\"M7 15a2 2 0 0 1 2 -2h6a2 2 0 0 1 2 2v4a2 2 0 0 1 -2 2h-6a2 2 0 0 1 -2 -2l0 -4\" />", "robots": "<path d=\"M6 6a2 2 0 0 1 2 -2h8a2 2 0 0 1 2 2v4a2 2 0 0 1 -2 2h-8a2 2 0 0 1 -2 -2l0 -4\" /> <path d=\"M12 2v2\" /> <path d=\"M9 12v9\" /> <path d=\"M15 12v9\" /> <path d=\"M5 16l4 -2\" /> <path d=\"M15 14l4 2\" /> <path d=\"M9 18h6\" /> <path d=\"M10 8v.01\" /> <path d=\"M14 8v.01\" />", "power-tools": "<path d=\"M12 15v6\" /> <path d=\"M16 5h4\" /> <path d=\"M8 5h-4\" /> <path d=\"M15 11h-6a1 1 0 0 1 -1 -1v-6a1 1 0 0 1 1 -1h6a1 1 0 0 1 1 1v6a1 1 0 0 1 -1 1\" /> <path d=\"M14 11h-4v3a1 1 0 0 0 1 1h2a1 1 0 0 0 1 -1v-3\" />", "cars": "<path d=\"M5 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M15 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M5 17h-2v-6l2 -5h9l4 5h1a2 2 0 0 1 2 2v4h-2m-4 0h-6m-6 -6h15m-6 0v-5\" />", "vans": "<path d=\"M5 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M15 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M5 17h-2v-4m-1 -8h11v12m-4 0h6m4 0h2v-6h-8m0 -5h5l3 5\" /> <path d=\"M3 9l4 0\" />", "trucks": "<path d=\"M5 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M15 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M5 17h-2v-11a1 1 0 0 1 1 -1h9v12m-4 0h6m4 0h2v-6h-8m0 -5h5l3 5\" />", "buses": "<path d=\"M4 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M16 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M4 17h-2v-11a1 1 0 0 1 1 -1h14a5 7 0 0 1 5 7v5h-2m-4 0h-8\" /> <path d=\"M16 5l1.5 7l4.5 0\" /> <path d=\"M2 10l15 0\" /> <path d=\"M7 5l0 5\" /> <path d=\"M12 5l0 5\" />", "motorcycles": "<path d=\"M2 16a3 3 0 1 0 6 0a3 3 0 1 0 -6 0\" /> <path d=\"M16 16a3 3 0 1 0 6 0a3 3 0 1 0 -6 0\" /> <path d=\"M7.5 14h5l4 -4h-10.5m1.5 4l4 -4\" /> <path d=\"M13 6h2l1.5 3l2 4\" />", "mopeds-scooters": "<path d=\"M16 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M4 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M8 17h5a6 6 0 0 1 5 -5v-5a2 2 0 0 0 -2 -2h-1\" />", "e-bikes": "<path d=\"M2 18a3 3 0 1 0 6 0a3 3 0 0 0 -6 0\" /> <path d=\"M16 18a3 3 0 1 0 6 0a3 3 0 0 0 -6 0\" /> <path d=\"M12 19v-4l-3 -3l5 -4l2 3h3\" /> <path d=\"M13.007 5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" />", "rail": "<path d=\"M21 13c0 -3.87 -3.37 -7 -10 -7h-8\" /> <path d=\"M3 15h16a2 2 0 0 0 2 -2\" /> <path d=\"M3 6v5h17.5\" /> <path d=\"M3 11v4\" /> <path d=\"M8 11v-5\" /> <path d=\"M13 11v-4.5\" /> <path d=\"M3 19h18\" />", "aircraft": "<path d=\"M16 10h4a2 2 0 0 1 0 4h-4l-4 7h-3l2 -7h-4l-2 2h-3l2 -4l-2 -4h3l2 2h4l-2 -7h3l4 7\" />", "helicopters": "<path d=\"M3 10l1 2h6\" /> <path d=\"M12 9a2 2 0 0 0 -2 2v3c0 1.1 .9 2 2 2h7a2 2 0 0 0 2 -2c0 -3.31 -3.13 -5 -7 -5h-2\" /> <path d=\"M13 9l0 -3\" /> <path d=\"M5 6l15 0\" /> <path d=\"M15 9.1v3.9h5.5\" /> <path d=\"M15 19l0 -3\" /> <path d=\"M19 19l-8 0\" />", "aircraft-engines": "<path d=\"M9 13a3 3 0 1 0 6 0a3 3 0 1 0 -6 0\" /> <path d=\"M14.167 10.5c.722 -1.538 1.156 -3.043 1.303 -4.514c.22 -1.63 -.762 -2.986 -3.47 -2.986s-3.69 1.357 -3.47 2.986c.147 1.471 .581 2.976 1.303 4.514\" /> <path d=\"M13.169 16.751c.97 1.395 2.057 2.523 3.257 3.386c1.3 1 2.967 .833 4.321 -1.512c1.354 -2.345 .67 -3.874 -.85 -4.498c-1.348 -.608 -2.868 -.985 -4.562 -1.128\" /> <path d=\"M8.664 13c-1.693 .143 -3.213 .52 -4.56 1.128c-1.522 .623 -2.206 2.153 -.852 4.498s3.02 2.517 4.321 1.512c1.2 -.863 2.287 -1.991 3.258 -3.386\" />", "ships": "<path d=\"M2 20a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1\" /> <path d=\"M4 18l-1 -5h18l-2 4\" /> <path d=\"M5 13v-6h8l4 6\" /> <path d=\"M7 7v-4h-1\" />", "boats-yachts": "<path d=\"M2 20a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1\" /> <path d=\"M4 18l-1 -3h18l-1 3\" /> <path d=\"M11 12h7l-7 -9v9\" /> <path d=\"M8 7l-2 5\" />", "tractors": "<path d=\"M3 15a4 4 0 1 0 8 0a4 4 0 1 0 -8 0\" /> <path d=\"M7 15l0 .01\" /> <path d=\"M17 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M10.5 17l6.5 0\" /> <path d=\"M20 15.2v-4.2a1 1 0 0 0 -1 -1h-6l-2 -5h-6v6.5\" /> <path d=\"M18 5h-1a1 1 0 0 0 -1 1v4\" />", "combines": "<path d=\"M12.014 21.514v-3.75\" /> <path d=\"M5.93 9.504l-.43 1.604c-.712 2.659 .866 5.391 3.524 6.105c.997 .268 1.993 .535 2.99 .801v-3.44c-.164 -2.105 -1.637 -3.879 -3.676 -4.426l-2.408 -.644\" /> <path d=\"M13.744 11.164c.454 -.454 .815 -.994 1.061 -1.587c.246 -.594 .372 -1.23 .372 -1.873c0 -.643 -.126 -1.279 -.372 -1.872c-.246 -.594 -.606 -1.133 -1.061 -1.588l-1.73 -1.73l-1.73 1.73c-.454 .454 -.815 .994 -1.06 1.588c-.246 .594 -.372 1.23 -.373 1.872c0 .643 .127 1.279 .373 1.873c.246 .594 .606 1.133 1.06 1.587\" /> <path d=\"M18.099 9.504l.43 1.604c.712 2.659 -.866 5.391 -3.525 6.105c-.997 .268 -1.994 .535 -2.99 .801v-3.44c.164 -2.105 1.637 -3.879 3.677 -4.426l2.408 -.644\" />", "excavators": "<path d=\"M2 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M11 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M13 19l-9 0\" /> <path d=\"M4 15l9 0\" /> <path d=\"M8 12v-5h2a3 3 0 0 1 3 3v5\" /> <path d=\"M5 15v-2a1 1 0 0 1 1 -1h7\" /> <path d=\"M21.12 9.88l-3.12 -4.88l-5 5\" /> <path d=\"M21.12 9.88a3 3 0 0 1 -2.12 5.12a3 3 0 0 1 -2.12 -.88l4.24 -4.24\" />", "loaders": "<path d=\"M2 17a2 2 0 1 0 4 0a2 2 0 0 0 -4 0\" /> <path d=\"M12 17a2 2 0 1 0 4 0a2 2 0 0 0 -4 0\" /> <path d=\"M19 13v4a2 2 0 0 0 2 2h1\" /> <path d=\"M14 19h-10\" /> <path d=\"M4 15h10\" /> <path d=\"M9 11v-5h2a3 3 0 0 1 3 3v6\" /> <path d=\"M5 15v-3a1 1 0 0 1 1 -1h8\" /> <path d=\"M19 17h-3\" />", "cranes": "<path d=\"M6 21h6\" /> <path d=\"M9 21v-18l-6 6h18\" /> <path d=\"M9 3l10 6\" /> <path d=\"M17 9v4a2 2 0 1 1 -2 2\" />", "mining-trucks": "<path d=\"M5 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M15 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M5 17h-2v-11a1 1 0 0 1 1 -1h9v12m-4 0h6m4 0h2v-6h-8m0 -5h5l3 5\" />", "compact-equipment": "<path d=\"M3 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M12 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0\" /> <path d=\"M7 17l5 0\" /> <path d=\"M3 17v-6h13v6\" /> <path d=\"M5 11v-4h4\" /> <path d=\"M9 11v-6h4l3 6\" /> <path d=\"M22 15h-3v-10\" /> <path d=\"M16 13l3 0\" />"};
let NEOI=0;
const neo=(cat,a='#2EE6FF',b='#B84DFF')=>{const i=++NEOI,p=TIC[cat]||TIC.phones;return `<svg viewBox="0 0 240 240" aria-hidden="true"><defs><linearGradient id="ng${i}" gradientUnits="userSpaceOnUse" x1="2" y1="2" x2="22" y2="22"><stop offset="0" stop-color="${a}"/><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="${b}"/></linearGradient><radialGradient id="nf${i}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="${a}" stop-opacity=".45"/><stop offset="1" stop-color="${a}" stop-opacity="0"/></radialGradient></defs>
<ellipse cx="120" cy="206" rx="92" ry="16" fill="none" stroke="${a}" stroke-opacity=".35"/><ellipse cx="120" cy="206" rx="62" ry="10" fill="none" stroke="${b}" stroke-opacity=".45"/><ellipse cx="120" cy="206" rx="70" ry="12" fill="url(#nf${i})"/>
<g transform="translate(24 12) scale(8)" fill="none" stroke-linecap="round" stroke-linejoin="round"><g stroke="${a}" stroke-width="2.4" opacity=".28">${p}</g><g stroke="url(#ng${i})" stroke-width=".9">${p}</g></g></svg>`};
const pic=(cat,seed,cls='')=>`<svg viewBox="0 0 200 150" class="${cls}" role="img" aria-label="Иллюстрация категории">${illo(cat,seed)}</svg>`;
function icon(key,s=22,col='#fff'){
  const P={phones:'<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',laptops:'<rect x="4" y="5" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>',cars:'<path d="M3 16v-4l2-5h12l3 5v4z"/><circle cx="7.5" cy="16.5" r="2"/><circle cx="16.5" cy="16.5" r="2"/>',aircraft:'<path d="M12 2v7L3 14v2l9-3v5l-3 2v1.5l3-1 3 1V20l-3-2v-5l9 3v-2l-9-5z"/>','boats-yachts':'<path d="M3 17h18l-3 4H6zM12 3v12M12 4l7 10h-7"/>',cameras:'<rect x="3" y="7" width="18" height="12" rx="2"/><circle cx="12" cy="13" r="3.5"/><path d="M8 7l1.5-3h5L16 7"/>','home-appliances':'<rect x="5" y="2" width="14" height="20" rx="2"/><circle cx="12" cy="13" r="4"/><path d="M8 5h3"/>',excavators:'<path d="M2 18h12v-5H7l-2 3H2zM10 13V8l7-5 4 7-3 2"/><circle cx="5" cy="20" r="1.5"/><circle cx="12" cy="20" r="1.5"/>'};
  return `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="${col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[key]||P.phones}</svg>`;
}

/* ---------- модели: строки категорий ---------- */
// строка категории: [id, brandIx, name, year, ready, stem, shard, facet, ...nums]
const R={id:0,b:1,n:2,y:3,ok:4,st:5,sh:6,f:7,N:8};
const href=(cat,id)=>`#m-${cat}-${id}`;
const bname=i=>M.brands[i];
function keyChips(cat,row,C){
  const defs=M.specs[cat]||[];
  return C.nums.map((k,j)=>[k,row[R.N+j]]).filter(([k,v])=>v!==null&&v!==undefined).slice(0,3).map(([k,v])=>`<span>${esc(fmtVal(defs.find(d=>d.key===k),v))}</span>`).join('');
}
/* ---------- фото (Wikimedia Commons) ---------- */
// data/media.json: {ids:{id:[atlas, tile, nFull, [[author,license,page],...]]}, top:{cat:[ids]}, t:tileSize, g:gridSize}
let MD={ids:{},top:{},t:320,g:6};const ATL={},TILE={};
let PRESS={},PCOL={};const PFR={};
async function pressAll(id){if(PFR[id])return PFR[id];const p=PRESS[id];if(!p)return[];
 const F=p.f,cv=document.createElement('canvas');cv.width=F;cv.height=F;const g=cv.getContext('2d');const out=[];
 for(let k=0;k<(p.s||1);k++){const src=pressSrc(p,id,k);
  const im=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=src});const cols=Math.round(im.naturalWidth/F),n=Math.min(cols*Math.round(im.naturalHeight/F),p.gc?(p.n||1e9)-k*(p.per||1e9):1e9);
  for(let j=0;j<n;j++){g.clearRect(0,0,F,F);g.drawImage(im,(j%cols)*F,Math.floor(j/cols)*F,F,F,0,0,F,F);out.push(await new Promise(ok=>cv.toBlob(b=>ok(URL.createObjectURL(b)),'image/webp',.92)))}}
 return PFR[id]=out}
const THF={},THN=8;function thumbOf(id){const k=(+id)%THN;THF[k]=THF[k]||fetch(`data/th/${k}.txt`).then(r=>r.ok?r.json():{}).catch(()=>({}));return THF[k].then(t=>t[id]||null)}
async function pressFirst(id){const p=PRESS[id];if(!p)return null;{const t=await thumbOf(id);if(t)return t}const first=(Object.values(p.c)[0]||{i:p.g||[0]}).i[0]??0;if(PFR[id])return PFR[id][first];
 const F=p.f,k=Math.floor(first/(p.per||99)),j=first%(p.per||99);
 const im=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=pressSrc(p,id,k)});
 const cv=document.createElement('canvas');cv.width=F;cv.height=F;cv.getContext('2d').drawImage(im,(j%(p.gc||1e9))*F,Math.floor(j/(p.gc||1e9))*F,F,F,0,0,F,F);return new Promise(ok=>cv.toBlob(b=>ok(URL.createObjectURL(b)),'image/webp',.9))}
const ROTN={};  /* сколько первых кадров галереи — ракурсы выбранного цвета (для «Поворота») */
let HID={};try{HID=JSON.parse(localStorage.getItem('sg-hide2')||'{}')}catch(e){}   /* кадры, удалённые владельцем в режиме редактора */
/* Удаления хранятся в общей базе сайта (db, коллекция hidden): видны на всех устройствах и всем посетителям; браузер — только запасная копия. */
let HDB=null;const HSIG={};
const ahash=u=>new Promise(ok=>{const i=new Image();i.onload=()=>{try{const c=document.createElement('canvas');c.width=c.height=8;const g=c.getContext('2d');g.drawImage(i,0,0,8,8);const d=g.getImageData(0,0,8,8).data;let s=[],m=0;for(let k=0;k<64;k++){const v=(d[k*4]+d[k*4+1]+d[k*4+2])/3*(d[k*4+3]/255);s.push(v);m+=v}m/=64;ok(s.map(v=>v>m?1:0).join(''))}catch(e){ok('')}};i.onerror=()=>ok('');i.src=u});
const hidPush=async id=>{try{localStorage.setItem('sg-hide2',JSON.stringify(HID))}catch(e){}
 if(!HDB)return;const fr=HID[id]||[];
 try{if(!fr.length){await HDB.doc('hidden/'+id).delete();return}
  const all=await pressAll(id).catch(()=>[]);const sig={};for(const f of fr){if(HSIG[id+':'+f]==null)HSIG[id+':'+f]=all[f]?await ahash(all[f]):'';sig[f]=HSIG[id+':'+f]}
  await HDB.doc('hidden/'+id).set({frames:fr,sig,n:all.length,at:new Date().toISOString()})}catch(e){toast('Не удалось сохранить удаление на сервере — проверьте вход в Claude')}};
let hidQ=new Set();const hidSave=id=>{if(id!=null){hidQ.add(id)}else Object.keys(HID).forEach(k=>hidQ.add(k));const q=[...hidQ];hidQ.clear();q.forEach(k=>hidPush(k))};
(async()=>{try{if(!window.claude||!claude.use)return;const db=await claude.use('db');if(!db)return;HDB=db;
 const local={...HID};
 db.collection('hidden').onSnapshot(snap=>{if(snap.metadata&&snap.metadata.fromCache)return;const srv={};snap.docs.forEach(d=>{const v=d.data();if(v&&Array.isArray(v.frames))srv[d.id]=[...v.frames]});
  /* перенос старых удалений из браузера на сервер (один раз) */
  if(editorOn())Object.entries(local).forEach(([k,v])=>{if(v&&v.length){const u=[...new Set([...(srv[k]||[]),...v])];if(u.length!==(srv[k]||[]).length){srv[k]=u;HID[k]=u;hidPush(k)}}});
  HID=srv;try{localStorage.setItem('sg-hide2',JSON.stringify(HID))}catch(e){}})}catch(e){}})();
const hidOk=(id,i)=>!(HID[id]&&HID[id].includes(i));
async function pressImgs(id){const p=PRESS[id];if(!p)return[];const all=await pressAll(id).catch(()=>[]);const cs=Object.keys(p.c);const c=PCOL[id]&&p.c[PCOL[id]]?PCOL[id]:cs[0];
 const own=(c?p.c[c].i:[]).filter(i=>hidOk(id,i)),rest=cs.filter(x=>x!==c).flatMap(x=>p.c[x].i).filter(i=>hidOk(id,i)),g=(p.g||[]).filter(i=>hidOk(id,i));ROTN[id]=own.length;
 const ord=[...own,...rest,...g];PIDX[id]=ord.filter(i=>all[i]);return ord.map(i=>all[i]).filter(Boolean)}
const PIDX={};let M3D={};let MV=null;const M3B={};  /* 3D-модели (вкладка «Поворот») */
const MOPT='https://cdn.jsdelivr.net/npm/meshoptimizer@0.22.0/meshopt_decoder.js';const mvLoad=()=>MV||(MV=new Promise(ok=>{const go=()=>{try{customElements.get('model-viewer').meshoptDecoderLocation=MOPT}catch(e){}ok()};if(customElements.get('model-viewer'))return go();const sc=document.createElement('script');sc.type='module';sc.src='https://cdn.jsdelivr.net/npm/@google/model-viewer@4.0.0/dist/model-viewer.min.js';sc.onload=()=>customElements.whenDefined('model-viewer').then(go);sc.onerror=()=>ok();document.head.appendChild(sc)}));  /* порядок показа → номер кадра (для подписи источника у каждого фото) */
const phSrc=id=>{const p=PRESS[id];if(!p||!p.src||!p.src.length)return 'Фото: Wikimedia Commons, авторы и лицензии указаны на каждом снимке.';const fs=p.fs||[],cnt={};fs.forEach(i=>cnt[i]=(cnt[i]||0)+1);
 return 'Фото ('+fs.length+'): '+p.src.map((r,i)=>[r,cnt[i]||0]).filter(x=>x[1]).map(([r,n])=>`<a href="${esc(r[1])}" target="_blank" rel="noopener">${esc(r[0])}</a>${r[2]?', автор: '+esc(r[2]):''}${r[3]?', '+esc(r[3]):''} — ${n}`).join('; ')+'. Фон убран автоматически, устройство не дорисовывалось.'};
const hasPh=id=>!!(OWN[id]&&OWN[id].length)||!!PRESS[id]||!!MD.ids[id];
const goodPh=c=>{const t=MD.top[c]||[];return t.filter(id=>MD.ids[id][2]>=3).concat(t.filter(id=>MD.ids[id][2]<3))};
const atlas=n=>ATL[n]||(ATL[n]=new Promise((ok,no)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=no;im.src=`data/img/a${n}.webp`}));
async function cardSrc(id){if(OWN[id]&&OWN[id].length)return OWN[id][0];if(PRESS[id]){const a=await pressFirst(id).catch(()=>null);if(a)return a}const m=MD.ids[id];if(!m)return null;if(TILE[id])return TILE[id];
  const im=await atlas(m[0]),t=MD.t,g=MD.g,cv=document.createElement('canvas');cv.width=cv.height=t;
  cv.getContext('2d').drawImage(im,(m[1]%g)*t,Math.floor(m[1]/g)*t,t,t,0,0,t,t);return TILE[id]=cv.toDataURL('image/webp',0.92)}
const STR={},FULL={};
const strip=n=>STR[n]||(STR[n]=new Promise((ok,no)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=no;im.src=`data/full/s${n}.webp`}));
async function fullSrcs(id){const own=[...(OWN[id]||[]),...(await pressImgs(id))];const m=MD.ids[id];if(!m||PRESS[id])return own;if(own.length)return [...own,...(await fullSrcs0(id))];return fullSrcs0(id)}
async function fullSrcs0(id){const m=MD.ids[id];if(!m)return[];if(FULL[id])return FULL[id];
  if(m[2]>0&&m[4]>=0){const im=await strip(m[4]),W=MD.fw,H=MD.fh;return FULL[id]=Array.from({length:m[2]},(_,i)=>{const cv=document.createElement('canvas');cv.width=W;cv.height=H;cv.getContext('2d').drawImage(im,0,(m[5]+i)*H,W,H,0,0,W,H);return cv.toDataURL('image/webp',0.9)})}
  const c=await cardSrc(id);return c?[c]:[]}
const credit=(id,i=0)=>{if(PRESS[id]&&!(OWN[id]&&OWN[id].length)){const p=PRESS[id],f=PIDX[id]&&PIDX[id][i],r=p.fs&&p.src&&f!=null?p.src[p.fs[f]]:null;return r?(/^(CC|Public|PD)/i.test(r[3]||'')?`<a class="cr" href="${esc(r[1])}" target="_blank" rel="noopener">Фото: ${esc(r[0]||'автор не указан')} · ${esc(r[3])} · Wikimedia Commons</a>`:`<a class="cr" href="${esc(r[1])}" target="_blank" rel="noopener">Официальное фото · ${esc(r[0])}</a>`):`<a class="cr" href="${esc(p.p)}" target="_blank" rel="noopener">Официальное фото · ${esc(p.b)}</a>`}if(OWN[id]&&OWN[id].length&&i<OWN[id].length)return'<span class="cr">Фото владельца сайта</span>';const m=MD.ids[id];if(!m)return'';i-=(OWN[id]||[]).length;const c=m[3][Math.min(i,m[3].length-1)];return c?`<a class="cr" href="${esc(c[2])}" target="_blank" rel="noopener" title="Wikimedia Commons">Фото: ${esc(c[0].slice(0,40))} · ${esc(c[1])}</a>`:''};
const lazy=new IntersectionObserver(es=>es.forEach(e=>{if(!e.isIntersecting)return;lazy.unobserve(e.target);const el=e.target;cardSrc(+el.dataset.ci).then(s=>{if(s){el.src=s;el.classList.add('ok');if(PRESS[+el.dataset.ci])el.classList.add('press');if(MD.ids[+el.dataset.ci]?.[7])el.classList.add('cutimg')}})}),{rootMargin:'400px'});
new MutationObserver(ms=>ms.forEach(m=>m.addedNodes.forEach(n=>{if(n.nodeType!==1)return;(n.matches?.('[data-ci]')?[n]:[]).concat([...n.querySelectorAll('[data-ci]')]).forEach(el=>{if(!el.src)lazy.observe(el)})}))).observe(document.body,{childList:true,subtree:true});
// маленькая картинка для поиска, подбора, сравнения
const thumb=(cat,id,brand,name)=>hasPh(id)?`<img class="th" data-ci="${id}" alt="${esc(brand+' '+name)}">`:`<span class="th poster neoph">${neo(cat)}</span>`;

/* ---------- карточка 3.0 ---------- */
const ERA={};
function eraSorted(cat,C,y,j){const k=cat+'|'+(y||0)+'|'+j;if(ERA[k])return ERA[k];const rows=eraRows(C,y);return ERA[k]=rows.map(x=>x[R.N+j]).filter(x=>typeof x==='number').sort((a,b)=>a-b)}
function pctFast(arr,v,key){if(arr.length<15||typeof v!=='number')return null;let lo=0,hi=arr.length;while(lo<hi){const m=(lo+hi)>>1;if(arr[m]<v)lo=m+1;else hi=m}let lt=lo;lo=0;hi=arr.length;while(lo<hi){const m=(lo+hi)>>1;if(arr[m]<=v)lo=m+1;else hi=m}const le=lo;return Math.round((LOWER.has(key)?1-le/arr.length:lt/arr.length)*100)}
function lineOf(C,row){
  if(row[R.st]<0)return[row];
  const rs=C.rows.filter(r=>r[R.b]===row[R.b]&&r[R.st]===row[R.st]);
  rs.sort((a,b)=>lineNum(a[R.n])-lineNum(b[R.n])||(a[R.y]||0)-(b[R.y]||0)||(b[R.id]===row[R.id])-(a[R.id]===row[R.id])||a[R.n].length-b[R.n].length);
  const seen=new Set();return rs.filter(r=>{const k=r[R.n].toLowerCase().replace(/\s+(5g|4g|lte)$/,'');if(seen.has(k)&&r[R.id]!==row[R.id])return false;seen.add(k);return true});
}
function cardStats(cat,C,row){
  const defs=M.specs[cat]||[];
  return C.nums.map((k,j)=>{const d=defs.find(x=>x.key===k),v=row[R.N+j];if(typeof v!=='number')return null;return {k,j,d,v,p:pctFast(eraSorted(cat,C,row[R.y],j),v,k)}}).filter(Boolean)
   .sort((a,b)=>(b.d.key_?1:0)-(a.d.key_?1:0));
}
function mcard(cat,row,C,from){
  const id=row[R.id],brand=bname(row[R.b]),inC=cmp.some(x=>x.id===id),inS=saved.some(x=>x.id===id);
  const st=C?cardStats(cat,C,row):[];const show=st.slice(0,3);
  const best=[...st].filter(x=>x.p!==null).sort((a,b)=>b.p-a.p)[0];
  const line=C?lineOf(C,row):[row];const li=line.findIndex(r=>r[R.id]===id);
  const prev=line[li-1],next=line[li+1];
  const tags=[];if(row[R.y]>=YEAR)tags.push('<span class="tgb new">Новинка</span>');if(best&&best.p>=95)tags.push(`<span class="tgb top">Топ-${Math.max(1,100-best.p)}% · ${esc(sname(best.d).toLowerCase())}</span>`);if(next)tags.push(`<span class="tgb">Есть новее</span>`);
  const fromRow=from&&C?C.rows.find(r=>r[R.id]===from):null;
  const delta=x=>{if(!fromRow)return'';const pv=fromRow[R.N+x.j];if(typeof pv!=='number'||pv===x.v)return'';const df=x.v-pv,good=LOWER.has(x.k)?df<0:df>0;return ` <i class="${NEUTRAL.has(x.k)?'nt':good?'up':'dn'}">${df>0?'+':'−'}${esc(fmtVal(x.d,Math.abs(df)))}</i>`};
  const ph=hasPh(id)
   ?`<img class="bg" data-ci="${id}" alt=""><img class="fg" data-ci="${id}" alt="${esc(brand+' '+row[R.n])}"><div class="segs" aria-hidden="true"></div>${credit(id)}`
   :`<div class="poster p5x" style="--h:${hue(brand)}"><span class="pgl">${neo(cat)}</span><span class="pb">${esc(brand)}</span>${show[0]?`<b>${esc(fmtVal(show[0].d,show[0].v))}</b><small>${esc(sname(show[0].d))}</small>`:`<b class="nm">${esc(row[R.n])}</b>`}<em>Фото подбирается</em></div>`;
  return `<article class="c3" data-cat="${cat}" data-id="${id}">
  <div class="c3ph${hasPh(id)?' hasph':''}" data-scrub="${id}">${ph}
   <div class="tags">${tags.slice(0,2).join('')}</div>
   <div class="acts2"><button class="ib${inS?' on':''}" data-save="${cat}|${id}" aria-label="В мой список" title="В мой список">♥</button>${row[R.ok]?`<button class="ib${inC?' on':''}" data-cmp="${cat}|${id}" aria-label="К сравнению" title="К сравнению">${inC?'✓':'⇄'}</button>`:''}</div>
  </div>
  <div class="c3bd">
   <div class="meta">${esc(brand)}${row[R.y]?' · '+row[R.y]:''}</div>
   <h3><a href="${href(cat,id)}">${esc(row[R.n])}</a></h3>
   ${row[R.ok]?(best&&best.p>=60?`<p class="verdict">${esc(sname(best.d))}: ${LOWER.has(best.k)?(BETTER[best.k]||['лучше'])[0]:'больше'}, чем у ${best.p}% ровесников</p>`:'<p class="verdict mute">Сбалансированная модель своего года</p>'):'<p class="verdict mute">Характеристики загружаются</p>'}
   ${show.length?`<div class="cst">${show.map(x=>`<div class="st" data-k="${x.k}"><span>${esc(sname(x.d))}</span><b>${esc(fmtVal(x.d,x.v))}${delta(x)}</b>${x.p!==null?`<div class="meter${x.p>=80?' hi':''}"><i style="width:${Math.max(4,x.p)}%"></i></div>`:''}</div>`).join('')}</div>`:''}
   ${line.length>1?`<div class="gen"><button data-gen="${prev?prev[R.id]:''}" ${prev?'':'disabled'} aria-label="Предыдущее поколение">‹<span>${prev?esc(prev[R.n]):''}</span></button><small>${li+1} из ${line.length} в линейке</small><button data-gen="${next?next[R.id]:''}" ${next?'':'disabled'} aria-label="Следующее поколение"><span>${next?esc(next[R.n]):''}</span>›</button></div>`:''}
  </div></article>`;
}
// переключение поколений прямо в карточке
document.addEventListener('click',async e=>{
  const g=e.target.closest('[data-gen]');if(g&&g.dataset.gen){e.preventDefault();const a=g.closest('.c3'),cat=a.dataset.cat,C=await getCat(cat),row=C.rows.find(r=>r[R.id]===+g.dataset.gen);if(row){a.outerHTML=mcard(cat,row,C,+a.dataset.id)}return}
  const q=e.target.closest('[data-qv]');if(q){e.preventDefault();const[c,i]=q.dataset.qv.split('|');quickView(c,+i);return}
  const z=e.target.closest('[data-zoom]');if(z){e.preventDefault();const[i,k]=z.dataset.zoom.split('|');lightbox(+i,+k||0)}
});
// листание фото движением мыши или касанием
let scrubLoaded={};
document.addEventListener('pointerover',async e=>{const p=e.target.closest('.c3ph.hasph');if(!p)return;const id=+p.dataset.scrub;if(scrubLoaded[id])return;scrubLoaded[id]=1;const s=await fullSrcs(id);p._imgs=s;const sg=p.querySelector('.segs');if(sg&&s.length>1)sg.innerHTML=s.map((_,i)=>`<i class="${i?'':'on'}"></i>`).join('')});
function scrubTo(p,i){const s=p._imgs;if(!s||s.length<2)return;i=(i+s.length)%s.length;if(p._i===i)return;p._i=i;p.querySelector('.fg').src=s[i];p.querySelectorAll('.segs i').forEach((x,k)=>x.classList.toggle('on',k===i));const id=+p.dataset.scrub,cr=p.querySelector('.cr');if(cr){const t=document.createElement('div');t.innerHTML=credit(id,i);cr.replaceWith(t.firstChild)}}
document.addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;const p=e.target.closest('.c3ph.hasph');if(!p||!p._imgs)return;const r=p.getBoundingClientRect();scrubTo(p,Math.min(p._imgs.length-1,Math.floor((e.clientX-r.left)/r.width*p._imgs.length)))});
document.addEventListener('click',e=>{const p=e.target.closest('.c3ph');if(!p||e.target.closest('button,a'))return;{const a=p.closest('.c3');location.hash=href(a.dataset.cat,+a.dataset.id).replace(/^#/,'')}});

/* ---------- быстрый просмотр и лайтбокс ---------- */
async function quickView(cat,id){
  const C=await getCat(cat),row=C.rows.find(r=>r[R.id]===id);if(!row)return;
  const D=(await getShard(cat,row[R.sh]))[id]||{s:{}};const brand=bname(row[R.b]);
  const st=cardStats(cat,C,row).slice(0,6);const imgs=await fullSrcs(id);
  const box=document.createElement('div');box.className='qvw';box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');
  const line=lineOf(C,row);
  box.innerHTML=`<div class="qvb"><button class="x" aria-label="Закрыть">✕</button><a class="btn c qgo8" href="${href(cat,id)}">Открыть паспорт →</a>
   <div class="qvg">${imgs.length?`<div class="qmain" data-zoom="${id}|0"><img src="${imgs[0]}" alt="${esc(brand+' '+row[R.n])}"></div><div class="qth">${imgs.map((s,i)=>`<button data-qi="${i}" class="${i?'':'on'}"><img src="${s}" alt=""></button>`).join('')}</div><div class="qcr">${credit(id)}</div>`:`<div class="poster big neobig"><span class="pgl">${neo(cat)}</span><b class="nm">${esc(row[R.n])}</b><em>Фото готовится</em></div>`}</div>
   <div class="qvi"><div class="meta">${esc(brand)} · ${esc(cname(cat))}${row[R.y]?' · '+row[R.y]:''}</div><h2>${esc(row[R.n])}</h2>
   <div class="cst">${st.map(x=>`<div class="st" data-k="${x.k}"><span>${esc(sname(x.d))}</span><b>${esc(fmtVal(x.d,x.v))}</b>${x.p!==null?`<div class="meter${x.p>=80?' hi':''}"><i style="width:${Math.max(4,x.p)}%"></i></div><small class="mute">${LOWER.has(x.k)?(BETTER[x.k]||['лучше'])[0]:'больше'}, чем у ${x.p}% ровесников</small>`:''}</div>`).join('')||'<p class="mute">Характеристики проверяются.</p>'}</div>
   ${line.length>1?`<div class="qline">${line.slice(Math.max(0,line.findIndex(r=>r[R.id]===id)-3),Math.max(0,line.findIndex(r=>r[R.id]===id)-3)+7).map(r=>`<button data-qgo="${r[R.id]}" class="${r[R.id]===id?'on':''}">${esc(r[R.n])}<small>${r[R.y]||''}</small></button>`).join('')}</div>`:''}
   <div class="chips" style="margin-top:16px"><a class="btn c" href="${href(cat,id)}">Открыть паспорт</a>${row[R.ok]?`<button class="btn" data-cmp="${cat}|${id}">${cmp.some(x=>x.id===id)?'✓ В сравнении':'+ Сравнить'}</button>`:''}<button class="btn" data-save="${cat}|${id}">♥</button></div></div></div>`;
  document.querySelectorAll('.qvw').forEach(x=>x.remove());document.body.appendChild(box);
  const close=()=>{box.remove();document.removeEventListener('keydown',kd)};const kd=e=>{if(e.key==='Escape')close()};document.addEventListener('keydown',kd);
  box.onclick=e=>{if(e.target===box||e.target.closest('.x'))close();const t=e.target.closest('[data-qi]');if(t){const i=+t.dataset.qi;box.querySelector('.qmain img').src=imgs[i];box.querySelector('.qmain').dataset.zoom=id+'|'+i;box.querySelectorAll('[data-qi]').forEach(b=>b.classList.toggle('on',b===t));box.querySelector('.qcr').innerHTML=credit(id,i)}
   const g=e.target.closest('[data-qgo]');if(g){quickView(cat,+g.dataset.qgo)}if(e.target.closest('a[href^="#"]'))close()};
}
async function lightbox(id,i){
  const imgs=await fullSrcs(id);if(!imgs.length)return;
  const lb=document.createElement('div');lb.className='lb';lb.innerHTML=`<img alt=""><div class="lbbar"><button data-l="-1" aria-label="Назад">‹</button><span class="lbc"></span><button data-l="1" aria-label="Вперёд">›</button><button data-l="x" aria-label="Закрыть">✕</button></div><p class="lbh">Колесо или двойной клик — увеличить, тянуть — двигать</p>`;
  document.body.appendChild(lb);const im=lb.querySelector('img');let s=1,x=0,y=0,drag=null;
  const ap=()=>im.style.transform=`translate(${x}px,${y}px) scale(${s})`;
  const show=k=>{i=(k+imgs.length)%imgs.length;im.src=imgs[i];s=1;x=y=0;ap();lb.querySelector('.lbc').innerHTML=`${i+1} / ${imgs.length} · ${credit(id,i)}`};
  show(i);
  lb.onwheel=e=>{e.preventDefault();s=Math.min(6,Math.max(1,s*(e.deltaY<0?1.15:0.87)));if(s===1)x=y=0;ap()};
  im.ondblclick=()=>{s=s>1?1:2.5;x=y=0;ap()};
  im.onpointerdown=e=>{drag=[e.clientX-x,e.clientY-y];im.setPointerCapture(e.pointerId)};im.onpointermove=e=>{if(drag&&s>1){x=e.clientX-drag[0];y=e.clientY-drag[1];ap()}};im.onpointerup=()=>drag=null;
  const kd=e=>{if(e.key==='Escape')close();if(e.key==='ArrowRight')show(i+1);if(e.key==='ArrowLeft')show(i-1)};document.addEventListener('keydown',kd);
  const close=()=>{lb.remove();document.removeEventListener('keydown',kd)};
  lb.onclick=e=>{const b=e.target.closest('[data-l]');if(b){b.dataset.l==='x'?close():show(i+ +b.dataset.l)}else if(e.target===lb)close()};
}

// карточка из «витрины» meta.featured: [id, brand, name, year, ...nums]
function fcard(cat,f){
  const C={nums:CATNUMS(cat)};const row=[f[0],M.brands.indexOf(f[1]),f[2],f[3],1,-1,0,null,...f.slice(4)];
  return mcard(cat,row,C);
}
const CATNUMS=cat=>(M.specs[cat]||[]).filter(d=>d.type==='number'||d.type==='integer').map(d=>d.key);

/* ---------- процентили ---------- */
function eraRows(C,y){let r=C.rows.filter(x=>x[R.ok]&&y&&x[R.y]&&Math.abs(x[R.y]-y)<=1);if(r.length<40)r=C.rows.filter(x=>x[R.ok]);return r}
function pct(C,rows,j,v,key){
  const arr=rows.map(x=>x[R.N+j]).filter(x=>typeof x==='number');if(arr.length<15||typeof v!=='number')return null;
  let lt=0,le=0;for(const x of arr){if(x<v)lt++;if(x<=v)le++}
  return Math.round((LOWER.has(key)?1-le/arr.length:lt/arr.length)*100);
}
const eraLabel=(rows,y)=>rows.length&&y&&rows.every(x=>Math.abs(x[R.y]-y)<=1)?`${y-1}–${Math.min(y+1,YEAR)}`:'всех лет';

/* ---------- сравнение и мой список ---------- */
function upd(){$('#cmpN').textContent=cmp.length;$('#savN').textContent=saved.length;store.set('sg-cmp2',cmp);store.set('sg-saved',saved);tray()}
async function toggleCmp(cat,id){
  id=+id;
  if(cmp.some(x=>x.id===id)){cmp=cmp.filter(x=>x.id!==id)}
  else{
    if(cmp.length&&cmp[0].cat!==cat){toast(`В сравнении уже ${gen(cmp[0].cat)}. Сравнивать можно модели одной категории — убери их или открой сравнение`);return}
    if(cmp.length>=4){toast('Можно сравнить до 4 моделей');return}
    const C=await getCat(cat),row=C.rows.find(r=>r[R.id]===id);
    cmp.push({cat,id,name:row?row[R.n]:'',brand:row?bname(row[R.b]):''});toast('Добавлено к сравнению')}
  upd();document.querySelectorAll(`[data-cmp="${cat}|${id}"]`).forEach(b=>{const on=cmp.some(x=>x.id===id);b.classList.toggle('on',on);if(b.classList.contains('ib'))b.textContent=on?'✓':'+';else b.textContent=on?'✓ В сравнении':'+ Сравнить'});
}
async function toggleSave(cat,id){
  id=+id;
  if(saved.some(x=>x.id===id)){saved=saved.filter(x=>x.id!==id);toast('Убрано из списка')}
  else{const C=await getCat(cat),row=C.rows.find(r=>r[R.id]===id);saved.unshift({cat,id,name:row[R.n],brand:bname(row[R.b]),year:row[R.y]});toast('Сохранено в «Мой список»')}
  upd();document.querySelectorAll(`[data-save="${cat}|${id}"]`).forEach(b=>b.classList.toggle('on',saved.some(x=>x.id===id)));
}
function tray(){
  const el=$('#tray');const h=location.hash;
  if(!cmp.length||h==='#compare'){el.hidden=true;return}
  el.hidden=false;el.innerHTML=`<div class="tm">${cmp.map(x=>`<span>${esc(x.brand)} ${esc(x.name)}</span>`).join('')}</div><a class="btn c" href="#compare">Сравнить ${cmp.length}</a>`;
}
document.addEventListener('click',e=>{
  const c=e.target.closest('[data-cmp]');if(c){e.preventDefault();const[a,b]=c.dataset.cmp.split('|');toggleCmp(a,b);return}
  const s=e.target.closest('[data-save]');if(s){e.preventDefault();const[a,b]=s.dataset.save.split('|');toggleSave(a,b);return}
  const q=e.target.closest('[data-ask]');if(q){e.preventDefault();openPal(q.dataset.ask)}
});

/* ---------- умный поиск ---------- */
const CATW=[[/телефон|смартфон|smartphone|phone/,'phones'],[/ноутбук|laptop|notebook|макбук/,'laptops'],[/планшет|tablet/,'tablets'],[/часы|watch/,'smartwatches'],[/видеокарт|gpu|graphics card/,'gpus'],[/процессор|\bcpu\b/,'cpus'],[/монитор|monitor/,'monitors'],[/мотоцикл|motorcycle/,'motorcycles'],[/грузовик|truck/,'trucks'],[/автомобил|машин|\bcar\b/,'cars']];
function parseIntent(q){
  let s=' '+q.toLowerCase().replace(/ё/g,'е')+' ';let cat=null;
  for(const[re,c]of CATW)if(re.test(s)){cat=c;s=s.replace(re,' ');break}
  const cons=[];
  const re=/(от|from|больше|более|не меньше|минимум|до|легче|меньше|не больше|under|max|макс)?\s*(\d+(?:[.,]\d+)?)\s*(mah|мач|ма·ч|тб|tb|гб|gb|кг|kg|грамм|г|g|дюйм\S*|″|"|inch|вт|w|ядер|ядра|cores|ггц|ghz|гц|hz)(?=\s|$|[,.])/g;
  let m;const rest=[];
  while((m=re.exec(s))){
    const pre=(m[1]||''),up=/до|легче|меньше|не больше|under|max|макс/.test(pre),num=parseFloat(m[2].replace(',','.')),u=m[3];
    let k=null,v=num,op=up?'max':'min';
    if(/mah|мач|ма·ч/.test(u)){k='battery_mah';cat=cat||'phones'}
    else if(/тб|tb/.test(u)){k=cat==='gpus'?'memory_gb':'storage_gb';v=num*1024;cat=cat||'laptops'}
    else if(/гб|gb/.test(u)){cat=cat||'phones';k=cat==='gpus'?'memory_gb':(num>=64&&cat==='laptops'?'storage_gb':'ram_gb')}
    else if(/кг|kg/.test(u)){k='weight_g';v=num*1000;if(!m[1])op='max'}
    else if(/^(г|g|грамм)$/.test(u)){k='weight_g';if(!m[1])op='max'}
    else if(/дюйм|″|"|inch/.test(u)){k='display_size_in'}
    else if(/вт|^w$/.test(u)){cat=cat||'phones';k=cat==='phones'||cat==='tablets'?'charging_wired_w':'tdp_w';if(!m[1]&&k==='tdp_w')op='max'}
    else if(/ядер|ядра|cores/.test(u)){k='cores';cat=cat||'cpus'}
    else if(/ггц|ghz/.test(u)){k='boost_clock_ghz';cat=cat||'cpus'}
    else if(/гц|hz/.test(u)){k='refresh_hz';cat=cat||'monitors'}
    if(k)cons.push({k,op,v});
  }
  s=s.replace(re,' ');
  const y=s.match(/\b(19[89]\d|20[0-3]\d)\b/);let year=null;if(y&&(cat||cons.length)){year=+y[1];s=s.replace(y[0],' ')}
  s=s.replace(/\b(года|год|с|и|для|with|and|the|батаре\S*|памят\S*|экран\S*|весом|диагональ\S*)\b/g,' ');
  return {cat,cons,year,rest:norm(s)};
}
function intentLabel(I){
  const parts=[];if(I.cat)parts.push(cname(I.cat));
  const defs=I.cat?M.specs[I.cat]||[]:[];
  for(const c of I.cons){const d=defs.find(x=>x.key===c.k);if(!d)continue;parts.push(`${sname(d).toLowerCase()} ${c.op==='min'?'от':'до'} ${fmtVal(d,c.v)}`)}
  if(I.year)parts.push(`с ${I.year} года`);
  if(I.rest&&I.cat)parts.push(`«${I.rest}»`);
  return parts;
}
let F=null;
function presetFromIntent(I){
  F={cat:I.cat,brands:new Set(),rng:{},year:[I.year||null,null],facet:null,ok:true,sort:'new',q:'',lim:48,view:'grid'};
  for(const c of I.cons){F.rng[c.k]=F.rng[c.k]||[null,null];F.rng[c.k][c.op==='min'?0:1]=c.v}
  if(I.rest){const bi=M.brands.findIndex(b=>norm(b)===I.rest);if(bi>=0)F.brands.add(bi);else F.q=I.rest}
  if(F.rng.battery_mah||F.rng.weight_g)F.sort='spec:'+Object.keys(F.rng)[0];
}
function openPal(q=''){const p=$('#pal');p.hidden=false;const i=$('#pq');i.value=q;i.focus();palSearch();getSearch().then(()=>palSearch())}
function closePal(){$('#pal').hidden=true}
let psel=-1;
async function palSearch(){
  const q=$('#pq').value,box=$('#pres');psel=-1;
  if(!q.trim()){box.innerHTML=`<div class="h">Попробуй спросить словами</div>${['телефон с батареей от 6000 mAh легче 200 г','ноутбук от 32 ГБ легче 1,5 кг','видеокарта от 16 ГБ','процессор от 16 ядер','Galaxy S25 Ultra','Apple'].map(x=>`<a href="#" data-ask="${esc(x)}"><span class="t">${esc(x)}</span></a>`).join('')}`;return}
  const I=parseIntent(q);let html='';
  if(I.cat&&(I.cons.length||I.year||!I.rest)){
    const C=await getCat(I.cat);presetFromIntent(I);const n=filterRows(I.cat,C).length;
    html+=`<a href="#c-${I.cat}" class="go" data-go="1"><span class="ic">${icon(WORLD[catWorld(I.cat)]?.ico||'phones',30,'#04102a')}</span><span class="t"><b>Понял так: ${intentLabel(I).map(esc).join(' · ')}</b><small>${fmtN(n)} подходящих моделей — открыть с фильтрами</small></span></a>`;
  }
  const nq=norm(q),cats=M.categories.filter(c=>c.parent&&c.models&&norm((c.ru||'')+' '+c.en).includes(nq)).slice(0,3);
  if(cats.length)html+=`<div class="h">Категории</div>`+cats.map(c=>`<a href="#c-${c.slug}"><span class="t">${esc(cname(c.slug))}<small>${fmtN(c.models)} моделей</small></span></a>`).join('');
  if(S){
    const qv=qx(q);const bs=M.brands.map((b,i)=>[b,i]).filter(([b])=>qv.some(v=>norm(b).startsWith(v.split(' ')[0])&&v.split(' ').length<=2)).slice(0,3);
    if(bs.length)html+=`<div class="h">Бренды</div>`+bs.map(([b,i])=>`<a href="#b-${i}"><span class="t">${esc(b)}<small>страница бренда: все категории и линейки</small></span></a>`).join('');
    const ms=findModels(q,8);
    if(ms.length)html+=`<div class="h">Модели</div>`+ms.map(r=>{const cat=S.cats[r[1]];return `<a href="${href(cat,r[0])}"><span class="ic">${thumb(cat,r[0],S.brands[r[2]],r[3])}</span><span class="t">${esc(S.brands[r[2]])} ${esc(r[3])}<small>${esc(cname(cat))}${r[4]?' · '+r[4]:''}${r[5]?'':' · проверяется'}</small></span></a>`}).join('');
  }else html+=`<div class="h">Загружаем поиск по всем ${fmtN(M.totals.models)} моделям…</div>`;
  if(!html)html=`<div class="h">Ничего не нашлось. Поиск идёт по всем ${fmtN(M.totals.models)} моделям базы.</div>`;
  if($('#pq').value===q)box.innerHTML=html;
}
function findModels(q,lim){
  const vs=qx(q);if(!vs.length)return[];const seen=new Set(),out=[];
  for(const nq of vs){const toks=nq.split(' ').filter(Boolean);if(!toks.length)continue;
   for(const r of S.rows){if(seen.has(r))continue;const h=r[6];if(toks.every(t=>h.includes(t))){seen.add(r);out.push([h===nq?0:(h.includes(' '+nq)||h.startsWith(nq)?1:2),r[5]?0:1,-(r[4]||0),h.length,r])}}}
  out.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);return out.slice(0,lim).map(x=>x[4]);
}
$('#searchBtn').onclick=()=>openPal();
$('#palX').onclick=closePal;$('#pal').onclick=e=>{if(e.target.id==='pal')closePal()};
$('#pq').oninput=palSearch;
$('#pq').onkeydown=e=>{const a=[...$('#pres').querySelectorAll('a')];
  if(e.key==='Escape')closePal();
  if(!a.length)return;
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();psel=(psel+(e.key==='ArrowDown'?1:-1)+a.length)%a.length;a.forEach((x,k)=>x.classList.toggle('sel',k===psel));a[psel].scrollIntoView({block:'nearest'})}
  if(e.key==='Enter'){e.preventDefault();a[Math.max(psel,0)].click()}};
$('#pres').onclick=e=>{const a=e.target.closest('a');if(!a||a.dataset.ask)return;if(!a.dataset.go)F=null;closePal()};
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'||(e.key==='/'&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))){e.preventDefault();openPal()}});

/* ---------- мега-меню миров ---------- */
const catWorld=c=>catM(c)?.parent;
function megaOpen(on){const m=$('#mega');m.hidden=!on;$('#worldsBtn').setAttribute('aria-expanded',on)}
function megaDraw(w){
  const W=WORLD[w],subs=M.categories.filter(c=>c.parent===w).sort((a,b)=>b.models-a.models);
  $('#mega').innerHTML=`<div class="in"><div class="mw">${WORDER.map(k=>`<button data-w="${k}" class="${k===w?'on':''}"><i style="background:linear-gradient(135deg,${WORLD[k].c},${WORLD[k].c2})">${icon(WORLD[k].ico,18)}</i>${esc(cname(k))}</button>`).join('')}</div>
  <div class="mc"><h3>${esc(cname(w))}</h3><p>${esc(W.d)} · <a href="#w-${w}" style="color:var(--cy)">весь мир</a></p><div class="mcs">${subs.map(c=>`<a href="#c-${c.slug}"><b>${esc(cname(c.slug))}</b><small>${c.models?fmtN(c.models)+' моделей':'собираем'}${(M.topBrands[c.slug]||[]).length?' · '+M.topBrands[c.slug].slice(0,3).map(b=>esc(b[0])).join(', '):''}</small></a>`).join('')}</div></div></div>`;
  $('#mega').querySelectorAll('[data-w]').forEach(b=>{b.onmouseenter=b.onclick=()=>megaDraw(b.dataset.w)});
  $('#mega').querySelectorAll('a').forEach(a=>a.onclick=()=>megaOpen(false));
}
$('#worldsBtn').onclick=()=>{const m=$('#mega');if(m.hidden){megaDraw('mobile');megaOpen(true)}else megaOpen(false)};
document.addEventListener('click',e=>{if(e.target.closest('[data-open-mega]')){const m=$('#mega');if(m.hidden){megaDraw('mobile');megaOpen(true)}else megaOpen(false);return}if(!e.target.closest('#mega,#worldsBtn'))megaOpen(false)});
/* активная категория в полосе чипов */
function chipsActive(){const h=location.hash||'#home';document.querySelectorAll('.ch8[href]').forEach(a=>{const t=a.getAttribute('href');a.classList.toggle('on',h===t||h.startsWith(t.replace('#c-','#m-')+'-'))})}
addEventListener('hashchange',chipsActive);chipsActive();

/* ---------- главная ---------- */
function home(){
  const tt=M.totals,cats=M.categories.filter(c=>c.parent&&c.models);
  const nModels=cats.reduce((s,c)=>s+c.models,0);
  const fcats=['phones','cars','laptops','motorcycles','gpus','tablets','smartwatches','cpus'].filter(c=>(MD.top[c]||[]).length>=4);
  const bagg={};for(const c of Object.keys(M.topBrands||{}))for(const[b,n]of M.topBrands[c])bagg[b]=(bagg[b]||0)+n;
  const MQB=[...new Set(['Apple','Samsung','BlackBerry','Vertu',...Object.entries(bagg).sort((x,y)=>y[1]-x[1]).map(x=>x[0])])].slice(0,26);
  const MQC=cats.slice().sort((x,y)=>y.models-x.models).slice(0,16);
  const DIA=['#2EE6FF','#B84DFF','#FF2D87','#C8FF2E'];
  const r1=MQB.map((b,i)=>{const bi=M.brands.indexOf(b);return `<a href="${bi>=0?'#b-'+bi:'#brands'}">${esc(b)}</a><i style="color:${DIA[i%4]}">◆</i>`}).join('');
  const r2=MQC.map(c=>`<span>${esc(cname(c.slug).toLowerCase())} ${fmtN(c.models)}</span><span>·</span>`).join('');
  const QI={car:'<path d="M3 13l2-5h14l2 5v5H3z"/><circle cx="7.5" cy="18" r="1.5"/><circle cx="16.5" cy="18" r="1.5"/>',ph:'<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',chip:'<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',pl:'<path d="M2 13l8-2 5-8h2l-2 8 5 1 2-2h1l-1 4 1 4h-1l-2-2-5 1 2 8h-2l-5-8-8-2z"/>'};
  const qi=(k,c)=>`<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="2" aria-hidden="true">${QI[k]}</svg>`;
  app.innerHTML=`<section class="hero5"><div class="in"><div class="h5g"><div>
   <a class="newtag" href="#m-phones-18235"><b>НОВИНКА</b><span>iPhone Duo — первый складной iPhone · экран 7,6″ · A20 Pro</span><span style="color:var(--cy)">→</span></a>
   <h1><span class="chrome">Вся техника с 2020 года.</span><br><span class="neon">От смартфонов до авиалайнеров</span></h1>
   <p class="sub">Каждая модель, вышедшая с 2020 года, — с характеристиками из проверенных источников. ${fmtN(nModels)} моделей от ${fmtN(tt.brands)} брендов, новинки добавляем по мере выхода.</p>
   <div class="ask5"><form id="askf"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#2EE6FF" stroke-width="1.8" aria-hidden="true"><path d="M12 3l1.8 4.7L18.5 9l-4.7 1.8L12 15.5l-1.8-4.7L5.5 9l4.7-1.3z"/><path d="M19 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/></svg><input id="askq" type="search" placeholder="Спросите о любой технике" aria-label="Спросить"><button>Найти</button></form></div>
   <div class="intent" id="intent" style="margin-top:10px"></div>
   <div class="qs5"><a href="#m-phones-18233">${qi('ph','#2EE6FF')}iPhone 18 Pro Max</a><a href="#m-phones-18235">${qi('ph','#FF2D87')}iPhone Duo</a><a href="#m-gpus-63044">${qi('chip','#9BD400')}GeForce RTX 5080</a><a href="#m-smartwatches-46898">${qi('ph','#B84DFF')}Apple Watch Ultra 3</a><button data-ask="ноутбук легче 1,3 кг">${qi('chip','#2EE6FF')}Ноутбук легче 1,3 кг</button></div>
  </div>
  <div class="side5"><div class="stage5"><div class="grid5"></div><div class="ring5"></div><div class="glow5"></div>
   <a class="hit h-ph" href="#c-phones" aria-label="Смартфоны" style="--d:.15s;--z:1;--f:7s"><span class="fl"><img src="assets/hero/phone.webp" alt="Смартфон" width="494" height="900"><i class="sh" style="--m:url(assets/hero/phone.webp)"></i></span></a>
   <a class="hit h-gp" href="#m-gpus-63044" aria-label="GeForce RTX 5080" style="--d:.35s;--z:2;--f:6s"><span class="fl"><img src="assets/hero/gpu.webp" alt="Видеокарта GeForce RTX" width="760" height="588"><i class="sh" style="--m:url(assets/hero/gpu.webp)"></i></span></a>
   <a class="hit h-wt" href="#c-smartwatches" aria-label="Смарт-часы" style="--d:.5s;--z:2;--f:8s"><span class="fl"><img src="assets/hero/watch.webp" alt="Смарт-часы (иллюстрация)" width="520" height="555"><i class="sh" style="--m:url(assets/hero/watch.webp)"></i></span></a>
   <a class="hit h-car" href="#c-cars" aria-label="Автомобили" style="--d:.7s;--z:3;--f:9s"><span class="fl"><img src="assets/hero/car.webp" alt="Спорткар (иллюстрация)" width="1400" height="658"><i class="sh" style="--m:url(assets/hero/car.webp)"></i></span><b class="flr"></b></a>
   <span class="ill5">Часы и автомобиль — иллюстрации</span></div>
   <div class="chips5"><a class="ch5 a" href="#m-phones-18235"><small>НОВИНКА · IPHONE DUO</small><b>Складной · 7,6″</b></a><a class="ch5 b" href="#m-gpus-63044"><small>ВИДЕОПАМЯТЬ · RTX 5080</small><b>16 ГБ GDDR7</b></a><a class="ch5 c" href="#c-cars"><small>АВТО · С 2020 ГОДА</small><b>${fmtN((M.categories.find(c=>c.slug==='cars')||{}).models||0)} моделей</b></a></div>
  </div></div>
  <div class="stats5"><div><b>${fmtN(nModels)}</b><span>моделей техники</span></div><div><b>${fmtN(tt.brands)}</b><span>брендов</span></div><div><b>${fmtN(Object.keys(MD.ids).length)}</b><span>моделей с фото</span></div><div><b>${fmtN(tt.lines)}</b><span>линеек и поколений</span></div></div>
  </div>
  <div class="mq5" aria-label="Бренды и категории"><div class="r1">${r1}<span aria-hidden="true">${r1}</span></div><div class="r2">${r2}<span aria-hidden="true">${r2}</span></div></div></section>
  <section class="now7" aria-label="Главное сейчас"><div class="in"><div class="nh7"><h2>Главное сейчас</h2><span class="mute">новинки и флагманы по дате выхода</span><a href="#news">Вся лента →</a></div><div class="nr7" id="now7"></div></div></section>
  <section class="hub9" aria-label="Новости, статьи и форум"><div class="in"><div class="hb9">
   <div class="ht9"><h2>Читать</h2><div class="tabs9" role="tablist"><button role="tab" class="on" data-h9="n">Новости</button><button role="tab" data-h9="t">Статьи и советы</button><button role="tab" data-h9="f">Форум <em class="demo8">DEMO</em></button></div><a id="h9all" href="#news">Все новости →</a></div>
   <div class="hg9" id="h9"></div></div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Вся техника</h2><p class="lead">Выберите раздел — внутри модели с 2020 года, бренды, фильтры и сравнение.</p></div><a href="#brands">Все бренды →</a></div>
  <div class="hm6">${homeMosaic(M,fmtN,esc)}</div><p class="ill6">Картинки разделов — иллюстрации, созданные по фото реальной техники. Фото конкретных моделей — на их страницах.</p></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Лента новинок</h2><p class="lead">Что вышло недавно — по дням.</p></div><a href="#news">Вся лента →</a></div><div class="fl7" id="hfeed"></div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Что умеет Smartgesta</h2><p class="lead">Не магазин, а справочник с инструментами: найти, понять, сравнить и следить.</p></div></div>
  <div class="caps">${CAPS.filter(c=>!/источник/i.test(c.t)).map(c=>`<a class="cap" href="${c.h}"${c.ask?` data-ask="${esc(c.ask)}"`:''}><span class="capi">${c.i}</span><b>${c.t}</b><span>${c.d}</span><em>${c.s?'Скоро':'Попробовать →'}</em></a>`).join('')}</div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Новинки и флагманы</h2><p class="lead">Где есть несколько снимков — наведи на фото, чтобы листать. Стрелки внизу карточки переключают поколения прямо на месте.</p></div></div>
  <div class="chips" id="ntabs">${fcats.map((c,i)=>`<button class="chip${i?'':' on'}" data-nc="${c}">${esc(cname(c))}</button>`).join('')}</div><div class="rail cards" id="nrail" style="margin-top:16px"></div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Подбор под задачу</h2><p class="lead">Не знаешь модель — скажи, что важно. Взвесим характеристики и объясним выбор.</p></div><a href="#finder">Все сценарии →</a></div>
  <div class="tasks">${TASKS.map(x=>`<a class="task" href="#f-${x.id}"><b>${esc(x.t)}</b><span>${esc(x.d)}</span></a>`).join('')}</div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Бренды</h2><p class="lead">От Apple и Samsung до Airbus и Caterpillar.</p></div><a href="#brands">Все ${fmtN(tt.brands)} →</a></div><div class="brands">${TOPB.map(b=>{const i=M.brands.indexOf(b);return i<0?'':`<a href="#b-${i}">${esc(b)}</a>`}).join('')}</div></div></section>
  <section class="sec"><div class="in"><div class="sh"><div><h2>Эволюция линейки</h2><p class="lead">Поколение за поколением: что прибавилось, что убавилось. Нажми на любую модель.</p></div></div><div id="lineDemo" class="pc"></div></div></section>
  <section class="sec"><div class="in"><div class="band"><div><h2>Smartgesta Pro</h2><p>3D-модели, HD-иллюстрации, история цен по странам и уведомления о новинках. 4,99 $ в месяц или 39 $ в год.</p></div><a class="btn p" href="#pro">Тарифы</a></div></div></section>`;
  const nrail=async c=>{document.querySelectorAll('[data-nc]').forEach(b=>b.classList.toggle('on',b.dataset.nc===c));$('#nrail').innerHTML='<div class="mute" style="padding:30px">Загружаем…</div>';const C=await getCat(c);
    const withPh=goodPh(c).map(id=>C.rows.find(r=>r[R.id]===id)).filter(Boolean).sort((a,b)=>(b[R.y]||0)-(a[R.y]||0)||b[R.ok]-a[R.ok]).slice(0,14);
    const fresh=(M.featured[c]||[]).filter(f=>hasPh(f[0])).map(f=>C.rows.find(r=>r[R.id]===f[0])).filter(Boolean);
    const list=[...new Map([...withPh,...fresh].map(r=>[r[R.id],r])).values()].slice(0,16);
    $('#nrail').innerHTML=list.map(r=>mcard(c,r,C)).join('')};
  document.querySelectorAll('[data-nc]').forEach(b=>b.onclick=()=>nrail(b.dataset.nc));nrail(fcats[0]);
  const ask=$('#askq');ask.oninput=()=>{const I=parseIntent(ask.value);const p=intentLabel(I);$('#intent').innerHTML=p.length?'Понял так: '+p.map(x=>`<b>${esc(x)}</b>`).join(' '):'';if(ask.value.trim().length>=2&&!p.length){const v=ask.value;ask.value='';$('#intent').innerHTML='';openPal(v)}};
  $('#askf').onsubmit=e=>{e.preventDefault();const I=parseIntent(ask.value);if(I.cat){presetFromIntent(I);location.hash='#c-'+I.cat}else openPal(ask.value)};
  lineDemo();
  (async()=>{FEED=FEED||await getJSON('data/feed.json').catch(()=>[]);
   const dt=d=>new Date(d+'T12:00:00').toLocaleDateString(lang==='ru'?'ru-RU':lang,{day:'numeric',month:'short',year:'numeric'});
   const ph=f=>hasPh(f.i)?`<img data-ci="${f.i}" alt="">`:`<span class="neoph">${neo(f.c)}</span>`;
   const card=f=>`<a class="n7" href="${href(f.c,f.i)}"><span class="p7">${ph(f)}</span><span class="t7"><small>${dt(f.d)} · ${esc(cname(f.c))}</small><b>${esc(f.b)} ${esc(f.n)}</b><i>${f.s.slice(0,2).map(esc).join(' · ')}</i></span></a>`;
   const hn=$('#hubN');if(hn)hn.innerHTML=FEED.slice(0,4).map(f=>`<a class="hr8" href="${href(f.c,f.i)}"><i style="background:#2ee6ff"></i><span><small>${dt(f.d)} · ${esc(cname(f.c))}</small><b>Вышел ${esc(f.b)} ${esc(f.n)}</b></span></a>`).join('');
   const h9=$('#h9');if(h9){
    const CPn=new Set(['phones','tablets','smartwatches','laptops','gpus','cars','motorcycles','cameras','drones','headphones','monitors']);
    const news=FEED.filter(f=>CPn.has(f.c)).slice(0,6);
    const R9={n:()=>news.map(f=>`<a class="c9" href="${href(f.c,f.i)}"><span class="i9">${hasPh(f.i)?`<img data-ci="${f.i}" alt="">`:`<span class="neoph">${neo(f.c)}</span>`}</span><span class="b9"><small>${dt(f.d)} · ${esc(cname(f.c))}</small><b>Вышел ${esc(f.b)} ${esc(f.n)}</b><i>${f.s.slice(0,3).map(esc).join(' · ')}</i></span></a>`).join(''),
     t:()=>TIPS.slice(0,6).map(t=>`<a class="c9" href="#tips"><span class="i9" style="--a:${t.c}"><img src="assets/cut/${t.cut}.webp" alt="" loading="lazy"></span><span class="b9"><small>${esc(t.tag)} · ${esc(t.d)}</small><b>${esc(t.t)}</b><i>${esc(t.b.slice(0,90))}…</i></span></a>`).join(''),
     f:()=>FTH.slice(0,6).map(t=>`<a class="c9" href="#forum"><span class="i9 f9"><b>${t.v}</b><small>полезно</small></span><span class="b9"><small>${esc(t.s)} · ${t.r} ответов${t.ok?' · ✓ решено':''}</small><b>${esc(t.t)}</b><i>${esc(t.m[0])}</i></span></a>`).join('')};
    const AL={n:['#news','Все новости →'],t:['#tips','Все статьи →'],f:['#forum','Весь форум →']};
    const show=k=>{h9.innerHTML=R9[k]();document.querySelectorAll('[data-h9]').forEach(b=>{b.classList.toggle('on',b.dataset.h9===k);b.setAttribute('aria-selected',b.dataset.h9===k)});const a=$('#h9all');a.href=AL[k][0];a.textContent=AL[k][1]};
    document.querySelectorAll('[data-h9]').forEach(b=>b.onclick=()=>show(b.dataset.h9));show('n')}
   const n=$('#now7');if(n){const CP={phones:5,tablets:3,smartwatches:3,laptops:4,gpus:4,cars:4,motorcycles:2,cameras:2,drones:2,headphones:1,monitors:1,'mobile-chips':1,aircraft:2,helicopters:2};
    const BIG=new Set(['Apple','Samsung','Google','Xiaomi','Huawei','OnePlus','Sony','NVIDIA','AMD','Intel','Tesla','BMW','Porsche','Ferrari','Lamborghini','Mercedes-Benz','Toyota','BYD','DJI','Canon','Nikon','Garmin','Microsoft','ASUS','Lenovo','Dell','HP','Honor','OPPO','vivo','Nothing','Ducati','Airbus','Boeing']);
    const now=Date.now(),sc=f=>(CP[f.c]||0)*2+(BIG.has(f.b)?6:0)+(hasPh(f.i)?2:0)-Math.max(0,(now-Date.parse(f.d))/864e5-30)/30;
    const top=FEED.filter(f=>CP[f.c]).map(f=>[sc(f),f]).sort((a,b)=>b[0]-a[0]).slice(0,12).map(x=>x[1]).sort((a,b)=>b.d.localeCompare(a.d));
    n.innerHTML=top.map(card).join('')}
   const el=$('#hfeed');if(el){el.innerHTML=FEED.slice(0,12).map(card).join('')}})();
}
const CUT={phones:'iphone17pro',cars:'temerario',motorcycles:'ducati899',gpus:'rtx50',smartwatches:'watchultra3',cpus:'threadripper','mobile-chips':'applem4',pdas:'treo'};
const TOPB=['Apple','Samsung','Google','Xiaomi','Huawei','HONOR','OnePlus','OPPO','vivo','Sony','Nokia','Motorola','BlackBerry','Vertu','Nothing','Asus','Lenovo','Dell','HP','NVIDIA','AMD','Intel','Toyota','BMW','Mercedes-Benz','Tesla','Porsche','Ferrari','Lamborghini','Volkswagen','Honda','Ducati','Yamaha','Kawasaki','Boeing','Airbus','DJI','Caterpillar'];
async function spotlight(){
  const el=$('#spot');if(!el)return;
  const picks=[];for(const c of ['phones','laptops','cars','gpus','smartwatches','motorcycles','tablets','aircraft'])for(const id of goodPh(c).filter(i=>MD.ids[i][2]>=1).slice(0,1))picks.push([c,id]);
  if(!picks.length){el.innerHTML=`<div class="orbit"><div class="core"><img src="assets/mark.svg" alt=""></div></div>`;return}
  const items=[];for(const[c,id]of picks){const C=await getCat(c).catch(()=>null);const row=C&&C.rows.find(r=>r[R.id]===id);if(row)items.push([c,row,C])}
  let k=0,timer;
  const draw=()=>{const[c,row,C]=items[k],st=cardStats(c,C,row)[0];
    el.innerHTML=`<a class="spc" href="${href(c,row[R.id])}"><img class="bg" alt=""><img class="fg" alt="${esc(bname(row[R.b])+' '+row[R.n])}"><div class="spt"><small>${esc(cname(c))}${row[R.y]?' · '+row[R.y]:''}</small><b>${esc(bname(row[R.b]))} ${esc(row[R.n])}</b>${st?`<span>${esc(sname(st.d))}: ${esc(fmtVal(st.d,st.v))}</span>`:''}</div>${credit(row[R.id])}</a><div class="spd">${items.map((_,i)=>`<button data-sp="${i}" class="${i===k?'on':''}" aria-label="Слайд ${i+1}"></button>`).join('')}</div>`;
    fullSrcs(row[R.id]).then(u=>{if(!u[0])return;el.querySelectorAll('.spc img').forEach(im=>{im.src=u[0];im.onload=()=>im.classList.add('ok')})});
    el.querySelectorAll('[data-sp]').forEach(b=>b.onclick=()=>{k=+b.dataset.sp;draw();restart()})};
  const restart=()=>{clearInterval(timer);timer=setInterval(()=>{if(!document.body.contains(el))return clearInterval(timer);k=(k+1)%items.length;draw()},5000)};
  draw();restart();
}
async function lineDemo(){
  const C=await getCat('phones');const bi=M.brands.indexOf('Samsung');const si=C.stems.indexOf('Galaxy S# Ultra');
  const row=C.rows.filter(r=>r[R.b]===bi&&r[R.st]===si&&r[R.ok]).sort((a,b)=>(b[R.y]||0)-(a[R.y]||0))[0];
  $('#lineDemo').innerHTML=row?`<h3>Samsung Galaxy S Ultra</h3>${lineHTML('phones',C,lineOf(C,row),row[R.id])}`:'';
}

const CAPS=[
 {i:'⌕',t:'Поиск словами',d:'«телефон с батареей от 6000 mAh легче 200 г» — поймём и сразу отфильтруем всю базу',h:'#',ask:'телефон с батареей от 6000 mAh легче 200 г'},
 {i:'◎',t:'Подбор под задачу',d:'Отметь, что важно, — получишь рейтинг с объяснением, почему модель наверху',h:'#f-phones-battery'},
 {i:'⟿',t:'Линейки поколений',d:'Каждая модель на ленте поколений: что прибавилось, что убавилось',h:'#c-phones'},
 {i:'⇄',t:'Честное сравнение',d:'До 4 моделей, шкалы в масштабе, режим «только различия»',h:'#compare'},
 {i:'%',t:'Место среди ровесников',d:'«Экран больше, чем у 86% телефонов своего года» — вместо сухих таблиц',h:'#m-phones-38647'},
 {i:'✓',t:'Каждая цифра с источником',d:'Лицензия, дата, уровень доверия. Спорное — на проверку, а не наугад',h:'#about'},
 {i:'◷',t:'Новинки и слухи',d:'Новые модели каждый день; слухи — только с пометкой, пока не подтвердит производитель',h:'#new'},
 {i:'$',t:'Цены по всему миру',d:'Где купить, цены в разных странах в одной валюте и история цены',h:'#pro',s:1},
];
function atlasMap(){
  const el=$('#amap');if(!el)return;
  const items=M.categories.filter(c=>c.parent&&c.models>0).map(c=>({c,v:Math.pow(c.models,.55)})).sort((a,b)=>b.v-a.v);
  const W=el.clientWidth||600,H=el.clientHeight||460;
  // squarified treemap
  const out=[];const rect={x:0,y:0,w:W,h:H};const total=items.reduce((s,i)=>s+i.v,0);const scale=W*H/total;
  let rest=items.map(i=>({...i,a:i.v*scale}));
  const worst=(row,side)=>{const s=row.reduce((a,b)=>a+b.a,0),mx=Math.max(...row.map(r=>r.a)),mn=Math.min(...row.map(r=>r.a));return Math.max(side*side*mx/(s*s),(s*s)/(side*side*mn))};
  while(rest.length){const side=Math.min(rect.w,rect.h);let row=[rest[0]],i=1;
    while(i<rest.length&&worst([...row,rest[i]],side)<=worst(row,side)){row.push(rest[i]);i++}
    rest=rest.slice(i);const s=row.reduce((a,b)=>a+b.a,0);
    if(rect.w>=rect.h){const w=s/rect.h;let y=rect.y;row.forEach(r=>{const h=r.a/w;out.push({...r,x:rect.x,y,w,h});y+=h});rect.x+=w;rect.w-=w}
    else{const h=s/rect.w;let x=rect.x;row.forEach(r=>{const w=r.a/h;out.push({...r,x,y:rect.y,w,h});x+=w});rect.y+=h;rect.h-=h}}
  el.innerHTML=out.map(o=>{const W2=WORLD[o.c.parent]||WORLD.mobile,ph=goodPh(o.c.slug)[0],big=o.w>110&&o.h>70;
    return `<a role="listitem" class="at${big?'':' sm'}" href="#c-${o.c.slug}" style="left:${o.x/W*100}%;top:${o.y/H*100}%;width:${o.w/W*100}%;height:${o.h/H*100}%;--a:${W2.c};--b:${W2.c2}" title="${esc(cname(o.c.slug))}: ${fmtN(o.c.models)}">${ph&&big?`<img data-ci="${ph}" alt="">`:''}${o.w>=62&&o.h>=30?`<span><b>${esc(cname(o.c.slug))}</b>${o.h>44?`<small>${fmtN(o.c.models)}</small>`:''}</span>`:''}</a>`}).join('');
}
/* ---------- мир ---------- */
async function worldView(w){
  const W=WORLD[w];if(!W)return notFound();
  const subs=M.categories.filter(c=>c.parent===w).sort((a,b)=>b.models-a.models);
  app.innerHTML=`<section class="hero" style="background:radial-gradient(120% 120% at 90% 0,${W.c}aa,var(--navy) 60%,#05071c)"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / ${esc(cname(w))}</div>
  <div style="padding:20px 0 50px"><h1 style="font-size:clamp(32px,5vw,58px);margin:10px 0">${esc(cname(w))}</h1><p class="sub" style="color:#dfe3ff;max-width:640px;margin:0">${esc(W.d)}. ${fmtN(subs.reduce((s,c)=>s+c.models,0))} моделей в ${subs.length} категориях.</p></div></div></section>
  <section class="sec"><div class="in"><div class="cats3">${subs.map(c=>{const h=M.hist[c.slug]||[];const yrs=h.length?`${h[0][0]}–${h[h.length-1][0]}`:'';const ph=goodPh(c.slug).slice(0,3);
   return `<a class="cat3" href="#c-${c.slug}"><div class="cph">${ph.length?ph.map(id=>`<img data-ci="${id}" alt="">`).join(''):`<span class="ci">${icon(W.ico,40,'currentColor')}</span>`}</div><div class="cbd"><h3>${esc(cname(c.slug))}</h3><span>${c.models?`${fmtN(c.models)} моделей${yrs?' · '+yrs:''}`:'Собираем модели'}</span><span class="mute">${(M.topBrands[c.slug]||[]).slice(0,3).map(b=>esc(b[0])).join(' · ')}</span></div></a>`}).join('')}</div></div></section>`;
}

/* ---------- категория ---------- */
function filterRows(cat,C){
  const f=F,ni=k=>C.nums.indexOf(k);
  const q=norm(f.q||'');
  return C.rows.filter(r=>{
    if(f.ok&&!r[R.ok])return false;if(f.ph&&!hasPh(r[R.id]))return false;
    if(f.brands.size&&!f.brands.has(r[R.b]))return false;
    if(f.year[0]&&(!r[R.y]||r[R.y]<f.year[0]))return false;
    if(f.year[1]&&(!r[R.y]||r[R.y]>f.year[1]))return false;
    if(f.facet&&r[R.f]!==f.facet)return false;
    for(const k in f.rng){const j=ni(k);if(j<0)continue;const[a,b]=f.rng[k],v=r[R.N+j];if(a==null&&b==null)continue;if(typeof v!=='number')return false;if(a!=null&&v<a)return false;if(b!=null&&v>b)return false}
    if(q&&!norm(bname(r[R.b])+' '+r[R.n]).includes(q))return false;
    return true});
}
async function catView(cat){
  const cm=catM(cat);if(!cm||!cm.models){return emptyCat(cat)}
  app.innerHTML=`<section class="load"><div class="in">Загружаем все ${fmtN(cm.models)} моделей категории…</div></section>`;
  const C=await getCat(cat);
  if(!F||F.cat!==cat)F={cat,brands:new Set(),rng:{},year:[null,null],facet:null,ok:cm.ready>cm.models*0.5,sort:'new',q:'',lim:48,view:'grid'};
  const defs=M.specs[cat]||[],ndefs=C.nums.map(k=>defs.find(d=>d.key===k));
  const bc=new Map();C.rows.forEach(r=>bc.set(r[R.b],(bc.get(r[R.b])||0)+1));const brands=[...bc].sort((a,b)=>b[1]-a[1]);
  const fc=new Map();C.rows.forEach(r=>r[R.f]&&fc.set(r[R.f],(fc.get(r[R.f])||0)+1));
  const hist=(M.hist[cat]||[]).filter(([y])=>y>=1990);const hmax=Math.max(1,...hist.map(h=>h[1]));
  const rngInfo=ndefs.map((d,j)=>{const v=C.rows.map(r=>r[R.N+j]).filter(x=>typeof x==='number').sort((a,b)=>a-b);return v.length>20?{d,j,lo:v[Math.floor(v.length*.01)],hi:v[Math.floor(v.length*.99)]}:null}).filter(Boolean);
  const W=WORLD[cm.parent]||WORLD.mobile;
  app.innerHTML=`<section class="hero" style="background:radial-gradient(120% 140% at 95% 0,${W.c}99,var(--navy) 55%,#05071c)"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / <a href="#w-${cm.parent}">${esc(cname(cm.parent))}</a> / ${esc(cname(cat))}</div>
  <div class="chead"><div><h1>${esc(cname(cat))}</h1><p style="color:#dfe3ff;margin:0">${fmtN(cm.models)} моделей от ${fmtN(bc.size)} брендов${cm.ready?` · ${fmtN(cm.ready)} с характеристиками`:''}</p>
   <div class="chips" style="margin-top:16px">${C.nums.length>=3?`<a class="btn ghost" href="#f-${cat}">Подобрать под задачу</a>`:''}<button class="btn ghost" data-ask="${esc(cname(cat).toLowerCase())} ">Спросить словами</button></div></div>
   ${hist.length>3?`<div><div style="font-size:13px;color:#aeb5e6;margin-bottom:6px">Модели по годам — нажми на год</div><div class="yh">${hist.map(([y,n])=>`<button data-yr="${y}" style="height:${Math.max(2,n/hmax*100)}%" title="${y}: ${n}" aria-label="${y}: ${n} моделей" class="${F.year[0]===y&&F.year[1]===y?'on':''}"></button>`).join('')}</div><div class="yhl"><span>${hist[0][0]}</span><span>${hist[hist.length-1][0]}</span></div></div>`:''}
  </div></div></section>
  <div class="in">${cm.ready?'':`<div class="note warn" style="margin-top:22px">Характеристики этой категории сейчас загружаются из официальных источников. Пока здесь названия, годы и фото.</div>`}
  <div class="lay"><aside class="flt fold" aria-label="Фильтры"><button class="ftg" type="button" onclick="this.parentNode.classList.toggle('fold');this.textContent=this.parentNode.classList.contains('fold')?'Фильтры ▾':'Скрыть фильтры ▴'">Фильтры ▾</button>
   <div class="fb"><input type="search" id="fq" placeholder="Искать в категории" value="${esc(F.q)}" aria-label="Искать в категории"></div>
   ${cm.ready?`<div class="fb tg"><span>Только с характеристиками</span><input type="checkbox" class="sw" id="fok" ${F.ok?'checked':''} aria-label="Только с проверенными данными"></div>`:''}
   <div class="fb tg"><span>Только с фото</span><input type="checkbox" class="sw" id="fph" ${F.ph?'checked':''} aria-label="Только с фото"></div>
   <div class="fb"><h4>Бренд · ${fmtN(bc.size)}</h4><input type="search" id="fbq" placeholder="Найти бренд" aria-label="Найти бренд"><div id="fbl" style="max-height:340px;overflow:auto;margin-top:6px"></div></div>
   ${fc.size?`<div class="fb"><h4>${esc(sname(defs.find(d=>d.key===C.facet)||{ru:'Тип'}))}</h4><div class="chips">${[...fc].sort((a,b)=>b[1]-a[1]).slice(0,8).map(([v,n])=>`<button class="chip${F.facet===v?' on':''}" data-fc="${esc(v)}">${esc(v)} <span class="mute">${fmtN(n)}</span></button>`).join('')}</div></div>`:''}
   <div class="fb"><h4>Год выхода</h4><div class="mm"><input type="number" id="fy0" placeholder="от" value="${F.year[0]??''}" aria-label="Год от"><input type="number" id="fy1" placeholder="до" value="${F.year[1]??''}" aria-label="Год до"></div></div>
   ${rngInfo.map(r=>`<div class="fb"><h4>${esc(sname(r.d))}${r.d.unit?`, ${esc(fmtVal(r.d,1).replace(/^1\s?/,''))}`:''}</h4><div class="mm"><input type="number" step="any" data-rk="${r.d.key}" data-i="0" placeholder="от ${esc(+r.lo.toFixed(2))}" value="${F.rng[r.d.key]?.[0]??''}" aria-label="${esc(sname(r.d))} от"><input type="number" step="any" data-rk="${r.d.key}" data-i="1" placeholder="до ${esc(+r.hi.toFixed(2))}" value="${F.rng[r.d.key]?.[1]??''}" aria-label="${esc(sname(r.d))} до"></div></div>`).join('')}
   <button class="btn" id="freset">Сбросить фильтры</button>
  </aside><div>
   <div class="tb"><select id="fsort" aria-label="Сортировка"><option value="new">Сначала новые</option><option value="photo">Сначала с фото</option><option value="old">Сначала старые</option><option value="name">По названию</option>${rngInfo.map(r=>`<option value="spec:${r.d.key}">${esc(sname(r.d))}: ${LOWER.has(r.d.key)?'меньше':'больше'}</option>`).join('')}</select>
   <div class="seg"><button id="vg" class="${F.view==='grid'?'on':''}">Плитки</button><button id="vl" class="${F.view==='list'?'on':''}">Список</button></div><b id="fcnt"></b></div>
   <div class="bch8" id="bch8" aria-label="Бренды"></div>
   <div class="chips" id="factive" style="margin-bottom:14px"></div>
   <div id="fres"></div><div class="more"><button class="btn" id="fmore">Показать ещё</button></div>
  </div></div></div>`;
  const drawBrands=()=>{const q=norm($('#fbq').value);const list=brands.filter(([b])=>!q||norm(bname(b)).includes(q));
    $('#fbl').innerHTML=list.map(([b,n])=>`<label><input type="checkbox" data-fb="${b}" ${F.brands.has(b)?'checked':''}>${esc(bname(b))}<small>${fmtN(n)}</small></label>`).join('');
    $('#fbl').querySelectorAll('[data-fb]').forEach(i=>i.onchange=()=>{i.checked?F.brands.add(+i.dataset.fb):F.brands.delete(+i.dataset.fb);F.lim=48;draw()})};
  const draw=()=>{
    let list=filterRows(cat,C);const s=F.sort;
    if(s.startsWith('spec:')){const k=s.slice(5),j=C.nums.indexOf(k),lo=LOWER.has(k);list.sort((a,b)=>{const x=a[R.N+j],y=b[R.N+j];if(x==null)return 1;if(y==null)return -1;return lo?x-y:y-x})}
    else if(s==='name')list.sort((a,b)=>(bname(a[R.b])+a[R.n]).localeCompare(bname(b[R.b])+b[R.n]));
    else if(s==='photo')list.sort((a,b)=>hasPh(b[R.id])-hasPh(a[R.id])||(b[R.y]||0)-(a[R.y]||0)||b[R.ok]-a[R.ok]||b[R.id]-a[R.id]);
    else{const rk=r=>REL[r[R.id]]||((r[R.y]||0)*100+6);list.sort((a,b)=>s==='old'?rk(a)-rk(b):rk(b)-rk(a)||TIER(b[R.n])-TIER(a[R.n])||b[R.ok]-a[R.ok]||b[R.id]-a[R.id])}
    $('#fcnt').textContent=`${fmtN(list.length)} ${list.length===1?'модель':'моделей'}`;
    $('#fres').className=F.view==='list'?'rows':'mgrid';
    $('#fres').innerHTML=list.slice(0,F.lim).map(r=>mcard(cat,r,C)).join('')||`<div class="note">Ничего не подходит. Ослабь фильтры${F.ok?' или выключи «Только проверенные»':''}.</div>`;
    $('#fmore').style.display=list.length>F.lim?'':'none';
    const act=[];F.brands.forEach(b=>act.push([`${bname(b)}`,()=>F.brands.delete(b)]));try{drawBch()}catch(e){}
    if(F.facet)act.push([F.facet,()=>F.facet=null]);
    if(F.year[0]||F.year[1])act.push([`годы ${F.year[0]||'…'}–${F.year[1]||'…'}`,()=>F.year=[null,null]]);
    for(const k in F.rng){const[a,b]=F.rng[k];if(a==null&&b==null)continue;const d=defs.find(x=>x.key===k);if(d)act.push([`${sname(d)} ${a!=null?'от '+fmtVal(d,a):''} ${b!=null?'до '+fmtVal(d,b):''}`,()=>delete F.rng[k]])}
    if(F.q)act.push([`«${F.q}»`,()=>F.q='']);
    $('#factive').innerHTML=act.map((a,i)=>`<button class="chip on" data-x="${i}">${esc(a[0])} ✕</button>`).join('');
    $('#factive').querySelectorAll('[data-x]').forEach(b=>b.onclick=()=>{act[+b.dataset.x][1]();catView(cat)});
  };
  const drawBch=()=>{const PRI=['Apple','Samsung','Google','Xiaomi','HONOR','OnePlus','Huawei','vivo','OPPO','realme','Motorola','Nothing','Sony','Lenovo','ASUS','Dell','HP','Toyota','BMW','Mercedes-Benz','Tesla'];const pr=b=>{const i=PRI.findIndex(x=>x.toLowerCase()===bname(b).toLowerCase());return i<0?99:i};const top=[...brands].sort((a,b)=>pr(a[0])-pr(b[0])||b[1]-a[1]).slice(0,16);$('#bch8').innerHTML=`<button class="${F.brands.size?'':'on'}" data-bc="all">Все бренды</button>`+top.map(([b,n])=>`<button class="${F.brands.has(b)?'on':''}" data-bc="${b}">${esc(bname(b))}<small>${fmtN(n)}</small></button>`).join('')+`<button data-bc="more">Ещё ${fmtN(Math.max(0,brands.length-16))} →</button>`;
   $('#bch8').querySelectorAll('[data-bc]').forEach(x=>x.onclick=()=>{const v=x.dataset.bc;if(v==='all')F.brands.clear();else if(v==='more'){const f=app.querySelector('.flt');f.classList.remove('fold');f.querySelector('.ftg').textContent='Скрыть фильтры ▴';$('#fbq').focus();f.scrollIntoView({behavior:'smooth',block:'start'});return}else{const b=+v;F.brands.has(b)?F.brands.delete(b):F.brands.add(b)}F.lim=48;drawBch();drawBrands();draw()})};
  drawBrands();drawBch();$('#fbq').oninput=drawBrands;
  $('#fsort').value=F.sort;$('#fsort').onchange=e=>{F.sort=e.target.value;draw()};
  $('#fq').oninput=e=>{F.q=e.target.value;F.lim=48;draw()};
  if($('#fok'))$('#fok').onchange=e=>{F.ok=e.target.checked;draw()};$('#fph').onchange=e=>{F.ph=e.target.checked;F.lim=48;draw()};
  $('#fy0').onchange=e=>{F.year[0]=e.target.value?+e.target.value:null;draw()};$('#fy1').onchange=e=>{F.year[1]=e.target.value?+e.target.value:null;draw()};
  app.querySelectorAll('[data-rk]').forEach(i=>i.onchange=()=>{const k=i.dataset.rk;F.rng[k]=F.rng[k]||[null,null];F.rng[k][+i.dataset.i]=i.value===''?null:+i.value;F.lim=48;draw()});
  app.querySelectorAll('[data-fc]').forEach(b=>b.onclick=()=>{F.facet=F.facet===b.dataset.fc?null:b.dataset.fc;app.querySelectorAll('[data-fc]').forEach(x=>x.classList.toggle('on',x.dataset.fc===F.facet));draw()});
  app.querySelectorAll('[data-yr]').forEach(b=>b.onclick=()=>{const y=+b.dataset.yr;F.year=F.year[0]===y&&F.year[1]===y?[null,null]:[y,y];$('#fy0').value=F.year[0]??'';$('#fy1').value=F.year[1]??'';app.querySelectorAll('[data-yr]').forEach(x=>x.classList.toggle('on',+x.dataset.yr===F.year[0]&&F.year[0]===F.year[1]));draw()});
  $('#freset').onclick=()=>{F=null;catView(cat)};
  $('#fmore').onclick=()=>{F.lim+=48;draw()};
  $('#vg').onclick=()=>{F.view='grid';$('#vg').classList.add('on');$('#vl').classList.remove('on');draw()};
  $('#vl').onclick=()=>{F.view='list';$('#vl').classList.add('on');$('#vg').classList.remove('on');draw()};
  draw();
}
function emptyCat(cat){
  const cm=catM(cat);if(!cm)return notFound();
  app.innerHTML=`<section class="hero"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / ${cm.parent?`<a href="#w-${cm.parent}">${esc(cname(cm.parent))}</a> / `:''}${esc(cname(cat))}</div><div style="padding:24px 0 50px"><h1 style="font-size:clamp(30px,4vw,50px)">${esc(cname(cat))}</h1></div></div></section>
  <div class="in"><div class="note warn" style="margin-top:22px">Категория в справочнике есть, но модели в неё ещё не загружены. Источники для неё подключаются на этапе 2. Пустую страницу мы не показываем поисковикам.</div></div>`;
}

/* ---------- линейка ---------- */
function lineNum(n){const m=String(n).match(/\d+/);return m?+m[0]:0}
function lineHTML(cat,C,rows,curId){
  let i=rows.findIndex(r=>r[R.id]===curId);if(i<0)i=rows.length-1;
  const from=Math.max(0,Math.min(i-5,rows.length-10));rows=rows.slice(from,from+10);
  const defs=M.specs[cat]||[];
  const js=C.nums.map((k,j)=>j).filter(j=>rows.filter(r=>typeof r[R.N+j]==='number').length>=Math.min(3,rows.length)).slice(0,2);
  return `<div class="line">${rows.map((r,k)=>{const prev=rows[k-1];
    const ds=js.map(j=>{const d=defs.find(x=>x.key===C.nums[j]),v=r[R.N+j];if(typeof v!=='number')return'';const pv=prev?prev[R.N+j]:null;let delta='';
      if(typeof pv==='number'&&pv!==v){const diff=v-pv,good=LOWER.has(d.key)?diff<0:diff>0;delta=` <span class="${NEUTRAL.has(d.key)?'nt':good?'up':'dn'}">${diff>0?'+':'−'}${esc(fmtVal(d,Math.abs(diff)))}</span>`}
      return `<div class="d">${esc(sname(d))}: <b>${esc(fmtVal(d,v))}</b>${delta}</div>`}).join('');
    return `<div class="ln${r[R.id]===curId?' cur':''}"><a class="lnp" href="${href(cat,r[R.id])}">${thumb(cat,r[R.id],bname(r[R.b]),r[R.n])}</a><a href="${href(cat,r[R.id])}">${esc(r[R.n])}</a><small>${r[R.y]||''}</small>${ds}</div>`}).join('')}</div>`;
}

/* ---------- паспорт модели ---------- */
async function modelView(cat,id){
  id=+id;app.innerHTML=`<section class="load"><div class="in">Открываем паспорт модели…</div></section>`;
  const C=await getCat(cat);const row=C.rows.find(r=>r[R.id]===id);if(!row)return notFound();
  const D=(await getShard(cat,row[R.sh]))[id]||{s:{}};
  const defs=M.specs[cat]||[],brand=bname(row[R.b]),y=row[R.y];
  const era=eraRows(C,y),eraL=eraLabel(era,y);
  const ranked=cardStats(cat,C,row).filter(x=>x.p!==null);
  const strong=[...ranked].filter(x=>x.p>=70).sort((a,b)=>b.p-a.p).slice(0,3),weak=[...ranked].filter(x=>x.p<=30).sort((a,b)=>a.p-b.p).slice(0,3);
  const word=(x,good)=>{const w=BETTER[x.k]||['больше','меньше'];return good?`${w[0]}, чем у ${x.p}%`:`${w[1]}, чем у ${100-x.p}%`};
  const big=ranked.slice(0,4);
  const have=defs.filter(d=>D.s[d.key]).sort((a,b)=>GORD.indexOf(a.grp)-GORD.indexOf(b.grp));
  const groups={};have.forEach(d=>(groups[d.grp]=groups[d.grp]||[]).push(d));
  const line=lineOf(C,row),li=line.findIndex(r=>r[R.id]===id),prev=line[li-1],next=line[li+1];
  const rng=C.nums.map((k,j)=>{const v=era.map(r=>r[R.N+j]).filter(x=>typeof x==='number');return v.length?[Math.min(...v),Math.max(...v)]:null});
  const riv=row[R.ok]?era.filter(r=>r[R.b]!==row[R.b]&&r[R.ok]&&r[R.id]!==id).map(r=>{let s=0,n=0;C.nums.forEach((k,j)=>{const a=row[R.N+j],b=r[R.N+j];if(typeof a==='number'&&typeof b==='number'&&rng[j]&&rng[j][1]>rng[j][0]){s+=Math.abs(a-b)/(rng[j][1]-rng[j][0]);n++}});return [n>=2?s/n-(hasPh(r[R.id])?.02:0):9,r]}).sort((a,b)=>a[0]-b[0]).slice(0,8).map(x=>x[1]):[];
  const inC=cmp.some(x=>x.id===id),inS=saved.some(x=>x.id===id);
  const vu=[...new Set(D.v||[])];
  const srcN={apple:'Apple (официальные характеристики)',samsung:'Samsung Mobile Press (официальные характеристики)',techapi:'TechAPI',vehiclesdb:'VehiclesDB','excel-gpt':'Подсказки (не публикуются)'};
  const imgs=await fullSrcs(id);
  app.innerHTML=`<section class="hero"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / <a href="#w-${catM(cat).parent}">${esc(cname(catM(cat).parent))}</a> / <a href="#c-${cat}">${esc(cname(cat))}</a> / <a href="#b-${row[R.b]}">${esc(brand)}</a></div>
  <div class="mhero"><div><div class="show3" id="show3"></div>${PRESS[id]&&Object.keys(PRESS[id].c).length>1?`<div class="sw8" aria-label="Цвета"><small>Цвета · ${Object.keys(PRESS[id].c).length}</small>${Object.entries(PRESS[id].c).map(([k,v])=>`<button data-col="${k}" class="${(PCOL[id]||Object.keys(PRESS[id].c)[0])===k?'on':''}" style="--sw:${v.h}" title="${esc(v.n||'')}" aria-label="Цвет ${esc(v.n||k)}"></button>`).join('')}</div>`:''}</div><div class="mtitle">
   <a href="#b-${row[R.b]}" style="color:var(--cy);text-decoration:none;font-weight:600">${esc(brand)}</a>
   <h1>${esc(row[R.n])}</h1><div class="sub">${esc(cname(cat))}${y?' · '+y:''}${D.nv>1?` · ${D.nv} модификаций`:''}</div>
   <div class="badges">${have.length?`<span class="badge">${have.length} характеристик</span>`:''}${hasPh(id)?`<span class="badge">${((OWN[id]||[]).length+(PRESS[id]?Object.values(PRESS[id].c).reduce((a,c)=>a+c.i.length,0):((MD.ids[id]||[])[2]||0)))||1} фото</span>`:''}${D.nv>1?`<span class="badge">${D.nv} модификаций</span>`:''}</div>
   ${line.length>1?`<div class="gennav">${prev?`<a href="${href(cat,prev[R.id])}">‹ ${esc(prev[R.n])}</a>`:'<span></span>'}<span>${li+1} из ${line.length} в линейке</span>${next?`<a href="${href(cat,next[R.id])}">${esc(next[R.n])} ›</a>`:'<span></span>'}</div>`:''}
   ${big.length?`<div class="big4">${big.map(x=>`<div><small>${esc(sname(x.d))}</small><b>${esc(fmtVal(x.d,x.v))}</b><small>${esc(word(x,true))} ${gen(cat)} ${eraL}</small><div class="meter${x.p>=80?' hi':''}"><i style="width:${Math.max(3,x.p)}%"></i></div></div>`).join('')}</div>`:''}
   ${vu.length>1?`<div class="vchips">${vu.slice(0,6).map(v=>`<span>${esc(v)}</span>`).join('')}${D.nv>6?`<span>ещё ${D.nv-6}</span>`:''}</div>`:''}
   <div class="chips">${row[R.ok]?`<button class="btn c" data-cmp="${cat}|${id}">${inC?'✓ В сравнении':'+ Сравнить'}</button>`:''}${prev&&row[R.ok]&&prev[R.ok]?`<button class="btn ghost" id="vsprev">Сравнить с ${esc(prev[R.n])}</button>`:''}<button class="btn ghost${inS?' on':''}" data-save="${cat}|${id}">♥ В мой список</button><button class="btn p" id="price8">◈ Цены</button><button class="btn ghost" id="watch">🔔 Следить за ценой</button></div>
  </div></div></div></section>
  <nav class="subnav" aria-label="Разделы паспорта"><div class="in"><a href="#" data-go="ov">Обзор</a>${prev&&row[R.ok]&&prev[R.ok]?'<a href="#" data-go="nw">Что нового</a>':''}<a href="#" data-go="sp">Характеристики</a>${line.length>=3?'<a href="#" data-go="ln">Линейка</a>':''}${riv.length?'<a href="#" data-go="rv">Соперники</a>':''}<a href="#" data-go="buy">Где купить</a><a href="#" data-go="src">Источники</a></div></nav>
  <div class="in">
  <section class="sec" id="ov"><h2>Коротко о модели</h2><p class="lead">Сравниваем с ${gen(cat)} ${eraL} в нашей базе (${fmtN(era.length)} ${plural(era.length,'модель','модели','моделей')}).</p>
  ${ranked.length?`<div class="sw2"><div class="pc plus"><h3>Сильные стороны</h3><ul>${strong.map(x=>`<li><i>+</i><span><b>${esc(sname(x.d))}: ${esc(fmtVal(x.d,x.v))}</b> — ${esc(word(x,true))} ${gen(cat)}</span></li>`).join('')||'<li class="mute">Явных преимуществ среди ровесников нет: модель в середине по всем показателям.</li>'}</ul></div>
  <div class="pc minus"><h3>Слабые места</h3><ul>${weak.map(x=>`<li><i>−</i><span><b>${esc(sname(x.d))}: ${esc(fmtVal(x.d,x.v))}</b> — ${esc(word(x,false))} ${gen(cat)}</span></li>`).join('')||'<li class="mute">Заметных слабых мест среди ровесников нет.</li>'}</ul></div></div>`:`<div class="note">${row[R.ok]?'Для сравнения с ровесниками пока мало числовых данных.':'Пока есть название и год. Характеристики появятся после сверки с официальными источниками — непроверенные цифры мы не показываем.'}</div>`}
  </section>
  ${prev&&row[R.ok]&&prev[R.ok]?`<section class="sec" id="nw"><h2>Что нового по сравнению с ${esc(prev[R.n])}</h2><div class="nw8">${whatsNew(cat,C,row,prev)}</div></section>`:''}
  ${have.length?`<section class="sec" id="sp"></section>`:''}
  ${line.length>=3?`<section class="sec" id="ln"><h2>Линейка ${esc(brand)} ${esc(C.stems[row[R.st]].replace('#','…'))}</h2><p class="lead">Все поколения подряд. Зелёным — что стало лучше, оранжевым — что ухудшилось. Нажми на модель, чтобы перейти.</p><div class="pc">${lineHTML(cat,C,line,id)}</div></section>`:''}
  ${riv.length?`<section class="sec" id="rv"><h2>Соперники</h2><p class="lead">Модели других брендов тех же лет с самыми похожими характеристиками.</p><div class="rail cards">${riv.map(r=>mcard(cat,r,C)).join('')}</div></section>`:''}
  <section class="sec" id="buy"><h2>Где купить</h2><div class="buy" id="buy9"><p class="mute" style="margin:0">Загружаем цены…</p></div></section>
  <section class="sec" id="src"><h2>Источники и лицензии</h2><div class="pc"><p style="margin:0">Характеристики: ${esc((D.src||[]).map(x=>srcN[x]||x).join(', ')||'—')} (${esc((D.lic||[]).join(', ')||'—')}). Каждое значение хранит ссылку, дату получения и уровень доверия от A (производитель) до E (подсказка). ${hasPh(id)?phSrc(id):'Фото этой модели пока нет: мы ставим только снимки со свободной лицензией или из пресс-китов.'}</p></div></section>
  </div>`;
  const pspec=[...big.map(x=>[sname(x.d),fmtVal(x.d,x.v),x.d.grp||'general']),...have.filter(d=>!big.some(x=>x.d.key===d.key)&&['text','string'].includes(d.type)&&!['manufacturer','country','brand'].includes(d.key)).slice(0,2).map(d=>[sname(d),String((D.s[d.key]||[])[0]??'').slice(0,28),d.grp])].filter(x=>x[1]).slice(0,4);
  document.querySelectorAll('[data-col]').forEach(b=>b.addEventListener('click',async()=>{PCOL[id]=b.dataset.col;document.querySelectorAll('[data-col]').forEach(x=>x.classList.toggle('on',x===b));const im=await fullSrcs(id);showroom(cat,id,brand,row[R.n],im,{specs:pspec,y,w:WORLD[catM(cat).parent]||WORLD.mobile,photos:1})}));
  document.getElementById('price8')?.addEventListener('click',()=>document.getElementById('buy')?.scrollIntoView({behavior:'smooth'}));setTimeout(()=>geoHint(),2500);
  showroom(cat,id,brand,row[R.n],imgs,{cut:CUTM[id],specs:pspec,y,w:WORLD[catM(cat).parent]||WORLD.mobile});buyUI(id,brand,row[R.n]);if(have.length)specsUI(cat,C,row,D,groups,eraL);
  app.querySelectorAll('[data-go]').forEach(a=>a.onclick=e=>{e.preventDefault();document.getElementById(a.dataset.go)?.scrollIntoView({behavior:'smooth'})});
  watchBtn(id,brand+' '+row[R.n]);
  const vp=$('#vsprev');if(vp)vp.onclick=()=>{cmp=[{cat,id:prev[R.id],name:prev[R.n],brand},{cat,id,name:row[R.n],brand}];upd();location.hash='#compare'};
}
const CUTM={63044:'rtx50',18228:'iphone17pro',64613:'tourbillon',3051:'temerario',5358:'cybertruck',1628:'sf90',38969:'s26',18214:'iphone',63013:'rtx',46898:'watchultra3',48032:'mbp',48017:'mba',5360:'tesla',4604:'polestar',5470:'lc',6566:'s1000rr',6506:'gs'};
const PIC={display:'<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M10 18h4"/>',battery:'<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 10v4M6 10v4M9 10v4"/>',memory:'<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',performance:'<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',body:'<path d="M4 20h16M6 20l2-12h8l2 12M9 8a3 3 0 0 1 6 0"/>',power:'<path d="M12 2v10M6 6a8 8 0 1 0 12 0"/>',software:'<path d="M4 5h16v14H4zM8 9l3 3-3 3M13 15h3"/>',general:'<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>'};
function posterHTML(brand,name,cat,P){const W=P.w;return `<div class="poster5" style="--a:${W.c};--b:${W.c2}"><div class="p5t"><small>${esc(brand)}</small><h3>${esc(name)}</h3><span>${esc(cname(cat))}${P.y?' · '+P.y:''}</span></div>
<ul class="p5s">${P.specs.map(([l,v,g])=>`<li><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">${PIC[g]||PIC.general}</svg></i><span><b>${esc(v)}</b><small>${esc(l)}</small></span></li>`).join('')}</ul>
<div class="p5st"><div class="pod"></div><img src="assets/cut/${P.cut}.webp" alt="${esc(brand+' '+name)}"></div><span class="p5n">Снимок: Wikimedia Commons · фон и оформление Smartgesta</span></div>`}

/* ---------- Где купить: только проверенные цены (магазин, страна, ссылка, дата проверки). Старше 3 суток — не показываем. ---------- */
let PRICES=null,RATES=null;
const CTRY={KZ:'Казахстан',RU:'Россия',US:'США',GB:'Великобритания',DE:'Германия',FR:'Франция',IT:'Италия',ES:'Испания',NL:'Нидерланды',BE:'Бельгия',AT:'Австрия',CH:'Швейцария',SE:'Швеция',PL:'Польша',IE:'Ирландия',PT:'Португалия',DK:'Дания',NO:'Норвегия',FI:'Финляндия',CZ:'Чехия',TR:'Турция',AE:'ОАЭ',SA:'Саудовская Аравия',IN:'Индия',JP:'Япония',KR:'Южная Корея',SG:'Сингапур',AU:'Австралия',NZ:'Новая Зеландия',HK:'Гонконг',TW:'Тайвань',MY:'Малайзия',TH:'Таиланд',MX:'Мексика',BR:'Бразилия',CL:'Чили',CA:'Канада',CN:'Китай'};
const TZC={'Asia/Almaty':'KZ','Asia/Qostanay':'KZ','Asia/Aqtobe':'KZ','Asia/Aqtau':'KZ','Asia/Oral':'KZ','Asia/Atyrau':'KZ','Asia/Qyzylorda':'KZ','Europe/Moscow':'RU','Asia/Yekaterinburg':'RU','Asia/Novosibirsk':'RU','Asia/Vladivostok':'RU','Europe/London':'GB','Europe/Berlin':'DE','Europe/Paris':'FR','Asia/Kolkata':'IN','Asia/Tokyo':'JP','Asia/Seoul':'KR','Asia/Dubai':'AE','Asia/Singapore':'SG','Australia/Sydney':'AU','Europe/Istanbul':'TR','Europe/Warsaw':'PL','Europe/Madrid':'ES','Europe/Rome':'IT','Europe/Amsterdam':'NL'};
function myCountry(){if(typeof geo!=='undefined'&&geo.c)return geo.c;try{const v=localStorage.getItem('sg-cc');if(v)return v}catch(e){}const tz=Intl.DateTimeFormat().resolvedOptions().timeZone||'';if(TZC[tz])return TZC[tz];if(tz.startsWith('America/'))return'US';const l=(navigator.language||'').split('-')[1];return l&&CTRY[l]?l:'US'}
const RGN=(()=>{try{return new Intl.DisplayNames(['ru'],{type:'region'})}catch(e){return null}})();
const cN=c=>CTRY[c]||(RGN&&RGN.of(c))||c;
const CURC={VN:'VND',ID:'IDR',PH:'PHP',UA:'UAH',UZ:'UZS',KG:'KGS',BY:'BYN',AM:'AMD',GE:'GEL',AZ:'AZN',IL:'ILS',EG:'EGP',ZA:'ZAR',AR:'ARS',CO:'COP',PE:'PEN',HU:'HUF',RO:'RON',BG:'BGN',KZ:'KZT',RU:'RUB',US:'USD',GB:'GBP',IN:'INR',JP:'JPY',KR:'KRW',AE:'AED',SA:'SAR',SG:'SGD',AU:'AUD',NZ:'NZD',HK:'HKD',TW:'TWD',MY:'MYR',TH:'THB',MX:'MXN',BR:'BRL',CL:'CLP',CA:'CAD',CN:'CNY',CH:'CHF',SE:'SEK',PL:'PLN',DK:'DKK',NO:'NOK',CZ:'CZK',TR:'TRY'};
const myCur=cc=>CURC[cc]||'EUR';
const ruDate=d=>{const t=Date.parse(d);return isNaN(t)?d:new Date(t).toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric'})};
const fmtP=(v,c)=>{try{return new Intl.NumberFormat('ru-RU',{style:'currency',currency:c,currencyDisplay:'narrowSymbol',maximumFractionDigits:(v>=1000||['JPY','KRW','KZT','CLP','VND','IDR','UZS'].includes(c))?0:2}).format(v)}catch(e){return Math.round(v)+' '+c}};
const conv=(v,from,to)=>{if(!RATES||!RATES.r||from===to)return from===to?v:null;const a=RATES.r[from],b=RATES.r[to];return a&&b?v/a*b:null};
const ageH=t=>(Date.now()-Date.parse(t))/36e5;
const CONDN={new:'Новые',refurb:'Восстановленные',used:'Б/у'};

/* Следить за ценой: список хранится в браузере; при следующем заходе показываем, как изменилась минимальная цена в вашей стране */
function watchBtn(id,title){const b=$('#watch');if(!b)return;const W=store.get('sg-watch',{});const on=!!W[id];b.classList.toggle('on',on);b.textContent=on?'✓ Слежу за ценой':'🔔 Следить за ценой';
 b.onclick=async()=>{const W=store.get('sg-watch',{});if(W[id]){delete W[id];store.set('sg-watch',W);toast('Больше не следим за ценой');}else{const m=await minPrice(id);W[id]={t:title,cc:myCountry(),p:m?m.p:null,cur:m?m.cur:null,at:Date.now()};store.set('sg-watch',W);toast(m?`Следим за ценой. Сейчас от ${fmtP(m.p,m.cur)} — покажем, если изменится`:'Следим за ценой. Как только появится проверенная цена в вашей стране — покажем здесь и в «Моём списке»')}watchBtn(id,title)}}
async function minPrice(id){if(!PRICES){[PRICES,RATES]=await Promise.all([getJSON('data/prices.json').catch(()=>({})),getJSON('data/rates.json').catch(()=>null)])}
 const cc=myCountry();const L=(PRICES[id]||[]).filter(o=>o.cc===cc&&o.cond==='new'&&ageH(o.t)<336).sort((a,b)=>a.p-b.p);return L[0]||null}
async function buyUI(id,brand,name){const el=$('#buy9');if(!el)return;
 if(!PRICES){[PRICES,RATES]=await Promise.all([getJSON('data/prices.json').catch(()=>({})),getJSON('data/rates.json').catch(()=>null)])}
 const all=(PRICES[id]||[]).filter(o=>ageH(o.t)<336);let cc=myCountry(),cond='new';
 const Wt=store.get('sg-watch',{})[id];let wmsg='';if(Wt){const m=all.filter(o=>o.cc===Wt.cc&&o.cond==='new').sort((a,b)=>a.p-b.p)[0];if(m&&Wt.p&&m.cur===Wt.cur&&Math.abs(m.p-Wt.p)>=1)wmsg=`<div class="wm9 ${m.p<Wt.p?'dn':'up'}">🔔 Цена ${m.p<Wt.p?'снизилась':'выросла'}: было ${fmtP(Wt.p,Wt.cur)}, сейчас ${fmtP(m.p,m.cur)} (${esc(m.s)})</div>`;else if(m&&!Wt.p){Wt.p=m.p;Wt.cur=m.cur;const W=store.get('sg-watch',{});W[id]=Wt;store.set('sg-watch',W)}}
 const draw=()=>{const ccs=[...new Set(all.map(o=>o.cc))].sort((a,b)=>(cN(a)).localeCompare(cN(b),'ru'));if(!ccs.includes(cc)&&ccs.length&&!all.some(o=>o.cc===cc))0;
  const conds=[...new Set(all.map(o=>o.cond))];if(!conds.includes(cond)&&conds.length)cond=conds[0];
  const here=all.filter(o=>o.cc===cc&&o.cond===cond).sort((a,b)=>a.p-b.p);const cur=myCur(cc);
  const byC={};all.filter(o=>o.cond===cond).forEach(o=>{const v=conv(o.p,o.cur,cur);if(v==null)return;if(!byC[o.cc]||v<byC[o.cc].v)byC[o.cc]={v,o}});
  const rows=Object.entries(byC).sort((a,b)=>a[1].v-b[1].v);const mx=rows.length?rows[rows.length-1][1].v:1;
  el.innerHTML=wmsg+`<div class="tb"><select id="buycc" aria-label="Страна">${[...new Set([cc,...Object.keys(CTRY)])].map(c=>`<option value="${c}" ${c===cc?'selected':''}>${cN(c)}${ccs.includes(c)?' ●':''}</option>`).join('')}</select>
   <div class="seg9">${['new','refurb','used'].map(c=>`<button data-cond="${c}" class="${c===cond?'on':''}" ${conds.includes(c)?'':'disabled'}>${CONDN[c]}</button>`).join('')}</div></div>
   ${here.length?`<div class="offers9">${here.map(o=>`<a class="off9" href="${esc(o.u)}" target="_blank" rel="noopener sponsored"><b>${esc(o.s)}</b><span>${esc(o.city||cN(o.cc))}</span><em>${o.hi>o.p?'от ':''}${fmtP(o.p,o.cur)}${o.hi>o.p?' до '+fmtP(o.hi,o.cur):''}</em><small>${esc(o.n||'')}</small><small>проверено ${new Date(o.t).toLocaleString('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})}</small></a>`).join('')}</div>`
    :`<p class="mute">В стране «${esc(cN(cc))}» проверенных предложений (${CONDN[cond].toLowerCase()}) пока нет.${ccs.length?' Есть цены в: '+ccs.map(c=>cN(c)).join(', ')+'.':''}</p>`}
   ${rows.length>1?`<h3 style="margin:18px 0 8px">Сравнение по странам · ${CONDN[cond].toLowerCase()}, минимальная цена в ${cur}</h3><div class="cmp9">${rows.map(([c,x])=>`<div class="r9 ${c===cc?'me':''}"><span>${esc(cN(c))}</span><i style="width:${Math.max(4,x.v/mx*100)}%"></i><b>${fmtP(x.v,cur)}</b><small>${esc(x.o.s)} · ${fmtP(x.o.p,x.o.cur)}</small></div>`).join('')}</div><p class="mute" style="font-size:13px">Пересчёт по курсу на ${RATES&&RATES.d?esc(ruDate(RATES.d)):''} (${RATES&&RATES.src?esc(RATES.src):'—'}), без доставки и пошлин. В магазине цена в местной валюте.</p>`:''}
   <p class="mute" style="font-size:13px;margin-top:10px">Цены собираются автоматически каждый день прямо с сайтов магазинов; показываем только проверенные за последние 14 дней, у каждой цены — дата проверки. Если цена изменилась — магазин прав.</p>`;
  el.querySelector('#buycc').onchange=e=>{cc=e.target.value;try{geo.c=cc;geo.auto=0;store.set('sg-geo',geo)}catch(x){}draw()};
  el.querySelectorAll('[data-cond]').forEach(b=>b.onclick=()=>{cond=b.dataset.cond;draw()})};
 draw()}
function showroom(cat,id,brand,name,imgs,P={}){
  const el=$('#show3');const hasP=!!P.cut;const RI=(ROTN[id]>=2?imgs.slice(0,ROTN[id]):imgs);const tabs=[...(hasP?['Постер']:[]),'Фото','3D-модель','Видео'];const yq=encodeURIComponent(brand+' '+name+' review');let k=0;
  const draw=t0=>{
    let body='';let t=hasP?t0-1:t0;if(t===2)t=3;
    if(t===-1)body=posterHTML(brand,name,cat,P);
    else if(t===0)body=imgs.length?`<div class="sm" data-zoom="${id}|${k}"><img class="bg" src="${imgs[k]}" alt=""><img class="fg" src="${imgs[k]}" alt="${esc(brand+' '+name)}"><span class="zh">⤢ Увеличить</span>${editorOn()&&k>=(OWN[id]||[]).length&&PIDX[id]?`<button class="del9" data-hid="${k}" title="Скрыть это фото на сайте">🗑 Удалить фото</button>`:''}${imgs.length>1?`<button class="nv l" data-sk="-1" aria-label="Назад">‹</button><button class="nv r" data-sk="1" aria-label="Вперёд">›</button>`:''}</div><div class="sth">${imgs.map((s,i)=>`<button data-si="${i}" class="${i===k?'on':''}"><img src="${s}" alt=""></button>`).join('')}</div><div class="scr">${credit(id,k)}</div>`
      :`<div class="sm"><div class="poster big neobig"><span class="pgl">${neo(cat)}</span><b class="nm">${esc(name)}</b><em>Фото готовится — ставим только снимки со свободной лицензией</em></div></div>`;
    else if(t===3){const V=(VIDS&&VIDS[id])||[];body=V.length?`<div class="sm vid9" id="vid9"><button class="vp9" data-v="${esc(V[0].video_id)}" aria-label="Смотреть: ${esc(V[0].title)}"><img src="https://i.ytimg.com/vi/${esc(V[0].video_id)}/hqdefault.jpg" alt="" loading="lazy" onerror="this.remove()"><span>▶</span></button></div><div class="vl9">${V.map((v,i)=>`<button class="${i?'':'on'}" data-v="${esc(v.video_id)}"><b>${esc(v.title)}</b><small>${esc(v.channel)} · ${v.source_type==='review'?'обзор, англ.':'официальный канал'}${v.published_at?' · '+esc(v.published_at.slice(0,10)):''}</small></button>`).join('')}</div>`
      :`<div class="sm">${imgs[0]?`<img class="bg" src="${imgs[0]}" alt=""><img class="fg" src="${imgs[0]}" alt="" style="opacity:.35">`:''}<div class="lockv" style="background:#07090ecc"><div><h3>Подтверждённого видео пока нет</h3><p>Показываем только официальные ролики производителя для этой модели. Как только найдём — появится здесь.</p><a class="btn ghost" href="https://www.youtube.com/results?search_query=${yq}" target="_blank" rel="noopener">Поискать самому на YouTube ↗</a></div></div></div>`}
    else if(t===1&&M3D[id]){const L=M3D[id].m;const j=Math.min(P.m3=P.m3||0,L.length-1);mvLoad();
      body=`<div class="sm m3d9"><model-viewer data-m3src="data/3d/${esc(L[j][0])}" alt="3D-модель ${esc(brand+' '+name)}" camera-controls auto-rotate auto-rotate-delay="2500" rotation-per-second="24deg" interaction-prompt="none" touch-action="pan-y" shadow-intensity="1.1" shadow-softness=".9" environment-image="neutral" exposure="1.05" tone-mapping="neutral" camera-orbit="${((L[j][2]==null?180:L[j][2])+28)%360}deg 78deg 112%" autoplay min-camera-orbit="auto auto 60%" max-camera-orbit="auto auto 250%" interpolation-decay="120"><div slot="progress-bar" class="m3dp"></div></model-viewer>
       <span class="rh8">⟲ Крутите пальцем · 3D</span>${L.length>1?`<div class="m3dc">${L.map((x,i)=>`<button data-m3="${i}" class="${i===j?'on':''}">${esc(x[1]||('Вариант '+(i+1)))}</button>`).join('')}</div>`:''}
       ${M3D[id].d?`<small class="m3ds">3D-модель того же дизайна: ${esc(M3D[id].d)}</small>`:''}${L[j][3]?`<small class="m3ds m3cr">3D-модель: <a href="${/^https:\/\//.test(L[j][3].u)?esc(L[j][3].u):'#'}" target="_blank" rel="noopener">${esc(L[j][3].a)}</a> · ${esc(L[j][3].l)} · Sketchfab</small>`:''}</div>`}
    else if(t===1&&RI.length>=2)body=`<div class="sm rot8" id="rot8"><img class="bg" src="${RI[0]}" alt=""><img class="fg" id="rot8i" src="${RI[0]}" alt="${esc(brand+' '+name)}" draggable="false"><span class="rh8">⟷ Тяните, чтобы повернуть · ${RI.length} официальных ракурсов</span><input type="range" min="0" max="${RI.length-1}" value="0" id="rot8r" aria-label="Ракурс">${PRESS[id]&&PRESS[id].p?`<a class="r3d8" href="${esc(PRESS[id].p)}" target="_blank" rel="noopener">Анимация на сайте ${esc(PRESS[id].b)} ↗</a>`:''}</div>`;
    else body=`<div class="sm">${imgs.length?`<img class="fg" src="${imgs[0]}" alt="" style="filter:blur(6px)">`:''}<div class="lockv"><div><h3>${t===1?'3D-модель скоро появится':'Было и стало'}</h3><p>${t===1?'Для этой модели мы ещё подбираем качественную 3D-модель. Как только найдём — её можно будет крутить пальцем и разглядывать со всех сторон.':'Архивное фото рядом с нашей реставрацией, с меткой «Восстановлено».'}</p></div></div></div>`;
    el.innerHTML=`<div class="stabs">${tabs.map((n,i)=>`<button data-st="${i}" class="${i===t0?'on':''}">${n}</button>`).join('')}</div>${body}`;
    el.querySelectorAll('[data-st]').forEach(b=>b.onclick=()=>draw(+b.dataset.st));
    const rot=el.querySelector('#rot8');if(rot){let i=0,x0=null,i0=0;const imgs=RI;const im=rot.querySelector('#rot8i'),rg=rot.querySelector('#rot8r');const set=n=>{i=((n%imgs.length)+imgs.length)%imgs.length;im.src=imgs[i];rg.value=i};
     imgs.forEach(u=>{const p=new Image();p.src=u});
     rot.addEventListener('pointerdown',e=>{if(e.target===rg)return;x0=e.clientX;i0=i;rot.setPointerCapture(e.pointerId)});
     rot.addEventListener('pointermove',e=>{if(x0===null)return;set(i0+Math.round((e.clientX-x0)/Math.max(30,rot.clientWidth/imgs.length/1.2)))});
     rot.addEventListener('pointerup',()=>x0=null);rot.addEventListener('pointercancel',()=>x0=null);rg.oninput=()=>set(+rg.value)}
    el.querySelectorAll('[data-si]').forEach(b=>b.onclick=()=>{k=+b.dataset.si;draw(hasP?1:0)});
    const mvEl=el.querySelector('model-viewer[data-m3src]');if(mvEl){const u=mvEl.dataset.m3src;mvLoad().then(()=>M3B[u]||(M3B[u]=fetch(u).then(r=>r.text()).then(t=>{const b=atob(t.trim()),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return URL.createObjectURL(new Blob([a],{type:'model/gltf-binary'}))}))).then(x=>{mvEl.src=x}).catch(()=>{})}
    el.querySelectorAll('[data-m3]').forEach(b=>b.onclick=()=>{P.m3=+b.dataset.m3;draw(t0)});
    el.querySelectorAll('[data-hid]').forEach(b=>b.onclick=async e=>{e.stopPropagation();const f=PIDX[id][k-(OWN[id]||[]).length];if(f==null)return;
     (HID[id]=HID[id]||[]).push(f);hidSave(id);toast('Фото скрыто. Вернуть можно в «✎ Фото модели»');imgs=await fullSrcs(id);k=Math.min(k,imgs.length-1);draw(hasP?1:0)});
    el.querySelectorAll('[data-sk]').forEach(b=>b.onclick=e=>{e.stopPropagation();k=(k+ +b.dataset.sk+imgs.length)%imgs.length;draw(hasP?1:0)});
  };draw((!imgs.length&&VIDS&&VIDS[id]&&VIDS[id].length)?tabs.length-1:(hasP?1:0));  /* есть фото — открываем фото; иначе видео */
}

/* ---------- характеристики: вкладки и плитки вместо длинного списка ---------- */
const GICON={display:'▭',performance:'⚡',camera:'◉',memory:'▤',battery:'▮',power:'⏻',body:'◰',software:'⌘',general:'ℹ'};
function specsUI(cat,C,row,D,groups,eraL){
  const el=$('#sp');if(!el)return;const keys=Object.keys(groups);let g=keys[0];
  const tile=d=>{const s=D.s[d.key],j=C.nums.indexOf(d.key),p=j>=0&&typeof s[0]==='number'?pctFast(eraSorted(cat,C,row[R.y],j),s[0],d.key):null;
    return `<div class="stile"><small>${esc(sname(d))}</small><b>${esc(fmtVal(d,s[0]))}</b>${p!==null?`<div class="meter${p>=80?' hi':''}"><i style="width:${Math.max(4,p)}%"></i></div><small>${LOWER.has(d.key)?(BETTER[d.key]||['лучше'])[0]:'больше'}, чем у ${p}% ${gen(cat)} ${eraL}</small>`:''}</div>`};
  const draw=()=>{el.innerHTML=`<h2>Характеристики</h2><p class="lead">Разделы вместо длинного списка. Полоска — место среди ровесников.</p>
   <div class="stabs2">${keys.map(k=>`<button class="chip${k===g?' on':''}" data-sg="${k}">${GICON[k]||'•'} ${esc(GRP[k]||k)} <span class="mute">${groups[k].length}</span></button>`).join('')}<button class="chip${g==='*'?' on':''}" data-sg="*">Все сразу</button></div>
   <div class="sgrid">${(g==='*'?keys.flatMap(k=>groups[k]):groups[g]).map(tile).join('')}</div>`;
   el.querySelectorAll('[data-sg]').forEach(b=>b.onclick=()=>{g=b.dataset.sg;draw()})};
  draw();
}

/* ---------- бренды ---------- */
async function brandsView(){
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px"><h1 style="font-size:clamp(30px,4.4vw,54px)">Все бренды</h1><p class="sub" style="color:#c7d0dc;margin:8px 0 0">${fmtN(M.brands.length)} производителей техники. Найди свой или листай по алфавиту.</p></div></div></section>
  <div class="in"><section class="sec" style="padding-top:28px"><div class="fb" style="max-width:520px"><input type="search" id="bq" placeholder="Например, BlackBerry, Vertu, Toyota" aria-label="Найти бренд"></div><div class="az" id="az"></div><div class="bgrid" id="bl"><p class="mute">Загружаем…</p></div></section></div>`;
  await getSearch();
  const cnt=new Map(),cats=new Map();S.rows.forEach(r=>{cnt.set(r[2],(cnt.get(r[2])||0)+1);const m=cats.get(r[2])||new Map();m.set(r[1],(m.get(r[1])||0)+1);cats.set(r[2],m)});
  const all=[...cnt].filter(([b])=>!(S.cats&&false)).sort((a,b)=>M.brands[a[0]].localeCompare(M.brands[b[0]]));
  const letters=[...new Set(all.map(([b])=>M.brands[b][0].toUpperCase()))].sort();
  let L=null;
  const draw=()=>{const q=norm($('#bq').value);let list=all.filter(([b])=>(!q||norm(M.brands[b]).includes(q))&&(!L||M.brands[b][0].toUpperCase()===L));
    if(!q&&!L)list=[...list].sort((a,b)=>b[1]-a[1]).slice(0,120);
    $('#bl').innerHTML=list.slice(0,400).map(([b,n])=>{const cs=[...cats.get(b)].sort((x,y)=>y[1]-x[1]).slice(0,3).map(([c,k])=>`${cname(S.cats[c])} ${fmtN(k)}`).join(' · ');return `<a class="bcard" href="#b-${b}"><b>${esc(M.brands[b])}</b><span>${fmtN(n)} моделей</span><span>${esc(cs)}</span></a>`}).join('')||'<p class="mute">Не нашли такой бренд.</p>';
    $('#az').innerHTML=`<button class="${L?'':'on'}" data-l="">Топ</button>`+letters.map(x=>`<button class="${L===x?'on':''}" data-l="${esc(x)}">${esc(x)}</button>`).join('');
    $('#az').querySelectorAll('[data-l]').forEach(b=>b.onclick=()=>{L=b.dataset.l||null;draw()})};
  $('#bq').oninput=draw;draw();
}

/* ---------- лента ---------- */
let FEED=null;
async function newsView(){
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px"><h1 style="font-size:clamp(30px,4.4vw,54px)">Лента</h1><p class="sub" style="color:#c7d0dc;margin:8px 0 0;max-width:700px">Выходы новых моделей по дням, с главными цифрами. Скоро здесь же — анонсы производителей, обзоры и слухи с пометкой «слух».</p></div></div></section>
  <div class="in"><div class="feed"><div><div class="chips" id="ft"></div><div id="fl"><p class="mute" style="padding:30px 0">Загружаем…</p></div></div>
  <aside class="fside"><div class="pc"><h3>Фильтр по мирам</h3><div class="chips" id="fw"></div></div><div class="pc"><h3>Скоро в ленте</h3><p class="mute" style="margin:0">Пресс-релизы производителей, премьеры и слухи. Слух помечается отдельно и не меняет характеристики, пока производитель его не подтвердит.</p></div></aside></div></div>`;
  FEED=FEED||await getJSON('data/feed.json');
  let w=null,tab='all';
  const tabs=[['all','Все выходы'],['phones','Смартфоны'],['laptops','Ноутбуки'],['gpus','Видеокарты'],['tablets','Планшеты'],['smartwatches','Часы'],['cpus','Процессоры']];
  const draw=()=>{
    $('#ft').innerHTML=tabs.map(([k,n])=>`<button class="chip${tab===k?' on':''}" data-ft="${k}">${n}</button>`).join('');
    $('#fw').innerHTML=WORDER.map(k=>`<button class="chip${w===k?' on':''}" data-fw="${k}">${esc(cname(k))}</button>`).join('');
    let list=FEED.filter(f=>(tab==='all'||f.c===tab)&&(!w||catWorld(f.c)===w)).slice(0,160);let mo='',html='';
    for(const f of list){const d=new Date(f.d+'T12:00:00'),m=d.toLocaleDateString(lang==='ru'?'ru-RU':lang,{month:'long',year:'numeric'});if(m!==mo){html+=`<div class="fmonth">${m[0].toUpperCase()+m.slice(1)}</div>`;mo=m}
      html+=`<a class="fi" href="${href(f.c,f.i)}"><div class="fp">${hasPh(f.i)?`<img data-ci="${f.i}" alt="">`:`<div class="poster neoph">${neo(f.c)}</div>`}</div><div class="fb2"><span class="k">${d.toLocaleDateString(lang==='ru'?'ru-RU':lang,{day:'numeric',month:'long'})} · ${esc(cname(f.c))}</span><h3>Вышел ${esc(f.b)} ${esc(f.n)}</h3><div class="sp">${f.s.map(x=>`<span>${esc(x)}</span>`).join('')}</div></div></a>`}
    $('#fl').innerHTML=html||'<p class="mute">Пока пусто.</p>';
    app.querySelectorAll('[data-ft]').forEach(b=>b.onclick=()=>{tab=b.dataset.ft;draw()});
    app.querySelectorAll('[data-fw]').forEach(b=>b.onclick=()=>{w=w===b.dataset.fw?null:b.dataset.fw;draw()})};
  draw();
}

/* ---------- бренд ---------- */
async function brandView(bi){
  bi=+bi;const b=M.brands[bi];if(b===undefined)return notFound();
  app.innerHTML=`<section class="load"><div class="in">Собираем всё о ${esc(b)}…</div></section>`;
  await getSearch();
  const rows=S.rows.filter(r=>r[2]===bi);
  const byCat=new Map();rows.forEach(r=>byCat.set(r[1],(byCat.get(r[1])||0)+1));
  const yrs=new Map();rows.forEach(r=>r[4]&&r[4]>=1990&&yrs.set(r[4],(yrs.get(r[4])||0)+1));const ys=[...yrs].sort((a,b)=>a[0]-b[0]);const ym=Math.max(1,...ys.map(x=>x[1]));
  const rkb=r=>REL[r[0]]||((r[4]||0)*100+6);const newest=[...rows].sort((a,b)=>rkb(b)-rkb(a)||TIER(b[3])-TIER(a[3])||b[0]-a[0]).slice(0,24);
  app.innerHTML=`<section class="hero" style="background:radial-gradient(120% 120% at 90% 0,hsl(${hue(b)} 60% 35% / .6),var(--navy) 60%,#05071c)"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / Бренды / ${esc(b)}</div>
  <div class="chead"><div><h1>${esc(b)}</h1><p style="color:#dfe3ff;margin:0">${fmtN(rows.length)} моделей в ${byCat.size} ${byCat.size===1?'категории':'категориях'}${ys.length?` · ${ys[0][0]}–${ys[ys.length-1][0]}`:''}</p></div>
  ${ys.length>2?`<div><div style="font-size:13px;color:#aeb5e6;margin-bottom:6px">Выпуск моделей по годам</div><div class="yh">${ys.map(([y,n])=>`<button style="height:${Math.max(2,n/ym*100)}%" title="${y}: ${n}" aria-label="${y}: ${n}"></button>`).join('')}</div><div class="yhl"><span>${ys[0][0]}</span><span>${ys[ys.length-1][0]}</span></div></div>`:''}</div></div></section>
  <div class="in"><section class="sec"><h2>Экосистема ${esc(b)}</h2><p class="lead">Все виды техники бренда в одном месте.</p>
  <div class="brandh">${[...byCat].sort((a,b)=>b[1]-a[1]).map(([ci,n])=>{const c=S.cats[ci];return `<a class="task" href="#c-${c}" data-bf="${c}"><b>${esc(cname(c))}</b><span>${fmtN(n)} моделей</span></a>`}).join('')}</div></section>
  ${newest.length?`<section class="sec"><h2>Новые модели</h2><div class="mgrid" id="bnew"></div></section>`:''}</div>`;
  app.querySelectorAll('[data-bf]').forEach(a=>a.onclick=()=>{F={cat:a.dataset.bf,brands:new Set([bi]),rng:{},year:[null,null],facet:null,ok:false,sort:'new',q:'',lim:48,view:'grid'}});
  if(newest.length){const cats=[...new Set(newest.map(r=>S.cats[r[1]]))];await Promise.all(cats.map(getCat));
    $('#bnew').innerHTML=newest.map(r=>{const c=S.cats[r[1]],C=CAT[c],row=C.rows.find(x=>x[R.id]===r[0]);return row?mcard(c,row,C):''}).join('')}
}

/* ---------- подбор ---------- */
const TASKS=[
 {id:'phones-battery',cat:'phones',t:'Телефон, который дольше держит заряд',d:'Большая батарея и быстрая зарядка, свежие модели',w:{battery_mah:2,charging_wired_w:1,weight_g:0},y:2024},
 {id:'phones-light',cat:'phones',t:'Компактный и лёгкий телефон',d:'Маленький вес и экран без потери плотности',w:{weight_g:2,display_ppi:1,display_size_in:0},y:2023},
 {id:'laptops-light',cat:'laptops',t:'Лёгкий ноутбук с большой памятью',d:'Для поездок: мало весит, много оперативки',w:{weight_g:2,ram_gb:2,storage_gb:1},y:2024},
 {id:'gpus-4k',cat:'gpus',t:'Видеокарта для игр в 4K',d:'Много видеопамяти и высокая производительность',w:{fp32_tflops:2,memory_gb:2,tdp_w:0},y:2023},
 {id:'cpus-work',cat:'cpus',t:'Процессор для монтажа и 3D',d:'Больше ядер и потоков, высокая частота',w:{cores:2,threads:2,boost_clock_ghz:1},y:2023},
 {id:'tablets-big',cat:'tablets',t:'Планшет с большим экраном',d:'Экран и батарея важнее веса',w:{display_size_in:2,battery_mah:1,display_ppi:1},y:2024},
];
const FCATS=['phones','laptops','tablets','gpus','cpus','smartwatches','monitors','mobile-chips'];
async function finderView(arg){
  let task=TASKS.find(x=>x.id===arg),cat=task?task.cat:(FCATS.includes(arg)?arg:'phones');
  const C=await getCat(cat);const defs=M.specs[cat]||[];
  const W={};C.nums.forEach(k=>W[k]=task?(task.w[k]??0):1);let yFrom=task?task.y:YEAR-2;let facet=null;
  const fc=new Map();C.rows.forEach(r=>r[R.ok]&&r[R.f]&&fc.set(r[R.f],(fc.get(r[R.f])||0)+1));
  app.innerHTML=`<section class="hero"><div class="in"><div class="crumbs"><a href="#home">Главная</a> / Подбор</div><div style="padding:20px 0 44px"><h1 style="font-size:clamp(30px,4.4vw,54px);margin:10px 0">Подбор под задачу</h1><p class="sub" style="color:#c9cff3;max-width:640px;margin:0">Отметь, что для тебя важно. Мы сравним все подходящие модели и объясним, почему они наверху.</p>
  <div class="chips" style="margin-top:18px">${TASKS.map(x=>`<a class="btn ghost${x.id===arg?' on':''}" href="#f-${x.id}">${esc(x.t)}</a>`).join('')}</div></div></div></section>
  <div class="in"><div class="fgrid"><aside class="flt"><div class="fb"><h4>Что подбираем</h4><select id="fcat" style="width:100%;min-height:44px;border-radius:12px;border:1px solid var(--line);background:var(--bg);padding:0 10px">${FCATS.map(c=>`<option value="${c}" ${c===cat?'selected':''}>${esc(cname(c))}</option>`).join('')}</select></div>
  <div class="fb"><h4>Насколько важно</h4><div class="prio">${C.nums.map(k=>{const d=defs.find(x=>x.key===k);return `<div class="p"><span>${esc(sname(d))}${LOWER.has(k)?' <small class="mute">(меньше — лучше)</small>':''}</span><div class="seg" data-pk="${k}">${['Нет','Важно','Очень'].map((n,i)=>`<button data-pv="${i}" class="${W[k]===i?'on':''}">${n}</button>`).join('')}</div></div>`}).join('')}</div></div>
  <div class="fb"><h4>Не старше</h4><div class="chips">${[YEAR-1,YEAR-2,YEAR-4,0].map(y=>`<button class="chip${yFrom===y?' on':''}" data-yf="${y}">${y?y+' года':'любые'}</button>`).join('')}</div></div>
  ${fc.size?`<div class="fb"><h4>${esc(sname(defs.find(d=>d.key===C.facet)||{ru:'Тип'}))}</h4><div class="chips">${[...fc].sort((a,b)=>b[1]-a[1]).slice(0,6).map(([v])=>`<button class="chip" data-ff="${esc(v)}">${esc(v)}</button>`).join('')}</div></div>`:''}
  </aside><div><div class="sh" style="margin-bottom:14px"><h2 style="font-size:24px" id="fhd"></h2></div><div class="res" id="fres"></div></div></div></div>`;
  const run=()=>{
    const cand=C.rows.filter(r=>r[R.ok]&&(!yFrom||(r[R.y]||0)>=yFrom)&&(!facet||r[R.f]===facet));
    const act=C.nums.map((k,j)=>({k,j,w:W[k]})).filter(x=>x.w>0);
    const sorted=act.map(x=>cand.map(r=>r[R.N+x.j]).filter(v=>typeof v==='number').sort((a,b)=>a-b));
    const P=(x,i,v)=>{const a=sorted[i];if(typeof v!=='number'||!a.length)return null;let lo=0,hi=a.length;while(lo<hi){const m=(lo+hi)>>1;if(a[m]<v)lo=m+1;else hi=m}let p=lo/a.length;if(LOWER.has(x.k)){let l2=0,h2=a.length;while(l2<h2){const m=(l2+h2)>>1;if(a[m]<=v)l2=m+1;else h2=m}p=1-l2/a.length}return p};
    const tw=act.reduce((s,x)=>s+x.w,0)||1;
    const sc=cand.map(r=>{let s=0,miss=0;const why=act.map((x,i)=>{const p=P(x,i,r[R.N+x.j]);if(p===null){miss++;return null}s+=p*x.w;return [x,p]});return [s/tw-miss*0.15,r,why]}).sort((a,b)=>b[0]-a[0]).slice(0,15);
    $('#fhd').textContent=`Лучшие из ${fmtN(cand.length)} ${gen(cat)}`;
    $('#fres').innerHTML=act.length?sc.map(([s,r,why],i)=>`<div class="ri"><div class="rk">${i+1}</div><a class="pic" href="${href(cat,r[R.id])}" aria-hidden="true" tabindex="-1">${thumb(cat,r[R.id],bname(r[R.b]),r[R.n])}</a><div><a href="${href(cat,r[R.id])}" style="text-decoration:none"><b>${esc(bname(r[R.b]))} ${esc(r[R.n])}</b></a> <span class="mute">${r[R.y]||''}</span>
     <div class="why">${why.filter(Boolean).map(([x,p])=>{const d=defs.find(z=>z.key===x.k);return `<div>${esc(sname(d))}: <b style="color:var(--ink)">${esc(fmtVal(d,r[R.N+x.j]))}</b><div class="meter${p>=.8?' hi':''}" style="background:var(--line)"><i style="width:${Math.max(3,p*100)}%"></i></div></div>`}).join('')}</div></div>
     <div class="sc" title="Оценка из 100">${Math.max(0,Math.round(s*100))}</div></div>`).join(''):'<div class="note">Отметь хотя бы одну характеристику как важную.</div>';
  };
  app.querySelectorAll('[data-pk]').forEach(sg=>sg.querySelectorAll('[data-pv]').forEach(b=>b.onclick=()=>{W[sg.dataset.pk]=+b.dataset.pv;sg.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));run()}));
  app.querySelectorAll('[data-yf]').forEach(b=>b.onclick=()=>{yFrom=+b.dataset.yf;app.querySelectorAll('[data-yf]').forEach(x=>x.classList.toggle('on',x===b));run()});
  app.querySelectorAll('[data-ff]').forEach(b=>b.onclick=()=>{facet=facet===b.dataset.ff?null:b.dataset.ff;app.querySelectorAll('[data-ff]').forEach(x=>x.classList.toggle('on',x.dataset.ff===facet));run()});
  $('#fcat').onchange=e=>location.hash='#f-'+e.target.value;
  run();
}

/* ---------- сравнение ---------- */
async function compareView(){
  tray();
  if(!cmp.length){app.innerHTML=`<section class="hero"><div class="in"><div style="padding:40px 0 50px"><h1 style="font-size:clamp(30px,4vw,50px)">Сравнение</h1><p class="sub" style="color:#c7d0dc">Выбери вид техники и добавь до 4 моделей — покажем разницу шкалами в масштабе.</p></div></div></section>
  <div class="in"><div class="catpick">${M.categories.filter(c=>c.parent&&c.models).sort((a,b)=>b.models-a.models).map(c=>`<button class="bcard" data-cp="${c.slug}" style="text-align:left"><b>${esc(cname(c.slug))}</b><span>${fmtN(c.models)} моделей</span></button>`).join('')}</div></div>`;
  app.querySelectorAll('[data-cp]').forEach(b=>b.onclick=()=>openPal(cname(b.dataset.cp).toLowerCase()+' '));return}
  const cat=cmp[0].cat,C=await getCat(cat),defs=M.specs[cat]||[];
  const rows=cmp.map(x=>C.rows.find(r=>r[R.id]===x.id)).filter(Boolean);
  const dets=await Promise.all(rows.map(async r=>(await getShard(cat,r[R.sh]))[r[R.id]]||{s:{}}));
  const use=defs.filter(d=>dets.some(D=>D.s[d.key])).sort((a,b)=>GORD.indexOf(a.grp)-GORD.indexOf(b.grp));
  let only=false;
  const draw=()=>{let html='',lg='';
   use.forEach(d=>{const vs=dets.map(D=>D.s[d.key]?.[0]),fv=vs.map(v=>fmtVal(d,v));if(only&&new Set(fv).size<2)return;
    const nums=vs.map(v=>typeof v==='number'?v:null),have=nums.filter(x=>x!==null);let best=null;
    if(have.length>1&&new Set(have).size>1)best=LOWER.has(d.key)?Math.min(...have):Math.max(...have);const mx=Math.max(...have.map(Math.abs),0);
    if(d.grp!==lg){html+=`<tr class="gh"><td colspan="${rows.length+1}">${esc(GRP[d.grp]||d.grp)}</td></tr>`;lg=d.grp}
    html+=`<tr><td>${esc(sname(d))}</td>${fv.map((v,i)=>`<td class="${nums[i]!==null&&nums[i]===best?'win':''}"><b>${esc(v)||'<span class="mute">нет данных</span>'}</b>${nums[i]!==null&&mx?`<div class="cb"><i style="width:${Math.max(4,Math.abs(nums[i])/mx*100)}%"></i></div>`:''}</td>`).join('')}</tr>`});
   $('#ct').innerHTML=`<thead><tr><th></th>${rows.map(r=>`<th><div class="cmph">${thumb(cat,r[R.id],bname(r[R.b]),r[R.n])}<a href="${href(cat,r[R.id])}" style="text-decoration:none"><b>${esc(bname(r[R.b]))} ${esc(r[R.n])}</b></a><span class="mute">${r[R.y]||''}</span><button class="chip" data-rm="${r[R.id]}">Убрать</button></div></th>`).join('')}</tr></thead><tbody>${html}</tbody>`;
   app.querySelectorAll('[data-rm]').forEach(b=>b.onclick=()=>{toggleCmp(cat,b.dataset.rm).then(compareView)});
  };
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:30px 0 40px" class="sh"><div><h1 style="font-size:clamp(28px,4vw,48px)">Сравнение: ${esc(cname(cat).toLowerCase())}</h1><p class="sub" style="color:#c9cff3;margin:8px 0 0">Полоски показывают разницу в масштабе. Цветом отмечено лучшее значение только там, где «больше» или «меньше» однозначно лучше.</p></div>
  <div class="seg" style="background:#ffffff12;border-color:#ffffff30"><button class="on" id="call" style="color:#fff">Всё</button><button id="cdiff" style="color:#fff">Только различия</button></div></div></div></section>
  <div class="in"><div class="tb" style="margin-top:22px">${rows.length<4?`<button class="btn" data-ask="${esc(cname(cat).toLowerCase())} ">+ Добавить модель</button>`:''}<button class="btn" id="cclr">Очистить сравнение</button></div><div class="scroll"><table class="cmp" id="ct"></table></div></div>`;
  draw();
  $('#call').onclick=()=>{only=false;$('#call').classList.add('on');$('#cdiff').classList.remove('on');draw()};
  $('#cdiff').onclick=()=>{only=true;$('#cdiff').classList.add('on');$('#call').classList.remove('on');draw()};
  $('#cclr').onclick=()=>{cmp=[];upd();compareView()};
}

/* ---------- прочие страницы ---------- */
async function savedView(){
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px"><h1 style="font-size:clamp(28px,4vw,48px)">Мой список</h1><p class="sub" style="color:#c9cff3;margin:8px 0 0">Модели, которые ты отметил ♥. Пока хранятся в этом браузере; с аккаунтом — на всех устройствах.</p></div></div></section><div class="in"><section class="sec"><div class="mgrid" id="sv"></div></section></div>`;
  if(!saved.length){$('#sv').outerHTML='<div class="note">Пока пусто. Нажми ♥ на любой карточке.</div>';return}
  const cats=[...new Set(saved.map(x=>x.cat))];await Promise.all(cats.map(getCat));
  $('#sv').innerHTML=saved.map(x=>{const C=CAT[x.cat],r=C.rows.find(y=>y[R.id]===x.id);return r?mcard(x.cat,r,C):''}).join('');
}
async function newView(){
  const cats=['phones','laptops','tablets','smartwatches','gpus','cpus','cars','motorcycles'];
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px"><h1 style="font-size:clamp(28px,4vw,48px)">Новинки</h1><p class="sub" style="color:#c9cff3;margin:8px 0 0;max-width:680px">Свежие модели по мирам. Скоро здесь же — новости производителей и слухи с явной пометкой «слух»: утечка не становится фактом, пока её не подтвердит производитель.</p></div></div></section><div class="in" id="nv"></div>`;
  for(const c of cats){const C=await getCat(c).catch(()=>null);if(!C)continue;const f=(M.featured[c]||[]).map(x=>C.rows.find(r=>r[R.id]===x[0])).filter(Boolean);
    const list=f.length?f:C.rows.filter(r=>hasPh(r[R.id])).sort((a,b)=>(b[R.y]||0)-(a[R.y]||0)).slice(0,12);if(!list.length)continue;
    $('#nv')?.insertAdjacentHTML('beforeend',`<section class="sec"><div class="sh"><h2>${esc(cname(c))}</h2><a href="#c-${c}">Все ${fmtN(catM(c).models)} →</a></div><div class="rail cards" style="margin-top:14px">${list.map(r=>mcard(c,r,C)).join('')}</div></section>`)}
}
function proView(){
  let yr=true;
  const P=[['Free',0,0,['Вся энциклопедия, поиск и подбор','Сравнение до 4 моделей','Официальные фото и видео','Где купить и сегодняшние цены']],['Pro',4.99,39,['Поворот моделей и HD-иллюстрации','История цен по странам','Уведомления о скидках и новинках','Без рекламы'],1],['Business',49,490,['Всё из Pro для команды','Выгрузки и API','Отчёты по рынку и ценам','Размещение для магазинов и дилеров']]];
  const draw=()=>{$('#plans').innerHTML=P.map(([n,mo,y,f,best])=>`<div class="plan${best?' best':''}"><h3>${n}</h3><div class="price">${mo?(yr?y+' $':String(mo).replace('.',',')+' $'):'0 $'}<small> ${mo?(yr?'в год':'в месяц'):'навсегда'}</small></div>${mo&&yr?`<small>Выгода ${Math.round((1-y/(mo*12))*100)}% против помесячной оплаты</small>`:''}<ul>${f.map(x=>`<li>${x}</li>`).join('')}</ul><button class="btn ${best?'p':''}" data-buy="1">${mo?'Оформить':'Пользоваться'}</button></div>`).join('');
   app.querySelectorAll('[data-buy]').forEach(b=>b.onclick=()=>toast('Демо: оплата ещё не подключена — цены показаны для ознакомления'))};
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px" class="sh"><div><h1 style="font-size:clamp(28px,4vw,48px)">Smartgesta Pro</h1><p class="sub" style="color:#c9cff3;margin:8px 0 0;max-width:640px">Энциклопедия бесплатна для всех. Платно только то, что делаем мы сами.</p></div><div class="seg" style="background:#ffffff12;border-color:#ffffff30"><button id="pm" style="color:#fff">Помесячно</button><button id="py" class="on" style="color:#fff">Годовой</button></div></div></div></section><div class="in"><div class="plans" id="plans"></div></div>`;
  draw();$('#pm').onclick=()=>{yr=false;$('#pm').classList.add('on');$('#py').classList.remove('on');draw()};$('#py').onclick=()=>{yr=true;$('#py').classList.add('on');$('#pm').classList.remove('on');draw()};
}
function aboutView(){
  app.innerHTML=`<section class="hero"><div class="in"><div style="padding:36px 0 44px"><h1 style="font-size:clamp(28px,4vw,48px)">Как мы проверяем данные</h1></div></div></section>
  <div class="in"><section class="sec"><div class="trust">${[['Источник','Каждое значение хранится с источником, ссылкой, лицензией и датой. Старые значения уходят в историю, а не стираются.'],['Сверка','Если источники расходятся, значение не выбирается наугад: оно уходит в очередь проверки.'],['Здравый смысл','Автопроверки ловят невозможное: 12 ГБ памяти у телефона 2008 года, турбо-частоту ниже базовой.'],['Публикация','Страница попадает в поиск, только когда у модели есть год, 5 проверенных характеристик и нет споров.']].map(([h,p])=>`<div><h3 style="font:600 18px Unbounded;margin-bottom:8px">${h}</h3>${p}</div>`).join('')}</div></section>
  <section class="sec"><h2>Источники</h2><p class="lead">Мобильные устройства и компьютеры: TechAPI, CC BY-SA 4.0 («Data from TechAPI»). Транспорт: VehiclesDB, CC BY 4.0. Следующие: Wikidata, EPA, NHTSA, EPREL и сайты производителей.</p></section></div>`;
}
function notFound(){app.innerHTML=`<section class="hero"><div class="in"><div style="padding:60px 0"><h1>Страница не найдена</h1><p class="sub" style="color:#c9cff3"><a href="#home">На главную</a></p></div></div></section>`}

/* ---------- маршруты и язык ---------- */

/* ===== Советы дня ===== */
const TIPS=[
 {d:'13.12.2026',cut:'s26',c:'#B84DFF',tag:'Что выбрать',t:'Galaxy S26 или Galaxy S25',b:'У S26 экран больше (6,3″ против 6,2″), батарея ёмче на 300 мА·ч (4 300 против 4 000), но он тяжелее на 5 г. Чип другой: Exynos 2600 вместо Snapdragon 8 Elite. Если важна автономность — берите S26; если цена — S25 после снижения.',m:'#m-phones-38969',src:'Характеристики: TechAPI'},
 {d:'12.12.2026',cut:'iphone',c:'#2EE6FF',tag:'Уход',t:'Как батарея смартфона проживёт дольше',b:'Литий-ионные аккумуляторы быстрее стареют от жары и от долгого хранения на 100%. Включите оптимизированную зарядку, не оставляйте телефон на солнце и под подушкой при зарядке, а для долгого хранения оставляйте около половины заряда.',src:'Общие рекомендации по Li-ion'},
 {d:'11.12.2026',cut:'rtx',c:'#C8FF2E',tag:'Что выбрать',t:'Когда видеокарте нужны 16 ГБ памяти',b:'16 ГБ, как у RTX 4070 Ti Super, пригодятся для игр в 4K с текстурами на максимуме, монтажа и локальных нейросетей. Для 1080p хватает 8–12 ГБ. Не забудьте про питание: у этой карты TDP 285 Вт — блок питания берите с запасом по рекомендации производителя.',m:'#m-gpus-63013',src:'Характеристики: TechAPI'},
 {d:'10.12.2026',cut:'tesla',c:'#FF2D87',tag:'Зима',t:'Проверьте давление в шинах после морозов',b:'Холодный воздух сжимается: давление падает примерно на 0,1 бар на каждые 10 °C. Мерьте на холодных шинах и ориентируйтесь на табличку в проёме двери, а не на цифру на боковине шины.',src:'Общие рекомендации'},
 {d:'09.12.2026',cut:'mbp',c:'#2F7BFF',tag:'Уход',t:'Ноутбук греется и шумит? Три шага',b:'Не ставьте его на мягкое — одеяло перекрывает воздухозаборники. Раз в год–два чистите вентиляторы от пыли. Проверьте, какое приложение грузит процессор, прежде чем винить железо.',src:'Общие рекомендации'},
 {d:'08.12.2026',cut:'watch',c:'#FFB547',tag:'Материалы',t:'Зачем часам титановый корпус',b:'Титан прочнее алюминия и легче стали. Apple Watch Ultra 3 в титане весят 61,6 г при экране 1,98″. Минус — цена и то, что царапины на матовом титане заметнее, чем кажется в магазине.',m:'#m-smartwatches-46898',src:'Характеристики: TechAPI'}];
function tipsView(){
  app.innerHTML=`<section class="sec tipsec"><div class="in"><div class="sh"><div><div class="eyebrow mono" style="color:var(--cy)">◆ ЛЕНТА СОВЕТОВ</div><h2>Совет дня</h2><p class="lead">Каждый день новый совет: что выбрать, как обслуживать, чем отличаются технологии. Цифры — из паспортов моделей.</p></div></div>
  <div class="tipgrid">${TIPS.map((t,i)=>`<article class="tip${i===0?' big':''}" style="--a:${t.c}"><div class="tipimg"><img src="assets/cut/${t.cut}.webp" alt="" loading="lazy"></div><div class="tipbd"><div class="tipm"><span class="tgb">${esc(t.tag)}</span><span class="mono">${t.d}</span></div><h3>${esc(t.t)}</h3><p>${esc(t.b)}</p><div class="tipf"><small>${esc(t.src)}</small>${t.m?`<a href="${t.m}">Паспорт модели →</a>`:''}</div></div></article>`).join('')}</div>
  <p class="note" style="margin-top:20px">Пилот ленты: 6 советов. В рабочей версии советы готовит ИИ раз в день по нашей базе (сравнения, поколения, уход) с картинкой из галереи модели; редакция может поправить или отклонить совет до публикации.</p></div></section>`;
}
/* ===== Форум ===== */
const FSEC=[['Смартфоны и гаджеты','mobile',1284,'#B84DFF'],['Компьютеры и комплектующие','computing',946,'#2EE6FF'],['Авто и мото','transport',1520,'#FF2D87'],['Авиация и флот','aviation',212,'#7FD3FF'],['Ремонт и обслуживание','repair',688,'#C8FF2E'],['Покупка и выбор','buy',1105,'#FFB547']];
const FTH=[{t:'Galaxy S26 на Exynos 2600: греется ли в играх?',s:'Смартфоны и гаджеты',m:['Galaxy S26','#m-phones-38969'],a:'kirill_t',r:42,v:118,ok:1,f:2,ai:'Большинство владельцев пишут, что заметный нагрев появляется только в тяжёлых играх после 20+ минут.'},
 {t:'Собираю ПК для монтажа 4K: 4070 Ti Super или ждать?',s:'Компьютеры и комплектующие',m:['RTX 4070 Ti Super','#m-gpus-63013'],a:'montage_pro',r:67,v:203,ok:0,f:1},
 {t:'Land Cruiser 300: опыт эксплуатации 3 года',s:'Авто и мото',m:['Toyota Land Cruiser','#c-cars'],a:'lc_owner',r:131,v:540,ok:1,f:6,ai:'Ветка — отчёт владельца: расход, ТО, слабые места. 6 вложений с фото и сметами.'},
 {t:'Как отличить оригинальный аккумулятор iPhone от копии',s:'Ремонт и обслуживание',m:['iPhone','#b-0'],a:'fixer',r:58,v:176,ok:1,f:3},
 {t:'Почему A350 тише в салоне, чем старые широкофюзеляжные',s:'Авиация и флот',m:['Airbus A350','#c-aircraft'],a:'avgeek',r:23,v:89,ok:0,f:0}];
function forumView(){
  const pro=store.get('sg-pro',false);
  app.innerHTML=`<section class="sec fsec"><div class="in"><div class="sh"><div><div class="eyebrow mono" style="color:var(--cy)">◆ ФОРУМ · DEMO</div><h2>Форум Smartgesta</h2><p class="lead">Обсуждайте технику, задавайте вопросы, делитесь опытом. Каждая ветка привязана к паспорту модели — цифры всегда под рукой.</p></div><button class="btn p" disabled title="Форум откроется после запуска аккаунтов">Новая тема · скоро</button></div>
  <div class="fsecs">${FSEC.map(([n,k,c,col])=>`<a class="fs" href="#forum" style="--a:${col}"><b>${esc(n)}</b><span class="mono">${fmtN(c)} тем</span></a>`).join('')}</div>
  <div class="fwrap"><div class="flist">${FTH.map(t=>`<article class="ft"><div class="fv"><button aria-label="Полезно" disabled title="Голосование появится вместе с аккаунтами">▲</button><b>${t.v}</b></div><div class="fb2"><div class="fmeta"><span>${esc(t.s)}</span>${t.ok?'<span class="fok">✓ Есть решение</span>':''}<a class="fmod" href="${t.m[1]}">${esc(t.m[0])}</a></div><h3><a href="#forum">${esc(t.t)}</a></h3>${t.ai?`<p class="fai"><b>Кратко от ИИ:</b> ${esc(t.ai)}</p>`:''}<div class="fmeta2"><span>@${esc(t.a)}</span><span>${t.r} ответов</span>${t.f?`<span class="ffile">${pro?'📎':'🔒'} ${t.f} влож. ${pro?'':'· доступно в Pro'}</span>`:''}</div></div></article>`).join('')}</div>
  <aside class="fside"><div class="glass fbox"><h3>Чем этот форум удобнее</h3><ul><li>Ветка связана с моделью: характеристики, сравнение и поколения в один клик</li><li>Режим «вопрос — ответ»: лучший ответ поднимается наверх и помечается решением</li><li>Краткий итог длинной ветки от ИИ — не нужно читать 30 страниц</li><li>Поиск по веткам с фильтрами по модели, бренду и году</li><li>Репутация по темам: видно, кто реально разбирается в машинах, а кто в смартфонах</li><li>Автоперевод: пишите на своём языке, читают на своём</li></ul></div>
  <div class="glass fbox"><h3>Файлы</h3><p>Писать и читать может каждый. Прикреплять и открывать файлы (фото, сметы, мануалы, прошивки) — по подписке <a href="#pro">Smartgesta Pro</a>.</p></div></aside></div></div></section>`;
}

async function route(){await route2()}  /* без View Transitions: они замораживали страницу, пока грузятся данные */
async function route2(){
  const h=location.hash.slice(1)||'home';megaOpen(false);
  document.querySelectorAll('[data-nav]').forEach(a=>a.classList.toggle('cur',h===a.dataset.nav||(a.dataset.nav==='finder'&&h.startsWith('f-'))));
  const _st=history.state,_back=!!(_st&&_st.sg);if(!_back)try{history.replaceState({sg:Date.now().toString(36)+Math.random().toString(36).slice(2,6)},'')}catch(e){}
  if(!_back)window.scrollTo(0,0);
  try{
    if(h==='home')home();else if(h==='compare')await compareView();else if(h==='saved')await savedView();else if(h==='new'||h==='news')await newsView();else if(h==='brands')await brandsView();
    else if(h==='tips')tipsView();else if(h==='forum')forumView();
    else if(h==='pro')proView();else if(h==='about')aboutView();else if(h==='finder')await finderView('phones-battery');
    else if(h.startsWith('w-'))worldView(h.slice(2));
    else if(h.startsWith('c-'))await catView(h.slice(2));
    else if(h.startsWith('f-'))await finderView(h.slice(2));
    else if(h.startsWith('b-'))await brandView(h.slice(2));
    else if(h.startsWith('m-')){const m=h.slice(2).match(/^(.+)-(\d+)$/);m?await modelView(m[1],m[2]):notFound()}
    else home();
  }catch(e){console.error(e);app.innerHTML=`<section class="hero"><div class="in"><div style="padding:60px 0"><h1>Не удалось загрузить</h1><p class="sub" style="color:#c9cff3">Проверь соединение и обнови страницу.</p></div></div></section>`}
  tray();
  if(_back)restorePos(_st.sg);
}
/* Назад/вперёд: страница возвращается туда, где была (по всему сайту). Позиция хранится на каждую запись истории. */
const POSK='sg-pos',POSM={};function posMap(){try{return Object.assign({},JSON.parse(sessionStorage.getItem(POSK)||'{}'),POSM)}catch(e){return POSM}}
function savePos(){const s=history.state;if(!s||!s.sg)return;POSM[s.sg]=Math.round(scrollY||document.documentElement.scrollTop||0);try{const m=JSON.parse(sessionStorage.getItem(POSK)||'{}');m[s.sg]=POSM[s.sg];const ks=Object.keys(m);if(ks.length>300)delete m[ks[0]];sessionStorage.setItem(POSK,JSON.stringify(m))}catch(e){}}
let _posT=0;addEventListener('scroll',()=>{clearTimeout(_posT);_posT=setTimeout(savePos,80)},{passive:true});
/* перед переходом по ссылке запоминаем место немедленно (на телефоне прокрутка с инерцией может не успеть сохраниться) */
document.addEventListener('click',e=>{if(e.target.closest('a[href^="#"],[data-cat],.c3'))savePos()},true);
addEventListener('pagehide',savePos);
try{history.scrollRestoration='manual'}catch(e){}
function restorePos(id){const y=posMap()[id];if(y==null){scrollTo(0,0);return}let n=0;const go=()=>{scrollTo(0,y);if(Math.abs((scrollY||0)-y)>4&&n++<50)setTimeout(go,100)};go()}
let I18={};
const CYR=/[А-Яа-яЁё]/;
function trStr(t){if(!t||!CYR.test(t))return t;const k=t.replace(/\s+/g,' ').trim();if(I18.ui[k]!==undefined)return I18.ui[k];
 let o=k;for(const [re,to] of (I18.rx||[]))if(re.test(o)){o=o.replace(re,to);break}
 if(CYR.test(o))o=o.split(' · ').map(p=>{const q=p.trim();if(I18.ui[q]!==undefined)return I18.ui[q];let r=q;for(const [re,to] of (I18.units||[]))r=r.replace(re,to);return I18.ui[r]??r}).join(' · ');
 return o}
function trNode(root){if(lang==='ru'||!I18.ui)return;const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const v=n.nodeValue;if(!CYR.test(v)||n.parentElement?.closest('script,style,[data-notr]'))continue;const t=v.trim();const r=trStr(t);if(r!==t)n.nodeValue=v.replace(t,r)}
 (root.querySelectorAll?root.querySelectorAll('[placeholder],[aria-label],[title]'):[]).forEach(e=>['placeholder','aria-label','title'].forEach(a=>{const x=e.getAttribute(a);if(x&&CYR.test(x)){const r=trStr(x);if(r!==x)e.setAttribute(a,r)}}))
 root.querySelectorAll&&root.querySelectorAll('[placeholder],[aria-label]').forEach(e=>{for(const a of['placeholder','aria-label']){const v=e.getAttribute(a);if(v&&I18.ui[v])e.setAttribute(a,I18.ui[v])}})}
const trObs=new MutationObserver(ms=>{if(lang==='ru')return;for(const m of ms)m.addedNodes.forEach(x=>{if(x.nodeType===1)trNode(x)})});
async function loadI18(){I18={};if(lang==='ru')return;if(lang!=='en'){try{I18=await getJSON(`data/i18n/${lang}.json`)}catch(e){I18={}}}if(!I18.ui&&window.I18_EN)I18=window.I18_EN}
function initLang(){
  const s=$('#lang');const sh=matchMedia('(max-width:900px)').matches;s.innerHTML=LANGS.map(([c,n])=>`<option value="${c}">${sh?c.toUpperCase()+' · '+n:n}</option>`).join('');s.value=lang;if(sh){const o=s.options[s.selectedIndex];if(o)o.textContent=lang.toUpperCase()}s.addEventListener('focus',()=>{if(sh)[...s.options].forEach((o,i)=>o.textContent=LANGS[i][0].toUpperCase()+' · '+LANGS[i][1])});s.addEventListener('blur',()=>{if(sh){const o=s.options[s.selectedIndex];if(o)o.textContent=s.value.toUpperCase()}});
  const apply=()=>{document.documentElement.lang=lang;document.documentElement.dir=RTL.includes(lang)?'rtl':'ltr';document.querySelectorAll('[data-t]').forEach(e=>{e.dataset.ru=e.dataset.ru||e.textContent;e.textContent=t(e.dataset.t,e.dataset.ru)})};
  s.onchange=async()=>{lang=s.value;store.set('sg-lang',lang);await loadI18();apply();await route();trNode(document.body);if(!['ru','en'].includes(lang))toast(`${LANGS.find(l=>l[0]===lang)[1]}: translation in progress — showing English for now`)};
  apply();loadI18().then(()=>trNode(document.body));trObs.observe(document.body,{childList:true,subtree:true});
}
function initMode(){
  const d=document.documentElement,b=$('#modeBtn'),m=$('#mmenu');if(!b)return;
  const mark=()=>m.querySelectorAll('button').forEach(x=>{const on=x.dataset.themeSet?x.dataset.themeSet===d.dataset.theme:x.dataset.fxSet===d.dataset.fx;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)});mark();
  b.onclick=e=>{e.stopPropagation();m.hidden=!m.hidden;b.setAttribute('aria-expanded',!m.hidden);mark()};
  m.onclick=e=>{const x=e.target.closest('button');if(!x)return;if(x.dataset.themeSet){d.dataset.theme=x.dataset.themeSet;store.set('sg-theme',d.dataset.theme)}if(x.dataset.fxSet){d.dataset.fx=x.dataset.fxSet;store.set('sg-fx',d.dataset.fx)}mark()};
  document.addEventListener('click',e=>{if(!m.hidden&&!e.target.closest('.mode')){m.hidden=true;b.setAttribute('aria-expanded',false)}});
}
/* ===================== Цены, страна/валюта, «что нового» ===================== */
const GEO=[['KZ','Казахстан','KZT','₸'],['US','США','USD','$'],['RU','Россия','RUB','₽'],['DE','Германия','EUR','€'],['GB','Великобритания','GBP','£'],['FR','Франция','EUR','€'],['ES','Испания','EUR','€'],['IT','Италия','EUR','€'],['PL','Польша','PLN','zł'],['UA','Украина','UAH','₴'],['UZ','Узбекистан','UZS','сўм'],['TR','Турция','TRY','₺'],['AE','ОАЭ','AED','د.إ'],['IN','Индия','INR','₹'],['CN','Китай','CNY','¥'],['JP','Япония','JPY','¥'],['KR','Южная Корея','KRW','₩'],['BR','Бразилия','BRL','R$'],['CA','Канада','CAD','$'],['VN','Вьетнам','VND','₫']];
const geoGuess=()=>{const tz=(Intl.DateTimeFormat().resolvedOptions().timeZone||'');const m={'Asia/Almaty':'KZ','Asia/Qostanay':'KZ','Asia/Aqtobe':'KZ','Asia/Oral':'KZ','Europe/Moscow':'RU','Europe/Berlin':'DE','Europe/London':'GB','Europe/Paris':'FR','Europe/Madrid':'ES','Europe/Rome':'IT','Europe/Warsaw':'PL','Europe/Kyiv':'UA','Europe/Kiev':'UA','Asia/Tashkent':'UZ','Europe/Istanbul':'TR','Asia/Dubai':'AE','Asia/Kolkata':'IN','Asia/Shanghai':'CN','Asia/Tokyo':'JP','Asia/Seoul':'KR','America/Sao_Paulo':'BR','America/Toronto':'CA','Asia/Ho_Chi_Minh':'VN','Asia/Saigon':'VN'};if(m[tz])return m[tz];if(tz.startsWith('America/'))return 'US';return 'US'};
let geo=store.get('sg-geo',null)||{c:geoGuess(),cur:null,auto:1};
const gN=g=>lang==='ru'?g[1]:((I18.ui||{})[g[1]]||g[1]);const geoRow=()=>GEO.find(g=>g[0]===geo.c)||GEO[1];const curOf=()=>geo.cur||geoRow()[2];
function geoPaint(){const b=document.querySelector('#geo8 b');if(b)b.textContent=geo.c+' · '+curOf();}
function sheet(html,cls=''){document.querySelector('.sh8')?.remove();const d=document.createElement('div');d.className='sh8 '+cls;d.innerHTML=`<div class="sh8w" role="dialog">${html}</div>`;document.body.appendChild(d);requestAnimationFrame(()=>d.classList.add('on'));d.addEventListener('click',e=>{if(e.target===d||e.target.closest('[data-x8]')){d.classList.remove('on');setTimeout(()=>d.remove(),200)}});if(lang!=='ru')trNode(d);return d}
function geoSheet(){const curs=[...new Set(GEO.map(g=>g[2]))];const d=sheet(`<div class="sh8h"><b>Страна и валюта</b><button class="x8" data-x8>×</button></div>
 <p class="mute" style="margin:0 0 12px">Страна решает, какие магазины, версии и сети связи показывать. Валюта — в какой пересчитывать цены всех стран.</p>
 <label class="f8">Страна<select data-g="c">${GEO.map(g=>`<option value="${g[0]}"${g[0]===geo.c?' selected':''}>${esc(gN(g))}</option>`).join('')}</select></label>
 <label class="f8">Валюта<select data-g="cur"><option value="">По стране (${esc(geoRow()[2])})</option>${curs.map(c=>`<option${geo.cur===c?' selected':''}>${c}</option>`).join('')}</select></label>
 <button class="btn p" data-x8 style="width:100%;margin-top:8px">Готово</button>`);
 d.addEventListener('change',e=>{const k=e.target.dataset.g;if(!k)return;geo[k]=e.target.value||null;geo.auto=0;store.set('sg-geo',geo);geoPaint()})}
function geoHint(){if(!geo.auto||sessionStorage.getItem('sg-geoh'))return;sessionStorage.setItem('sg-geoh','1');const t=document.createElement('div');t.className='gh8';t.innerHTML=`<span>Показываем для: <b>${esc(gN(geoRow()))} · ${esc(curOf())}</b></span><button class="btn ghost" data-gh="ch">Изменить</button><button class="x8" data-gh="x">×</button>`;document.body.appendChild(t);if(lang!=='ru')trNode(t);t.addEventListener('click',e=>{const a=e.target.dataset.gh;if(a==='ch')geoSheet();if(a){t.remove();if(a==='x'){geo.auto=0;store.set('sg-geo',geo)}}});setTimeout(()=>t.remove(),12000)}
document.addEventListener('click',e=>{if(e.target.closest('#geo8'))geoSheet()});setTimeout(geoPaint,0);
function priceSheet(cat,id,title,vars,img){let sel=vars[0]||'Базовая версия',cond='new';
 const draw=()=>{const d=sheet(`<div class="sh8h"><b>◈ Цены</b><button class="x8" data-x8>×</button></div>
  <div class="pv8">${img?`<img src="${img}" alt="">`:''}<div><b>${esc(title)}</b><small>${esc(sel)}</small></div>${vars.length>1?'<button class="btn ghost" data-p="ver">Изменить ⇅</button>':''}</div>
  <div class="seg8 pc8"><button data-p="new" class="${cond==='new'?'on':''}">✦ Новый<small>Нет цены</small></button><button data-p="used" class="${cond==='used'?'on':''}">♻ Б/у<small>Нет цены</small></button></div>
  <div class="pl8"><b>Все цены · ${esc(gN(geoRow()))} · ${esc(curOf())}</b><p class="mute">Проверенных предложений пока нет. Магазины подключаются по одному — цену показываем, только когда она реальная, с датой проверки. Выдумывать не будем.</p></div>
  <div class="pa8"><span>🔔 Оповещение о снижении цены</span><small>скоро · Pro</small></div>
  <div class="pa8"><span>📈 История цены и лучший месяц для покупки</span><small>после подключения магазинов</small></div>
  <p class="mute" style="font-size:12px;margin:10px 0 0"><a href="#" data-p="geo">Страна и валюта: ${esc(gN(geoRow()))} · ${esc(curOf())} — изменить</a></p>`,'price');
  d.addEventListener('click',e=>{const a=e.target.closest('[data-p]')?.dataset.p;if(!a)return;e.preventDefault();if(a==='new'||a==='used'){cond=a;draw()}if(a==='geo')geoSheet();if(a==='ver')verSheet()})};
 const verSheet=()=>{const d=sheet(`<div class="sh8h"><b>Выберите версию</b><button class="x8" data-x8>×</button></div><div class="vl8">${vars.map(v=>`<button data-v8="${esc(v)}" class="${v===sel?'on':''}"><b>${esc(v)}</b><small>Нет цены</small></button>`).join('')}</div>`);
  d.addEventListener('click',e=>{const b=e.target.closest('[data-v8]');if(b){sel=b.dataset.v8;draw()}})};
 draw()}
function whatsNew(cat,C,row,prev){const defs=M.specs[cat]||[];const out=[];C.nums.forEach((k,j)=>{const a=row[R.N+j],b=prev[R.N+j];if(typeof a!=='number'||typeof b!=='number'||a===b)return;const d=defs.find(x=>x.key===k);if(!d)return;const good=LOWER.has(k)?a<b:a>b,neu=NEUTRAL.has(k);const rel=b?Math.abs(a-b)/Math.abs(b):1;out.push({d,a,b,good,neu,rel})});
 out.sort((x,y)=>(y.neu?0:1)-(x.neu?0:1)||y.rel-x.rel);if(!out.length)return '<p class="mute">По проверенным характеристикам отличий нет.</p>';
 return out.slice(0,8).map(x=>`<div class="${x.neu?'nt':x.good?'up':'dn'}"><span>${esc(sname(x.d))}</span><b>${esc(fmtVal(x.d,x.b))} → ${esc(fmtVal(x.d,x.a))}</b><i>${x.neu?'изменилось':x.good?'лучше':'хуже'}${x.rel>=.01&&x.rel<10?' · '+(x.a>x.b?'+':'−')+Math.round(x.rel*100)+'%':''}</i></div>`).join('')}
/* ===================== Аккаунт (Supabase Auth: Google + ссылка на почту) ===================== */
const SB_URL='https://vjzfwljkdsrbcvpxpyzg.supabase.co',SB_KEY='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZqemZ3bGprZHNyYmN2cHhweXpnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTcxOTk0MzksImV4cCI6MjExMjc3NTQzOX0.N2PBAbd8tgY7A_joeUqE_EiCPFoGZol0IXfcxGHb2tc'; /* публичный anon-ключ */
let SB=null,USER=null;
async function sb(){if(SB)return SB;if(!window.supabase)await new Promise((ok,no)=>{const s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js';s.onload=ok;s.onerror=no;document.head.appendChild(s)});
 SB=window.supabase.createClient(SB_URL,SB_KEY,{auth:{persistSession:true,detectSessionInUrl:true}});SB.auth.onAuthStateChange((_e,ses)=>{USER=ses?.user||null;accPaint()});return SB}
function accPaint(){const b=document.getElementById('acc8');if(!b)return;b.textContent=USER?(USER.user_metadata?.name||USER.email||'Профиль').split(' ')[0]:(lang==='ru'?'Войти':'Sign in');b.classList.toggle('in',!!USER)}
function accSheet(){if(USER){const d=sheet(`<div class="sh8h"><b>Профиль</b><button class="x8" data-x8>×</button></div><p>${esc(USER.email||'')}</p>
  <div class="pa8"><span>♥ Избранное и сравнения синхронизируются</span><small>скоро</small></div><div class="pa8"><span>🔔 Оповещения о ценах и новинках</span><small>Pro</small></div><div class="pa8"><span>💬 Профиль на форуме</span><small>скоро</small></div>
  <button class="btn ghost" data-a="out" style="width:100%;margin-top:12px">Выйти</button>`);d.addEventListener('click',async e=>{if(e.target.dataset.a==='out'){await (await sb()).auth.signOut();d.remove()}});return}
 const d=sheet(`<div class="sh8h"><b>Вход в Smartgesta</b><button class="x8" data-x8>×</button></div>
  <p class="mute" style="margin:0 0 14px">Избранное и сравнения на всех устройствах, оповещения о ценах, форум и подписка Pro.</p>
  <button class="btn p" data-a="google" style="width:100%">Продолжить с Google</button>
  <div class="or8">или по ссылке на почту</div>
  <form data-a="mail" class="ml8"><input type="email" required placeholder="you@example.com" autocomplete="email"><button class="btn ghost">Получить ссылку</button></form>
  <p class="mute" data-a="msg" style="font-size:13px;margin:10px 0 0"></p>`);
 const msg=t=>{const m=d.querySelector('[data-a=msg]');m.textContent=t};
 const fail=()=>msg(lang==='ru'?'Вход работает на сайте smartgesta, в этом предпросмотре браузер не пускает к серверу входа.':'Sign-in works on the live site; this preview blocks the sign-in server.');
 d.addEventListener('click',async e=>{if(e.target.dataset.a!=='google')return;try{const c=await sb();const r=await c.auth.signInWithOAuth({provider:'google',options:{redirectTo:location.origin+location.pathname}});if(r.error)throw r.error}catch(err){console.warn(err);fail()}});
 d.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();const em=e.target.querySelector('input').value.trim();try{const c=await sb();const r=await c.auth.signInWithOtp({email:em,options:{emailRedirectTo:location.origin+location.pathname}});if(r.error)throw r.error;msg(lang==='ru'?'Ссылка отправлена — откройте письмо.':'Link sent — check your email.')}catch(err){console.warn(err);fail()}})}
document.addEventListener('click',e=>{if(e.target.closest('#acc8'))accSheet()});setTimeout(()=>{accPaint();if(/access_token|code=/.test(location.href))sb().catch(()=>{});else try{if(Object.keys(localStorage).some(k=>k.startsWith('sb-')))sb().then(c=>c.auth.getSession()).then(r=>{USER=r?.data?.session?.user||null;accPaint()}).catch(()=>{})}catch(e){}},0);
/* ===================== Режим редактора (для владельца) =====================
   Включается: Подвал → «Режим редактора» или адрес #edit-on. Фото хранятся в этом браузере (IndexedDB);
   «Экспорт правок» скачивает файл — его можно передать, чтобы правки попали на сайт для всех. */
const SBG={"gpus":.72,"jet-skis":.8,"computing":.78,"buses":.86,"helicopters":.86,"industrial":.86,"trucks":.86,"cars":.84,"phones":.78,"drones":.8,"marine":.8,"desktops":.74,"ships":.82,"rail":.86,"monitors":.71,"mopeds-scooters":.86,"motorcycles":.86,"laptops":.8,"tablets":.8,"cpus":.66,"robots":.86,"aircraft":.84,"cameras":.84,"vans":.86,"smartwatches":.66,"mobile-chips":.66,"boats-yachts":.84};
const SBG_ALIAS={excavators:'industrial',loaders:'industrial',cranes:'industrial','compact-equipment':'industrial',tractors:'industrial',combines:'industrial','mining-trucks':'industrial',headphones:'smartwatches',tvs:'monitors',pdas:'phones','e-readers':'tablets'};
function idb(){return new Promise((ok,no)=>{const r=indexedDB.open('sg-editor',1);r.onupgradeneeded=()=>r.result.createObjectStore('own');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function ownLoad(){const db=await idb();return new Promise(ok=>{const out={};const tx=db.transaction('own');const c=tx.objectStore('own').openCursor();c.onsuccess=()=>{const x=c.result;if(x){out[x.key]=x.value.map(i=>i.out);x.continue()}else ok(out)}})}
async function ownGet(id){const db=await idb();return new Promise(ok=>{const r=db.transaction('own').objectStore('own').get(String(id));r.onsuccess=()=>ok(r.result||[])})}
async function ownPut(id,list){const db=await idb();return new Promise(ok=>{const tx=db.transaction('own','readwrite');list.length?tx.objectStore('own').put(list,String(id)):tx.objectStore('own').delete(String(id));tx.oncomplete=()=>{OWN[id]=list.map(i=>i.out);if(!list.length)delete OWN[id];ok()}})}
const editorOn=()=>{try{return localStorage.getItem('sg-editor')==='1'}catch(e){return false}};
addEventListener('hashchange',()=>{if(location.hash==='#edit-on'){try{localStorage.setItem('sg-editor','1')}catch(e){}toast('Режим редактора включён');history.back()}if(location.hash==='#edit-off'){try{localStorage.removeItem('sg-editor')}catch(e){}toast('Режим редактора выключен');history.back()}});
function edBtn(){document.getElementById('ed8b')?.remove();const m=/^#m-([a-z0-9-]+)-(\d+)$/.exec(location.hash);if(!m||!editorOn())return;
 const b=document.createElement('button');b.id='ed8b';b.className='ed8b';b.textContent='✎ Фото модели';b.onclick=()=>edOpen(m[1],+m[2]);document.body.appendChild(b)}
addEventListener('hashchange',()=>setTimeout(edBtn,300));setTimeout(edBtn,1500);
let RMBG=null;async function removeBg(blob){if(!RMBG){toast('Загружаю нейросеть для удаления фона (один раз, ~40 МБ)…');RMBG=await import('https://cdn.jsdelivr.net/npm/@imgly/background-removal@1.5.5/+esm')}
 return RMBG.removeBackground(blob,{publicPath:'https://cdn.jsdelivr.net/npm/@imgly/background-removal-data@1.5.5/dist/',output:{format:'image/png'}})}
const loadImg=src=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=src});
const b2u=b=>new Promise(ok=>{const r=new FileReader();r.onload=()=>ok(r.result);r.readAsDataURL(b)});
async function compose(it,cat){const bgKey=it.bg==='none'?null:(it.bg||SBG_ALIAS[cat]||cat);const src=await loadImg(it.cut||it.src);
 let W=1600,H=1200,bg=null;if(bgKey&&SBG[bgKey]!==undefined){bg=await loadImg(`assets/studio/${bgKey}.webp`);W=bg.naturalWidth;H=bg.naturalHeight}
 const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');if(bg)g.drawImage(bg,0,0,W,H);else if(!it.cut){g.fillStyle='#0c0e18';g.fillRect(0,0,W,H)}
 const floor=bgKey?SBG[bgKey]:.88,sc=(it.scale||70)/100,fit=Math.min(W*.9/src.width,H*.8/src.height)*sc/.7;const w=src.width*fit,h=src.height*fit;
 const x=(W-w)/2+(it.dx||0)/100*W,y=H*floor-h+(it.dy||0)/100*H;
 if(it.cut&&bg){g.save();g.globalAlpha=.45;g.filter='blur(18px)';g.fillStyle='#000';g.beginPath();g.ellipse(x+w/2,y+h,w*.42,h*.035+8,0,0,Math.PI*2);g.fill();g.restore()}
 g.drawImage(src,x,y,w,h);return c.toDataURL('image/webp',.9)}
async function renderPress(box,id){const el=box.querySelector('[data-press]');const p=PRESS[id];if(!el||!p)return;const all=await pressAll(id).catch(()=>[]);
 const col={};Object.entries(p.c).forEach(([c,x])=>x.i.forEach(i=>col[i]=x.n||c));(p.g||[]).forEach(i=>col[i]='пресс-фото');const h=HID[id]||[];
 el.innerHTML=`<h3 style="margin:14px 0 6px">Официальные фото · ${all.length} (скрыто ${h.length})</h3><p class="mute" style="margin:0 0 8px">Нажмите на фото, чтобы скрыть его на сайте; ещё раз — вернуть. Список скрытых попадает в «Экспорт всех правок».</p>
 <div class="ed8g">${all.map((u,i)=>`<button class="ed8f${h.includes(i)?' off':''}" data-ph="${i}" title="${esc(col[i]||'')}"><img src="${u}" alt="" data-ph="${i}"><small data-ph="${i}">${esc(col[i]||'')}</small>${h.includes(i)?'<b data-ph="'+i+'">скрыто</b>':''}</button>`).join('')}</div>`}
async function edOpen(cat,id){let list=await ownGet(id);const box=document.createElement('div');box.className='ed8';box.innerHTML=`<div class="ed8w" role="dialog" aria-label="Фото модели">
 <div class="ed8h"><b>Фото модели · редактор</b><span class="mute">сохраняются в этом браузере</span><button class="x8" data-x>×</button></div>
 <div class="ed8t"><label class="btn p">+ Добавить фото<input type="file" accept="image/*" multiple hidden data-add></label><button class="btn ghost" data-exp>Экспорт всех правок</button><span class="mute">Первое фото — главное. Источник и права на фото — на вашей ответственности.</span></div>
 <div class="ed8l" data-list></div><div class="ed8p" data-press></div></div>`;document.body.appendChild(box);
 renderPress(box,id);
 const render=()=>{const L=box.querySelector('[data-list]');if(!list.length){L.innerHTML='<p class="mute" style="padding:20px">Фото пока нет. Нажмите «Добавить фото».</p>';return}
  L.innerHTML=list.map((it,i)=>`<div class="ed8i" data-i="${i}"><img src="${it.out}" alt=""><div class="ed8c">
   <div class="row"><button class="btn ghost" data-act="rmbg">${it.cut?'✓ Фон удалён':'Удалить фон'}</button><select data-act="bg"><option value="">Фон раздела</option><option value="none"${it.bg==='none'?' selected':''}>Без фона</option>${Object.keys(SBG).map(k=>`<option value="${k}"${it.bg===k?' selected':''}>${k}</option>`).join('')}</select></div>
   <label>Размер <input type="range" min="20" max="140" value="${it.scale||70}" data-act="scale"></label>
   <label>Влево / вправо <input type="range" min="-40" max="40" value="${it.dx||0}" data-act="dx"></label>
   <label>Вверх / вниз <input type="range" min="-40" max="40" value="${it.dy||0}" data-act="dy"></label>
   <div class="row"><button class="btn ghost" data-act="first"${i?'':' disabled'}>Сделать главным</button><button class="btn ghost" data-act="del">Удалить</button></div></div></div>`).join('')};
 const save=async()=>{await ownPut(id,list);FULL[id]=null;TILE[id]=null};
 const redo=async i=>{list[i].out=await compose(list[i],cat);render();await save()};
 box.addEventListener('click',async e=>{const t=e.target;if(t.dataset.x!==undefined||t===box){box.remove();route();return}
  if(t.dataset.ph!==undefined){const f=+t.dataset.ph;const L=HID[id]=HID[id]||[];const j=L.indexOf(f);j>=0?L.splice(j,1):L.push(f);if(!L.length)delete HID[id];hidSave(id);renderPress(box,id);return}
  if(t.dataset.exp!==undefined){const db=await idb();const all={};await new Promise(ok=>{const c=db.transaction('own').objectStore('own').openCursor();c.onsuccess=()=>{const x=c.result;if(x){all[x.key]=x.value.map(v=>({out:v.out,bg:v.bg,scale:v.scale,dx:v.dx,dy:v.dy,name:v.name}));x.continue()}else ok()}});
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({smartgesta_edits:1,at:new Date().toISOString(),models:all,hidden:HID})],{type:'application/json'}));a.download='smartgesta-edits.json';a.click();return}
  const it=t.closest('[data-i]');if(!it)return;const i=+it.dataset.i,act=t.dataset.act;
  if(act==='del'){list.splice(i,1);render();await save()}
  if(act==='first'){list.unshift(...list.splice(i,1));render();await save()}
  if(act==='rmbg'&&!list[i].cut){t.disabled=true;t.textContent='Удаляю фон…';try{const blob=await (await fetch(list[i].src)).blob();list[i].cut=await b2u(await removeBg(blob));await redo(i)}catch(err){console.error(err);toast('Не удалось удалить фон: нейросеть не загрузилась');render()}}});
 box.addEventListener('change',async e=>{const t=e.target;if(t.dataset.add!==undefined){for(const f of t.files){const src=await b2u(f);const item={src,name:f.name,scale:70,dx:0,dy:0,bg:''};item.out=await compose(item,cat);list.push(item)}render();await save();return}
  const it=t.closest('[data-i]');if(!it)return;const i=+it.dataset.i;const act=t.dataset.act;if(act==='bg'){list[i].bg=t.value;await redo(i)}});
 let tm;box.addEventListener('input',e=>{const t=e.target;const it=t.closest('[data-i]');if(!it||t.type!=='range')return;const i=+it.dataset.i;list[i][t.dataset.act]=+t.value;clearTimeout(tm);tm=setTimeout(()=>redo(i),250)});
 render()}

(async()=>{
  try{M=await getJSON('data/meta.json');M.categories=M.categories.filter(c=>c.slug!=='appliances'&&c.parent!=='appliances');MD=await getJSON('data/media.json').catch(()=>({ids:{},top:{}}));[VIDS,PRESS,REL,M3D]=await Promise.all([getJSON('data/videos.json').catch(()=>({})),getJSON('data/press.json').catch(()=>({})),getJSON('data/rel.json').catch(()=>({})),getJSON('data/m3d.json').catch(()=>({}))]);}catch(e){app.innerHTML='<section class="load"><div class="in">Не удалось загрузить данные. Обнови страницу.</div></section>';return}
  initLang();initMode();upd();try{OWN=await ownLoad()}catch(e){}route();window.addEventListener('hashchange',route);
  setTimeout(()=>getSearch(),2500);
})();
}

/* шапка: вниз — скрыть, вверх — показать */
(()=>{const h=document.querySelector('header.top');if(!h)return;let y0=scrollY,tick=false;
addEventListener('scroll',()=>{if(tick)return;tick=true;requestAnimationFrame(()=>{const y=scrollY,d=y-y0;
if(y<80||d<-6)h.classList.remove('hide');else if(d>6&&!h.contains(document.activeElement)&&!document.querySelector('#mmenu:not([hidden]),.menu.open'))h.classList.add('hide');
if(Math.abs(d)>6)y0=y;tick=false})},{passive:true});
addEventListener('hashchange',()=>h.classList.remove('hide'))})();

/* Герой: параллакс за курсором (только где есть мышь и движение не отключено) */
(()=>{if(!matchMedia('(hover:hover) and (pointer:fine)').matches||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 let raf=0,tx=0,ty=0;
 addEventListener('pointermove',e=>{const st=document.querySelector('.stage5');if(!st||document.documentElement.dataset.fx==='off')return;
  const r=st.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)return;
  tx=Math.max(-1,Math.min(1,(e.clientX-(r.left+r.width/2))/(r.width/1.4)));ty=Math.max(-1,Math.min(1,(e.clientY-(r.top+r.height/2))/(r.height/1.4)));
  if(!raf)raf=requestAnimationFrame(()=>{raf=0;st.style.setProperty('--px',tx.toFixed(3));st.style.setProperty('--py',ty.toFixed(3))})},{passive:true})})();


/* Главная: мозаика разделов с готовыми картинками владельца (assets/home/<раздел>.webp) */
const HM=[
 ['Мобильные устройства',[['phones','Смартфоны','m'],['tablets','Планшеты','m'],['smartwatches','Умные часы','m'],['headphones','Наушники и аксессуары','m']]],
 ['Компьютеры и комплектующие',[['desktops','Настольные ПК','S'],['laptops','Ноутбуки','w'],['monitors','Мониторы','w'],['gpus','Видеокарты','w'],['cpus','Процессоры','s'],['mobile-chips','Мобильные чипы','s']]],
 ['Транспорт',[['cars','Легковые автомобили','W'],['motorcycles','Мотоциклы','s'],['mopeds-scooters','Мопеды и скутеры','s'],['trucks','Грузовики и тягачи','w'],['buses','Автобусы','w'],['vans','Фургоны и минивэны','w'],['rail','Поезда','W']]],
 ['Авиация',[['drones','Дроны','S'],['aircraft','Самолёты','w'],['helicopters','Вертолёты','w']]],
 ['Водный транспорт',[['boats-yachts','Яхты и катера','w'],['jet-skis','Гидроциклы','w'],['ships','Суда и паромы','W']]],
 ['Спецтехника, роботы и камеры',[['industrial','Спецтехника','W','Экскаваторы, погрузчики, тракторы, комбайны, краны'],['robots','Роботы','S'],['cameras','Фото- и видеокамеры','S']]]];
function homeMosaic(M,fmtN,esc){
 const cnt=slug=>{if(slug==='industrial')return M.categories.filter(c=>c.parent==='industrial').reduce((s,c)=>s+(c.models||0),0);const c=M.categories.find(c=>c.slug===slug);return c?c.models||0:0};
 return HM.map(([title,items])=>{const tot=items.reduce((s,it)=>s+cnt(it[0]),0);
  return `<div class="hw6"><h3>${esc(title)}<small>${tot?fmtN(tot)+' '+plural(tot,'модель','модели','моделей'):''}</small></h3><div class="hg6">${items.map(([slug,name,r,sub])=>{const n=cnt(slug);const href=slug==='industrial'?'#w-industrial':'#c-'+slug;
   const tb=sub||(M.topBrands[slug]||[]).slice(0,3).map(b=>b[0]).join(', ');
   return `<a class="ht6 r-${r}${n?'':' soon'}" href="${href}"><img src="assets/home/${slug}.webp" alt="${esc(name)}" loading="lazy" decoding="async"><span class="tx"><b>${esc(name)}</b><em>${n?fmtN(n)+' '+plural(n,'модель','модели','моделей'):'Скоро'}</em>${tb?`<i>${esc(tb)}</i>`:''}</span></a>`}).join('')}</div></div>`}).join('')}
function plural(n,a,b,c){n=Math.abs(n)%100;const n1=n%10;if(n>10&&n<20)return c;if(n1>1&&n1<5)return b;if(n1===1)return a;return c}

/* Скорость: анимации первого экрана работают, только пока он виден */
(()=>{const io=new IntersectionObserver(es=>es.forEach(e=>e.target.classList.toggle('off',!e.isIntersecting)));
 new MutationObserver(()=>{const h=document.querySelector('.hero5:not([data-io])');if(h){h.dataset.io=1;io.observe(h)}}).observe(document.getElementById('app'),{childList:true})})();

/* ===== Полоса категорий: то, что не влезло, — в «Ещё»; колесо мыши листает вбок ===== */
(()=>{const nav=document.querySelector('.chips8'),more=document.querySelector('.more8');if(!nav||!more)return;
 const btn=more.querySelector('.mbtn8'),list=more.querySelector('.mlist8');const all=[...nav.children];
 function fit(){all.forEach(c=>{c.hidden=false;nav.appendChild(c)});list.innerHTML='';if(innerWidth<=900){more.hidden=true;return}
  const max=nav.parentElement.clientWidth-more.offsetWidth-24;let w=0,over=[];
  all.forEach(c=>{w+=c.offsetWidth+8;if(w>max&&!c.classList.contains('all'))over.push(c)});
  over.forEach(c=>{c.hidden=true;const a=c.cloneNode(true);a.hidden=false;a.classList.add('mi8');list.appendChild(a)});more.hidden=!over.length}
 btn.onclick=e=>{e.stopPropagation();list.hidden=!list.hidden;btn.setAttribute('aria-expanded',!list.hidden)};
 document.addEventListener('click',e=>{if(!e.target.closest('.more8')){list.hidden=true;btn.setAttribute('aria-expanded',false)}});
 nav.addEventListener('wheel',e=>{if(Math.abs(e.deltaY)>Math.abs(e.deltaX)&&nav.scrollWidth>nav.clientWidth){nav.scrollLeft+=e.deltaY;e.preventDefault()}},{passive:false});
 let t;addEventListener('resize',()=>{clearTimeout(t);t=setTimeout(fit,150)});document.fonts?.ready.then(fit);fit()})();
/* ===== Плашка Pro: появляется через 3 с, закрывается и не мешает ===== */
(()=>{const p=document.getElementById('pro8');if(!p)return;let off=false;try{off=sessionStorage.getItem('sg-pro8')==='0'||localStorage.getItem('sg-pro')}catch(e){}
 if(off)return;setTimeout(()=>{if(!/^#pro/.test(location.hash))p.hidden=false},3000);
 p.querySelector('.x8').onclick=()=>{p.hidden=true;try{sessionStorage.setItem('sg-pro8','0')}catch(e){}};
 addEventListener('hashchange',()=>{if(/^#pro/.test(location.hash))p.hidden=true})})();

/* Видео: настоящий проигрыватель только по клику (youtube-nocookie), только проверенные ролики */
document.addEventListener('click',e=>{const b=e.target.closest('[data-v]');if(!b)return;const box=document.getElementById('vid9');if(!box)return;const id=b.dataset.v;
 if(!/^[\w-]{6,20}$/.test(id))return;box.innerHTML=`<iframe src="https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0" title="Видео" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" loading="lazy"></iframe>`;
 document.querySelectorAll('.vl9 [data-v]').forEach(x=>x.classList.toggle('on',x.dataset.v===id))});

/* ===== Горизонтальные ленты по всему сайту: стрелки, колесо мыши, перетаскивание ===== */
(()=>{const SEL='.rail,.nr7,.rv,.chips,.mrow,.lrail,.hscroll,[data-hs],.sth,.cards-row,#rv .mgrid,.gen-rail';
 function hs(el){const cs=getComputedStyle(el);return /(auto|scroll)/.test(cs.overflowX)&&el.scrollWidth>el.clientWidth+8}
 function enhance(el){if(el._hs||el.closest('.chips8,.tn8,.pal'))return;el._hs=1;
  const wrap=document.createElement('div');wrap.className='hsw';el.parentNode.insertBefore(wrap,el);wrap.appendChild(el);
  const mk=(d,t)=>{const b=document.createElement('button');b.type='button';b.className='hsa '+d;b.setAttribute('aria-label',t);b.textContent=d==='l'?'‹':'›';b.onclick=()=>el.scrollBy({left:(d==='l'?-1:1)*el.clientWidth*.85,behavior:'smooth'});wrap.appendChild(b);return b};
  const L=mk('l','Прокрутить влево'),R=mk('r','Прокрутить вправо');
  const upd=()=>{const can=el.scrollWidth>el.clientWidth+8;L.hidden=!can||el.scrollLeft<=4;R.hidden=!can||el.scrollLeft+el.clientWidth>=el.scrollWidth-4;wrap.classList.toggle('fl',!L.hidden);wrap.classList.toggle('fr',!R.hidden)};
  el.addEventListener('scroll',upd,{passive:true});addEventListener('resize',upd);setTimeout(upd,300);upd();
  el.addEventListener('wheel',e=>{if(Math.abs(e.deltaX)>Math.abs(e.deltaY)||e.shiftKey)return;const dir=Math.sign(e.deltaY);const atEnd=dir>0?el.scrollLeft+el.clientWidth>=el.scrollWidth-2:el.scrollLeft<=0;if(atEnd)return;el.scrollLeft+=e.deltaY;e.preventDefault()},{passive:false});
  let down=null;el.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button)return;down={x:e.clientX,s:el.scrollLeft,m:0}});
  addEventListener('pointermove',e=>{if(!down)return;const dx=e.clientX-down.x;if(Math.abs(dx)>5){down.m=1;el.scrollLeft=down.s-dx;el.classList.add('drag')}});
  addEventListener('pointerup',()=>{if(down&&down.m){const stop=ev=>{ev.preventDefault();ev.stopPropagation()};el.addEventListener('click',stop,{capture:true,once:true});setTimeout(()=>el.removeEventListener('click',stop,true),50)}down=null;el.classList.remove('drag')})}
 const scan=()=>document.querySelectorAll('#app *').forEach(el=>{if(!el._hs&&(el.matches(SEL)||(el.children.length>2&&hs(el))))if(hs(el))enhance(el)});
 let t;new MutationObserver(()=>{clearTimeout(t);t=setTimeout(scan,250)}).observe(document.getElementById('app'),{childList:true,subtree:true});addEventListener('load',scan);setTimeout(scan,1500)})();

{

const $=i=>document.getElementById(i), esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const T={
kr:{h1:'Қарақалпақ телеграм каналлары рейтинги',intro:'Қайсы канал ең көп оқылады? Каналлар бир посттың әдетте неше рет қаралатуғыны бойынша дизилген.',when:'{n} канал. Санлар оқылған ўақыт: {d}',find:'Канал излеў',order:'Тәртип',topics:'Бөлимлер',s_views:'Қаралыў',s_subs:'Жазылыўшы',s_ratio:'Оқылыў үлеси',none:'Бундай канал табылмады.',
h_views:'Каналдың бир посты әдетте неше рет қаралады.',h_subs:'Каналға неше адам жазылған.',h_ratio:'Бир посттың қаралыўы жазылыўшылар санының неше проценти. 100 проценттен көп болса, постты канал сыртындағы адамлар да оқыған.',
u_views:'қаралыў',u_subs:'жазылыўшы',u_ratio:'оқылыў үлеси',k:'мың',
last:'Соңғы {n} посттың қаралыўы, ескисинен жаңасына',lastpost:'Соңғы пост',open:'Каналды ашыў',card:'Орын карточкасы',share:'Орнымды бөлисиў',whole:'улыўма дизимде {r}-орын',stat:'Күнлик статистика',full:'Толық статистика',nostat:'Күнлик санлар енди жыйналып атыр. График ертеңнен баслап көринеди.',send:'Сүўретти бөлисиў',among:'Қарақалпақ телеграм каналлары арасында',incat:'«{c}» бөлиминде {r}-орын',rise:'Тез өсип атырған каналлар',risep:'Соңғы 7 күнде жазылыўшылары ең тез көбейген каналлар.',place:'-орын',hold2:'Сүўретти каналыңызда бөлисиң.',
hold:'Сүўретти басып турып сақлаң ҳәм каналыңызда бөлисиң.',tg:'Телеграмда бөлисиў',save:'Сүўретти сақлаў',close:'Жабыў',sh:'{t}: қарақалпақ телеграм каналлары рейтингинде {r}-орын',perpost:'қаралыў әдеттеги бир постта',
add:'Каналыңыз бул жерде жоқ па?',addp:'Канал қарақалпақ тилинде ҳәм ашық болса, атын бизге жибериң. Тексерип, рейтингке қосамыз.',addb:'Канал усыныў',how:'Қалай есаплаймыз',
rules:['Ҳәр каналдан соңғы 90 күнде шыққан постларды аламыз: ең көби менен 10 пост, ең жаңалары. Ески постлар есапланбайды.','Посттың шыққанына кеминде бир күн болыўы керек. Жаңа пост еле толық оқылып үлгермейди.','Олардың қаралыўын азынан көбине қарай дизип, қақ ортасындағы санды аламыз. Сонлықтан айрықша көп қаралған бир-еки пост орынды өзгертпейди.','Санлар каналлардың Телеграмдағы ашық бетлеринен алынады. Telegram үлкен санларды дөңгелеклеп көрсетеди.','Дизимде соңғы 30 күнде пост шығарған, кеминде 50 жазылыўшысы бар каналлар турады. Постлары толық ямаса бир бөлеги қарақалпақ тилинде болыўы керек.','Бул барлық қарақалпақ каналларының толық дизими емес, биз тапқан каналлар.','ÁLEM 24 каналы да усы қағыйда бойынша есапланады.'],
cats:{all:'Барлығы',news:'Жаңалық',law:'Ҳуқық',gov:'Рәсмий',area:'Районлар',faith:'Дин',sport:'Спорт',art:'Мәденият',jobs:'Жумыс',edu:'Билимлендириў',health:'Денсаўлық',fun:'Юмор',ads:'Дағаза'},
m:['январь','февраль','март','апрель','май','июнь','июль','август','сентябрь','октябрь','ноябрь','декабрь']},
lt:{h1:'Qaraqalpaq telegram kanalları reytingi',intro:'Qaysı kanal eń kóp oqıladı? Kanallar bir posttıń ádette neshe ret qaralatuǵını boyınsha dizilgen.',when:'{n} kanal. Sanlar oqılǵan waqıt: {d}',find:'Kanal izlew',order:'Tártip',topics:'Bólimler',s_views:'Qaralıw',s_subs:'Jazılıwshı',s_ratio:'Oqılıw úlesi',none:'Bunday kanal tabılmadı.',
h_views:'Kanaldıń bir postı ádette neshe ret qaraladı.',h_subs:'Kanalǵa neshe adam jazılǵan.',h_ratio:'Bir posttıń qaralıwı jazılıwshılar sanınıń neshe procenti. 100 procentten kóp bolsa, posttı kanal sırtındaǵı adamlar da oqıǵan.',
u_views:'qaralıw',u_subs:'jazılıwshı',u_ratio:'oqılıw úlesi',k:'mıń',
last:'Sońǵı {n} posttıń qaralıwı, eskisinen jańasına',lastpost:'Sońǵı post',open:'Kanaldı ashıw',card:'Orın kartochkası',share:'Ornımdı bólisiw',whole:'ulıwma dizimde {r}-orın',stat:'Kúnlik statistika',full:'Tolıq statistika',nostat:'Kúnlik sanlar endi jıynalıp atır. Grafik erteńnen baslap kórinedi.',send:'Súwretti bólisiw',among:'Qaraqalpaq telegram kanalları arasında',incat:'«{c}» bóliminde {r}-orın',rise:'Tez ósip atırǵan kanallar',risep:'Sońǵı 7 kúnde jazılıwshıları eń tez kóbeygen kanallar.',place:'-orın',hold2:'Súwretti kanalıńızda bólisiń.',
hold:'Súwretti basıp turıp saqlań hám kanalıńızda bólisiń.',tg:'Telegramda bólisiw',save:'Súwretti saqlaw',close:'Jabıw',sh:'{t}: qaraqalpaq telegram kanalları reytinginde {r}-orın',perpost:'qaralıw ádettegi bir postta',
add:'Kanalıńız bul jerde joq pa?',addp:'Kanal qaraqalpaq tilinde hám ashıq bolsa, atın bizge jiberiń. Tekserip, reytingke qosamız.',addb:'Kanal usınıw',how:'Qalay esaplaymız',
rules:['Hár kanaldan sońǵı 90 kúnde shıqqan postlardı alamız: eń kóbi menen 10 post, eń jańaları. Eski postlar esaplanbaydı.','Posttıń shıqqanına keminde bir kún bolıwı kerek. Jańa post ele tolıq oqılıp úlgermeydi.','Olardıń qaralıwın azınan kóbine qaray dizip, qaq ortasındaǵı sandı alamız. Sonlıqtan ayrıqsha kóp qaralǵan bir-eki post orındı ózgertpeydi.','Sanlar kanallardıń Telegramdaǵı ashıq betlerinen alınadı. Telegram úlken sanlardı dóńgeleklep kórsetedi.','Dizimde sońǵı 30 kúnde post shıǵarǵan, keminde 50 jazılıwshısı bar kanallar turadı. Postları tolıq yamasa bir bólegi qaraqalpaq tilinde bolıwı kerek.','Bul barlıq qaraqalpaq kanallarınıń tolıq dizimi emes, biz tapqan kanallar.','ÁLEM 24 kanalı da usı qaǵıyda boyınsha esaplanadı.'],
cats:{all:'Barlıǵı',news:'Jańalıq',law:'Huqıq',gov:'Rásmiy',area:'Rayonlar',faith:'Din',sport:'Sport',art:'Mádeniyat',jobs:'Jumıs',edu:'Bilimlendiriw',health:'Densawlıq',fun:'Yumor',ads:'Daǵaza'},
m:['yanvar','fevral','mart','aprel','may','iyun','iyul','avgust','sentyabr','oktyabr','noyabr','dekabr']}};
const D=JSON.parse($('data').textContent), L=/Latn/.test(document.documentElement.lang)?'lt':'kr'; let sort='views', cat='all', open=null, t;
const NB='\u00a0';
const dec=x=>String(x).replace('.',',');
const num=n=>n<1000?String(Math.round(n)):dec(n>=1e5?Math.round(n/1000):+(n/1000).toFixed(1))+NB+t.k;
const kk=n=>n<1000?String(n):dec(+(n/1000).toFixed(n<1e4?1:0))+'K';
const day=s=>{const [,m,d]=s.split('-');return +d+'-'+t.m[m-1]};
const ratio=c=>c.views/c.subs;
const val=(c,s)=>s=='ratio'?ratio(c):c[s];
const show=(c,s)=>s=='ratio'?Math.round(ratio(c)*100)+'%':num(c[s]);
const fill=(s,o)=>s.replace(/\{(\w)\}/g,(_,k)=>o[k]);
const name=c=>esc(c.t).replace(/(қалпақ|qalpaq)(ст|st)/gi,'$1\u00AD$2');
const av=c=>`<span class="av" aria-hidden="true">${c.img?`<img src="${esc(c.img)}" alt="">`:esc((c.t.match(/[\p{L}\p{N}]/u)||['?'])[0].toUpperCase())}</span>`;
const my=u=>'/'+(L=='kr'?'kr/':'')+'reyting/'+u.toLowerCase()+'/';


let ST;
function line(v,days,label){
  const p=v.map((y,i)=>[Date.parse(days[i]),y,days[i]]).filter(a=>a[1]!=null);if(p.length<2)return '';
  const lo=Math.min(...p.map(a=>a[1])),hi=Math.max(...p.map(a=>a[1])),pad=(hi-lo)*.12||Math.max(1,hi*.02),x=a=>(a[0]-p[0][0])/(p.at(-1)[0]-p[0][0])*100,y=a=>100-(a[1]-lo+pad)/(hi-lo+2*pad)*100,d=p.at(-1)[1]-p[0][1];
  const pts=p.map(a=>x(a).toFixed(2)+','+y(a).toFixed(2)),full=n=>n.toLocaleString('ru-RU');
  return `<figure class="ln2" data-p="${esc(JSON.stringify(p.map(a=>[+x(a).toFixed(2),+y(a).toFixed(2),day(a[2]),full(a[1])])))}"><figcaption>${label}<b>${full(p.at(-1)[1])}</b><i class="${d<0?'dn':''}">${d>0?'+':d<0?'−':''}${d?full(Math.abs(d)):''}</i></figcaption><div class="pl2"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="ar" d="M0,100L${pts.join('L')}L100,100Z"/><path class="li" d="M${pts.join('L')}"/></svg><span class="dot" style="left:100%;top:${y(p.at(-1)).toFixed(2)}%"></span><span class="tipp" hidden></span></div><div class="ax"><span>${day(p[0][2])}</span><span>${day(p.at(-1)[2])}</span></div></figure>`}
async function stat(u){
  ST=ST||fetch('/reyting/stats.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).catch(()=>null);const s=await ST,e=document.getElementById('h-'+u);if(!e||e.dataset.ok)return;e.dataset.ok=1;
  const c=s&&s.ch[u],h=c?line(c[0],s.days,t.u_subs)+line(c[1],s.days,t.u_views):'';e.innerHTML=`<h3>${t.stat}</h3>`+(h?`<div class="two2">${h}</div>`:`<p class="hint">${t.nostat}</p>`);
}
document.onpointermove=document.onpointerdown=e=>{const b=e.target.closest?.('.pl2');if(!b)return;const r=b.getBoundingClientRect(),q=(e.clientX-r.left)/r.width*100,p=JSON.parse(b.parentNode.dataset.p),n=p.reduce((a,o)=>Math.abs(o[0]-q)<Math.abs(a[0]-q)?o:a),d=b.querySelector('.dot'),i=b.querySelector('.tipp');d.style.left=n[0]+'%';d.style.top=n[1]+'%';i.hidden=false;i.textContent=n[2]+': '+n[3];i.style.left=Math.min(78,Math.max(22,n[0]))+'%'};


function wrap(x,s,w,max){const out=[];let line='';for(const p of s.split(/\s+/)){const n=line?line+' '+p:p;if(x.measureText(n).width>w&&line){out.push(line);line=p}else line=n}out.push(line);if(out.length>max){out.length=max;out[max-1]+='…'}return out}
async function card(u){
  const c=D.channels.find(c=>c.u==u),W=1080,H=1350,cv=document.createElement('canvas');cv.width=W;cv.height=H;const x=cv.getContext('2d'),F='"Libre Franklin",Arial,sans-serif',M=W/2,first=c.vr==1;
  try{await Promise.all(['800 60px '+F,'600 40px '+F].map(f=>document.fonts.load(f,'Қ3Á')))}catch{}
  const same=D.channels.filter(o=>o.c==c.c).sort((a,b)=>a.vr-b.vr),cr=c.cr||same.indexOf(c)+1,place=fill(t.incat,{c:t.cats[c.c],r:cr});
  const g=x.createLinearGradient(0,0,0,H);g.addColorStop(0,'#124091');g.addColorStop(.55,'#0b2f66');g.addColorStop(1,'#061a3b');x.fillStyle=g;x.fillRect(0,0,W,H);
  x.fillStyle='rgba(255,255,255,.055)';[210,330,480,660,880,1130].forEach((h,i)=>x.fillRect(i*180+10,H-h,160,h));
  const text=(s,y,size,weight,color,max)=>{x.font=weight+' '+size+'px '+F;x.fillStyle=color;x.fillText(s,M,y,max||936)};
  x.textBaseline='alphabetic';x.textAlign='left';x.font='800 66px '+F;x.fillStyle='#fff';x.fillText('ÁLEM 24',72,124);
  x.textAlign='right';x.font='600 32px '+F;x.fillStyle='#c3d2ec';x.fillText(day(new Date(Date.parse(D.updated)+18e6).toISOString().slice(0,10)),1008,120);x.textAlign='center';
  const cy=352,ring=(r,color)=>{x.beginPath();x.arc(M,cy,r,0,7);x.fillStyle=color;x.fill()};ring(182,'#f97316');ring(170,'#0b2f66');ring(160,'#fff');let ok=false;
  if(c.img){const im=new Image;im.src=c.img;try{await im.decode();x.save();x.beginPath();x.arc(M,cy,152,0,7);x.clip();x.imageSmoothingQuality='high';x.drawImage(im,M-152,cy-152,304,304);x.restore();ok=true}catch{}}
  if(!ok){x.textBaseline='middle';text((c.t.match(/[\p{L}\p{N}]/u)||['?'])[0].toUpperCase(),cy+10,170,800,'#0b2f66');x.textBaseline='alphabetic'}
  let size=62,ls;do{x.font='800 '+size+'px '+F;ls=wrap(x,c.t.replace(/\s*\|\s*/g,' | '),930,9);size-=4}while(ls.length>2&&size>38);if(ls.length>2){ls.length=2;ls[1]+='…'}size+=4;
  const top=ls.length>1?622:650;ls.forEach((l,i)=>text(l,top+i*(size+8),size,800,'#fff'));
  text(t.among,764,36,600,'#c3d2ec');
  const n=String(c.vr);x.font='800 330px '+F;const nw=x.measureText(n).width;x.font='800 92px '+F;const pw=x.measureText(t.place).width,l=M-(nw+pw+10)/2;x.textAlign='left';
  x.fillStyle=first?'#f97316':'#fff';x.font='800 330px '+F;x.fillText(n,l,1040);x.font='800 92px '+F;x.fillText(t.place,l+nw+10,1040);x.textAlign='center';
  x.font='800 42px '+F;const w=Math.min(936,x.measureText(place).width+84);x.fillStyle='#f97316';x.beginPath();x.moveTo(M-w/2+42,1088);x.arc(M+w/2-42,1130,42,-Math.PI/2,Math.PI/2);x.arc(M-w/2+42,1130,42,Math.PI/2,Math.PI*1.5);x.fill();text(place,1145,42,800,'#1c0d02',852);
  text(num(c.views)+NB+t.u_views+'   ·   '+num(c.subs)+NB+t.u_subs,1234,36,600,'#fff');
  text('alem24.uz/reyting',1302,40,800,'#ffb067');
  const url=cv.toDataURL('image/png'),line=fill(t.sh,{t:c.t,r:c.vr});$('cardimg').src=url;$('cardimg').alt=line+'. '+place;
  $('cardnote').textContent=t.hold;$('save').href=url;$('tgshare').href='https://t.me/share/url?url='+encodeURIComponent('https://alem24.uz'+my(c.u))+'&text='+encodeURIComponent(line);
  $('send').hidden=true;$('dlg').showModal();$('dlg').scrollTop=0;
  try{const f=new File([await(await fetch(url)).blob()],'alem24-reyting.png',{type:'image/png'});if(navigator.canShare&&navigator.canShare({files:[f]})){$('send').hidden=false;$('cardnote').textContent=t.hold2;$('send').onclick=()=>navigator.share({files:[f],text:line+' https://alem24.uz'+my(c.u)}).catch(()=>{})}}catch{}
}


$('close').onclick=()=>$('dlg').close();
$('dlg').onclick=e=>{if(e.target==$('dlg'))$('dlg').close()};

t=T[L];$('mine').onclick=()=>card(D.channels[0].u);stat(D.channels[0].u);
}
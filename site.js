{const K=document.documentElement.lang==="kaa-Cyrl",X=(a,b)=>K?b:a,W=K?["Дүйшемби","Шийшемби","Сәршемби","Пийшемби","Жума","Шемби","Екшемби"]:["Dúyshembi", "Shiyshembi", "Sárshembi", "Piyshembi", "Juma", "Shembi", "Ekshembi"],M=K?["январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]:["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentyabr", "oktyabr", "noyabr", "dekabr"],t=new Date(Date.now()+5*36e5),d=document.getElementById("d");
d.firstChild.data=W[(t.getUTCDay()+6)%7]+", "+t.getUTCDate()+"-"+M[t.getUTCMonth()];d.lastChild.textContent=" "+t.getUTCFullYear()+X("-jıl","-жыл");d.dateTime=t.toISOString().slice(0,10);
const n=s=>s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/ı/g,"i"),r=document.getElementById("r");
if(r){const ul=r.querySelector("ul"),st=r.querySelector("p"),q=document.getElementById("q");
document.querySelector("form").addEventListener("submit",async e=>{e.preventDefault();const k=n(q.value.trim());if(!k)return;const seen=new Set;ul.textContent="";
const L=f=>fetch(f).then(x=>x.json()),A=/[а-яё]/i.test(k)?"/kr/search.json":"/search.json",B=X("/search.json","/kr/search.json");
let all,own;try{all=await L(A);own=A===B?all:await L(B)}catch{all=own=[...document.querySelectorAll("main .lead h2 a,main h3 a")].map(a=>[a.textContent,a.getAttribute("href"),""])}
ul.textContent="";all.forEach(([t,,s],i)=>{const[T,u]=own[i]||[];if(u&&!seen.has(u)&&n(t+" "+s).includes(k)){seen.add(u);if(seen.size>50)return;const l=document.createElement("li"),c=document.createElement("a");c.href=u;c.textContent=T;l.append(c);ul.append(l)}});
st.textContent=seen.size?"«"+q.value.trim()+"»: "+seen.size+X(" xabar tabıldı"," хабар табылды"):"«"+q.value.trim()+X("» boyınsha hesh nárse tabılmadı","» бойынша ҳеш нәрсе табылмады");r.hidden=false});
const Q=new URLSearchParams(location.search).get("q");if(Q){q.value=Q;document.querySelector("form").requestSubmit()}
r.querySelector("button").addEventListener("click",()=>{r.hidden=true;q.value="";q.focus()})}
const c=document.getElementById("copy");if(c){c.hidden=false;c.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(document.querySelector("link[rel=canonical]").href);c.textContent=X("Silteme kóshirildi","Силтеме көширилди")}catch{c.textContent=X("Kóshirilmedi","Көширилмеди")}})}
/* the alphabet: a tap is remembered; a new reader gets the question once */
const go=v=>{try{localStorage.abc=v}catch{}},S=document.querySelectorAll(".abc a");let o=1;try{o=localStorage.abc}catch{}
S.forEach(a=>a.addEventListener("click",()=>go(a.dataset.abc)));
if(S.length&&!o){const b=document.createElement("section");b.className="ask";b.setAttribute("role","dialog");b.setAttribute("aria-label","Кирилл / Latın");
b.innerHTML='<div class="w"><p lang="kaa-Cyrl">Қайсы әлипбеде оқыйсыз?</p><p lang="kaa-Latn">Qaysı álipbede oqıysız?</p><div><a data-v="kr" lang="kaa-Cyrl">Кирилл</a><a data-v="la" lang="kaa-Latn">Latın</a></div><button type="button" aria-label="'+X("Jabıw","Жабыў")+'">×</button></div>';
b.querySelectorAll("a").forEach((a,i)=>{a.href=S[i].getAttribute("href");a.addEventListener("click",e=>{go(a.dataset.v);if((a.dataset.v==="kr")===K){e.preventDefault();b.remove()}})});
b.querySelector("button").addEventListener("click",()=>{go(X("la","kr"));b.remove()});document.body.append(b)}}

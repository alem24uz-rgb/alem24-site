{const W=["Dúyshembi", "Shiyshembi", "Sárshembi", "Piyshembi", "Juma", "Shembi", "Ekshembi"],M=["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentyabr", "oktyabr", "noyabr", "dekabr"],t=new Date(Date.now()+5*36e5),d=document.getElementById("d");
d.firstChild.data=W[(t.getUTCDay()+6)%7]+", "+t.getUTCDate()+"-"+M[t.getUTCMonth()];d.lastChild.textContent=" "+t.getUTCFullYear()+"-jıl";d.dateTime=t.toISOString().slice(0,10);
const n=s=>s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/ı/g,"i"),r=document.getElementById("r");
if(r){const ul=r.querySelector("ul"),st=r.querySelector("p"),q=document.getElementById("q");
document.querySelector("form").addEventListener("submit",e=>{e.preventDefault();const k=n(q.value.trim());if(!k)return;const seen=new Set;ul.textContent="";
for(const a of document.querySelectorAll("main .lead h2 a,main h3 a"))if(!seen.has(a.textContent)&&n(a.textContent).includes(k)){seen.add(a.textContent);const l=document.createElement("li"),c=a.cloneNode(true);l.append(c);ul.append(l)}
st.textContent=seen.size?"«"+q.value.trim()+"»: "+seen.size+" xabar tabıldı":"«"+q.value.trim()+"» boyınsha hesh nárse tabılmadı";r.hidden=false});
const Q=new URLSearchParams(location.search).get("q");if(Q){q.value=Q;document.querySelector("form").requestSubmit()}
r.querySelector("button").addEventListener("click",()=>{r.hidden=true;q.value="";q.focus()})}
const c=document.getElementById("copy");if(c){c.hidden=false;c.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(document.querySelector("link[rel=canonical]").href);c.textContent="Silteme kóshirildi"}catch{c.textContent="Kóshirilmedi"}})}}

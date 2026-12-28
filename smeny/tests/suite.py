"""Regresní sada scénářů NEJČI Směny: po každém kroku musí být data konzistentní (kontrola dat nenajde nic) a žádná JS chyba."""
import datetime,sys,json
from playwright.sync_api import sync_playwright
FILE='file:///home/claude/smeny/index.html'
DRY="""(()=>{const bak=JSON.stringify(S);const sv=S.chkLog;const n=fixWishFlags();const l=n?(S.chkLog||[]).slice(0,n).map(x=>x.t):[];S=JSON.parse(bak);buildPeople();applyRules();return l})()"""
res=[];fails=0
def run(name,steps,clock=(2026,12,11,17)):
    global fails
    with sync_playwright() as pw:
        b=pw.chromium.launch();pg=b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time=datetime.datetime(*clock));pg.goto(FILE);pg.wait_for_timeout(1200)
        bad=[]
        for i,(lbl,js) in enumerate(steps):
            try:out=pg.evaluate(js)
            except Exception as e:bad.append(f'{lbl}: EXC {str(e)[:150]}');break
            if isinstance(out,str) and out.startswith('FAIL'):bad.append(f'{lbl}: {out}')
            inc=pg.evaluate(DRY)
            if inc:bad.append(f'{lbl}: nekonzistence {inc[:3]}')
        if errs:bad.append('JS: '+'; '.join(errs[:2]))
        b.close()
    ok=not bad;fails+=0 if ok else 1;print(('OK  ' if ok else 'FAIL'),name,'' if ok else '\n     '+'\n     '.join(bad));sys.stdout.flush()
# pomocné JS
def day(pin,cond="get(%d,d)==='S'",after='2027-01-05'):return f"monthDays('2027-01').find(d=>d>'{after}'&&dayInfo(storeOf(P[{pin}]),d).open&&{cond%pin})"
def req(pin,t,why='',var='D'):return f"(()=>{{const d={day(pin) if t!='S' else day(pin,'get(%d,d)===\"\"')};window.{var}=d;commitReq({pin},'{t}',d,d,{{why:'{why}'}});return d}})()"
def cancel_last(pin):return f"(()=>{{const r=S.rq.find(r=>r.pin==={pin}&&!r.cancel);if(!r)return 'FAIL no rq';cancelRq(r);return 'ok'}})()"
NORM="(()=>{const o=[];for(const p in S.plan)for(const d in S.plan[p])if(S.plan[p][d]&&d>='2027-01-01'&&d<'2027-02-01')o.push(p+'|'+d+'|'+S.plan[p][d]);return o.sort()})()"
SNAP="(()=>{if(freeOpen('2027-01'))STORES.forEach(st=>replanStoreMonth(st,'2027-01'));window.SNAP="+NORM+";return 'ok'})()"
SAME="(()=>{const a=window.SNAP,b="+NORM+";const x=a.filter(v=>!b.includes(v)),y=b.filter(v=>!a.includes(v));return x.length||y.length?'FAIL plán jiný: chybí '+x.slice(0,4)+' navíc '+y.slice(0,4):'ok'})()"
# Opava 95 Heiserová, 286 Škaroupková; ČB 446 Bednářová, 409 Gottliebová; Blansko 380 Sychra
for pin,store in [(95,'Opava'),(446,'ČB'),(380,'Blansko')]:
    run(f'{store}: Chci volno → zrušit vrátí plán',[('snap',SNAP),('V',req(pin,'V','Rodina')),('cancel',cancel_last(pin)),('same',SAME)])
    run(f'{store}: Nemůžu → zrušit vrátí plán',[('snap',SNAP),('X',req(pin,'X')),('cancel',cancel_last(pin)),('same',SAME)])
    run(f'{store}: Chci směnu Rád → zrušit',[('snap',SNAP),('S',req(pin,'S','Rád/a bych')),('cancel',cancel_last(pin)),('same',SAME)])
    run(f'{store}: Chci směnu Musím → zrušit',[('snap',SNAP),('S',req(pin,'S','Musím (nutné)')),('cancel',cancel_last(pin)),('same',SAME)])
run('Opava: Nemůžu přepsat na Chci směnu (stejný den)',[('X',req(95,'X')),('S',"(()=>{commitReq(95,'S',window.D,window.D,{why:'Rád/a bych'});return get(95,window.D)==='X'?'FAIL zůstalo X':'ok'})()")])
run('Opava: dva lidé volno stejný den → spor, vycouvání',[('V1',req(286,'V','Rodina','D')),('V2',"(()=>{const d=window.D;const o=staffOf(SB.opava).find(c=>c.pin!==286&&get(c.pin,d)==='S'&&!c.lead);if(!o)return 'ok';commitReq(o.pin,'V',d,d,{why:'Jiné'});const sp=(S.spor||[]).find(x=>x.s===d&&x.status!=='done');if(sp)sporYield(sp,o.pin,'ved');return 'ok'})()")])
run('ČB: dovolená schválit → zrušit vrátí plán',[('snap',SNAP),('vac',"(()=>{const d="+day(409)+";const r={id:nid(),pin:409,mode:'fixed',from:d,to:d,unit:'d',len:0,note:'',created:S.today,status:'new'};S.vac.push(r);placeVac(r);return approveVac(r,true)?'ok':'FAIL neschváleno'})()"),('cancel',"(()=>{const r=S.vac[S.vac.length-1];unVac(r);r.status='cancelled';recheckVac();return 'ok'})()"),('same',SAME)])
run('Přerov: volno na část dne → zrušit',[('P',"(()=>{const d="+day(410)+";commitReq(410,'V',d,d,{part:1,lf:'15:00',lt:'19:00'});return (S.part[410]||{})[d]?'ok':'FAIL part'})()"),('cancel',cancel_last(410)),('chk',"Object.keys((S.part||{})[410]||{}).length?'FAIL part zůstal':'ok'")])
run('Štětec: 3 dny volno a zpět',[('snap',SNAP),('paint',"(()=>{S.pin=95;S.role='prodavac';S.paint='V';const ds=monthDays('2027-01').filter(d=>d>'2027-01-10'&&get(95,d)==='S').slice(0,3);window.DS=ds;ds.forEach(paintDay);return 'ok'})()"),('unpaint',"(()=>{window.DS.forEach(paintDay);return 'ok'})()"),('same',SAME)])
run('ČB: brigádnice Maxová za mě a zpět',[('snap',SNAP),('in',"(()=>{const d="+day(446)+";window.D=d;dppIn(P[446],P[990],d);return get(990,d)==='S'?'ok':'FAIL'})()"),('replan','replanKeep()'),('kept',"get(990,window.D)==='S'?'ok':'FAIL brigádnice zmizela po přepočtu'"),('out',"dppOut(P[446],P[990],window.D)"),('same',"[446,409,990].every(p=>get(p,window.D)===(window.SNAP.find(x=>x.startsWith(p+'|'+window.D+'|'))||'||').split('|')[2])?'ok':'FAIL ČB den se nevrátil'")])
run('Přepočet plánu nic nerozbije',[('V',req(95,'V','Rodina')),('X',req(286,'X')),('replan','replanKeep()'),('replan2','replanKeep()')])
run('Zamčený měsíc: nemoc → záskok, Musím po uzávěrce',[('lock',"(()=>{autoLock();return phase('2027-01')===3?'ok':'FAIL nezamčeno '+phase('2027-01')})()"),
    ('nemoc',"(()=>{const d="+day(446,after='2027-01-10')+";reportAbsence(446,d,d,'nemoc');return 'ok'})()"),
    ('musim',"(()=>{const d="+day(399,"get(%d,d)===''",'2027-01-10')+";commitReq(399,'S',d,d,{why:'Musím (nutné)'});return wishOf(399,d)&&wishOf(399,d).kolize?'ok':'FAIL Musím není u vedení'})()"),
    ('bal','balanceAll()')],clock=(2026,12,23,9))
# ===== volný režim (v106) =====
TWO="""(()=>{const st=SB.opava;const d=monthDays('2027-01').find(d=>d>'2027-01-11'&&dayInfo(st,d).typ==='wd'&&coverage(st,d).length===dayInfo(st,d).exc&&coverage(st,d).filter(x=>x.store==='opava').length>=2);
 const ws=staffOf(st).filter(x=>!isDpp(x)&&activeIn(x,'2027-01'));window.D=d;window.WS=ws.map(x=>x.pin);
 ws.forEach(x=>commitReq(x.pin,'V',d,d,{why:'Rodina'}));
 if(ws.some(x=>get(x.pin,d)==='S'))return 'FAIL volno nezapsáno';
 if((S.spor||[]).some(sp=>sp.s===d))return 'FAIL vznikl spor';if(Object.keys(S.moved||{}).some(k=>k.endsWith('|'+d)))return 'FAIL vznikla výměna';
 const n=coverage(st,d).length;window.N=n;if(n>=dayInfo(st,d).exc)return 'FAIL test: den je pořád pokrytý ('+n+')';if(!storeIssues(st,'2027-01').some(x=>x.lv==='bad'))return 'FAIL den nesvítí';return 'ok n='+n})()"""
OVER="""(()=>{const st=SB.brno;const p=staffOf(st).find(p=>!isDpp(p));const d=monthDays('2027-01').find(d=>d>'2027-01-11'&&dayInfo(st,d).open&&get(p.pin,d)===''&&legalAdd(p,d));window.D=d;window.PP=p.pin;
 commitReq(p.pin,'S',d,d,{why:'Rád/a bych'});if(get(p.pin,d)!=='S')return 'FAIL směnu nedostal(a)';replanKeep();STORES.forEach(st=>replanStoreMonth(st,'2027-01'));return get(p.pin,d)==='S'?'ok':'FAIL směna po přepočtu zmizela'})()"""
LOCK="""(()=>{S.lockAt={'2027-01':'2026-12-10'};autoLock();if(phase('2027-01')!==3)return 'FAIL nezamčeno '+lockDate('2027-01')+' '+realToday();const st=SB.opava,i=dayInfo(st,window.D);const n=coverage(st,window.D).length;return n>=i.exc?'ok':'FAIL po zamčení pořád '+n+' z '+i.exc})()"""
FOND="""(()=>{const K=['blansko','bruntal','prerov'];const bad=STORES.filter(st=>fillHome(st)!==K.includes(st.id));return bad.length?'FAIL plnění do fondu: '+bad.map(s=>s.id+'='+fillHome(s)):'ok'})()"""
MIG116="""(()=>{const ym='2027-01',K=['blansko','bruntal','prerov'];const w=JSON.stringify(S.wish),vac=JSON.stringify(S.vac);
 STORES.forEach(st=>{S.fill[st.id]=st.id!=='opava'});STORES.forEach(st=>replanStoreMonth(st,ym));
 const navic=st=>monthDays(ym).filter(d=>dayInfo(st,d).open&&coverage(st,d).length>dayInfo(st,d).min).length;const pod=()=>STORES.map(st=>monthDays(ym).filter(d=>dayInfo(st,d).open&&coverage(st,d).length<dayInfo(st,d).min).length).join();
 if(!navic(SB.modo))return 'FAIL test nic netestuje';const p0=pod(),plan=id=>JSON.stringify(staffOf(SB[id]).map(p=>monthDays(ym).map(d=>get(p.pin,d))));const k0=K.map(plan).join();
 delete S.mig116;migrate();if(STORES.some(st=>fillHome(st)!==K.includes(st.id)))return 'FAIL přepínače';
 const n=['cb','hk','mb','olhana','plzen','butovice','modo','brno'].filter(id=>navic(SB[id]));if(n.length)return 'FAIL lidé navíc: '+n;if(pod()!==p0)return 'FAIL pod minimem '+p0+' / '+pod();
 if(K.map(plan).join()!==k0)return 'FAIL změnil se plán Blansko/Bruntál/Přerov';if(JSON.stringify(S.wish)!==w||JSON.stringify(S.vac)!==vac)return 'FAIL požadavky/dovolené';
 const a=JSON.stringify(S.plan);migrate();return JSON.stringify(S.plan)===a?'ok':'FAIL migrace běží opakovaně'})()"""
run('Volný režim: 2× volno v Opavě → bez sporu, den svítí, zamčení srovná',[('snap',SNAP),('two',TWO),('lock',LOCK)],clock=(2026,12,11,17))
run('Volný režim: Chci směnu nad plán zůstane i po přepočtu',[('over',OVER)])
run('Plnění do fondu jen Blansko, Bruntál, Přerov',[('fond',FOND)])
FTL="""(()=>{const ym='2027-01';S.role='vedeni';S.netView='nastaveni';S.store=null;render();const btn=id=>document.querySelector('[data-act="fillCfg"][data-st="'+id+'"]');
 if(document.querySelectorAll('[data-act="fillCfg"]').length!==STORES.length)return 'FAIL chybí tlačítka';
 STORES.forEach(st=>replanStoreMonth(st,ym));const all=()=>JSON.stringify(STORES.map(st=>staffOf(st).map(p=>monthDays(ym).map(d=>get(p.pin,d)))));const oth=()=>JSON.stringify(STORES.filter(s=>s.id!=='modo').map(st=>staffOf(st).map(p=>monthDays(ym).map(d=>get(p.pin,d)))));
 const h=()=>staffOf(SB.modo).reduce((a,p)=>a+planned(p,ym).total,0);const a0=all(),o0=oth(),h0=h(),w0=JSON.stringify(S.wish);
 btn('modo').click();if(!fillHome(SB.modo)||btn('modo').getAttribute('aria-pressed')!=='true')return 'FAIL nezapnulo';if(!(h()>h0))return 'FAIL nepřidalo hodiny';if(oth()!==o0)return 'FAIL změnilo jiné prodejny';
 btn('modo').click();if(fillHome(SB.modo))return 'FAIL nevypnulo';if(all()!==a0)return 'FAIL vypnutí nevrátilo plán';return JSON.stringify(S.wish)===w0?'ok':'FAIL požadavky'})()"""
run('Nastavení: tlačítko plnění do fondu zapne, vypne a vrátí plán',[('btn',FTL)])
run('v116: vypnutí plnění odebere lidi navíc, zbytek beze změny',[('mig',MIG116)])

KOMP="""(()=>{const ym='2027-02';ensureMonth(ym);const st=SB.opava;const d='2027-02-11';
 commitReq(286,'V',d,d,{why:'Rodina'});commitReq(393,'V',d,d,{why:'Rodina'});commitReq(9,'X',d,d,{why:'Zdraví'});commitReq(95,'X',d,d,{why:'Zdraví'});
 const e0=kEval(st,ym);const k=kSearch(st,ym,1);const ok=k.list.find(v=>v.e.under<e0.under);if(e0.under&&!ok)return 'FAIL žádná lepší varianta';if(!ok)return 'ok (nic nechybělo)';
 if(ok.yl.some(y=>[9,95].includes(y.pin)))return 'FAIL ustoupil nutný požadavek';
 S.ym=ym;kUse('opava',ym,k.list.indexOf(ok));if(kEval(st,ym).under>ok.e.under)return 'FAIL varianta se nepoužila';
 commitReq(258,'S','2027-02-20','2027-02-20',{why:'Rád/a bych'});if(!S.kVar['opava|'+ym])return 'FAIL varianta zmizela';kOff('opava',ym);return S.kVar['opava|'+ym]?'FAIL nezrušeno':'ok'})()"""
run('Kompromis: varianta, použití, zrušení',[('komp',KOMP)])

DOH="""(()=>{const ym='2027-01';const st=SB.opava;const A=95;
 const d=monthDays(ym).find(d=>d>'2027-01-05'&&get(A,d)===''&&staffOf(st).some(c=>c.pin!==A&&get(c.pin,d)==='S')&&legalAdd(P[A],d));if(!d)return 'ok (není den)';const B=staffOf(st).find(c=>c.pin!==A&&get(c.pin,d)==='S').pin;
 commitReq(A,'S',d,d,{why:'Domluva s kolegyní',with:B});if(get(B,d)!=='S'||get(A,d)==='S')return 'FAIL změnilo se před potvrzením';
 const x=S.dohoda[S.dohoda.length-1];if(dohodaAccept(x))return 'FAIL nepřijato';STORES.forEach(s=>replanStoreMonth(s,ym));if(get(A,d)!=='S'||get(B,d)!=='')return 'FAIL po přepočtu nesedí';
 cancelRq(S.rq.find(q=>q.id===x.rid));return get(B,d)==='S'&&get(A,d)===''?'ok':'FAIL zrušení nevrátilo'})()"""
run('Domluva s kolegyní: čeká na Ano, přepočet, zrušení',[('doh',DOH)],clock=(2026,12,22,11))

RST="""(()=>{const ym='2027-01';const st=SB.opava;const ps=staffOf(st);S.pref=S.pref||{};S.pref[399]={blk:'5-6',no:[1],noWhy:'Druhá práce'};
 commitReq(286,'V','2027-01-13','2027-01-13',{why:'Rodina'});commitReq(393,'X','2027-01-14','2027-01-14',{why:'Zdraví'});const dS=monthDays(ym).find(d=>d>'2027-01-15'&&get(258,d)===''&&legalAdd(P[258],d));commitReq(258,'S',dS,dS,{why:'Musím (nutné)'});
 const dm=monthDays(ym).find(d=>d>'2027-01-16'&&get(9,d)==='S'&&!wishOf(9,d));set(9,dm,'');set(95,dm,'S');S.kVar=S.kVar||{};S.kVar['opava|'+ym]={mode:1,seed:3,off:[399]};
 const wN=JSON.stringify(ps.map(p=>Object.keys((S.wish||{})[p.pin]||{}).length)),pref=JSON.stringify(S.pref[399]),rq=(S.rq||[]).length;
 storeResetPlan('opava',ym);
 if(JSON.stringify(ps.map(p=>Object.keys((S.wish||{})[p.pin]||{}).length))!==wN)return 'FAIL smazané požadavky';if(JSON.stringify(S.pref[399])!==pref)return 'FAIL smazané nastavení';if(S.rq.length!==rq)return 'FAIL smazané rq';
 if(S.kVar['opava|'+ym])return 'FAIL kompromis zůstal';if(get(393,'2027-01-14')==='S')return 'FAIL Nemůžu nedodrženo';if(get(258,dS)!=='S')return 'FAIL Musím nedodrženo';
 if(monthDays(ym).some(d=>get(399,d)==='S'&&dow(d)===1))return 'FAIL nastavení pondělí nedodrženo';return 'ok'})()"""
run('Reset prodejny: plán znovu, požadavky a nastavení zůstanou',[('rst',RST)],clock=(2026,12,11,11))

PLK="""(()=>{const ym='2027-01';const st=SB.opava;const A=393;const before=monthDays(ym).map(d=>get(A,d)).join(',');pLockSet(A,ym,true);
 const others=staffOf(st).filter(p=>p.pin!==A);monthDays(ym).filter(d=>d>'2027-01-04'&&dayInfo(st,d).open).slice(0,8).forEach((d,i)=>{const q=others[i%others.length];if(get(q.pin,d)==='S')commitReq(q.pin,'X',d,d,{why:'Zdraví'})});
 STORES.forEach(x=>replanStoreMonth(x,ym));if(monthDays(ym).map(d=>get(A,d)).join(',')!==before)return 'FAIL zamčený plán se změnil';
 storeResetPlan('opava',ym);if(monthDays(ym).map(d=>get(A,d)).join(',')!==before)return 'FAIL reset změnil zamčený plán';
 const d=monthDays(ym).find(d=>d>'2027-01-10'&&get(A,d)==='S');commitReq(A,'V',d,d,{why:'Rodina'});return pLockOn(A,ym)?'FAIL vlastní požadavek neodemkl':'ok'})()"""
run('Zamčený plán jednotlivce: přepočty ho nemění',[('plk',PLK)],clock=(2026,12,11,11))

VIK="""(()=>{const yms=['2027-01','2027-02','2027-03','2027-04'];yms.forEach(ensureMonth);const st=SB.opava,ps=staffOf(st);
 commitReq(393,'X','2027-02-07','2027-02-07',{why:'Rodina'});commitReq(95,'S','2027-02-13','2027-02-13',{why:'Musím (nutné)'});commitReq(95,'V','2027-02-14','2027-02-14',{why:'Rodina'});
 const w=wholeWeekends;const st0=m=>{const o={pod:0,lead:0,rest:0};monthDays(m).forEach(d=>{if(!dayInfo(st,d).open)return;if(coverage(st,d).length<dayInfo(st,d).exc)o.pod++;if(coverage(st,d).length>dayInfo(st,d).min)o.pod+=100;if(leadMissing(st,d))o.lead++});ps.forEach(p=>o.rest+=restIssues(p,m).length);return JSON.stringify(o)};
 wholeWeekends=()=>0;yms.forEach(m=>replanStoreMonth(st,m));const h=()=>yms.reduce((a,m)=>a+ps.reduce((b,p)=>b+halfWeekends(p,m).length,0),0);const a=h(),c0=yms.map(st0).join();wholeWeekends=w;yms.forEach(m=>replanStoreMonth(st,m));const b=h(),c1=yms.map(st0).join();
 if(a<10)return 'FAIL test nic netestuje '+a;if(b>2)return 'FAIL půlených víkendů '+a+' → '+b;if(c0!==c1)return 'FAIL obsazení/vedoucí/odpočinek '+c0+' / '+c1;
 if(get(393,'2027-02-07')==='S')return 'FAIL Nemůžu porušeno';if(get(95,'2027-02-13')!=='S'||get(95,'2027-02-14')==='S')return 'FAIL požadavky na půl víkendu nedodrženy';
 const p1=JSON.stringify(S.plan);yms.forEach(m=>replanStoreMonth(st,m));return JSON.stringify(S.plan)===p1?'ok':'FAIL přepočet není stálý'})()"""
run('v117: víkendy vcelku, obsazení, odpočinky a požadavky drží',[('vik',VIK)],clock=(2026,12,11,11))
LK2="""(()=>{const ym='2027-01',A=393,st=SB.opava;STORES.forEach(x=>replanStoreMonth(x,ym));pLockSet(A,ym,true);const f=()=>monthDays(ym).map(d=>get(A,d)).join();const a=f();
 staffOf(st).filter(p=>p.pin!==A).forEach((p,i)=>{const d=monthDays(ym).filter(d=>d>'2027-01-05'&&get(p.pin,d)==='S')[i];commitReq(p.pin,'X',d,d,{why:'Zdraví'})});
 for(const [n,fn] of [['Přeplánovat',()=>replanAll()],['Přepočítat návrh',()=>replanKeep()],['akce',()=>replanMonths(ym+'-05',ym+'-20')],['Jak chci pracovat',()=>regenStore(st)]]){fn();if(f()!==a)return 'FAIL '+n+' změnil zamčený plán'}return PLG===0?'ok':'FAIL PLG'})()"""
run('v117: hromadné přeplánování nemění zamčený plán',[('lk',LK2)],clock=(2026,12,11,11))
WKO="""(()=>{const p=P[286];S.pref[286]={wk:2,blk:''};const m=d=>commitReq(286,'S',d,d,{why:'Rád/a bych'}).msgs.some(x=>/max 2 víkendy/.test(x.txt));
 if(m('2027-02-06')||m('2027-02-07')||m('2027-02-13'))return 'FAIL upozorňuje moc brzy';if(!m('2027-02-20'))return 'FAIL neupozornilo na třetí víkend';if(m('2027-02-24'))return 'FAIL upozorňuje u všedního dne';
 S.role='prodavac';S.pin=286;openPref();return /zadané na 3/.test($('sheet').textContent)?'ok':'FAIL chybí v Jak chci pracovat'})()"""
run('v117: upozornění na víkend navíc',[('wko',WKO)],clock=(2026,12,11,11))
VRE="""(()=>{const ym='2027-02';ensureMonth(ym);const A=95;const off=monthDays(ym).find(d=>dow(d)>0&&dow(d)<6&&d>'2027-02-08'&&get(A,d)==='');const r=commitReq(A,'D',off,off,{});const v=S.vac.find(x=>x.id===r.rec.vac);
 if(v.status!=='proposed')return 'FAIL volný den = '+v.status;cancelRq(r.rec);
 const d2=monthDays(ym).find(d=>dow(d)>0&&dow(d)<6&&d>'2027-02-10'&&get(A,d)==='S');const x={id:nid(),pin:A,mode:'fixed',from:d2,to:d2,unit:'d',len:0,note:'',created:S.today,status:'impossible',opts:[],pick:0};S.vac.unshift(x);recheckNejde();if(x.status!=='proposed')return 'FAIL nepřehodnoceno '+x.status;
 if(!S.notes.some(n=>n.id==='vr'+x.id))return 'FAIL oznámení';x.status='cancelled';
 S.netAkce=[{id:nid(),name:'Akce',from:'2027-02-15',to:'2027-02-28',stores:'all',noVac:true,mode:'plus',tent:true}];const y={id:nid(),pin:A,mode:'fixed',from:'2027-02-22',to:'2027-02-24',unit:'d',len:0,note:'',created:S.today,status:'impossible',opts:[],pick:0};S.vac.unshift(y);recheckNejde();return y.status==='impossible'?'ok':'FAIL dovolená v akci prošla'})()"""
run('v117: dovolená „nejde“ se přehodnotí',[('vre',VRE)],clock=(2026,12,11,11))
VYT="""(()=>{const ym='2027-01',G=409,D=['04','08','18','22','27'].map(x=>ym+'-'+x);STORES.forEach(x=>replanStoreMonth(x,ym));const pl=SB.plzen,cb=SB.cb;const snap=()=>JSON.stringify([pl,cb].map(st=>staffOf(st).map(p=>monthDays(ym).map(d=>get(p.pin,d)))));const a=snap();
 S.role='vedeni';S.leader=LEADERS[0];S.ym=ym;S.store='plzen';render();$('sheet').hidden=true;document.querySelector('[data-act="vypO"]').click();const sel=document.querySelector('[data-vyp="pin"]');sel.value=G;sel.dispatchEvent(new Event('change',{bubbles:true}));
 for(const d of D){const b=document.querySelector('[data-act="vypD"][data-s="'+d+'"]');if(!b||b.disabled)return 'FAIL den nejde '+d+' '+(b&&b.textContent);b.click()}
 if(!/204,5/.test($('pane').textContent))return 'FAIL souhrn hodin '+$('pane').textContent.slice(-600);document.querySelector('[data-act="vypSave"]').click();
 const ok=n=>{for(const d of D){if(get(G,d)!=='V:plzen')return 'FAIL '+n+' smazal výpomoc '+d;if(coverage(pl,d).length!==1)return 'FAIL '+n+' Plzeň '+d+' lidí '+coverage(pl,d).length;if(coverage(cb,d).length!==1)return 'FAIL '+n+' ČB '+d}return ''};
 for(const [n,f] of [['uložení',()=>0],['přepočet',()=>{replanStoreMonth(pl,ym);replanStoreMonth(cb,ym)}],['Přepočítat návrh',()=>replanKeep()],['Přeplánovat',()=>replanAll()],['akce',()=>replanMonths(ym+'-03',ym+'-09')],['reset Plzně',()=>storeResetPlan('plzen',ym)],['reset ČB',()=>storeResetPlan('cb',ym)]]){f();const e=ok(n);if(e)return e}
 if(restIssues(P[G],ym).length)return 'FAIL odpočinek';D.forEach(d=>vypDel(G,d));STORES.forEach(x=>replanStoreMonth(x,ym));return snap()===a?'ok':'FAIL zrušení nevrátilo plán'})()"""
run('v118: zadat výpomoc (ČB → Plzeň), přepočty ji nesmažou, zrušení vrátí plán',[('vyp',VYT)],clock=(2026,12,21,11))
VY2="""(()=>{const ym='2027-01',G=409,st=SB.plzen;STORES.forEach(x=>replanStoreMonth(x,ym));const T=staffOf(st).find(p=>get(p.pin,ym+'-04')==='S');reportAbsence(T.pin,ym+'-04',ym+'-14','nemoc');const d=ym+'-04',d2=ym+'-08';
 vypAdd(G,'plzen',[d],'');const r=S.cover.find(x=>x.s===d&&x.store==='plzen');if(r.status!=='filled'||r.by!==G)return 'FAIL prosba nezavřena';coverAssign(S.cover.find(x=>x.s===d2&&x.store==='plzen'),G,'ved');replanKeep();if(get(G,d)!=='V:plzen'||get(G,d2)!=='V:plzen')return 'FAIL přepočet smazal záskok';
 vypDel(G,d);if(r.status!=='open')return 'FAIL prosba se neotevřela';
 const own=monthDays(ym).find(x=>x>ym+'-10'&&dow(x)>0&&dow(x)<6&&get(G,x)==='S'&&vypChk(P[G],st,x).ok);if(own){vypAdd(G,'plzen',[own],'');if(coverage(SB.cb,own).length!==1)return 'FAIL ČB po výměně nepokryta '+own}
 const x=monthDays(ym).find(q=>q>ym+'-10'&&get(G,q)==='');commitReq(G,'X',x,x,{why:'Zdraví'});if(vypChk(P[G],st,x).ok)return 'FAIL Nemůžu nerespektováno';
 S.phase[ym]=3;const f=monthDays(ym).find(q=>vypChk(P[G],st,q).ok);if(monthDays(ym).some(q=>get(G,q)==='S'&&vypChk(P[G],st,q).ok))return 'FAIL zamčený měsíc bere směnu doma';
 S.role='vedeni';S.leader=LEADERS[0];S.ym=ym;S.store='plzen';render();openVyp('plzen',f);VYP.pin=G;vypRender();document.querySelector('[data-act="vypSave"]').click();if(get(G,f))return 'FAIL zamčeno bez důvodu';VYP.why='domluva';document.querySelector('[data-act="vypSave"]').click();return get(G,f)==='V:plzen'?'ok':'FAIL zamčeno s důvodem'})()"""
run('v118: výpomoc při nepřítomnosti, směna doma, Nemůžu, zamčený měsíc',[('vy2',VY2)],clock=(2026,12,21,11))
LST="""(()=>{const go=(role,pin)=>{S.role=role;if(pin)S.pin=pin;$('sheet').hidden=true;S.whoSet=1;render()};const L=()=>S.last||{};const G=409,K=staffOf(SB.plzen).find(p=>/Kajer/.test(p.last)).pin;['me','ved'].forEach(k=>localStorage.removeItem('nejci_smeny_'+k));S.last={};S.netView='rozpis';S.store=null;
 go('prodavac',446);if(L()[446]&&L()[446].at)return 'FAIL výchozí jméno jako jisté';if(!L()[446].qAt)return 'FAIL výchozí jméno nezapsáno jako nejisté';
 const b=document.createElement('button');b.dataset.act='whoPick';b.dataset.v=G;document.body.appendChild(b);b.click();b.remove();if(!L()[G]||!L()[G].at)return 'FAIL vybrané jméno nezapsáno';
 const j=JSON.stringify(S.last);render();render();if(JSON.stringify(S.last)!==j)return 'FAIL zapisuje při každém vykreslení';
 go('vedeni');go('prodavac',K);if(L()[K].at)return 'FAIL prohlížení vedením jako jisté';if(!L()[K].qAt)return 'FAIL nejisté chybí';
 S.netView='prehled';go('vedeni');const c=document.getElementById('lastCard');if(!c)return 'FAIL karta';const t=[...c.querySelectorAll('.lastP')].map(x=>x.innerText||x.textContent);if(!t.some(x=>/Gottlieb/.test(x)&&!/zatím nic|nejisté/.test(x)))return 'FAIL Gottliebová v kartě';if(!t.some(x=>/Kajer/.test(x)&&/nejisté/.test(x)))return 'FAIL Kajerová v kartě';if(!t.some(x=>/zatím nic/.test(x)))return 'FAIL nikdo bez stopy';
 const X=staffOf(SB.opava)[1].pin;commitReq(X,'X','2027-02-10','2027-02-10',{why:'Zdraví'});if(lastState(P[X]).k!==1)return 'FAIL stopa požadavku';
 S.role='prodavac';S.pin=G;render();openDrw();return /Vedení vidí/.test($('drw').textContent)&&!/Kdo byl v aplikaci/.test($('app').textContent)?'ok':'FAIL prodejce'})()"""
run('v119: naposledy v aplikaci',[('last',LST)],clock=(2026,12,21,11))
FUT="""(()=>{const B=staffOf(SB.bruntal)[0].pin;commitReq(95,'X','2027-02-03','2027-02-03',{why:'a'});const g=S.rq[0].at;S.autoToday=false;S.today='2027-01-04';commitReq(B,'X','2027-02-10','2027-02-10',{why:'b'});const r=S.rq.find(x=>x.pin===B);if(r.at.slice(0,10)!=='2027-01-04')return 'FAIL test nic netestuje';S.last={[B]:{at:r.at}};
 localStorage.setItem('nejci_smeny_sync_force','1');delete S.mig120;migrate();localStorage.removeItem('nejci_smeny_sync_force');if(!S.autoToday||S.today!==realToday())return 'FAIL datum není skutečné';
 if(r.at!==g||!r.atFix)return 'FAIL čas požadavku '+r.at+' / '+g;if(wishOf(B,'2027-02-10').at!==g||get(B,'2027-02-10')!=='X')return 'FAIL požadavek';if(S.last[B].at)return 'FAIL naposledy';if(lastState(P[B]).k!==1)return 'FAIL stopa';
 commitReq(B,'X','2027-02-11','2027-02-11',{why:'c'});return S.rq[0].at.slice(0,10)===realToday()?'ok':'FAIL nový čas'})()"""
run('v120: společná verze má vždy skutečné datum, budoucí časy opraveny',[('fut',FUT)],clock=(2026,12,21,11))
print(f'\n{fails} selhalo')

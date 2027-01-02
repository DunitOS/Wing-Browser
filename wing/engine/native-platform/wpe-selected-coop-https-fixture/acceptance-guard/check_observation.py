"""Independently read unaltered stock QEMU evidence; no guest execution or synthetic markers."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
import controlled_guest as c
a,g=c.a,c.g
def one(log,pat):return a.once(log,pat,pat)
def ensure(b,msg):
    if not b:raise ValueError(msg)
def verify(out):
    command=json.loads((out/'command.json').read_text())
    exits=json.loads((out/'exits.json').read_text())
    ensure(exits['stock_harness_exit']==exits['peer_exit']==0,'host/peer did not complete successfully')
    log=(out/'harness/qemu-serial.full.log').read_text()
    for bad in c.manifest(out)['forbidden']:ensure(bad not in log,'forbidden serial evidence '+bad)
    for required in c.manifest(out)['required']:ensure(required in log,'missing serial evidence '+required)
    def line(p):return one(log,p)
    idpat=r'([1-9][0-9]{0,9})'
    start=line(re.escape(c.NEW)+idpat+' new='+idpat+' network='+idpat)
    retired=line(re.escape(c.OLD)+idpat+' new='+idpat+' network='+idpat)
    ensure(start.groups()==retired.groups(),'replacement identity changed')
    old,new,net=map(int,start.groups())
    sup=int(line(re.escape(g.BOOT_PREFIX)+idpat)[1]);dwm=int(line(re.escape(g.DWM_PREFIX)+idpat)[1])
    d=line(re.escape(a.DWM_SPAWN)+idpat+' conn='+idpat)
    b=line(re.escape(a.DWM_BOOTSTRAP)+idpat+' conn='+idpat+' bytes=8')
    ui=int(d[1]);ensure(d.groups()==b.groups(),'DWM private bootstrap mismatch')
    ui_evt=[line(re.escape(s)+idpat+suffix) for s,suffix in ((a.INIT_SPAWN,''),(a.INIT_BOOT,'; SELECT permitted only now'),(a.INIT_REAP,' kind=0 code=0; window and connection closed'),(a.DWM_REAP,' kind=0 code=0 report=1'),('WING-ACCEPT clean-close pid=',''))]
    ensure(all(int(e[1])==ui for e in ui_evt),'real UI identity mismatch')
    ensure(len({old,new,net,ui,dwm,sup})==6 and (1<min(old,new,net,ui,dwm,sup)<=max(old,new,net,ui,dwm,sup)<2**32-1),'process role alias/impossible identity')
    ensure(int(line(re.escape(a.SDK_CONNECT)+idpat)[1])==dwm,'wrong SDK private DWM')
    ready=line(r'WING-ACCEPT window-ready pid=(\d+) width=(\d+) height=(\d+) content-top=(\d+)');ensure(int(ready[1])==ui,'different Window owner')
    w=int(ready[2]);h=int(ready[3])-int(ready[4])
    grant=line(re.escape(a.DEV_SPAWN));ack=line(re.escape(a.COHORT_READY));admit=line(re.escape(g.ADMIT));terminal=line(re.escape(g.TERMINAL));done=line(re.escape(c.DONE))
    ensure(grant.start()<ack.start()<start.start()<retired.start()<admit.start()<terminal.start()<ui_evt[2].start()<done.start(),'invalid actual launch/promote/graceful retirement order')
    roles={}
    for role,pid in [('Web',old),('WebReplacement',new),('Network',net),('UI',ui)]:
        ex=line(rf'^\[PROCESS-RUN\] exited pid={pid} code=0$');wait=line(rf'^\[WAIT\] pid={pid} kind=0 code=0$')
        ensure(ex.start()<wait.start(),'missing ordered kernel exit→wait for '+role)
        if role!='UI':
            named=line(re.escape(g.ROLE_REAP+role+' kind=0 code=0'))
            ensure(wait.start()<named.start(),'wrong named role wait')
            if role=='Web':ensure(start.start()<named.start()<retired.start(),'missing wait of old Web during transition')
            else:ensure(admit.start()<named.start()<terminal.start(),'missing graceful wait for retained '+role)
        roles[role]={'pid':pid,'kernel_exit':0,'actual_wait_kind':0,'actual_wait_code':0}
    peer=json.loads((out/'peer/net-peer.json').read_text())
    ensure(peer['ok'] and not peer['errors'] and {'dns_resolved','tls_handshake_ok'}.issubset(peer['stages']) and peer['transport']=='localhost-tcp-qemu-socket','no successful isolated DNS/TLS1.3')
    ensure([(r['path'],r['ordinal']) for r in peer['prepared_responses']]==[('/start',1),('/coop',1),('/coop',2)],'unexpected actual peer response order')
    phases={}
    for m in re.finditer(r'WING-ACCEPT load phase=(started|committed|finished) uri=([a-f0-9-]+) serial=(\d+) title=([a-f0-9-]+)',log):
        nav=phases.setdefault(int(m[3]),{});ensure(m[1] not in nav,'duplicate actual load phase');nav[m[1]]=(m.start(),a.decoded_field(m[2]))
    ensure(len(phases)==3,'expected exactly three genuine main-frame loads')
    serials=sorted(phases);uris=[c.START,c.COOP,c.COOP]
    for n,uri in zip(serials,uris):
        nav=phases[n];ensure(n>0 and set(nav)=={'started','committed','finished'} and nav['started'][0]<nav['committed'][0]<nav['finished'][0] and nav['committed'][1]==nav['finished'][1]==uri,'invalid main-frame phase / origin')
    rel=line(r'WING-ACCEPT reload-request serial=(\d+)');ensure(int(rel[1])==serials[1] and phases[serials[1]]['finished'][0]<rel.start()<phases[serials[2]]['started'][0],'reload not fresh')
    ensure(phases[serials[0]]['finished'][0]<start.start()<phases[serials[1]]['finished'][0] and retired.start()<admit.start(),'replacement not correlated with actual navigation')
    draw=None;last=0;frames={s:[] for s in serials}
    for m in re.finditer(r'WING-ACCEPT (?:sdk-draw-ok pid=(\d+) width=(\d+) height=(\d+)|present serial=(\d+) frame=(\d+) phase=(\d+) width=(\d+) height=(\d+) stride=(\d+) hash=([a-f0-9]{16}))',log):
        if m[1]:
            ensure(draw is None,'unpaired previous SDK draw');draw=tuple(map(int,m.groups()[:3]));continue
        n,f,p,x,y,pitch=map(int,m.groups()[3:9]);ensure(draw==(ui,w,h) and (x,y)==(w,h) and pitch>=4*x and n in phases and f>last and p in (2,3) and phases[n]['committed'][0]<m.start(),'unpaired/out-of-order presentation')
        last=f;draw=None;frames[n].append((m.start(),m[10]))
    ensure(draw is None,'unpaired final SDK draw')
    labeldata=[('Start',c.START,serials[0]),('COOP 1',c.COOP,serials[1]),('COOP 1 marked',c.COOP,serials[1]),('COOP 2',c.COOP,serials[2])]
    points=[]
    for label,uri,n in labeldata:
        m=re.search(re.escape(c.title(label,uri))+rf'serial={n}(?!\d)',log);ensure(m,'missing title '+label);points.append(m.start())
    ensure(points==sorted(points) and points[2]<rel.start()<points[3],'title ordering')
    hashes=[]
    for (label,uri,n),p,end in zip(labeldata,points,points[1:]+[ui_evt[-1].start()]):
        f=[v for pos,v in frames[n] if p<pos<end];ensure(f,'no actual SDK/WPE present after '+label);hashes.append(f[-1])
    ensure(len(set(hashes))==4,'identical content for different document/interaction')
    shots={};colors={'start':'14629b','coop':'a84a1a','marked':'397546','reload':'a84a1a'}
    for name in ('before','start','coop','marked','reload','closed'):
        file=out/(name+'.ppm');pic=a.ppm(file);shots[name]={'sha256':c.sha(file),'size':pic[:2]}
        if name in colors:
            region=a.color_geometry(pic,colors[name]);ensure(region['sampled_pixels']>=30000,'CSS background absent on '+name);shots[name]['color']=region
        else:
            for color in set(colors.values()):ensure(a.color_geometry(pic,color)['sampled_pixels']<400,'unclosed/premature browser page on '+name)
    return {'scope':'owned offline TLS1.3 test only, public sites/media not tested','actual_processes':roles,'supervisor_pid':sup,'dwm_pid':dwm,'same_network_pid':net,'single_swap':True,'load_serials':serials,'actual_frame_hashes':hashes,'QMP_frames':shots,'manual_required':'Independently review actual Start/Secure context, COOP 1, Marked, COOP 2 glyphs and genuine desktop close; this program does not OCR or assert them.'}
if __name__=='__main__':
    out=Path(sys.argv[1]).resolve();print(json.dumps(verify(out),indent=2))

(() => {
    'use strict';
    const video = document.getElementById('v'), go = document.getElementById('go');
    const result = document.getElementById('result'), canvas = document.createElement('canvas');
    canvas.width = 160; canvas.height = 90;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    let stage = 0, first = null, mse = null;
    const mark = (s,detail='') => { result.textContent = s + ' ' + detail; document.title = 'WING_MSE_' + s; };
    const require = (ok,why) => { if (!ok) throw Error(why); };
    const fail = e => { video.pause(); go.disabled = true; mark('FAIL',String(e)); };
    function until(test, why) {
        return new Promise((resolve,reject) => {
            const start = performance.now();
            const check = () => {
                if (video.error) return reject(Error('media error ' + video.error.code));
                try { if (test()) return resolve(); } catch(e) { return reject(e); }
                if (performance.now()-start > 30000) return reject(Error(why));
                setTimeout(check, 35);
            };
            check();
        });
    }
    function image() {
        ctx.drawImage(video,0,0,160,90);
        const d=ctx.getImageData(0,0,160,90).data;
        let colored=0;
        for(let i=0;i<d.length;i+=4) if(d[i]+d[i+1]+d[i+2]>65) colored++;
        require(colored>3000, 'empty decoded frame');
        return d;
    }
    function changed(a,b) {
        let n=0;
        for(let i=0;i<a.length;i+=4) if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>30) n++;
        return n;
    }
    // Exact local synthetic fixture, fetched as init plus three contiguous media
    // chunks. No ordinary src fallback and no preload/autoplay.
    async function primeMSE() {
        const mime = 'video/webm; codecs="vp8, opus"';
        require(typeof MediaSource === 'function' && MediaSource.isTypeSupported(mime),'MSE WebM unsupported');
        const media = new MediaSource();
        function event(target,name,errorNames=[]) {
            return new Promise((resolve,reject) => {
                const done = (ok,e) => {
                    clearTimeout(timer);
                    target.removeEventListener(name,yes);
                    for (const bad of errorNames) target.removeEventListener(bad,no);
                    ok ? resolve(e) : reject(Error(name + ' failed'));
                };
                const yes = e => done(true,e), no = e => done(false,e);
                const timer = setTimeout(()=>done(false),30000);
                target.addEventListener(name,yes,{once:true});
                for(const bad of errorNames) target.addEventListener(bad,no,{once:true});
            });
        }
        const opened = event(media,'sourceopen',['sourceclose']);
        const url = URL.createObjectURL(media);
        video.src = url;
        await opened;
        require(media.readyState === 'open' && video.paused,'MSE did not open paused');
        const sb = media.addSourceBuffer(mime);
        require(sb.mode === 'segments','not timestamp-preserving source buffer');
        const parts = [[0,591],[592,31712],[31713,64041],[64042,119286]];
        let end = 0, updates=0;
        for (const [j,[lo,hi]] of parts.entries()) {
            const response = await fetch('/fixture.webm',{
                headers:{Range:'bytes='+lo+'-'+hi},cache:'no-store',credentials:'omit',redirect:'error'
            });
            require(response.status===206 &&
                response.headers.get('Content-Range')==='bytes '+lo+'-'+hi+'/119287','bad media fragment response');
            const buffer=await response.arrayBuffer();
            require(buffer.byteLength===hi-lo+1,'truncated media fragment');
            const updated=event(sb,'updateend',['error','abort']);
            sb.appendBuffer(buffer);
            await updated; updates++;
            require(!sb.updating && media.readyState==='open' && !video.error && video.paused,'append state');
            if(j>0) {
                require(sb.buffered.length>0,'missing buffered media');
                const next=sb.buffered.end(sb.buffered.length-1);
                require(next>end+0.6,'buffer did not grow after media append');
                end=next;
            }
        }
        require(updates===4 && media.sourceBuffers.length===1 && end>=4.75,'not four successful MSE appends');
        const ended=event(media,'sourceended',['sourceclose']);
        media.endOfStream();
        await ended;
        await until(()=>video.readyState>=2 && media.readyState==='ended','MSE buffered readiness');
        require(video.paused && video.currentTime<0.10 && video.videoWidth===160 && video.videoHeight===90 &&
            video.duration>=4.9 && video.duration<=5.2 && video.getAttribute('src')===url &&
            video.currentSrc===url,'unexpected MSE video metadata/source');
        require(video.buffered.length===1 && video.buffered.start(0)<0.10 && video.buffered.end(0)>=4.75,'incomplete continuous media range');
        mse={media,sb,url};
    }
    video.addEventListener('error', () => fail('media error ' + (video.error && video.error.code)));
    go.addEventListener('click',async event => {
        if (!event.isTrusted || go.disabled || stage>3) return;
        go.disabled=true;
        try {
            if (!mse) {
                await primeMSE();
                mark('BUFFERED','4 range responses, 4 updateend events, sourceended, full continuous timestamp range');
                go.textContent='Start playback';go.disabled=false;return;
            }
            require(mse.media.readyState==='ended' && video.getAttribute('src')===mse.url,'lost MSE source');
            if (stage===2) {
                require(video.paused,'seek while playing');
                const seeked = new Promise(resolve => video.addEventListener('seeked',resolve,{once:true}));
                video.currentTime=3;
                // Bound both the actual seeked event and presentation readiness.
                let seen=false; seeked.then(()=>{seen=true;});
                await until(()=>seen && !video.seeking && video.readyState>=2 && Math.abs(video.currentTime-3)<0.2,'seek');
                require(changed(first,image())>150,'seek image unchanged');
                mark('SEEKED'); go.textContent='Play to end';
            } else {
                // Starts on the real user's input task, never an autoplay workaround.
                video.volume=0.25; video.muted=false;
                const played=video.play(); let started=false, failure=null;
                played.then(()=>{started=true;},e=>{failure=e;});
                await until(()=>{if(failure) throw failure; return started && video.readyState>=2;},'play');
                require(video.videoWidth===160 && video.videoHeight===90 && video.duration>=4.9 && video.duration<=5.2,'metadata');
                if(stage===3) {
                    await until(()=>video.ended && Math.abs(video.currentTime-video.duration)<0.15,'EOS');
                    mark('EOS'); go.textContent='Playback finished';
                } else {
                    const target=stage===0?0.80:1.75;
                    await until(()=>video.currentTime>=target && !video.ended,'playback time');
                    video.pause(); require(video.paused && video.currentTime<target+0.6,'missed hold point');
                    const pixels=image();
                    if(stage===0){first=pixels;mark('FRAME_A');go.textContent='Play second interval';}
                    else {require(changed(first,pixels)>150,'unchanged played frame');mark('FRAME_B');go.textContent='Seek to 3 seconds';}
                }
            }
            stage++; go.disabled=stage>3;
        } catch(e) { fail(e); }
    });
    require(ctx,'missing 2D context');
    mark('READY');
})();

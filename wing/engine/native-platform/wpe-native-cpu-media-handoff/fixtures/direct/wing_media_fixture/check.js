(() => {
    'use strict';
    const video = document.getElementById('v'), go = document.getElementById('go');
    const result = document.getElementById('result'), canvas = document.createElement('canvas');
    canvas.width = 160; canvas.height = 90;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    let stage = 0, first = null;
    const mark = (s,detail='') => { result.textContent = s + ' ' + detail; document.title = 'WING_MEDIA_' + s; };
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
    video.addEventListener('error', () => fail('media error ' + (video.error && video.error.code)));
    go.addEventListener('click',async event => {
        if (!event.isTrusted || go.disabled || stage>3) return;
        go.disabled=true;
        try {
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

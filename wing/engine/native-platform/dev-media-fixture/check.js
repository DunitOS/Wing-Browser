(() => {
    "use strict";
    const video = document.getElementById("video");
    const run = document.getElementById("run");
    const results = document.getElementById("results");
    const canvas = document.createElement("canvas");
    canvas.width = 160;
    canvas.height = 90;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    function record(label, ok, detail = "") {
        const row = document.createElement("li");
        row.dataset.result = ok ? "pass" : "fail";
        row.textContent = `${ok ? "PASS" : "FAIL"}: ${label}${detail ? ` (${detail})` : ""}`;
        results.appendChild(row);
        if (!ok) throw new Error(label);
    }
    function waitUntil(predicate, description, timeout = 12000) {
        return new Promise((resolve, reject) => {
            const started = performance.now();
            function poll() {
                if (video.error) return reject(new Error(`media error ${video.error.code}`));
                if (predicate()) return resolve();
                if (performance.now() - started > timeout) return reject(new Error(`timeout: ${description}`));
                setTimeout(poll, 50);
            }
            poll();
        });
    }
    function frame() {
        if (!context) throw new Error("2D canvas unavailable");
        context.drawImage(video, 0, 0, canvas.width, canvas.height);
        const data = context.getImageData(0, 0, canvas.width, canvas.height).data;
        let nonBlack = 0;
        for (let i = 0; i < data.length; i += 4) {
            if (data[i] + data[i + 1] + data[i + 2] > 45) nonBlack++;
        }
        return { data, nonBlack };
    }
    run.addEventListener("click", async () => {
        run.disabled = true;
        results.replaceChildren();
        try {
            video.muted = false;
            video.volume = 0.25;
            video.currentTime = 0;
            // Invoke play from the genuine user click, not an autoplay bypass.
            const playback = video.play();
            await waitUntil(() => video.readyState >= 2, "metadata and first decoded frame");
            await playback;
            record("metadata", video.videoWidth === 160 && video.videoHeight === 90 && video.duration > 4.9);
            await waitUntil(() => video.currentTime >= 0.5, "playback advances");
            const first = frame();
            record("decoded image", first.nonBlack > 1000);
            await waitUntil(() => video.currentTime >= 1.2, "second frame");
            const second = frame();
            let changed = 0;
            for (let i = 0; i < first.data.length; i += 4) {
                if (Math.abs(first.data[i] - second.data[i]) + Math.abs(first.data[i + 1] - second.data[i + 1]) + Math.abs(first.data[i + 2] - second.data[i + 2]) > 25) changed++;
            }
            record("video advances with different pixels", changed > 100, `${changed} pixels`);
            video.pause();
            record("pause", video.paused);
            video.currentTime = 3;
            await waitUntil(() => !video.seeking && video.readyState >= 2 && Math.abs(video.currentTime - 3) < 0.2, "seek decoded frame");
            record("seek", frame().nonBlack > 1000);
            const note = document.createElement("li");
            note.textContent = "Audio playback must be verified separately through captured native PCM; this page does not certify speakers or HDA.";
            results.appendChild(note);
            document.title = "Wing media witness: video passed";
        } catch (error) {
            video.pause();
            const row = document.createElement("li");
            row.dataset.result = "fail";
            row.textContent = `Stopped: ${error.message}`;
            results.appendChild(row);
            document.title = "Wing media witness: failed";
        } finally {
            run.disabled = false;
        }
    });
})();

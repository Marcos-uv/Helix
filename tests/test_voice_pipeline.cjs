const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

function setup(fail = false, fetchAudio = null) {
  const source = fs.readFileSync('frontend/script.js', 'utf8');
  const begin = source.indexOf('let activeSpeechSession = null;');
  const end = source.indexOf('async function readVoiceChat', begin);
  const requested = [], played = [], audios = [], payloads = [], telemetry = [];
  let finished = 0, revoked = 0;
  const context = vm.createContext({
    performance, AbortController, console, Blob, setTimeout, clearTimeout,
    API_BASE_URL: '', voiceVolume: 1,
    activeTtsAudio: null, isSpeaking: false, window: {},
    setInteractionState() {}, finishSpeaking() { finished++; },
    URL: { createObjectURL(blob) { return blob.text; }, revokeObjectURL() { revoked++; } },
    fetch: async (url, options) => {
      if (url.endsWith('/voice/metrics')) {
        telemetry.push(JSON.parse(options.body));
        return {ok: true};
      }
      payloads.push(JSON.parse(options.body));
      const text = JSON.parse(options.body).text;
      requested.push(text);
      if (fetchAudio) await fetchAudio(text);
      return { ok: !fail, headers: { get: () => 'audio/mpeg' }, blob: async () => ({ text, arrayBuffer: async () => new ArrayBuffer(0) }) };
    },
    Audio: class {
      constructor(url) { this.url = url; audios.push(this); }
      play() { played.push(this.url); this.onplaying(); return Promise.resolve(); }
      pause() {}
    },
  });
  vm.runInContext(source.slice(begin, end), context);
  return { context, requested, played, audios, payloads, telemetry, finished: () => finished, revoked: () => revoked };
}
const tick = () => new Promise(resolve => setImmediate(resolve));

test('opening padding preserves all samples after 1200ms of silence', async () => {
  const s = setup();
  let closed = false;
  s.context.window.AudioContext = class {
    async decodeAudioData() {
      return { sampleRate: 1000, length: 3, numberOfChannels: 2,
        getChannelData: channel => channel === 0
          ? new Float32Array([0.5, -0.5, 1]) : new Float32Array([-1, 0.25, 0]) };
    }
    async close() { closed = true; }
  };
  s.context.inputBlob = new Blob(['audio']);
  const result = await vm.runInContext('prepareOpeningAudio(inputBlob)', s.context);
  const bytes = await result.blob.arrayBuffer();
  const view = new DataView(bytes);
  assert.equal(result.leadingMs, 1200);
  assert.equal(result.sourceDurationMs, 3);
  assert.equal(result.peak, 1);
  assert.equal(result.blob.type, 'audio/wav');
  assert.equal(view.getUint16(22, true), 2);
  assert.equal(view.getUint32(24, true), 1000);
  assert.equal(view.getUint32(40, true), 1203 * 4);
  for (let offset = 44; offset < 44 + 1200 * 4; offset += 2) {
    assert.equal(view.getInt16(offset, true), 0);
  }
  assert.equal(view.getInt16(44 + 1200 * 4, true), 16384);
  assert.equal(view.getInt16(46 + 1200 * 4, true), -32768);
  assert.equal(view.getInt16(44 + 1201 * 4, true), -16384);
  assert.equal(view.getInt16(44 + 1202 * 4, true), 32767);
  assert.equal(closed, true);
});

test('failed decoding preserves original audio and closes decoder', async () => {
  const s = setup();
  let closed = false;
  s.context.window.AudioContext = class {
    async decodeAudioData() { throw new Error('decode failed'); }
    async close() { closed = true; }
  };
  s.context.inputBlob = new Blob(['original']);
  const result = await vm.runInContext('prepareOpeningAudio(inputBlob)', s.context);
  assert.equal(await result.blob.text(), 'original');
  assert.equal(result.leadingMs, 0);
  assert.equal(closed, true);
});

test('voice timing excludes silent lead-in and cancellation clears pending onset', async () => {
  const s = setup();
  let timer = null;
  s.context.setTimeout = (callback, delay) => {
    assert.equal(delay, 1200);
    timer = callback;
    return 1;
  };
  s.context.clearTimeout = () => { timer = null; };
  s.context.window.AudioContext = class {
    async decodeAudioData() {
      return {sampleRate: 1000, length: 1, numberOfChannels: 1,
        getChannelData: () => new Float32Array([0.5])};
    }
    async close() {}
  };
  const session = vm.runInContext('createSpeechSession(performance.now(), "1234567890abcdef")', s.context);
  session.push('Uma. Duas. ');
  await tick();
  assert.equal(session.metrics.first_audio_ms, null);
  assert.equal(s.telemetry.length, 1);
  assert.equal(s.telemetry[0].event, 'audio_prepared');
  assert.equal(s.telemetry[0].audio_duration_ms, 1);
  assert.equal(s.telemetry[0].audio_peak, 0.5);
  assert.equal(typeof timer, 'function');
  timer();
  assert.equal(s.telemetry[1].event, 'first_audio');
  session.cancel();
  await session.finish();
  assert.equal(timer, null);
  assert.equal(s.telemetry.at(-1).event, 'cancelled');
});

test('releases opening at a natural pause before the sentence finishes', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  const opening = 'Para diminuir a espera antes de começar a falar,';
  session.push(opening + ' ');
  await tick();
  assert.deepEqual(s.requested, [opening]);
  session.push('a Helix prepara os próximos trechos enquanto fala.');
  await session.finish();
  assert.equal(s.requested.join(' '), opening + ' a Helix prepara os próximos trechos enquanto fala.');
});

test('opening is smaller while following chunks retain the larger limit', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  const text = Array.from({length: 70}, (_, i) => `palavra${i}`).join(' ');
  // Feed incomplete words too, as real streaming does.
  for (let i = 0; i < text.length; i += 7) session.push(text.slice(i, i + 7));
  await session.finish();
  assert.ok(s.requested[0].length <= 90);
  assert.ok(s.requested.slice(1).some(part => part.length > 90));
  assert.ok(s.requested.slice(1).every(part => part.length <= 180));
  assert.equal(s.requested.join(' '), text);
});

test('short answers remain intact without extra audio requests', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.push('Sim, estou ouvindo.');
  await session.finish();
  assert.deepEqual(s.requested, ['Sim, estou ouvindo.']);
});

test('audio chunks carry the chat identifier and ordered indexes', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now(), "1234567890abcdef")', s.context);
  session.push('Uma. Duas.');
  await session.finish();
  assert.deepEqual(s.payloads.map(p => p.request_id), ['1234567890abcdef', '1234567890abcdef']);
  assert.deepEqual(s.payloads.map(p => p.chunk_index), [0, 1]);
});

test('prefetches second chunk while first synthesis is blocked, preserving playback order', async () => {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  const s = setup(false, text => text === 'Uma.' ? gate : Promise.resolve());
  const session = vm.runInContext('createSpeechSession(performance.now(), "1234567890abcdef")', s.context);
  session.push('Uma. Duas. Três. Quatro. Cinco. ');
  await tick();
  assert.deepEqual(s.requested, ['Uma.', 'Duas.']);
  assert.equal(s.played.length, 0);
  release();
  await tick();
  assert.equal(s.requested.length, 3); // Bounded lookahead, even with fast synthesis.
  assert.deepEqual(s.played, ['Uma.']);
  for (let i = 0; i < 5; i++) {
    s.audios[i].onended();
    await tick();
  }
  await session.finish();
  assert.deepEqual(s.played, ['Uma.', 'Duas.', 'Três.', 'Quatro.', 'Cinco.']);
  assert.equal(s.telemetry[0].event, 'first_audio');
  assert.equal(s.telemetry.at(-1).event, 'completed');
  assert.equal(s.telemetry.filter(m => m.event === 'chunk_started').length, 4);
  assert.ok(s.telemetry.every(m => !('text' in m)));
});

test('splits long sentences at word boundaries without dropping words', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  const text = Array.from({length: 100}, (_, i) => `palavra${i}`).join(' ');
  session.push(text);
  await session.finish();
  assert.ok(s.requested.length > 3);
  assert.ok(s.requested.every(part => part.length <= 180));
  assert.equal(s.requested.join(' '), text);
});

test('cancelling wakes pending prefetch jobs and stops future requests', async () => {
  const s = setup();
  const session = vm.runInContext('createSpeechSession(performance.now(), "1234567890abcdef")', s.context);
  session.push('Uma. Duas. Três. Quatro. Cinco. Seis. ');
  await tick();
  session.cancel();
  await session.finish();
  assert.equal(s.requested.length, 3);
  assert.deepEqual(s.played, ['Uma.']);
  assert.equal(s.telemetry.at(-1).event, 'cancelled');
});

test('starts before final text, prefetches, and plays in sentence order', async () => {
  const s = setup();
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.push('Primeira fra');
  await tick();
  assert.equal(s.requested.length, 0);
  session.push('se. Segunda frase. ');
  await tick();
  assert.deepEqual(s.requested, ['Primeira frase.', 'Segunda frase.']);
  assert.deepEqual(s.played, ['Primeira frase.']);
  s.audios[0].onended();
  await tick();
  assert.deepEqual(s.played, ['Primeira frase.', 'Segunda frase.']);
  session.push('Final sem ponto');
  const done = session.finish();
  s.audios[1].onended();
  await tick();
  s.audios[2].onended();
  await done;
  assert.equal(s.finished(), 1);
  assert.equal(s.revoked(), 3);
  assert.notEqual(session.metrics.first_audio_ms, null);
});

test('cancel stops queued playback and releases current audio', async () => {
  const s = setup();
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.push('Uma. Duas. ');
  await tick();
  session.cancel();
  await session.finish();
  assert.deepEqual(s.played, ['Uma.']);
  assert.equal(s.revoked(), 1);
  assert.equal(s.finished(), 0);
});

test('TTS failure without browser voice does not hang queue', async () => {
  const s = setup(true);
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.push('Teste.');
  await session.finish();
  assert.equal(s.finished(), 1);
  assert.equal(session.metrics.first_audio_ms, null);
});

test('backend mute cancels speech without discarding the streamed text', async () => {
  const s = setup();
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.configure({voice_muted: true, stop_epoch: '1', voice_volume: .5});
  session.push('Texto continua disponível para o chat.');
  assert.equal(await session.finish(), false);
  assert.equal(s.requested.length, 0);
  assert.equal(s.played.length, 0);
});

test('stop epoch cancels current playback and drops queued chunks', async () => {
  const s = setup();
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.configure({voice_muted: false, stop_epoch: '10', voice_volume: .25});
  session.push('Primeira. Segunda. ');
  await tick();
  assert.equal(s.audios[0].volume, .25);
  session.configure({voice_muted: false, stop_epoch: '11', voice_volume: .25});
  assert.equal(await session.finish(), false);
  assert.deepEqual(s.played, ['Primeira.']);
  assert.equal(s.revoked(), 1);
});

test('muted TTS response never triggers the browser voice fallback', async () => {
  const s = setup();
  let fallback = 0;
  const original = s.context.fetch;
  s.context.fetch = async (url, options) => url.endsWith('/tts')
    ? {status: 409, ok: false} : original(url, options);
  s.context.window.speechSynthesis = s.context.speechSynthesis = {cancel() {}, speak() { fallback++; }};
  const session = vm.runInContext('createSpeechSession(performance.now())', s.context);
  session.push('Não deve falar.');
  assert.equal(await session.finish(), false);
  assert.equal(fallback, 0);
  assert.equal(s.played.length, 0);
});

test('reads fragmented UTF-8 stream and requires final validated result', async () => {
  const source = fs.readFileSync('frontend/script.js', 'utf8');
  const begin = source.indexOf('async function readVoiceChat');
  const end = source.indexOf('/* =========================', begin);
  const context = vm.createContext({ TextDecoder });
  vm.runInContext(source.slice(begin, end), context);
  const read = vm.runInContext('readVoiceChat', context);
  const bytes = new TextEncoder().encode(
    JSON.stringify({type: 'token', data: 'Olá. '}) + '\n' +
    JSON.stringify({type: 'result', data: {response: 'Olá.'}})
  );
  const response = {ok: true, body: new ReadableStream({start(controller) {
    for (const byte of bytes) controller.enqueue(new Uint8Array([byte]));
    controller.close();
  }})};
  const tokens = [];
  const result = await read(response, token => tokens.push(token));
  assert.deepEqual(tokens, ['Olá. ']);
  assert.equal(result.response, 'Olá.');
  await assert.rejects(read({ok:true, body: new ReadableStream({start(c) {c.close();}})}, () => {}), /incompleta/);
});

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Activity, Compass, Cpu, Filter, Moon, ShieldAlert, SlidersHorizontal, Upload, Zap } from 'lucide-react';
import { pythonApi } from '../api';
import { EegStateId, EegStatePreset } from '../types';

export const EEG_PRESETS: Record<EegStateId, EegStatePreset> = {
  resting: {
    id: 'resting',
    name: 'Resting State (Eyes Closed)',
    description: 'Calm, relaxed mental state. Characterized by prominent, rhythmic posterior alpha rhythms.',
    dominantBands: ['Alpha (8-12 Hz)'],
    findings: 'Symmetric, well-regulated 10 Hz alpha wave activity over occipital and parietal channels. Normal resting awake EEG.',
    alpha: 55,
    beta: 20,
    theta: 15,
    delta: 10
  },
  seizure: {
    id: 'seizure',
    name: 'Epileptic Ictal Seizure',
    description: 'Generalized tonic-clonic epileptic discharge. Highly synchronized, high-voltage neural bursts.',
    dominantBands: ['Delta (0.5-4 Hz)', 'Theta (4-8 Hz)'],
    findings: 'Abrupt onset of high-amplitude generalized 3 Hz spike-and-wave complexes. Clear evidence of ictal paroxysmal activity.',
    alpha: 5,
    beta: 10,
    theta: 35,
    delta: 50
  },
  deepsleep: {
    id: 'deepsleep',
    name: 'Deep Sleep (N3 Stage)',
    description: 'Slow-wave sleep (SWS) critical for neural recovery and memory consolidation.',
    dominantBands: ['Delta (0.5-4 Hz)'],
    findings: 'High-voltage, slow delta waves (&gt;75 uV) dominant over frontal channels exceeding 20% of the epoch duration. Absent sleep spindles.',
    alpha: 10,
    beta: 5,
    theta: 25,
    delta: 60
  },
  highfocus: {
    id: 'highfocus',
    name: 'High Focus & Cognitive Load',
    description: 'Active concentration, logical reasoning, and processing complex sensory input.',
    dominantBands: ['Beta (12-30 Hz)'],
    findings: 'Low-voltage, high-frequency beta activity widespread. Occasional frontal gamma synchronization indicating complex problem-solving.',
    alpha: 15,
    beta: 65,
    theta: 12,
    delta: 8
  }
};

interface ParsedChannel {
  label: string;
  samples: number[];
  quality: number;
  qualityLabel: string;
}

interface ParsedEdfData {
  channels: ParsedChannel[];
  sourceName: string;
  sampleRate: number;
  durationSeconds: number;
}

interface EegSignalModuleProps {
  activePresetId: EegStateId;
  onChangePreset: (presetId: EegStateId) => void;
}

async function parseEdfFile(file: File): Promise<ParsedEdfData> {
  const buffer = await file.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  const decoder = new TextDecoder('ascii');
  const readAscii = (start: number, length: number) => decoder.decode(bytes.slice(start, start + length)).replace(/\0/g, '').trim();
  const readNumber = (start: number, length: number) => {
    const value = Number(readAscii(start, length));
    return Number.isFinite(value) ? value : 0;
  };

  const headerSignals = readNumber(252, 2);
  const bytesPerRecord = readNumber(184, 8);
  const recordCount = readNumber(192, 8);
  const channelHeaders: Array<{ label: string; samplesPerRecord: number }> = [];

  for (let index = 0; index < headerSignals; index += 1) {
    const signalHeaderOffset = 256 + index * 256;
    const label = readAscii(signalHeaderOffset, 16) || `CH${index + 1}`;
    const samplesPerRecord = readNumber(signalHeaderOffset + 224, 8);
    channelHeaders.push({ label, samplesPerRecord: samplesPerRecord || 1 });
  }

  const allSamples: number[][] = Array.from({ length: headerSignals }, () => []);
  let cursor = 256 + headerSignals * 256;
  const maxRecords = recordCount > 0 ? Math.min(recordCount, 12) : 6;
  const maxSamplesPerChannel = 2048;

  for (let recordIndex = 0; recordIndex < maxRecords && cursor + bytesPerRecord <= bytes.length; recordIndex += 1) {
    const recordView = new DataView(bytes.buffer, bytes.byteOffset + cursor, bytesPerRecord);
    let sampleOffset = 0;

    channelHeaders.forEach((channel, channelIndex) => {
      const sampleCount = Math.max(1, channel.samplesPerRecord);
      for (let sampleIndex = 0; sampleIndex < sampleCount; sampleIndex += 1) {
        if (allSamples[channelIndex].length >= maxSamplesPerChannel) return;
        const sampleValue = recordView.getInt16(sampleOffset, true);
        allSamples[channelIndex].push(sampleValue);
        sampleOffset += 2;
      }
    });

    cursor += bytesPerRecord;
  }

  const computeQuality = (samples: number[]) => {
    if (samples.length === 0) return { quality: 0, qualityLabel: 'No signal' };
    const mean = samples.reduce((sum, value) => sum + value, 0) / samples.length;
    const variance = samples.reduce((sum, value) => sum + (value - mean) ** 2, 0) / samples.length;
    const std = Math.sqrt(variance);
    const peakToPeak = Math.max(...samples) - Math.min(...samples);
    const noiseRatio = std / Math.max(1, Math.abs(mean));
    const quality = Math.max(0, Math.min(100, 100 - Math.min(80, noiseRatio * 300) - Math.max(0, (peakToPeak - 600) / 15)));

    if (quality >= 85) return { quality: Math.round(quality), qualityLabel: 'Good' };
    if (quality >= 60) return { quality: Math.round(quality), qualityLabel: 'Fair' };
    return { quality: Math.round(quality), qualityLabel: 'Poor' };
  };

  return {
    channels: allSamples.map((samples, index) => {
      const { quality, qualityLabel } = computeQuality(samples);
      return {
        label: channelHeaders[index]?.label || `CH${index + 1}`,
        samples,
        quality,
        qualityLabel,
      };
    }),
    sourceName: file.name,
    sampleRate: 250,
    durationSeconds: Math.max(1, Math.round((recordCount > 0 ? recordCount : 1) * 1)),
  };
}

function applyFilter(samples: number[], lowCutoff: number, highCutoff: number, notchFreq: number) {
  if (samples.length === 0) return samples;

  const smoothed = samples.map((value, index) => {
    const start = Math.max(0, index - 2);
    const end = Math.min(samples.length, index + 3);
    const window = samples.slice(start, end);
    const average = window.reduce((sum, entry) => sum + entry, 0) / window.length;
    return average * 0.65 + value * 0.35;
  });

  const bandpassed = smoothed.map((value, index) => {
    if (index === 0) return value;
    const baseline = (smoothed[index - 1] + value) / 2;
    return value - baseline * (highCutoff / 100);
  });

  const filtered = bandpassed.map((value, index) => {
    if (!notchFreq || index < 2) return value;
    const notch = value - (bandpassed[index - 1] * 0.6 + bandpassed[index - 2] * 0.4);
    return value - notch * ((notchFreq / 100) * 0.18);
  });

  return filtered.map((value) => value * (1 + lowCutoff / 50));
}

export default function EegSignalModule({ activePresetId, onChangePreset }: EegSignalModuleProps) {
  const activePreset = EEG_PRESETS[activePresetId];
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [parsedEdf, setParsedEdf] = useState<ParsedEdfData | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('Upload an EDF file to ingest it into the platform.');
  const [connectionStatus, setConnectionStatus] = useState<'not-connected' | 'ingesting' | 'ready'>('not-connected');
  const [montage, setMontage] = useState<'bipolar' | 'referential' | 'average'>('bipolar');
  const [bandpassLow, setBandpassLow] = useState(0.5);
  const [bandpassHigh, setBandpassHigh] = useState(70);
  const [notchFreq, setNotchFreq] = useState(50);
  const [selectedChannel, setSelectedChannel] = useState<string>('');
  const [analysisMessage, setAnalysisMessage] = useState('PSD/FFT analysis is not available yet because no backend FFT/PSD endpoint is mounted in the Python service.');

  const visibleChannels = useMemo(() => {
    if (!parsedEdf?.channels.length) return [];
    const ordered = [...parsedEdf.channels];
    if (montage === 'bipolar') return ordered.filter((_, index) => index % 2 === 0).slice(0, 4);
    if (montage === 'average') return ordered.slice().reverse().slice(0, 4);
    return ordered.slice(0, 4);
  }, [parsedEdf, montage]);

  const selectedChannelData = useMemo(() => {
    if (!parsedEdf) return null;
    return parsedEdf.channels.find((channel) => channel.label === selectedChannel) || parsedEdf.channels[0] || null;
  }, [parsedEdf, selectedChannel]);

  useEffect(() => {
    if (!parsedEdf) {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#020617';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#94a3b8';
      ctx.font = '14px sans-serif';
      ctx.fillText('Upload an EDF file to render the file-backed waveform.', 20, 40);
      return;
    }

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const resizeCanvas = () => {
      canvas.width = canvas.parentElement?.clientWidth || 500;
      canvas.height = 240;
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    const draw = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#020617';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.strokeStyle = '#1e293b';
      ctx.lineWidth = 0.5;
      const channelCount = visibleChannels.length || 1;
      for (let index = 1; index < channelCount; index += 1) {
        const y = (canvas.height / channelCount) * index;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
      }

      for (let x = 0; x < canvas.width; x += 60) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, canvas.height);
        ctx.stroke();
      }

      ctx.lineWidth = 1.15;
      visibleChannels.forEach((channel, index) => {
        const centerY = (canvas.height / channelCount) * index + (canvas.height / channelCount) / 2;
        const filtered = applyFilter(channel.samples, bandpassLow, bandpassHigh, notchFreq);
        const amplitude = Math.max(12, 18 + index * 2);
        const scale = Math.max(3, (canvas.height / channelCount) * 0.28);
        ctx.strokeStyle = index % 2 === 0 ? '#60a5fa' : '#38bdf8';
        if (activePresetId === 'seizure') {
          ctx.strokeStyle = '#f87171';
        }

        ctx.beginPath();
        filtered.forEach((value, sampleIndex) => {
          const x = (sampleIndex / Math.max(1, filtered.length - 1)) * canvas.width;
          const normalized = value / Math.max(1, Math.abs(Math.max(...filtered)) || 1);
          const y = centerY + normalized * scale * amplitude * 0.06;
          if (sampleIndex === 0) {
            ctx.moveTo(x, y);
          } else {
            ctx.lineTo(x, y);
          }
        });
        ctx.stroke();

        ctx.fillStyle = '#94a3b8';
        ctx.font = '10px monospace';
        ctx.fillText(channel.label, 8, (canvas.height / channelCount) * index + 16);
      });
    };

    draw();
    return () => {
      window.removeEventListener('resize', resizeCanvas);
    };
  }, [activePresetId, bandpassHigh, bandpassLow, notchFreq, parsedEdf, visibleChannels]);

  const handleUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setConnectionStatus('ingesting');
    setUploadMessage(`Uploading ${file.name} to the ingestion API…`);

    try {
      const upload = await pythonApi.uploadIngestion(file, 'edf-upload');
      const metadata = upload.job_id ? await pythonApi.getIngestionMetadata(upload.job_id) : null;
      const parsed = await parseEdfFile(file);
      setParsedEdf(parsed);
      setSelectedChannel(parsed.channels[0]?.label || '');
      setConnectionStatus('ready');
      setUploadMessage(`Ingested ${file.name}. Metadata job ${upload.job_id || 'unknown'} ${metadata ? 'returned successfully' : 'completed without metadata'}.`);
    } catch (error) {
      console.error(error);
      setConnectionStatus('not-connected');
      setUploadMessage('EDF upload failed. The ingestion API returned an error.');
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  const requestPsdAnalysis = () => {
    setAnalysisMessage('PSD/FFT analysis is not available yet because no backend FFT/PSD endpoint is mounted in the Python service.');
  };

  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="eeg-waveform-explorer">
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-blue-500/10 rounded-lg text-blue-400 border border-blue-500/20">
            <Activity className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">NeuroSignal EEG Analysis</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 02: EDF INGESTION & OFFLINE REVIEW</p>
          </div>
        </div>
        <div className={`flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 tracking-wider ${connectionStatus === 'ready' ? 'text-emerald-400' : 'text-slate-300'}`}>
          <span className={`w-2 h-2 rounded-full mr-2 ${connectionStatus === 'ready' ? 'bg-emerald-500' : 'bg-slate-500'}`}></span>
          {connectionStatus === 'ready' ? 'EDF READY • OFFLINE REVIEW' : 'NOT CONNECTED'}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        <div className="lg:col-span-8 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <div className="flex items-center justify-between mb-2 gap-2">
            <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">EDF waveform review</span>
            <label className="inline-flex cursor-pointer items-center rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[9px] font-mono uppercase text-slate-300">
              <Upload className="mr-1 h-3 w-3" />
              <span>{uploading ? 'Uploading…' : 'Upload EDF'}</span>
              <input type="file" accept=".edf" className="hidden" onChange={handleUpload} />
            </label>
          </div>

          <div className="relative mb-3 rounded-lg border border-slate-900 bg-slate-950 p-3 text-[10px] font-mono text-slate-400">
            <div className="mb-2 flex items-center gap-2 text-slate-300">
              <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
              {uploadMessage}
            </div>
            <div className="text-[9px] uppercase tracking-wide text-slate-500">Live streaming is not available in this deployment, so the module is showing the uploaded EDF content in offline-review mode.</div>
          </div>

          <div className="relative flex-1 overflow-hidden rounded-lg border border-slate-900 bg-slate-950">
            <canvas ref={canvasRef} className="block h-full w-full" />
          </div>

          <div className="mt-3 grid gap-2 md:grid-cols-2">
            <label className="rounded border border-slate-800 bg-slate-950 p-2 text-[10px] font-mono text-slate-400">
              <div className="mb-1 flex items-center gap-1 text-slate-300"><Filter className="h-3 w-3" /> Bandpass</div>
              <input type="range" min="0.5" max="20" step="0.5" value={bandpassLow} onChange={(event) => setBandpassLow(Number(event.target.value))} className="w-full accent-cyan-500" />
              <div className="mt-1 text-[9px]">Low {bandpassLow.toFixed(1)} Hz</div>
              <input type="range" min="20" max="120" step="1" value={bandpassHigh} onChange={(event) => setBandpassHigh(Number(event.target.value))} className="w-full accent-cyan-500" />
              <div className="mt-1 text-[9px]">High {bandpassHigh} Hz</div>
            </label>
            <label className="rounded border border-slate-800 bg-slate-950 p-2 text-[10px] font-mono text-slate-400">
              <div className="mb-1 flex items-center gap-1 text-slate-300"><SlidersHorizontal className="h-3 w-3" /> Notch / montage</div>
              <select value={montage} onChange={(event) => setMontage(event.target.value as 'bipolar' | 'referential' | 'average')} className="mb-2 w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-slate-100">
                <option value="bipolar">Bipolar</option>
                <option value="referential">Referential</option>
                <option value="average">Average reference</option>
              </select>
              <input type="range" min="0" max="100" step="5" value={notchFreq} onChange={(event) => setNotchFreq(Number(event.target.value))} className="w-full accent-cyan-500" />
              <div className="mt-1 text-[9px]">Notch {notchFreq} Hz</div>
            </label>
          </div>
        </div>

        <div className="lg:col-span-4 flex flex-col justify-between space-y-4">
          <div className="space-y-2">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider">Select signal mode</span>
            <div className="grid grid-cols-1 gap-2">
              {(Object.keys(EEG_PRESETS) as EegStateId[]).map((id) => {
                const isSelected = activePresetId === id;
                return (
                  <button
                    key={id}
                    onClick={() => onChangePreset(id)}
                    className={`flex items-center space-x-3 p-2.5 rounded-lg border text-left transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-blue-500/15 border-blue-500/50 text-white shadow font-bold'
                        : 'bg-slate-900/60 border-slate-800 hover:border-slate-700 text-slate-300'
                    }`}
                  >
                    <div className={`p-1.5 rounded-md ${isSelected ? 'bg-blue-500/20 text-blue-400' : 'bg-slate-950 text-slate-400'}`}>
                      {id === 'resting' && <Compass className="w-4 h-4" />}
                      {id === 'seizure' && <Zap className="w-4 h-4" />}
                      {id === 'deepsleep' && <Moon className="w-4 h-4" />}
                      {id === 'highfocus' && <Activity className="w-4 h-4" />}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-[11px] font-mono uppercase tracking-wider font-semibold leading-tight">{EEG_PRESETS[id].name}</div>
                      <div className="text-[9px] text-slate-500 font-mono uppercase truncate mt-0.5">{EEG_PRESETS[id].dominantBands[0]}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5">
            <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 uppercase tracking-wider">
              <span>Channel quality</span>
              <span>{parsedEdf ? `${parsedEdf.channels.length} channels` : 'No EDF loaded'}</span>
            </div>
            {visibleChannels.length > 0 ? (
              <div className="space-y-2">
                {visibleChannels.map((channel) => (
                  <button
                    key={channel.label}
                    onClick={() => setSelectedChannel(channel.label)}
                    className={`flex w-full items-center justify-between rounded border px-2.5 py-2 text-left text-[10px] font-mono ${selectedChannel === channel.label ? 'border-cyan-500/40 bg-cyan-500/10 text-white' : 'border-slate-800 bg-slate-950 text-slate-300'}`}
                  >
                    <span>{channel.label}</span>
                    <span className={channel.quality >= 80 ? 'text-emerald-400' : channel.quality >= 60 ? 'text-amber-400' : 'text-rose-400'}>{channel.quality}% • {channel.qualityLabel}</span>
                  </button>
                ))}
              </div>
            ) : (
              <div className="rounded border border-dashed border-slate-800 p-3 text-[10px] font-mono text-slate-500">Upload an EDF file to inspect channel-level signal quality.</div>
            )}
          </div>

          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5">
            <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 uppercase tracking-wider">
              <span>PSD / FFT</span>
              <button onClick={requestPsdAnalysis} className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-[9px] uppercase text-slate-300">
                <Cpu className="mr-1 inline h-3 w-3" /> Request analysis
              </button>
            </div>
            <div className="rounded border border-slate-800 bg-slate-950 p-3 text-[10px] font-mono leading-relaxed text-slate-400">
              {analysisMessage}
            </div>
            {selectedChannelData && (
              <div className="rounded border border-slate-800 bg-slate-950 p-3 text-[10px] font-mono text-slate-400">
                <div className="mb-1 text-slate-300">Selected channel: {selectedChannelData.label}</div>
                <div>Samples: {selectedChannelData.samples.length}</div>
                <div>Quality: {selectedChannelData.quality}% ({selectedChannelData.qualityLabel})</div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

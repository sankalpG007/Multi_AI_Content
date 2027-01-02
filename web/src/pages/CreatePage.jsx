import React, { useEffect, useState } from 'react';
import { Sparkles, Copy, Check, Loader2, Image as ImageIcon, Send, Save, Search } from 'lucide-react';
import { api } from '../lib/api';
import { ASPECT_RATIOS } from '../lib/workspaces';

export default function CreatePage({ workspace }) {
  const [channels, setChannels] = useState([]);
  const [channelId, setChannelId] = useState('');
  const [format, setFormat] = useState('Carousel posts');
  const [language, setLanguage] = useState('Hinglish');
  const [topic, setTopic] = useState('');
  const [aspectRatio, setAspectRatio] = useState('3:4');
  const [useDefaultPortrait, setUseDefaultPortrait] = useState(true);
  const [customRefFile, setCustomRefFile] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [researchResult, setResearchResult] = useState(null);
  const [generated, setGenerated] = useState(null);
  const [loading, setLoading] = useState(false);
  const [researching, setResearching] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');
  const [copiedKey, setCopiedKey] = useState('');

  useEffect(() => {
    setResearchResult(null);
    setGenerated(null);
    setTopic('');
    setSearchQuery('');
    api.getChannels(workspace.id).then((res) => {
      const list = Array.isArray(res.channels) ? res.channels : [];
      setChannels(list);
      if (list[0]) setChannelId(list[0].channel_id);
    }).catch(() => {});
  }, [workspace.id]);

  // Clear stale research when topic changes
  const handleTopicChange = (val) => {
    setTopic(val);
    setSearchQuery(val);
    if (researchResult && researchResult.topic?.trim().toLowerCase() !== val.trim().toLowerCase()) {
      setResearchResult(null);
    }
  };

  const handleResearch = async () => {
    if (!searchQuery.trim() || !channelId) return;
    setResearching(true);
    setError('');
    try {
      const res = await api.runResearch({
        business_id: workspace.id,
        channel_id: channelId,
        topic: searchQuery.trim(),
        language,
      });
      setResearchResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setResearching(false);
    }
  };

  const handleGenerate = async () => {
    if (!topic.trim() || !channelId) {
      setError('Please enter a topic before generating.');
      return;
    }
    setLoading(true);
    setError('');
    setStatusMsg('');
    try {
      const payload = {
        business_id: workspace.id,
        channel_id: channelId,
        content_format: format,
        language,
        topic: topic.trim(),
        mode: researchResult ? 'research_backed' : 'standalone',
      };
      if (researchResult?.campaign_id) payload.campaign_id = researchResult.campaign_id;
      if (researchResult?.research_id) payload.research_id = researchResult.research_id;
      const pkg = await api.generateContent(payload);
      setGenerated(pkg);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (key, text) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(''), 1500);
  };

  const handlePushToAir = async () => {
    if (!generated) return;
    setSaving(true);
    setError('');
    try {
      await api.updateContent(generated.id, {
        hook: generated.hook,
        caption_or_description: generated.caption_or_description,
        cta: generated.cta,
        format_payload: generated.format_payload,
      });
      const updated = await api.pushToAir(generated.id);
      setGenerated(updated);
      setStatusMsg('Pushed to AIR! Ready to schedule on Content Calendar.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleAddToDraft = async () => {
    if (!generated) return;
    setSaving(true);
    setError('');
    try {
      const updated = await api.updateContent(generated.id, {
        hook: generated.hook,
        caption_or_description: generated.caption_or_description,
        cta: generated.cta,
        format_payload: generated.format_payload,
      });
      setGenerated(updated);
      setStatusMsg('Saved as Draft in Content Library.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const slides = generated?.format_payload?.slides || [];

  return (
    <div className="space-y-6">
      <div className="card-surface space-y-5 p-6">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Channel</label>
            <select value={channelId} onChange={(e) => setChannelId(e.target.value)} className="input-surface w-full px-3 py-2.5 text-sm">
              {channels.map((ch) => (
                <option key={ch.channel_id} value={ch.channel_id}>
                  {ch.platform.toUpperCase()} — {ch.channel_id}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Format</label>
            <select value={format} onChange={(e) => { setFormat(e.target.value); setAspectRatio(e.target.value === 'Reels' || e.target.value === 'Stories' || e.target.value === 'YouTube Shorts' ? '9:16' : '3:4'); }} className="input-surface w-full px-3 py-2.5 text-sm">
              <option value="Carousel posts">Carousel (3:4)</option>
              <option value="Static posts">Post (3:4)</option>
              <option value="Stories">Story (9:16)</option>
              <option value="Reels">Reel (9:16)</option>
              <option value="YouTube Shorts">YouTube Shorts (9:16)</option>
              <option value="Long-form videos">YouTube Video (16:9)</option>
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Language</label>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="input-surface w-full px-3 py-2.5 text-sm">
              <option value="Hinglish">Hinglish (Roman Hindi)</option>
              <option value="English">English</option>
              <option value="Hindi">Hindi</option>
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Aspect Ratio</label>
            <select value={aspectRatio} onChange={(e) => setAspectRatio(e.target.value)} className="input-surface w-full px-3 py-2.5 text-sm">
              {ASPECT_RATIOS.map((r) => (
                <option key={r.label} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Topic / Post Idea</label>
          <input
            value={topic}
            onChange={(e) => handleTopicChange(e.target.value)}
            placeholder="e.g., 3 RERA checks every first-time buyer must do"
            className="input-surface w-full px-3.5 py-2.5 text-sm"
          />
        </div>

        {/* Optional Fresh Web Research */}
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Optional web research query..."
            className="input-surface flex-1 px-3.5 py-2 text-xs"
          />
          <button
            onClick={handleResearch}
            disabled={researching || !searchQuery.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl border px-4 py-2 text-xs font-bold"
            style={{ borderColor: 'var(--border-color)' }}
          >
            {researching ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Search className="h-3.5 w-3.5" />}
            Run Fresh Research
          </button>
        </div>

        {/* Reference Image (Defaults to Workspace Portrait) */}
        <div className="flex flex-wrap items-center gap-4 rounded-xl border p-3" style={{ borderColor: 'var(--border-color)' }}>
          <img
            src={customRefFile ? URL.createObjectURL(customRefFile) : workspace.portrait}
            alt="Reference"
            className="h-14 w-14 rounded-lg border object-cover object-top"
            style={{ borderColor: 'var(--border-color)' }}
          />
          <div className="flex-1 text-xs">
            <div className="font-bold flex items-center gap-1.5">
              <ImageIcon className="h-3.5 w-3.5" /> Reference Image for Image Prompt Studio
            </div>
            <label className="mt-1 flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
              <input
                type="checkbox"
                checked={useDefaultPortrait && !customRefFile}
                disabled={Boolean(customRefFile)}
                onChange={(e) => setUseDefaultPortrait(e.target.checked)}
              />
              Use saved workspace portrait ({workspace.label})
            </label>
          </div>
          <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setCustomRefFile(e.target.files?.[0] || null)} className="text-xs" />
        </div>

        {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-500">{error}</div>}
        {statusMsg && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs font-semibold text-emerald-500">{statusMsg}</div>}

        <button onClick={handleGenerate} disabled={loading} className="btn-primary flex w-full items-center justify-center gap-2 px-5 py-3 text-sm">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {loading ? 'Generating Content Package...' : 'Generate Content Package'}
        </button>
      </div>

      {/* Generated Editable Output */}
      {generated && (
        <div className="space-y-4">
          <div className="card-surface p-5">
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Hook</label>
            <textarea
              value={generated.hook || ''}
              onChange={(e) => setGenerated({ ...generated, hook: e.target.value })}
              rows={2}
              className="input-surface w-full px-3 py-2 text-sm"
            />
          </div>

          {slides.length > 0 && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {slides.map((slide, idx) => {
                const copyText = `Slide ${slide.slide_number || idx + 1}: ${slide.headline || ''}\n${slide.body_text || ''}`;
                const cKey = `slide-${idx}`;
                return (
                  <div key={cKey} className="card-surface space-y-2 p-4">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--accent)' }}>
                        Slide {slide.slide_number || idx + 1}
                      </span>
                      <button onClick={() => handleCopy(cKey, copyText)} className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-semibold" style={{ borderColor: 'var(--border-color)' }}>
                        {copiedKey === cKey ? <Check className="h-3 w-3 text-emerald-500" /> : <Copy className="h-3 w-3" />}
                        {copiedKey === cKey ? 'Copied' : 'Copy'}
                      </button>
                    </div>
                    <input
                      value={slide.headline || ''}
                      onChange={(e) => {
                        const next = [...slides];
                        next[idx] = { ...next[idx], headline: e.target.value };
                        setGenerated({ ...generated, format_payload: { ...generated.format_payload, slides: next } });
                      }}
                      className="input-surface w-full px-3 py-1.5 text-sm font-bold"
                    />
                    <textarea
                      value={slide.body_text || ''}
                      rows={3}
                      onChange={(e) => {
                        const next = [...slides];
                        next[idx] = { ...next[idx], body_text: e.target.value };
                        setGenerated({ ...generated, format_payload: { ...generated.format_payload, slides: next } });
                      }}
                      className="input-surface w-full px-3 py-1.5 text-xs"
                    />
                  </div>
                );
              })}
            </div>
          )}

          <div className="card-surface p-5">
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Caption</label>
            <textarea
              value={generated.caption_or_description || ''}
              onChange={(e) => setGenerated({ ...generated, caption_or_description: e.target.value })}
              rows={3}
              className="input-surface w-full px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button onClick={handlePushToAir} disabled={saving} className="btn-primary flex items-center justify-center gap-2 px-5 py-3 text-sm">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Push to AIR
            </button>
            <button onClick={handleAddToDraft} disabled={saving} className="flex items-center justify-center gap-2 rounded-xl border px-5 py-3 text-sm font-bold" style={{ borderColor: 'var(--border-color)' }}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Add to Draft
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

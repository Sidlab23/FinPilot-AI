"use client";
import { useState, useRef } from "react";
import { api } from "@/lib/api";
import type { RAGAnswer } from "@/types";
import LoadingSpinner from "@/components/LoadingSpinner";
import MarkdownRenderer from "@/components/MarkdownRenderer";
import clsx from "clsx";

export default function DocumentsPage() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [uploading,   setUploading]   = useState(false);
  const [uploadMsg,   setUploadMsg]   = useState<string | null>(null);
  const [question,    setQuestion]    = useState("");
  const [querying,    setQuerying]    = useState(false);
  const [answer,      setAnswer]      = useState<RAGAnswer | null>(null);
  const [queryError,  setQueryError]  = useState<string | null>(null);
  const [dragging,    setDragging]    = useState(false);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setUploadMsg(null);
    try {
      const result = await api.uploadDocument(file);
      if (result.error || result.detail) {
        setUploadMsg(`✗ ${result.detail || result.error}`);
      } else {
        setUploadMsg(`✓ Indexed "${result.filename}" — ${result.chunks} chunks stored`);
      }
    } catch (e: any) {
      setUploadMsg(`✗ ${e.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleUpload(file);
  };

  const handleQuery = async () => {
    if (!question.trim()) return;
    setQuerying(true);
    setQueryError(null);
    setAnswer(null);
    try {
      setAnswer(await api.queryDocuments(question));
    } catch (e: any) {
      setQueryError(e.message);
    } finally {
      setQuerying(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Documents & RAG</h1>
        <p className="text-[var(--muted)] text-sm mt-0.5">
          Upload financial documents, then ask questions grounded in their content
        </p>
      </div>

      {/* How it works */}
      <div className="card bg-purple-50/50 dark:bg-purple-900/10 border-purple-200 dark:border-purple-900/30">
        <div className="flex gap-3">
          <span className="text-2xl">🧠</span>
          <div className="text-sm">
            <p className="font-semibold text-purple-700 dark:text-purple-300 mb-1">RAG Pipeline</p>
            <p className="text-[var(--muted)]">
              Documents are chunked → embedded with <strong>sentence-transformers</strong> → stored in <strong>ChromaDB</strong>.
              At query time: embed your question → cosine similarity search → top chunks sent to <strong>Ollama</strong> as context.
              All local. Requires <code className="text-xs bg-[var(--bg)] px-1 rounded">pip install sentence-transformers chromadb</code>.
            </p>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {/* Upload */}
        <div className="space-y-4">
          <h2 className="font-semibold">1. Upload Document</h2>
          <div
            className={clsx(
              "border-2 border-dashed rounded-2xl p-8 text-center transition-all cursor-pointer",
              dragging
                ? "border-brand-500 bg-brand-50/50 dark:bg-brand-900/10"
                : "border-[var(--border)] hover:border-brand-400 hover:bg-[var(--bg)]"
            )}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current?.click()}
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.txt"
              className="hidden"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) handleUpload(f); }}
            />
            <div className="text-4xl mb-3">{uploading ? "⏳" : "📄"}</div>
            {uploading ? (
              <div className="flex items-center justify-center gap-2 text-[var(--muted)]">
                <LoadingSpinner/> Indexing...
              </div>
            ) : (
              <>
                <p className="font-medium">Drop PDF or TXT here</p>
                <p className="text-sm text-[var(--muted)] mt-1">or click to browse</p>
              </>
            )}
          </div>

          {uploadMsg && (
            <div className={clsx(
              "card text-sm font-medium",
              uploadMsg.startsWith("✓")
                ? "border-brand-300 bg-brand-50/50 dark:bg-brand-900/10 text-brand-700 dark:text-brand-300"
                : "border-red-300 bg-red-50/50 dark:bg-red-900/10 text-red-600 dark:text-red-400"
            )}>
              {uploadMsg}
            </div>
          )}

          <div className="card bg-[var(--bg)] text-xs text-[var(--muted)] space-y-1">
            <p className="font-semibold text-[var(--text)] mb-1">Supported files:</p>
            <p>✅ PDF — bank statements, lease agreements, invoices</p>
            <p>✅ TXT — exported transaction notes, financial summaries</p>
          </div>
        </div>

        {/* Query */}
        <div className="space-y-4">
          <h2 className="font-semibold">2. Ask a Question</h2>
          <div className="space-y-3">
            <textarea
              className="input min-h-[120px] resize-none"
              placeholder="What are my recurring monthly charges?&#10;What is the lease renewal policy?&#10;Summarize the key fees in this document."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button
              className="btn-primary w-full"
              onClick={handleQuery}
              disabled={querying || !question.trim()}
            >
              {querying ? (
                <span className="flex items-center justify-center gap-2">
                  <LoadingSpinner size={16}/> Searching & Generating...
                </span>
              ) : "Ask Question"}
            </button>
          </div>

          {queryError && (
            <div className="card border-red-300 bg-red-50/50 dark:bg-red-900/10 text-red-600 text-sm">
              {queryError}
            </div>
          )}
        </div>
      </div>

      {/* Answer */}
      {answer && (
        <div className="card animate-slide-in-up space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Answer</h2>
            <span className={clsx(
              "text-xs font-semibold px-2.5 py-1 rounded-full",
              answer.grounded
                ? "bg-brand-100 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300"
                : "bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300"
            )}>
              {answer.grounded ? "✓ Grounded" : "⚠ Possibly ungrounded"}
            </span>
          </div>

          <MarkdownRenderer content={answer.answer}/>

          {answer.sources.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-[var(--muted)] mb-2 uppercase tracking-wide">Sources used</p>
              <div className="space-y-2">
                {answer.sources.map((s, i) => (
                  <div key={i} className="bg-[var(--bg)] border rounded-xl px-3 py-2 text-xs text-[var(--muted)] font-mono leading-relaxed">
                    {s}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

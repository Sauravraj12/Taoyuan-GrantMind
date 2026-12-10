"use client";

import { ChangeEvent, DragEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Check, CircleAlert, CloudUpload, ExternalLink, FileCheck2, FileText, RefreshCw, ShieldCheck, Upload } from "lucide-react";
import { API_URL, apiGet } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type DocumentRow = { id: string; title: string; status: string; original_filename?: string; error_message?: string; created_at?: string };

export default function Documents() {
  const { language } = useLanguage();
  const [rows, setRows] = useState<DocumentRow[]>([]);
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const zh = language === "zh";

  async function load() {
    try { setRows(await apiGet<DocumentRow[]>("/api/documents")); }
    catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
  }
  useEffect(() => { load(); }, []);
  useEffect(() => {
    if (!file) { setPreviewUrl(""); return; }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const processed = rows.filter((row) => row.status === "extracted" || row.status === "verified").length;
  const pending = rows.filter((row) => row.status === "uploaded" || row.status === "processing").length;
  const failed = rows.filter((row) => row.status === "failed").length;
  const fileSize = useMemo(() => file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB` : "", [file]);

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.target.files?.[0] ?? null);
    if (event.target.files?.[0] && !title) setTitle(event.target.files[0].name.replace(/\.pdf$/i, ""));
  }
  function dropFile(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    const dropped = event.dataTransfer.files[0];
    if (dropped) { setFile(dropped); if (!title) setTitle(dropped.name.replace(/\.pdf$/i, "")); }
  }
  async function upload() {
    if (!file) { setError(zh ? "請先選擇 PDF 檔案。" : "Choose a PDF file first."); return; }
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) { setError(zh ? "僅接受 PDF 檔案。" : "Only PDF files are accepted."); return; }
    setBusy(true); setError(""); setMessage("");
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(`${API_URL}/api/documents/upload?title=${encodeURIComponent(title || file.name)}`, { method: "POST", body });
      if (!response.ok) {
        const detail = await response.text();
        throw new Error(response.status === 409 ? (zh ? "此文件已經上傳過。" : "This file has already been uploaded.") : detail);
      }
      setMessage(zh ? "文件上傳完成，現在可以開始擷取。" : "Upload complete. The document is ready to process.");
      setFile(null); setTitle("");
      await load();
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { setBusy(false); }
  }
  async function processDocument(id: string) {
    setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`${API_URL}/api/documents/${id}/process`, { method: "POST" });
      if (!response.ok) throw new Error(await response.text());
      setMessage(zh ? "文件文字擷取完成；可前往人工驗證欄位。" : "Text extraction completed. Review the fields in human verification.");
      await load();
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { setBusy(false); }
  }

  const statusLabel = (status: string) => ({
    uploaded: zh ? "待處理" : "Uploaded",
    processing: zh ? "處理中" : "Processing",
    extracted: zh ? "已擷取" : "Extracted",
    verified: zh ? "已驗證" : "Verified",
    failed: zh ? "處理失敗" : "Failed",
  }[status] || status);
  const statusStyle = (status: string) => status === "extracted" || status === "verified" ? "badge-green" : status === "failed" ? "badge-red" : status === "processing" ? "badge-blue" : "badge-amber";

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "研究工作台" : "RESEARCH WORKSPACE"}</span><h1>{zh ? "文件與 AI 擷取" : "Documents & extraction"}</h1><p>{zh ? "匯入公開補助文件，擷取條件並保留證據文字；檢查欄位後再用於研究與配對。" : "Ingest public grant documents, extract requirements with supporting evidence, and review fields before research or matching."}</p></div><Link href="/verification" className="btn btn-secondary"><FileCheck2 size={14} />{zh ? "人工驗證" : "Human review"}</Link></header>
      <section className="analytics-metrics">
        <SmallMetric label={zh ? "文件總數" : "Total documents"} value={rows.length} icon={<FileText size={15} />} />
        <SmallMetric label={zh ? "已處理" : "Processed"} value={processed} icon={<Check size={15} />} />
        <SmallMetric label={zh ? "待處理" : "Pending"} value={pending} icon={<RefreshCw size={15} />} />
        <SmallMetric label={zh ? "處理失敗" : "Failed"} value={failed} icon={<CircleAlert size={15} />} />
      </section>
      {error && <div className="error"><CircleAlert size={15} />{error}</div>}
      {message && <div className="notice"><Check size={15} />{message}</div>}
      <section className="dashboard-grid" style={{ gridTemplateColumns: previewUrl ? "minmax(0, .85fr) minmax(0, 1.15fr)" : "1fr" }}>
        <div className="card">
          <div className="card-title-row"><div><h2>{zh ? "匯入政府公開 PDF" : "Import a public PDF"}</h2><p className="card-subtitle">{zh ? "檔案僅儲存於此環境的本機資料夾。" : "Files are stored in the local environment."}</p></div><span className="card-icon"><CloudUpload size={17} /></span></div>
          <div className="field" style={{ marginBottom: 13 }}><span className="field-label">{zh ? "文件標題" : "Document title"}</span><input className="input" value={title} onChange={(event) => setTitle(event.target.value)} placeholder={zh ? "例如：青年創業補助要點" : "e.g. Youth Startup Grant Guidelines"} /></div>
          <label className={`upload-zone ${dragging ? "dragging" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={dropFile}>
            <input type="file" accept="application/pdf,.pdf" onChange={chooseFile} style={{ display: "none" }} />
            <span className="upload-icon"><Upload size={19} /></span>
            <strong>{file ? file.name : (zh ? "拖放 PDF 至此，或點擊選取檔案" : "Drop a PDF here, or click to browse")}</strong>
            <span>{file ? `${fileSize} · ${zh ? "本機預覽已就緒" : "Local preview ready"}` : (zh ? "PDF 格式 · 最大 20 MB" : "PDF format · 20 MB maximum")}</span>
          </label>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, marginTop: 13 }}>
            <span className="tiny-label"><ShieldCheck size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />{zh ? "僅上傳有權處理的公開文件" : "Upload only documents you are authorized to process"}</span>
            <button className="btn btn-primary" onClick={upload} disabled={busy || !file}>{busy ? <><span className="spinner" />{zh ? "處理中" : "Working"}</> : <><Upload size={13} />{zh ? "上傳文件" : "Upload document"}</>}</button>
          </div>
        </div>
        {previewUrl && <div className="card"><div className="card-title-row"><div><h2>{zh ? "PDF 預覽" : "PDF preview"}</h2><p className="card-subtitle">{file?.name}</p></div><button className="btn btn-quiet" onClick={() => setFile(null)}>{zh ? "關閉" : "Close"}</button></div><iframe title="Local PDF preview" src={previewUrl} className="document-preview" /></div>}
      </section>
      <section className="card">
        <div className="card-title-row"><div><h2>{zh ? "文件處理佇列" : "Document processing queue"}</h2><p className="card-subtitle">{zh ? "每份文件的狀態可追蹤；失敗時可重新處理。" : "Track each document status and retry processing when it fails."}</p></div><button className="btn btn-secondary" onClick={() => load()}><RefreshCw size={13} />{zh ? "重新整理" : "Refresh"}</button></div>
        {rows.length ? <div className="document-table-wrap"><table className="data-table"><thead><tr><th>{zh ? "文件" : "Document"}</th><th>{zh ? "處理狀態" : "Status"}</th><th>{zh ? "建立時間" : "Added"}</th><th>{zh ? "操作" : "Actions"}</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td><span className="document-name"><span className="document-file-icon"><FileText size={15} /></span><span>{row.title}<small style={{ display: "block", marginTop: 3, color: "#98a4b3", fontSize: 9 }}>{row.original_filename || (zh ? "未提供檔名" : "No filename")}</small></span></span></td><td><span className={`badge ${statusStyle(row.status)}`}>{row.status === "processing" && <span className="spinner" style={{ width: 10, height: 10 }} />}{statusLabel(row.status)}</span>{row.error_message && <small style={{ display: "block", marginTop: 4, color: "#bc4c58" }}>{row.error_message}</small>}</td><td>{row.created_at ? new Date(row.created_at).toLocaleDateString(zh ? "zh-TW" : "en-US") : "—"}</td><td><div style={{ display: "flex", gap: 6 }}><button className="btn btn-secondary" disabled={busy || row.status === "processing"} onClick={() => processDocument(row.id)}><RefreshCw size={12} />{row.status === "extracted" || row.status === "verified" ? (zh ? "重新處理" : "Reprocess") : (zh ? "開始擷取" : "Process")}</button>{(row.status === "extracted" || row.status === "verified") && <Link className="btn btn-quiet" href={`/verification?document=${row.id}`}>{zh ? "檢視欄位" : "Review"} <ExternalLink size={11} /></Link>}</div></td></tr>)}</tbody></table></div> : <div className="empty"><FileText size={16} />{zh ? "尚無文件。上傳公開 PDF 後即可開始擷取。" : "No documents yet. Upload a public PDF to start extraction."}</div>}
      </section>
    </div>
  );
}

function SmallMetric({ label, value, icon }: { label: string; value: number; icon: React.ReactNode }) {
  return <div className="analytics-kpi"><div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}><span className="analytics-kpi-label">{label}</span><span className="metric-icon">{icon}</span></div><div className="analytics-kpi-value">{value}</div></div>;
}

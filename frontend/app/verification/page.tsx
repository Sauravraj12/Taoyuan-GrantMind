"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, CircleAlert, FileCheck2, FileText, Save, ShieldCheck } from "lucide-react";
import { API_URL, apiGet } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type DocumentRow = { id: string; title: string; status: string };
type FieldRow = { id: string; field_name: string; extracted_value?: string | null; evidence?: string | null; verification_status: string; human_value?: string | null };

const fieldLabels: Record<string, [string, string]> = {
  program_name: ["計畫名稱", "Program name"],
  issuing_department: ["發佈機關", "Issuing department"],
  eligible_applicant_type: ["適用申請人類型", "Eligible applicant type"],
  geographic_eligibility: ["地理區域資格", "Geographic eligibility"],
  business_registration_requirements: ["公司登記要求", "Business registration"],
  company_establishment_years: ["公司設立年限", "Company age"],
  capital_requirements: ["資本額要求", "Capital requirements"],
  employee_requirements: ["員工人數要求", "Employee requirements"],
  industry_eligibility: ["適用產業", "Industry eligibility"],
  project_application_scope: ["專案申請範圍", "Project scope"],
  funding_amount_or_subsidy_limit: ["補助金額上限", "Funding amount"],
  matching_fund_or_self_funding: ["自籌款或配合款", "Matching funds"],
  application_start_date: ["申請開始日期", "Application start date"],
  application_deadline: ["申請截止日期", "Application deadline"],
  required_documents_and_supporting_conditions: ["應備文件與附加條件", "Required documents"],
};

const statusClass: Record<string, string> = { verified: "badge-green", corrected: "badge-blue", pending: "badge-amber", missing: "badge-neutral", uncertain: "badge-red" };

export default function Verification() {
  const { language } = useLanguage();
  const [documents, setDocuments] = useState<DocumentRow[]>([]);
  const [documentId, setDocumentId] = useState("");
  const [fields, setFields] = useState<FieldRow[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const zh = language === "zh";

  useEffect(() => {
    apiGet<DocumentRow[]>("/api/documents")
      .then((items) => {
        setDocuments(items);
        const requested = new URLSearchParams(window.location.search).get("document");
        if (requested && items.some((item) => item.id === requested)) setDocumentId(requested);
        else if (items[0]) setDocumentId(items[0].id);
      })
      .catch((reason) => setError(reason instanceof Error ? reason.message : String(reason)));
  }, []);

  useEffect(() => {
    if (!documentId) { setFields([]); return; }
    setLoading(true); setError("");
    apiGet<FieldRow[]>(`/api/extraction/${documentId}`)
      .then(setFields)
      .catch((reason) => { setFields([]); setError(reason instanceof Error ? reason.message : String(reason)); })
      .finally(() => setLoading(false));
  }, [documentId]);

  const completedCount = fields.filter((field) => ["verified", "corrected", "missing"].includes(field.verification_status)).length;
  const progress = fields.length ? Math.round((completedCount / fields.length) * 100) : 0;
  const orderedFields = useMemo(() => [...fields].sort((a, b) => Object.keys(fieldLabels).indexOf(a.field_name) - Object.keys(fieldLabels).indexOf(b.field_name)), [fields]);

  async function save(field: FieldRow, value: string, status: string) {
    setError(""); setMessage("");
    const humanValue = status === "missing" ? null : value.trim() || null;
    if ((status === "verified" || status === "corrected") && humanValue === null) {
      setError(zh ? "已確認或已修正的欄位必須填入人工參考值。" : "Verified and corrected fields require a human reference value.");
      return;
    }
    try {
      const response = await fetch(`${API_URL}/api/extraction/${field.id}/verify`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ human_value: humanValue, verification_status: status }),
      });
      if (!response.ok) throw new Error(await response.text());
      setMessage(zh ? "欄位標註已儲存。" : "Field annotation saved.");
      const updated = await apiGet<FieldRow[]>(`/api/extraction/${documentId}`);
      setFields(updated);
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
  }

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "人機協作研究" : "HUMAN-IN-THE-LOOP RESEARCH"}</span><h1>{zh ? "人工資料驗證" : "Human verification"}</h1><p>{zh ? "逐欄檢視模型擷取結果及原文證據，修正值會與原始模型輸出分別保留，供後續研究評估。" : "Review extracted values against source evidence. Human corrections are stored separately from model output for evaluation."}</p></div><span className="badge badge-blue"><ShieldCheck size={12} />{zh ? "保留原始擷取" : "Original output preserved"}</span></header>
      <div className="card">
        <div className="form-grid" style={{ alignItems: "end" }}>
          <label className="field"><span className="field-label">{zh ? "選擇處理完成的文件" : "Select a processed document"}</span><select className="select" value={documentId} onChange={(event) => { setDocumentId(event.target.value); setMessage(""); }}><option value="">{zh ? "選擇文件" : "Select document"}</option>{documents.map((doc) => <option key={doc.id} value={doc.id}>{doc.title} · {doc.status}</option>)}</select>{documentId && <a className="text-link" style={{ display: "inline-flex", marginTop: 8 }} href={`${API_URL}/api/documents/${documentId}/file`} target="_blank" rel="noreferrer">{zh ? "開啟原始 PDF 核對" : "Open source PDF"} <FileText size={12} /></a>}</label>
          <div><div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}><span className="field-label">{zh ? "驗證進度" : "Review progress"}</span><span className="tiny-label">{completedCount} / {fields.length} · {progress}%</span></div><div className="mini-progress" style={{ height: 8 }}><span style={{ width: `${progress}%` }} /></div></div>
        </div>
      </div>
      {message && <div className="notice"><Check size={15} />{message}</div>}
      {error && <div className="error"><CircleAlert size={15} />{error}</div>}
      {loading ? <div className="loading"><span className="spinner" />{zh ? "正在載入擷取欄位..." : "Loading extracted fields..."}</div> : orderedFields.length ? <>
        <div className="card" style={{ padding: 14 }}>
          <div className="card-title-row" style={{ alignItems: "center", margin: 0 }}><div><h2>{zh ? "15 項資格欄位" : "15 eligibility fields"}</h2><p className="card-subtitle">{zh ? "核對欄位值與證據；資訊未出現在文件中時，請標記為「缺漏」，不要推測。" : "Compare the value with its evidence. Mark absent information as missing rather than guessing."}</p></div><span className="badge badge-neutral"><FileCheck2 size={12} />{orderedFields.length} {zh ? "欄位" : "fields"}</span></div>
        </div>
        <section className="extraction-grid">
          {orderedFields.map((field, index) => <VerificationCard key={field.id} field={field} index={index} zh={zh} onSave={save} />)}
        </section>
      </> : !error && <div className="empty"><FileText size={17} />{documents.length ? (zh ? "此文件尚未產生擷取欄位，請先到文件管理執行處理。" : "No extracted fields yet. Process the document first.") : (zh ? "目前沒有文件。先上傳並處理 PDF 文件。" : "No documents yet. Upload and process a PDF first.")}</div>}
    </div>
  );
}

function VerificationCard({ field, index, zh, onSave }: { field: FieldRow; index: number; zh: boolean; onSave: (field: FieldRow, value: string, status: string) => Promise<void> }) {
  const [value, setValue] = useState(field.human_value ?? field.extracted_value ?? "");
  const [status, setStatus] = useState(field.verification_status);
  const [saving, setSaving] = useState(false);
  useEffect(() => { setValue(field.human_value ?? field.extracted_value ?? ""); setStatus(field.verification_status); }, [field]);
  const label = fieldLabels[field.field_name]?.[zh ? 0 : 1] || field.field_name.replaceAll("_", " ");
  const statusLabels: Record<string, string> = zh
    ? { pending: "待驗證", verified: "已確認", corrected: "已修正", missing: "原文缺漏", uncertain: "不確定" }
    : { pending: "Pending", verified: "Verified", corrected: "Corrected", missing: "Missing", uncertain: "Uncertain" };
  return (
    <article className="extraction-field animate-in">
      <div className="extraction-field-top"><h3><span style={{ color: "#a1adbd", marginRight: 6 }}>{String(index + 1).padStart(2, "0")}</span>{label}</h3><span className={`badge ${statusClass[status] || "badge-neutral"}`}>{statusLabels[status] || status}</span></div>
      <span className="tiny-label">{zh ? "模型擷取值" : "Model-extracted value"}</span>
      <div className="field-value">{field.extracted_value || <span style={{ color: "#a6afbc", fontStyle: "italic" }}>{zh ? "未能從文件擷取" : "Not found in extraction"}</span>}</div>
      <div className="evidence-box"><span className="evidence-label">{zh ? "原文證據" : "Source evidence"}</span>{field.evidence || (zh ? "沒有附帶證據文字；請回到文件人工檢查。" : "No evidence attached. Refer to the source document.")}</div>
      <label className="field" style={{ marginTop: 10 }}><span className="field-label">{zh ? "研究人員確認值" : "Researcher-verified value"}</span><textarea className="textarea" style={{ minHeight: 65 }} value={value} disabled={status === "missing"} onChange={(event) => setValue(event.target.value)} placeholder={zh ? "保留原文；沒有資料時留白並選擇缺漏..." : "Preserve source wording. Leave blank and mark missing if absent..."} /></label>
      <div style={{ display: "flex", alignItems: "center", gap: 7, marginTop: 9 }}>
        <select className="select" aria-label={zh ? "驗證狀態" : "Verification status"} value={status} onChange={(event) => { setStatus(event.target.value); if (event.target.value === "missing") setValue(""); }} style={{ minHeight: 34, width: "auto", flex: 1 }}>
          {Object.entries(statusLabels).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
        </select>
        <button className="btn btn-primary" disabled={saving} onClick={async () => { setSaving(true); try { await onSave(field, value, status); } finally { setSaving(false); } }}><Save size={12} />{saving ? (zh ? "儲存中..." : "Saving...") : (zh ? "儲存標註" : "Save review")}</button>
      </div>
    </article>
  );
}

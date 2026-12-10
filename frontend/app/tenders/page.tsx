"use client";

import { useEffect, useState } from "react";
import { ArrowUpRight, Building2, CalendarDays, CircleHelp, ExternalLink, FileSearch2, MapPin, Wallet } from "lucide-react";
import { apiGet } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type Tender = { id: string; title: string; issuing_authority?: string; location?: string; deadline?: string; estimated_budget?: string; description?: string; source_url?: string };

export default function Tenders() {
  const { language } = useLanguage();
  const [rows, setRows] = useState<Tender[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const zh = language === "zh";

  useEffect(() => {
    apiGet<Tender[]>("/api/tenders")
      .then(setRows)
      .catch((reason) => setError(reason instanceof Error ? reason.message : String(reason)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "第二階段 · 採購資料架構" : "PHASE 2 · PROCUREMENT DATA MODEL"}</span><h1>{zh ? "政府採購標案" : "Government tenders"}</h1><p>{zh ? "標案與補助分開管理，資料模型已就緒。只有在連接並驗證授權公開資料來源後，才會顯示即時採購機會。" : "Tenders are modeled separately from grants. Live opportunities will appear only after an authorized public data source is connected and verified."}</p></div><span className="badge badge-neutral"><Building2 size={12} />{rows.length} {zh ? "筆標案" : "tenders"}</span></header>
      <section className="metric-grid metric-grid-three">
        <Metric label={zh ? "資料模型" : "Data model"} value={zh ? "已建立" : "Ready"} icon={<FileSearch2 size={15} />} />
        <Metric label={zh ? "已匯入標案" : "Ingested tenders"} value={rows.length} icon={<Building2 size={15} />} />
        <Metric label={zh ? "即時資料來源" : "Live data sources"} value={0} icon={<CircleHelp size={15} />} />
      </section>
      <div className="notice"><CircleHelp size={15} />{zh ? "本原型尚未連接經授權的政府電子採購資料來源；不會以模擬資料冒充真實標案。" : "This prototype is not connected to an authorized government procurement feed. Simulated tenders are not presented as real opportunities."}</div>
      {error && <div className="error">{error}</div>}
      {loading ? <div className="loading"><span className="spinner" />{zh ? "正在載入標案資料..." : "Loading tender records..."}</div> : rows.length ? <section className="grant-grid">{rows.map((tender) => <article className="grant-card animate-in" key={tender.id}><div className="grant-top"><span className="grant-dept-icon"><Building2 size={18} /></span><div style={{ minWidth: 0, flex: 1 }}><h2 className="grant-name">{tender.title}</h2><p className="grant-department">{tender.issuing_authority || (zh ? "發標機關未提供" : "Issuing authority not provided")}</p></div></div><div className="grant-meta"><div className="grant-meta-item"><span><MapPin size={11} /> {zh ? "履約地點" : "Location"}</span><strong>{tender.location || "—"}</strong></div><div className="grant-meta-item"><span><CalendarDays size={11} /> {zh ? "截止日期" : "Deadline"}</span><strong>{tender.deadline || "—"}</strong></div><div className="grant-meta-item"><span><Wallet size={11} /> {zh ? "預估預算" : "Estimated budget"}</span><strong>{tender.estimated_budget || "—"}</strong></div></div>{tender.description && <p className="card-subtitle">{tender.description}</p>}{tender.source_url && <a className="text-link" href={tender.source_url} target="_blank" rel="noreferrer">{zh ? "官方來源" : "Official source"} <ExternalLink size={12} /></a>}</article>)}</section> : <div className="card" style={{ padding: 34, textAlign: "center" }}><span className="card-icon" style={{ width: 45, height: 45, margin: "0 auto 13px" }}><Building2 size={20} /></span><h2 style={{ marginBottom: 8 }}>{zh ? "尚未匯入標案機會" : "No tender opportunities ingested"}</h2><p className="card-subtitle" style={{ maxWidth: 520, margin: "0 auto 16px" }}>{zh ? "資料表已支援標案名稱、機關、需求、履約地點、期限、預算與官方來源。API 可用於新增已確認的公開資料。" : "The model supports title, authority, requirements, location, deadline, budget, and source. Use the API to add verified public records."}</p><a className="btn btn-secondary" href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer">{zh ? "查看 API 文件" : "View API docs"} <ArrowUpRight size={13} /></a></div>}
    </div>
  );
}

function Metric({ label, value, icon }: { label: string; value: number | string; icon: React.ReactNode }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className="metric-icon">{icon}</span></div><div className="metric-value" style={typeof value === "string" ? { fontSize: 17 } : undefined}>{value}</div></div>;
}

"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, BriefcaseBusiness, CalendarDays, ExternalLink, Filter, Search, Wallet } from "lucide-react";
import { apiGet } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type Grant = {
  id: string;
  program_name: string;
  issuing_department?: string;
  source_url?: string;
  application_deadline?: string;
  funding_amount?: string;
  eligible_applicant_type?: string[];
  industry_eligibility?: string;
  project_scope?: string;
};

export default function Grants() {
  const { language } = useLanguage();
  const [rows, setRows] = useState<Grant[]>([]);
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("all");
  const [industry, setIndustry] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const zh = language === "zh";

  useEffect(() => {
    setSearch(new URLSearchParams(window.location.search).get("q") || "");
    apiGet<Grant[]>("/api/grants?limit=100")
      .then(setRows)
      .catch((reason) => setError(reason instanceof Error ? reason.message : String(reason)))
      .finally(() => setLoading(false));
  }, []);

  const departments = useMemo(() => Array.from(new Set(rows.map((row) => row.issuing_department).filter(Boolean))) as string[], [rows]);
  const industries = useMemo(() => Array.from(new Set(rows.map((row) => row.industry_eligibility).filter(Boolean))) as string[], [rows]);
  const filtered = useMemo(() => rows.filter((row) => {
    const text = `${row.program_name} ${row.issuing_department ?? ""} ${row.industry_eligibility ?? ""} ${row.project_scope ?? ""}`.toLowerCase();
    return text.includes(search.toLowerCase()) && (department === "all" || row.issuing_department === department) && (industry === "all" || row.industry_eligibility === industry);
  }), [rows, search, department, industry]);

  return (
    <div className="page-stack">
      <header className="page-heading">
        <div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "機會探索" : "OPPORTUNITY DISCOVERY"}</span><h1>{zh ? "補助計畫探索" : "Grant explorer"}</h1><p>{zh ? "搜尋並探索資料庫中已收錄的公開補助計畫。請以來源機關公告為準，平台資訊不代表申請資格或核准保證。" : "Search public grant records in your database. Always confirm requirements with the issuing agency; listings do not guarantee eligibility or approval."}</p></div>
        <div className="page-actions"><span className="badge badge-neutral"><BriefcaseBusiness size={12} />{rows.length} {zh ? "筆資料" : "records"}</span></div>
      </header>
      <div className="card">
        <div className="toolbar">
          <label className="search-control"><Search size={15} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={zh ? "搜尋計畫、機關或產業..." : "Search program, department, industry..."} /></label>
          <label className="filter-chip"><Filter size={13} /><span>{zh ? "發佈機關" : "Department"}</span><select className="select" aria-label="Filter department" value={department} onChange={(event) => setDepartment(event.target.value)} style={{ width: "auto", minHeight: 28, padding: "3px 22px 3px 5px", border: 0, background: "transparent" }}><option value="all">{zh ? "全部機關" : "All departments"}</option>{departments.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
          <label className="filter-chip"><span>{zh ? "產業" : "Industry"}</span><select className="select" aria-label="Filter industry" value={industry} onChange={(event) => setIndustry(event.target.value)} style={{ width: "auto", minHeight: 28, padding: "3px 22px 3px 5px", border: 0, background: "transparent" }}><option value="all">{zh ? "全部產業" : "All industries"}</option>{industries.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
          <span className="results-count">{zh ? `顯示 ${filtered.length} / ${rows.length} 項` : `Showing ${filtered.length} of ${rows.length}`}</span>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {loading ? <div className="loading"><span className="spinner" />{zh ? "正在載入補助資料..." : "Loading grant records..."}</div> : filtered.length ? (
        <section className="grant-grid">
          {filtered.map((grant) => {
            const simulated = /^\[(demo|research demo)/i.test(grant.program_name) || (grant.source_url || "").toLowerCase().includes("demo.local");
            return <article className="grant-card animate-in" key={grant.id}>
              <div className="grant-top"><span className="grant-dept-icon"><BriefcaseBusiness size={18} /></span><div style={{ minWidth: 0, flex: 1 }}><h2 className="grant-name">{grant.program_name}</h2><p className="grant-department">{grant.issuing_department || (zh ? "尚未確認發佈機關" : "Issuing department not identified")}</p></div><span className={`badge ${simulated ? "badge-amber" : "badge-neutral"}`}>{simulated ? (zh ? "模擬資料" : "Simulated demo") : (zh ? "來源未核實" : "Source unverified")}</span></div>
              <div className="grant-meta">
                <div className="grant-meta-item"><span><Wallet size={11} style={{ verticalAlign: "middle", marginRight: 4 }} />{zh ? "補助金額" : "Funding"}</span><strong>{grant.funding_amount || (zh ? "未提供" : "Not provided")}</strong></div>
                <div className="grant-meta-item"><span><CalendarDays size={11} style={{ verticalAlign: "middle", marginRight: 4 }} />{zh ? "申請期限" : "Deadline"}</span><strong>{grant.application_deadline || (zh ? "未提供" : "Not provided")}</strong></div>
                <div className="grant-meta-item"><span>{zh ? "適用對象" : "Applicant types"}</span><strong>{grant.eligible_applicant_type?.join("、") || (zh ? "需查閱公告" : "Review official notice")}</strong></div>
                <div className="grant-meta-item"><span>{zh ? "產業領域" : "Industry"}</span><strong>{grant.industry_eligibility || (zh ? "尚未擷取" : "Not extracted")}</strong></div>
              </div>
              {grant.project_scope && <p className="card-subtitle" style={{ margin: "0 0 14px" }}>{grant.project_scope}</p>}
              <div className="grant-card-footer"><span className="tiny-label">{zh ? "資格需依來源文件人工確認" : "Verify eligibility in source document"}</span>{grant.source_url && <a className="text-link" href={grant.source_url} target="_blank" rel="noreferrer">{zh ? "查看來源" : "View source"} <ExternalLink size={12} /></a>}</div>
            </article>;
          })}
        </section>
      ) : <div className="empty"><Search size={17} />{rows.length ? (zh ? "找不到符合條件的計畫。調整關鍵字或篩選條件。" : "No programs match these filters. Try adjusting the search.") : (zh ? "目前尚無補助計畫資料。匯入官方公開文件後，資料會顯示於此。" : "No grant records yet. Ingest a public official document to see opportunities here.")}</div>}
      <div className="notice"><ArrowUpRight size={15} />{zh ? "所有計畫內容均應回到原始官方來源核對。本平台為研究原型，不提供法律或申請資格認定。" : "Confirm all requirements against the original official source. This research prototype does not make legal or eligibility determinations."}</div>
    </div>
  );
}

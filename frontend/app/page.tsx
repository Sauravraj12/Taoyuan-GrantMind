"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Activity,
  BriefcaseBusiness,
  FileCheck2,
  FileText,
  Info,
  MapPin,
  Sparkles,
  UsersRound,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../services/api";
import { useLanguage } from "../components/LanguageProvider";

type Summary = {
  total_grant_programs: number;
  total_grant_records: number;
  duplicate_grant_records: number;
  simulated_grant_programs: number;
  source_unverified_grant_programs: number;
  total_documents: number;
  extracted_records: number;
  extraction_record_count: number;
  duplicate_extraction_records: number;
  records_awaiting_verification: number;
  records_verified: number;
  records_uncertain: number;
  active_opportunities: number;
  document_status: Record<string, number>;
  matching_runs: number;
  matching_results: number;
  unattributed_matching_results: number;
};
type Analytics = {
  grants_by_department: { name: string; value: number }[];
  grants_by_industry: { name: string; value: number }[];
};
type DocumentRow = { id: string; title: string; status: string; created_at?: string };

export default function Dashboard() {
  const { language } = useLanguage();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [documents, setDocuments] = useState<DocumentRow[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiGet<Summary>("/api/dashboard/summary"),
      apiGet<Analytics>("/api/dashboard/analytics"),
      apiGet<DocumentRow[]>("/api/documents?limit=5"),
    ])
      .then(([summaryValue, analyticsValue, documentRows]) => {
        setSummary(summaryValue);
        setAnalytics(analyticsValue);
        setDocuments(documentRows);
      })
      .catch((reason) => setError(reason instanceof Error ? reason.message : "Unable to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  const zh = language === "zh";
  return (
    <div className="page-stack">
      <section className="hero-panel animate-in">
        <div className="hero-content">
          <div className="hero-kicker"><Sparkles size={14} /> {zh ? "AI 驅動的公共資源探索" : "AI-powered public opportunity intelligence"}</div>
          <h1>{zh ? "讓每一份好計畫，找到適合的資源。" : "Make the right public funding easier to find."}</h1>
          <p>{zh ? "從政府公開文件擷取申請條件，結合資格規則與語意配對，協助團隊更有效率地探索補助機會。" : "Turn public notices into structured requirements, then combine eligibility rules and semantic matching to help teams explore opportunities."}</p>
          <div className="hero-actions">
            <Link href="/grants" className="btn btn-primary">{zh ? "探索補助計畫" : "Explore grants"} <ArrowRight size={14} /></Link>
            <Link href="/recommendations" className="btn btn-secondary"><Sparkles size={14} /> {zh ? "開始智慧配對" : "Start AI matching"}</Link>
          </div>
        </div>
        <div className="hero-orbit" aria-hidden="true"><span className="hero-orbit-dot one" /><span className="hero-orbit-dot two" /><span className="hero-orbit-center"><Sparkles size={21} /></span></div>
      </section>

      {error && <div className="error">{error}</div>}
      {loading ? <div className="loading"><span className="spinner" />{zh ? "正在載入資料庫統計..." : "Loading database metrics..."}</div> : summary && (
        <>
          {(summary.duplicate_grant_records > 0 || summary.duplicate_extraction_records > 0 || summary.simulated_grant_programs > 0 || summary.source_unverified_grant_programs > 0) && <div className="notice"><Info size={15} />{zh ? `資料庫保留 ${summary.duplicate_grant_records} 筆重複補助紀錄及 ${summary.duplicate_extraction_records} 筆重複擷取欄位；統計已按文件去重。${summary.simulated_grant_programs} 個計畫為模擬資料，${summary.source_unverified_grant_programs} 個來源尚未確認為官方來源。` : `${summary.duplicate_grant_records} duplicate grant records and ${summary.duplicate_extraction_records} duplicate extraction rows are retained; active counts deduplicate by document. ${summary.simulated_grant_programs} programs are simulated and ${summary.source_unverified_grant_programs} sources are not verified as official.`}</div>}
          <section className="metric-grid" aria-label={zh ? "平台統計" : "Platform metrics"}>
            <MetricCard icon={<BriefcaseBusiness size={16} />} label={zh ? "已收錄補助計畫" : "Grant programs"} value={summary.total_grant_programs} note={`${summary.total_grant_records} ${zh ? "筆資料列" : "stored records"}`} />
            <MetricCard icon={<FileText size={16} />} label={zh ? "已管理文件" : "Managed documents"} value={summary.total_documents} note={`${(summary.document_status.extracted ?? 0) + (summary.document_status.verified ?? 0)} ${zh ? "份已完成擷取" : "processed"}`} />
            <MetricCard icon={<FileCheck2 size={16} />} label={zh ? "待人工驗證欄位" : "Fields to verify"} value={summary.records_awaiting_verification} note={`${summary.extracted_records} ${zh ? "個唯一欄位" : "unique fields"}`} />
            <MetricCard icon={<Sparkles size={16} />} label={zh ? "配對執行次數" : "Matching runs"} value={summary.matching_runs} note={`${summary.matching_results} ${zh ? "筆結果" : "results"} · ${summary.unattributed_matching_results} ${zh ? "筆未分組" : "unattributed"}`} />
          </section>
          <section className="dashboard-grid">
            <ChartPanel title={zh ? "機會來源分布" : "Opportunity sources"} subtitle={zh ? "依已收錄計畫的發佈機關統計" : "Programs grouped by issuing department"} data={analytics?.grants_by_department ?? []} language={language} />
            <div className="card">
              <div className="card-title-row"><div><h2>{zh ? "研究工作流程" : "Research workflow"}</h2><p className="card-subtitle">{zh ? "從公開資料到可解釋的推薦" : "From public data to explainable recommendations"}</p></div><span className="card-icon"><Sparkles size={17} /></span></div>
              <div className="insight-list">
                <WorkflowRow icon={<FileText size={15} />} title={zh ? "文件擷取" : "Document extraction"} detail={zh ? `${summary.total_documents} 份文件 · ${summary.document_status.failed ?? 0} 份處理失敗` : `${summary.total_documents} documents · ${summary.document_status.failed ?? 0} failed`} href="/documents" />
                <WorkflowRow icon={<FileCheck2 size={15} />} title={zh ? "人工驗證" : "Human verification"} detail={zh ? `${summary.records_awaiting_verification} 個欄位等待研究人員確認` : `${summary.records_awaiting_verification} fields awaiting review`} href="/verification" />
                <WorkflowRow icon={<UsersRound size={15} />} title={zh ? "申請人配對" : "Applicant matching"} detail={zh ? `${summary.matching_runs} 次配對執行，規則優先、語意輔助` : `${summary.matching_runs} recorded runs · rules first, semantics second`} href="/recommendations" />
              </div>
            </div>
          </section>
          <section className="dashboard-grid">
            <ChartPanel title={zh ? "產業領域分布" : "Industry coverage"} subtitle={zh ? "依已收錄計畫的產業欄位統計" : "Programs grouped by extracted industry"} data={analytics?.grants_by_industry ?? []} language={language} />
            <div className="card">
              <div className="card-title-row"><div><h2>{zh ? "最近文件活動" : "Recent document activity"}</h2><p className="card-subtitle">{zh ? "顯示資料庫中最近管理的文件" : "Most recently managed documents"}</p></div><Link className="text-link" href="/documents">{zh ? "查看全部" : "View all"} <ArrowRight size={13} /></Link></div>
              {documents.length ? <div className="insight-list">{documents.slice(0, 5).map((doc) => <div className="insight-row" key={doc.id}><span className="insight-icon"><FileText size={14} /></span><div className="insight-copy"><strong>{doc.title}</strong><span>{doc.created_at ? new Date(doc.created_at).toLocaleDateString(zh ? "zh-TW" : "en-US") : (zh ? "匯入文件" : "Imported document")}</span></div><span className={`badge ${doc.status === "extracted" ? "badge-green" : doc.status === "failed" ? "badge-red" : "badge-neutral"}`}>{doc.status}</span></div>)}</div> : <div className="empty"><FileText size={16} />{zh ? "尚無文件活動。上傳公開文件以開始擷取。" : "No document activity. Upload a public document to begin."}</div>}
            </div>
          </section>
          <section className="quick-actions">
            <QuickAction href="/documents" icon={<FileText size={17} />} title={zh ? "匯入官方文件" : "Ingest a public document"} detail={zh ? "上傳 PDF 並擷取申請條件" : "Upload a PDF and extract requirements"} />
            <QuickAction href="/profiles" icon={<UsersRound size={17} />} title={zh ? "建立申請人資料" : "Create an applicant profile"} detail={zh ? "儲存條件並執行補助配對" : "Save criteria and match grants"} />
            <QuickAction href="/evaluation" icon={<Activity size={17} />} title={zh ? "檢視研究分析" : "Review research metrics"} detail={zh ? "以人工標註計算擷取表現" : "Measure extraction against annotations"} />
          </section>
        </>
      )}
    </div>
  );
}

function MetricCard({ icon, label, value, note }: { icon: React.ReactNode; label: string; value: number; note: string }) {
  return <article className="metric-card animate-in"><div className="metric-top"><span>{label}</span><span className="metric-icon">{icon}</span></div><div className="metric-value">{value.toLocaleString()}</div><div className="metric-foot"><ArrowUpRight size={12} />{note}</div></article>;
}

function ChartPanel({ title, subtitle, data, language }: { title: string; subtitle: string; data: { name: string; value: number }[]; language: string }) {
  return (
    <section className="card">
      <div className="card-title-row"><div><h2>{title}</h2><p className="card-subtitle">{subtitle}</p></div><span className="card-icon"><MapPin size={16} /></span></div>
      {data.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.slice(0, 6)} layout="vertical" margin={{ top: 2, right: 12, bottom: 0, left: 5 }}><CartesianGrid horizontal={false} stroke="#edf1f6" /><XAxis type="number" allowDecimals={false} axisLine={false} tickLine={false} tick={{ fontSize: 9, fill: "#98a4b3" }} /><YAxis type="category" dataKey="name" width={115} axisLine={false} tickLine={false} tickFormatter={(value) => String(value).length > 18 ? `${String(value).slice(0, 17)}…` : String(value)} tick={{ fontSize: 9, fill: "#65758d" }} /><Tooltip cursor={{ fill: "#f5f7fc" }} contentStyle={{ border: "1px solid #e8edf4", borderRadius: 9, fontSize: 10, boxShadow: "0 6px 20px rgba(30,50,80,.08)" }} /><Bar dataKey="value" name={language === "zh" ? "計畫數" : "Programs"} fill="#687fe0" radius={[0, 5, 5, 0]} barSize={15} /></BarChart></ResponsiveContainer></div> : <div className="empty"><ArrowDownRight size={15} />{language === "zh" ? "收錄計畫後，圖表將依實際資料呈現。" : "Charts will appear when grant records are available."}</div>}
    </section>
  );
}

function WorkflowRow({ icon, title, detail, href }: { icon: React.ReactNode; title: string; detail: string; href: string }) {
  return <Link href={href} className="insight-row" style={{ textDecoration: "none" }}><span className="insight-icon">{icon}</span><span className="insight-copy"><strong>{title}</strong><span>{detail}</span></span><ArrowRight size={14} style={{ marginTop: 7, color: "#a1adbd" }} /></Link>;
}

function QuickAction({ href, icon, title, detail }: { href: string; icon: React.ReactNode; title: string; detail: string }) {
  return <Link className="quick-action" href={href}><span className="quick-action-icon">{icon}</span><span>{title}<small>{detail}</small></span><ArrowRight size={14} /></Link>;
}

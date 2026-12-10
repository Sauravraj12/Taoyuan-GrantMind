"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, BarChart3, CircleHelp, Download, FileCheck2, Gauge, Info } from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { API_URL, apiGet } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type FieldMetric = { precision: number | null; recall: number | null; f1: number | null; accuracy: number; missing_field_rate: number; annotated_count: number };
type Metrics = {
  total_documents_evaluated: number;
  manually_annotated_documents: number;
  total_annotated_fields: number;
  total_extraction_fields: number;
  pending_annotations: number;
  uncertain_annotations: number;
  overall_extraction_f1: number | null;
  macro_precision: number | null;
  macro_recall: number | null;
  micro_precision: number | null;
  micro_recall: number | null;
  micro_f1: number | null;
  highest_performing_field?: string | null;
  lowest_performing_field?: string | null;
  highest_accuracy_field?: string | null;
  lowest_accuracy_field?: string | null;
  field_metrics: Record<string, FieldMetric>;
  top_five_hit_rate: number | null;
  expert_relevance_rate: number | null;
  expert_review_count: number;
  matching_runs_recorded: number;
  matching_runs_evaluated: number;
  matching_runs_pending: number;
  matching_evaluation_status: string;
};

const colors = ["#667eea", "#42a98c", "#e7aa4a", "#8796b7", "#d27d8b"];

export default function Evaluation() {
  const { language } = useLanguage();
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const zh = language === "zh";

  useEffect(() => {
    apiGet<Metrics>("/api/evaluation/metrics")
      .then(setMetrics)
      .catch((reason) => setError(reason instanceof Error ? reason.message : String(reason)))
      .finally(() => setLoading(false));
  }, []);

  const fieldRows = useMemo(() => Object.entries(metrics?.field_metrics ?? {}).sort((a, b) => (b[1].f1 ?? -1) - (a[1].f1 ?? -1)), [metrics]);
  const statusData = useMemo(() => metrics ? [
    { name: zh ? "已完成標註" : "Annotated", value: metrics.total_annotated_fields },
    { name: zh ? "待標註／不確定" : "Pending or uncertain", value: Math.max(0, metrics.total_extraction_fields - metrics.total_annotated_fields) },
  ].filter((item) => item.value > 0) : [], [metrics, zh]);

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "研究方法與評估" : "RESEARCH & EVALUATION"}</span><h1>{zh ? "研究分析" : "Research analytics"}</h1><p>{zh ? "指標只由資料庫中的人工標註與專家回饋計算。沒有足夠標註時顯示「尚無資料」，不會以模擬值代替。" : "Metrics are calculated from stored human annotations and expert reviews. Insufficient data is shown as unavailable, never replaced with simulated results."}</p></div><div className="page-actions"><a className="btn btn-secondary" href={`${API_URL}/api/evaluation/export?format=csv`}><Download size={13} />{zh ? "匯出 CSV" : "Export CSV"}</a><a className="btn btn-primary" href={`${API_URL}/api/evaluation/export?format=json`}><Download size={13} />{zh ? "匯出 JSON" : "Export JSON"}</a></div></header>
      {error && <div className="error">{error}</div>}
      {loading ? <div className="loading"><span className="spinner" />{zh ? "正在載入研究指標..." : "Loading research metrics..."}</div> : metrics && <>
        <section className="analytics-metrics analytics-metrics-five">
          <Kpi label={zh ? "人工標註文件" : "Annotated documents"} value={metrics.manually_annotated_documents} caption={zh ? "已提供參考答案的文件" : "Documents with human references"} icon={<FileCheck2 size={15} />} />
          <Kpi label={zh ? "整體 F1（Macro）" : "Overall F1 (macro)"} value={formatMetric(metrics.overall_extraction_f1)} caption={zh ? "依有標註欄位取平均" : "Mean across annotated fields"} icon={<Gauge size={15} />} />
          <Kpi label={zh ? "Micro Precision" : "Micro precision"} value={formatMetric(metrics.micro_precision)} caption={zh ? "欄位合併計算" : "Aggregated across fields"} icon={<BarChart3 size={15} />} />
          <Kpi label={zh ? "Micro Recall" : "Micro recall"} value={formatMetric(metrics.micro_recall)} caption={zh ? "欄位合併計算" : "Aggregated across fields"} icon={<Activity size={15} />} />
          <Kpi label="Top-5 Hit Rate" value={formatMetric(metrics.top_five_hit_rate)} caption={zh ? `${metrics.matching_runs_evaluated} 組完整標註 / ${metrics.matching_runs_recorded} 組配對執行` : `${metrics.matching_runs_evaluated} complete of ${metrics.matching_runs_recorded} batches`} icon={<CircleHelp size={15} />} />
        </section>
        <section className="dashboard-grid">
          <div className="card">
            <div className="card-title-row"><div><h2>{zh ? "欄位級擷取表現" : "Field-level extraction performance"}</h2><p className="card-subtitle">{zh ? "Precision / Recall / F1，僅顯示已具備人工參考值的欄位。" : "Precision / Recall / F1 for fields with human reference values."}{fieldRows.length > 0 && <><br />{zh ? `準確率最高：${metrics.highest_accuracy_field ?? "—"}；最低：${metrics.lowest_accuracy_field ?? "—"}` : `Highest accuracy: ${metrics.highest_accuracy_field ?? "—"} · Lowest: ${metrics.lowest_accuracy_field ?? "—"}`}</>}</p></div><span className="card-icon"><BarChart3 size={16} /></span></div>
            {fieldRows.length ? <div style={{ width: "100%", height: Math.max(240, fieldRows.length * 38) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={fieldRows.map(([name, value]) => ({ name: name.replaceAll("_", " "), precision: value.precision, recall: value.recall, f1: value.f1 }))} layout="vertical" margin={{ left: 8, right: 12, top: 4, bottom: 4 }}><CartesianGrid horizontal={false} stroke="#edf1f6" /><XAxis type="number" domain={[0, 1]} tickFormatter={(value) => `${Math.round(value * 100)}%`} axisLine={false} tickLine={false} tick={{ fontSize: 9, fill: "#98a4b3" }} /><YAxis type="category" dataKey="name" width={175} axisLine={false} tickLine={false} tick={{ fontSize: 9, fill: "#65758d" }} /><Tooltip formatter={(value) => value == null ? "N/A" : `${(Number(value) * 100).toFixed(1)}%`} contentStyle={{ border: "1px solid #e8edf4", borderRadius: 9, fontSize: 10 }} /><Bar dataKey="precision" name="Precision" fill="#667eea" radius={[0, 4, 4, 0]} barSize={8} /><Bar dataKey="recall" name="Recall" fill="#41aa8e" radius={[0, 4, 4, 0]} barSize={8} /><Bar dataKey="f1" name="F1" fill="#e1a541" radius={[0, 4, 4, 0]} barSize={8} /></BarChart></ResponsiveContainer></div> : <div className="empty"><CircleHelp size={15} />{zh ? "尚無可計算指標。請至人工驗證頁面填入參考值並標記為「已確認」或「已修正」。" : "No metrics yet. Add human reference values and mark them verified or corrected."}</div>}
          </div>
          <div className="page-stack" style={{ gap: 14 }}>
            <div className="card">
              <div className="card-title-row"><div><h2>{zh ? "標註覆蓋狀況" : "Annotation coverage"}</h2><p className="card-subtitle">{zh ? "依已標註欄位資料計算" : "From stored field annotations"}</p></div><span className="card-icon"><FileCheck2 size={16} /></span></div>
              {statusData.length ? <><div style={{ width: "100%", height: 145 }}><ResponsiveContainer><PieChart><Pie data={statusData} dataKey="value" nameKey="name" innerRadius={42} outerRadius={62} paddingAngle={4}>{statusData.map((item, index) => <Cell key={item.name} fill={colors[index % colors.length]} />)}</Pie><Tooltip contentStyle={{ borderRadius: 8, fontSize: 10 }} /></PieChart></ResponsiveContainer></div><div className="chart-legend">{statusData.map((item, index) => <span key={item.name}><i style={{ background: colors[index % colors.length] }} />{item.name}: {item.value}</span>)}</div></> : <div className="empty"><Info size={15} />{zh ? "尚無人工標註資料。" : "No human annotations available."}</div>}
            </div>
            <div className="card">
              <div className="card-title-row"><div><h2>{zh ? "配對專家評估" : "Expert matching review"}</h2><p className="card-subtitle">{zh ? "目前尚未把專家回饋連結成可計算的 Top-5 真值集合。" : "Top-5 hit rate requires expert-labeled relevance sets."}</p></div><span className="card-icon"><CircleHelp size={16} /></span></div>
              <div className="analytics-metrics" style={{ gridTemplateColumns: "repeat(2,minmax(0,1fr))" }}>
                <Kpi label={zh ? "專家已審查推薦" : "Expert-reviewed results"} value={metrics.expert_review_count} caption={metrics.matching_evaluation_status} icon={<Activity size={15} />} compact />
                <Kpi label={zh ? "已審查推薦相關率" : "Reviewed relevance rate"} value={formatMetric(metrics.expert_relevance_rate)} caption={zh ? "僅為已提交標註中的相關比例" : "Relevant share among submitted reviews only"} icon={<Activity size={15} />} compact />
              </div>
              <div className="notice" style={{ marginTop: 12, padding: 11 }}><Info size={14} />{zh ? `${metrics.matching_evaluation_status}「部分相關」視為 Top-5 命中；「需審查」不作為真值標籤。` : `${metrics.matching_evaluation_status} Partially Relevant counts as a hit; Requires Review is not treated as ground truth.`}</div>
            </div>
          </div>
        </section>
        <section className="card">
          <div className="card-title-row"><div><h2>{zh ? "欄位指標明細" : "Field metric details"}</h2><p className="card-subtitle">{zh ? "每個欄位的 Precision、Recall、F1、Accuracy 與樣本數" : "Precision, recall, F1, accuracy, and sample count per field"}</p></div><span className="badge badge-neutral">{metrics.total_annotated_fields} {zh ? "筆標註" : "annotations"}</span></div>
          {fieldRows.length ? <div className="document-table-wrap"><table className="data-table"><thead><tr><th>{zh ? "欄位" : "Field"}</th><th>Precision</th><th>Recall</th><th>F1</th><th>{zh ? "Accuracy" : "Accuracy"}</th><th>{zh ? "缺漏率" : "Missing rate"}</th><th>{zh ? "樣本數" : "Samples"}</th></tr></thead><tbody>{fieldRows.map(([name, value]) => <tr key={name}><td>{name.replaceAll("_", " ")}</td><td>{formatMetric(value.precision)}</td><td>{formatMetric(value.recall)}</td><td>{formatMetric(value.f1)}</td><td>{formatMetric(value.accuracy)}</td><td>{formatMetric(value.missing_field_rate)}</td><td>{value.annotated_count}</td></tr>)}</tbody></table></div> : <div className="empty"><CircleHelp size={15} />{zh ? "完成欄位驗證後，指標明細會顯示於此。" : "Metrics will appear after fields are human-verified."}</div>}
        </section>
        <section className="card">
          <div className="card-title-row"><div><h2>{zh ? "模型比較" : "Model comparison"}</h2><p className="card-subtitle">{zh ? "只顯示實際執行並記錄的模型測試。" : "Only models actually tested and recorded are shown."}</p></div><span className="badge badge-neutral">{zh ? "尚未測試" : "Not tested"}</span></div>
          <div className="empty"><Info size={15} />{zh ? "目前沒有已記錄的多模型比較結果。設定 LLM Provider 並實際處理文件後，才可比較模型表現。" : "No multi-model evaluation runs have been recorded. Configure a provider and process documents before comparing models."}</div>
        </section>
      </>}
    </div>
  );
}

function formatMetric(value: number | null | undefined) {
  return value == null || !Number.isFinite(value) ? "—" : `${(value * 100).toFixed(1)}%`;
}

function Kpi({ label, value, caption, icon, compact = false }: { label: string; value: number | string; caption: string; icon: React.ReactNode; compact?: boolean }) {
  return <div className="analytics-kpi"><div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}><span className="analytics-kpi-label">{label}</span><span className="metric-icon">{icon}</span></div><div className="analytics-kpi-value" style={compact ? { fontSize: 20 } : undefined}>{value}</div><div className="analytics-kpi-caption">{caption}</div></div>;
}

"use client";

import { useState } from "react";
import { Activity, Check, Copy, ExternalLink, PlugZap, Server, Terminal, Wrench } from "lucide-react";
import { API_URL } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

const endpoints = [
  ["GET", "/health", "Health check"],
  ["GET", "/api/dashboard/summary", "Database-derived dashboard metrics"],
  ["GET", "/api/grants", "Search grant records"],
  ["POST", "/api/documents/upload", "Upload a source PDF"],
  ["POST", "/api/documents/{id}/process", "Process document and extract fields"],
  ["PUT", "/api/extraction/{id}/verify", "Save human verification"],
  ["POST", "/api/matching/recommend", "Generate explainable recommendations"],
  ["GET", "/api/evaluation/metrics", "Get annotation-based metrics"],
];
const endpointDescriptionsZh: Record<string, string> = {
  "Health check": "檢查 API 服務狀態",
  "Database-derived dashboard metrics": "取得資料庫統計儀表板指標",
  "Search grant records": "搜尋已收錄補助計畫",
  "Upload a source PDF": "上傳來源 PDF 文件",
  "Process document and extract fields": "處理文件並擷取欄位",
  "Save human verification": "儲存人工驗證結果",
  "Generate explainable recommendations": "產生可解釋的推薦結果",
  "Get annotation-based metrics": "取得依人工標註計算的指標",
};
const tools = ["search_grants", "get_grant_details", "recommend_grants", "get_evaluation_metrics", "search_government_tenders"];

export default function ApiDocs() {
  const { language } = useLanguage();
  const [copied, setCopied] = useState(false);
  const [health, setHealth] = useState("");
  const [checking, setChecking] = useState(false);
  const zh = language === "zh";
  const config = JSON.stringify({ mcpServers: { grantmind: { command: "python", args: ["mcp_server/server.py"], env: { GRANTMIND_BACKEND_URL: "http://127.0.0.1:8000" } } } }, null, 2);

  async function copyConfig() {
    await navigator.clipboard.writeText(config);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }
  async function checkHealth() {
    setChecking(true); setHealth("");
    try {
      const response = await fetch(`${API_URL}/health`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const result = await response.json();
      setHealth(`${result.status} · ${result.service}`);
    } catch (reason) { setHealth(reason instanceof Error ? reason.message : String(reason)); }
    finally { setChecking(false); }
  }

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "平台整合" : "PLATFORM INTEGRATION"}</span><h1>{zh ? "API 與 MCP" : "API & MCP"}</h1><p>{zh ? "以 REST API 串接研究工作流程，透過 MCP 將真實服務提供給相容的 AI 用戶端。" : "Connect research workflows through REST APIs and expose real backend services to compatible AI clients over MCP."}</p></div><div className="page-actions"><button className="btn btn-secondary" onClick={checkHealth} disabled={checking}><Activity size={13} />{checking ? (zh ? "檢查中..." : "Checking...") : (zh ? "測試 API 連線" : "Test API connection")}</button><a className="btn btn-primary" href={`${API_URL}/docs`} target="_blank" rel="noreferrer"><ExternalLink size={13} />Swagger UI</a></div></header>
      {health && <div className={health.startsWith("ok") ? "notice" : "error"}><Activity size={14} />{health}</div>}
      <section className="api-grid">
        <div className="card"><div className="card-title-row"><div><h2>{zh ? "REST API 端點" : "REST API endpoints"}</h2><p className="card-subtitle">{zh ? "FastAPI OpenAPI 規格，回應來自應用程式後端。" : "FastAPI OpenAPI endpoints backed by the application services."}</p></div><span className="card-icon"><Server size={16} /></span></div><div className="endpoint-list">{endpoints.map(([method, path, description]) => <div className="endpoint-row" key={`${method}-${path}`}><span className="method" style={method === "POST" ? { color: "#526bc3", background: "#edf1ff" } : method === "PUT" ? { color: "#a16c1e", background: "#fff5e3" } : undefined}>{method}</span><code>{path}</code><span>{zh ? endpointDescriptionsZh[description] : description}</span></div>)}</div></div>
        <div className="card"><div className="card-title-row"><div><h2>{zh ? "MCP 工具" : "MCP tools"}</h2><p className="card-subtitle">{zh ? "由 MCP server 呼叫目前後端服務" : "Tools call the running backend"}</p></div><span className="card-icon"><PlugZap size={16} /></span></div><div style={{ display: "flex", flexWrap: "wrap", gap: 7 }}>{tools.map((tool) => <code key={tool} className="badge badge-blue">{tool}</code>)}</div><hr className="divider" style={{ margin: "17px 0" }} /><p className="card-subtitle">{zh ? "啟動後端，再使用 Python MCP server。" : "Start the backend, then launch the Python MCP server."}</p><div className="code-block">python mcp_server/server.py</div><p className="card-subtitle" style={{ marginTop: 11 }}>{zh ? "MCP server 需從專案根目錄執行，並設定 GRANTMIND_BACKEND_URL。" : "Run from the project root and set GRANTMIND_BACKEND_URL."}</p></div>
      </section>
      <section className="card">
        <div className="card-title-row"><div><h2>{zh ? "MCP 用戶端設定範例" : "MCP client configuration"}</h2><p className="card-subtitle">{zh ? "請依照所使用的用戶端調整設定格式與 Python 路徑。" : "Adjust the configuration format and Python path for your client."}</p></div><button className="btn btn-secondary" onClick={copyConfig}>{copied ? <Check size={13} /> : <Copy size={13} />}{copied ? (zh ? "已複製" : "Copied") : (zh ? "複製設定" : "Copy config")}</button></div><pre className="code-block">{config}</pre>
      </section>
      <div className="notice"><Wrench size={14} />{zh ? "API 金鑰只應設定於後端環境變數；請勿把服務金鑰放在瀏覽器端。" : "Configure provider credentials only as backend environment variables. Never expose API keys in the browser."}</div>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Check, CircleAlert, CheckCircle2, ExternalLink, ShieldCheck, Sparkles, Target, UsersRound } from "lucide-react";
import { apiGet, apiPost } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type Profile = { id: string; organization_name: string; applicant_type?: string; industry?: string; is_simulated?: boolean };
type Rec = {
  result_id: string;
  grant_id: string;
  grant_name: string;
  issuing_department?: string;
  matching_score: number;
  eligibility_status: string;
  matching_reasons: string[];
  potential_issues: string[];
  funding_amount?: string;
  application_deadline?: string;
  required_documents?: string;
  source_url?: string;
};

const statusClass: Record<string, string> = {
  eligible: "badge-green",
  potentially_eligible: "badge-amber",
  not_eligible: "badge-red",
  requires_manual_review: "badge-neutral",
};

export default function Recommendations() {
  const { language } = useLanguage();
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [profileId, setProfileId] = useState("");
  const [rows, setRows] = useState<Rec[]>([]);
  const [message, setMessage] = useState("");
  const [loadingProfiles, setLoadingProfiles] = useState(true);
  const [matching, setMatching] = useState(false);
  const [reviewLabels, setReviewLabels] = useState<Record<string, string>>({});
  const [reviewSaved, setReviewSaved] = useState<Record<string, boolean>>({});
  const zh = language === "zh";

  useEffect(() => {
    apiGet<Profile[]>("/api/profiles")
      .then((items) => { setProfiles(items); if (items[0]) setProfileId(items[0].id); })
      .catch((reason) => setMessage(reason instanceof Error ? reason.message : String(reason)))
      .finally(() => setLoadingProfiles(false));
  }, []);

  async function run() {
    if (!profileId) { setMessage(zh ? "請先選擇或建立申請人資料。" : "Select or create an applicant profile first."); return; }
    setMatching(true);
    setMessage("");
    try { setRows(await apiPost<Rec[]>("/api/matching/recommend", { profile_id: profileId })); }
    catch (reason) { setMessage(reason instanceof Error ? reason.message : String(reason)); }
    finally { setMatching(false); }
  }
  async function submitReview(resultId: string) {
    const relevance = reviewLabels[resultId];
    if (!relevance) return;
    try {
      await apiPost("/api/evaluation/matching", { matching_result_id: resultId, relevance });
      setReviewSaved((current) => ({ ...current, [resultId]: true }));
    } catch (reason) { setMessage(reason instanceof Error ? reason.message : String(reason)); }
  }

  const selected = profiles.find((profile) => profile.id === profileId);
  const labelStatus = (status: string) => ({
    eligible: zh ? "符合已知條件" : "Eligible",
    potentially_eligible: zh ? "可能符合" : "Potentially eligible",
    not_eligible: zh ? "不符合已知條件" : "Not eligible",
    requires_manual_review: zh ? "需要人工確認" : "Manual review required",
  }[status] || status.replaceAll("_", " "));

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "規則優先 · 語意輔助" : "RULES FIRST · SEMANTICS SECOND"}</span><h1>{zh ? "AI 智慧配對" : "AI grant matching"}</h1><p>{zh ? "先檢查已知資格條件，再以文字相似度補充排序。缺少或未驗證的要求會標示為需確認，不會自動視為符合。" : "Known eligibility rules are checked first, with text similarity used to supplement ranking. Missing or unverified requirements are flagged, never assumed satisfied."}</p></div><span className="badge badge-blue"><Sparkles size={12} />{zh ? "可解釋推薦" : "Explainable ranking"}</span></header>
      <div className="recommendation-layout">
        <aside className="card profile-select-card">
          <div className="card-title-row"><div><h2>{zh ? "配對條件" : "Match profile"}</h2><p className="card-subtitle">{zh ? "選擇要評估的申請人" : "Choose the applicant to evaluate"}</p></div><span className="card-icon"><UsersRound size={16} /></span></div>
          {loadingProfiles ? <div className="loading"><span className="spinner" /></div> : profiles.length ? <>
            <label className="field"><span className="field-label">{zh ? "申請人資料" : "Applicant profile"}</span><select className="select" value={profileId} onChange={(event) => { setProfileId(event.target.value); setRows([]); }}><option value="">{zh ? "選擇申請人" : "Select profile"}</option>{profiles.map((profile) => <option value={profile.id} key={profile.id}>{profile.organization_name}{profile.is_simulated ? (zh ? "（模擬）" : " (simulated)") : ""}</option>)}</select></label>
            {selected && <div style={{ marginTop: 14, padding: 12, borderRadius: 9, background: "#f7f8fc" }}><span className="tiny-label">{zh ? "申請類型" : "Applicant type"}</span><p style={{ margin: "5px 0 11px", color: "#465a77", fontSize: 11 }}>{selected.applicant_type || "—"}</p><span className="tiny-label">{zh ? "產業領域" : "Industry"}</span><p style={{ margin: "5px 0 0", color: "#465a77", fontSize: 11 }}>{selected.industry || "—"}</p></div>}
            <button className="btn btn-primary" onClick={run} disabled={matching || !profileId} style={{ width: "100%", marginTop: 14 }}>{matching ? <><span className="spinner" />{zh ? "正在配對..." : "Matching..."}</> : <><Sparkles size={14} />{zh ? "執行智慧配對" : "Run matching"}</>}</button>
            <Link href="/profiles" className="btn btn-secondary" style={{ width: "100%", marginTop: 8 }}><UsersRound size={14} />{zh ? "管理申請人資料" : "Manage profiles"}</Link>
          </> : <div className="empty" style={{ padding: 12 }}>{zh ? "尚無申請人資料。" : "No applicant profiles yet."}<Link href="/profiles" className="text-link">{zh ? "建立資料" : "Create profile"} <ArrowRight size={12} /></Link></div>}
          <hr className="divider" style={{ margin: "17px 0 12px" }} />
          <p className="card-subtitle" style={{ margin: 0 }}><ShieldCheck size={13} style={{ verticalAlign: "middle", marginRight: 5 }} />{zh ? "配對分數為研究排序參考，非政府核准機率。" : "Scores are research ranking signals, not approval probabilities."}</p>
        </aside>
        <section>
          {message && <div className="error" style={{ marginBottom: 12 }}>{message}</div>}
          {rows.length ? <>
            <div className="card-title-row" style={{ alignItems: "center", margin: "1px 2px 12px" }}><div><h2>{zh ? "推薦結果" : "Recommendations"}</h2><p className="card-subtitle">{zh ? `依配對分數排列 · ${rows.length} 項結果` : `Ranked by match score · ${rows.length} results`}</p></div><span className="badge badge-neutral"><Target size={12} />{zh ? "最高 5 項" : "Top five"}</span></div>
            <div className="recommendation-list">{rows.map((row, index) => <article className="card recommendation-card animate-in" key={row.result_id}>
              <div className="recommendation-head">
                <div className="recommendation-title-group"><span className="section-number">{String(index + 1).padStart(2, "0")}</span><div><h2>{row.grant_name}</h2><p className="card-subtitle">{row.issuing_department || (zh ? "尚未確認發佈機關" : "Issuing department not identified")}</p></div></div>
                <div className="recommendation-score"><span className="score-number">{Math.round(row.matching_score)}<small style={{ fontSize: 12, color: "#8d9aac" }}>/100</small></span><span className="score-label">{zh ? "配對分數" : "Match score"}</span><div className="score-track"><span style={{ width: `${Math.min(100, Math.max(0, row.matching_score))}%` }} /></div></div>
              </div>
              <div className="recommendation-body">
                <span className={`badge ${statusClass[row.eligibility_status] || "badge-neutral"}`}><span className="eyebrow-dot" style={{ width: 5, height: 5, background: row.eligibility_status === "eligible" ? "#169b73" : row.eligibility_status === "not_eligible" ? "#d14d5b" : "#c68a30" }} />{labelStatus(row.eligibility_status)}</span>
                <div className="reason-grid">
                  {(row.matching_reasons.length ? row.matching_reasons : [zh ? "目前沒有足夠的匹配證據。" : "No matching evidence available yet."]).map((reason, i) => <div className="reason-item" key={`r-${i}`}><Check size={13} />{reason}</div>)}
                  {row.potential_issues.map((issue, i) => <div className="reason-item issue-item" key={`i-${i}`}><CircleAlert size={13} />{issue}</div>)}
                </div>
                <div className="recommendation-footer" style={{ marginTop: 13 }}>
                  <span className="tiny-label">{zh ? "補助" : "Funding"}: {row.funding_amount || (zh ? "未提供" : "Not provided")} · {zh ? "期限" : "Deadline"}: {row.application_deadline || (zh ? "未提供" : "Not provided")}</span>
                  {row.source_url && <a className="text-link" href={row.source_url} target="_blank" rel="noreferrer">{zh ? "來源文件" : "Source"} <ExternalLink size={12} /></a>}
                </div>
                {row.required_documents && <p className="card-subtitle" style={{ marginTop: 10 }}><strong>{zh ? "所需文件：" : "Required documents: "}</strong>{row.required_documents}</p>}
                <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 7, marginTop: 13, paddingTop: 11, borderTop: "1px solid #eff2f6" }}>
                  <span className="tiny-label">{zh ? "專家相關性標註" : "Expert relevance review"}</span>
                  <select className="select" aria-label={zh ? "專家相關性標註" : "Expert relevance review"} value={reviewLabels[row.result_id] || ""} onChange={(event) => setReviewLabels((current) => ({ ...current, [row.result_id]: event.target.value }))} style={{ width: "auto", minHeight: 31, marginLeft: "auto", padding: "5px 25px 5px 8px" }}>
                    <option value="">{zh ? "選擇標註" : "Select label"}</option>
                    <option value="Relevant">{zh ? "相關" : "Relevant"}</option>
                    <option value="Partially Relevant">{zh ? "部分相關" : "Partially relevant"}</option>
                    <option value="Not Relevant">{zh ? "不相關" : "Not relevant"}</option>
                    <option value="Requires Review">{zh ? "需進一步審查" : "Requires review"}</option>
                  </select>
                  <button className="btn btn-secondary" disabled={!reviewLabels[row.result_id]} onClick={() => submitReview(row.result_id)}>{reviewSaved[row.result_id] ? <CheckCircle2 size={12} /> : <Check size={12} />}{reviewSaved[row.result_id] ? (zh ? "已記錄" : "Recorded") : (zh ? "提交標註" : "Submit review")}</button>
                </div>
              </div>
            </article>)}</div>
          </> : <div className="card" style={{ minHeight: 230, display: "grid", placeItems: "center", textAlign: "center" }}><div><span className="card-icon" style={{ margin: "0 auto 12px", width: 43, height: 43 }}><Sparkles size={19} /></span><h2>{zh ? "準備探索合適機會" : "Ready to discover relevant opportunities?"}</h2><p className="card-subtitle" style={{ maxWidth: 350, margin: "8px auto 0" }}>{zh ? "選擇左側申請人資料，配對引擎將分析已收錄計畫並解釋相符條件與待確認事項。" : "Select an applicant profile to evaluate saved grants and see supporting reasons and open questions."}</p></div></div>}
        </section>
      </div>
    </div>
  );
}

"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { Building2, CircleHelp, MapPin, Plus, Rocket, Save, UsersRound } from "lucide-react";
import { apiGet, apiPost } from "../../services/api";
import { useLanguage } from "../../components/LanguageProvider";

type Profile = {
  id: string;
  organization_name: string;
  applicant_type: string;
  industry: string;
  business_location?: string;
  district?: string;
  is_simulated: boolean;
};
type FormValues = {
  organization_name: string;
  applicant_type: string;
  business_location: string;
  district: string;
  establishment_date: string;
  registered_capital: string;
  employee_count: string;
  industry: string;
  business_description: string;
  project_description: string;
  funding_requirement: string;
  intended_application_period: string;
};

const initialForm: FormValues = {
  organization_name: "", applicant_type: "Startup", business_location: "Taoyuan",
  district: "", establishment_date: "", registered_capital: "", employee_count: "",
  industry: "", business_description: "", project_description: "",
  funding_requirement: "", intended_application_period: "",
};

export default function Profiles() {
  const { language } = useLanguage();
  const [rows, setRows] = useState<Profile[]>([]);
  const [form, setForm] = useState<FormValues>(initialForm);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const zh = language === "zh";

  async function loadProfiles() {
    try { setRows(await apiGet<Profile[]>("/api/profiles")); }
    catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { setLoading(false); }
  }
  useEffect(() => { loadProfiles(); }, []);

  function update<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function createProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    try {
      await apiPost("/api/profiles", {
        ...form,
        establishment_date: form.establishment_date || null,
        registered_capital: form.registered_capital ? Number(form.registered_capital) : null,
        employee_count: form.employee_count ? Number(form.employee_count) : null,
        is_simulated: false,
      });
      setForm(initialForm);
      setMessage(zh ? "申請人資料已儲存。" : "Applicant profile saved.");
      await loadProfiles();
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { setSaving(false); }
  }

  async function createSimulated(type: string, industry: string, project: string) {
    setSaving(true);
    setError("");
    try {
      await apiPost("/api/profiles", {
        organization_name: `Simulated ${type}`, applicant_type: type,
        business_location: "Taoyuan", industry, project_description: project, is_simulated: true,
      });
      setMessage(zh ? "已建立標示為模擬資料的研究測試檔案。" : "Created a clearly labeled simulated research profile.");
      await loadProfiles();
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { setSaving(false); }
  }

  return (
    <div className="page-stack">
      <header className="page-heading"><div><span className="eyebrow"><span className="eyebrow-dot" />{zh ? "申請人工作區" : "APPLICANT WORKSPACE"}</span><h1>{zh ? "申請人資料" : "Applicant profiles"}</h1><p>{zh ? "建立組織及專案概況，讓配對引擎根據已知資格與專案描述檢視相關計畫。" : "Describe your organization and project so matching can evaluate known eligibility requirements and relevance."}</p></div><span className="badge badge-neutral"><UsersRound size={12} />{rows.length} {zh ? "份資料" : "profiles"}</span></header>
      {message && <div className="notice">{message}</div>}
      {error && <div className="error">{error}</div>}
      <div className="profile-layout">
        <form className="card profile-form-card" onSubmit={createProfile}>
          <section className="form-section">
            <div className="form-section-heading"><span className="section-number">01</span><div><h2>{zh ? "組織基本資料" : "Organization details"}</h2><p className="card-subtitle">{zh ? "說明申請主體與登記資訊" : "Applicant type and registration information"}</p></div></div>
            <div className="form-grid">
              <Field label={zh ? "組織或新創名稱 *" : "Organization or startup name *"}><input className="input" required value={form.organization_name} onChange={(e) => update("organization_name", e.target.value)} placeholder={zh ? "例如：桃園創新科技有限公司" : "e.g. Taoyuan Innovation Co."} /></Field>
              <Field label={zh ? "申請人類型 *" : "Applicant type *"}><select className="select" value={form.applicant_type} onChange={(e) => update("applicant_type", e.target.value)}><option>Startup</option><option>Small and Medium Enterprise</option><option>Youth Entrepreneurship Team</option><option>Individual</option><option>Research Team</option></select></Field>
              <Field label={zh ? "營業所在地" : "Business location"}><input className="input" value={form.business_location} onChange={(e) => update("business_location", e.target.value)} placeholder="Taoyuan" /></Field>
              <Field label={zh ? "行政區" : "District"}><input className="input" value={form.district} onChange={(e) => update("district", e.target.value)} placeholder={zh ? "例如：中壢區" : "e.g. Zhongli District"} /></Field>
              <Field label={zh ? "設立日期" : "Establishment date"}><input className="input" type="date" value={form.establishment_date} onChange={(e) => update("establishment_date", e.target.value)} /></Field>
              <Field label={zh ? "登記資本額" : "Registered capital"}><input className="input" type="number" min="0" value={form.registered_capital} onChange={(e) => update("registered_capital", e.target.value)} placeholder={zh ? "金額（新臺幣）" : "Amount (TWD)"} /></Field>
              <Field label={zh ? "員工人數" : "Number of employees"}><input className="input" type="number" min="0" value={form.employee_count} onChange={(e) => update("employee_count", e.target.value)} placeholder="0" /></Field>
              <Field label={zh ? "產業領域 *" : "Industry *"}><input className="input" required value={form.industry} onChange={(e) => update("industry", e.target.value)} placeholder={zh ? "例如：AI、生技、智慧製造" : "e.g. AI, biotech, smart manufacturing"} /></Field>
            </div>
          </section>
          <section className="form-section">
            <div className="form-section-heading"><span className="section-number">02</span><div><h2>{zh ? "專案與資金需求" : "Project and funding needs"}</h2><p className="card-subtitle">{zh ? "提供配對引擎比較用途與計畫目標" : "Help matching compare your project with grant objectives"}</p></div></div>
            <div className="form-grid">
              <Field label={zh ? "組織業務簡介" : "Business description"}><textarea className="textarea" value={form.business_description} onChange={(e) => update("business_description", e.target.value)} placeholder={zh ? "描述產品、服務或核心能力..." : "Describe your product, services, or capabilities..."} /></Field>
              <Field label={zh ? "預計申請專案" : "Project description"}><textarea className="textarea" value={form.project_description} onChange={(e) => update("project_description", e.target.value)} placeholder={zh ? "說明專案目標、執行方式及預期成果..." : "Describe project goals, approach, and intended outcomes..."} /></Field>
              <Field label={zh ? "資金需求" : "Funding requirement"}><input className="input" value={form.funding_requirement} onChange={(e) => update("funding_requirement", e.target.value)} placeholder={zh ? "金額或資金用途" : "Amount or intended use"} /></Field>
              <Field label={zh ? "預計申請期間" : "Intended application period"}><input className="input" value={form.intended_application_period} onChange={(e) => update("intended_application_period", e.target.value)} placeholder={zh ? "例如：2026 年下半年" : "e.g. second half of 2026"} /></Field>
            </div>
          </section>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 9, padding: "15px 20px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setForm(initialForm)}>{zh ? "清除欄位" : "Clear fields"}</button>
            <button className="btn btn-primary" type="submit" disabled={saving}><Save size={14} />{saving ? (zh ? "儲存中..." : "Saving...") : (zh ? "儲存申請人資料" : "Save applicant profile")}</button>
          </div>
        </form>

        <aside className="page-stack" style={{ gap: 14 }}>
          <div className="card profile-side-card">
            <div className="card-title-row"><div><h2>{zh ? "研究測試範例" : "Research test profiles"}</h2><p className="card-subtitle">{zh ? "建立標示清楚的模擬資料" : "Create explicitly simulated examples"}</p></div><span className="card-icon"><Rocket size={16} /></span></div>
            <div className="notice" style={{ padding: 11, marginBottom: 13 }}><CircleHelp size={14} />{zh ? "這些是研究模擬資料，不代表真實申請人。" : "Simulated research data, not real applicants."}</div>
            <div style={{ display: "grid", gap: 8 }}>
              <button className="btn btn-secondary" disabled={saving} onClick={() => createSimulated("Startup", "AI and Healthcare Technology", "AI-based healthcare technology development")}><Plus size={13} />AI Biomedical Startup</button>
              <button className="btn btn-secondary" disabled={saving} onClick={() => createSimulated("Youth Entrepreneurship Team", "Design and Creative Industry", "Digital design and creative services")}><Plus size={13} />Youth Design Team</button>
              <button className="btn btn-secondary" disabled={saving} onClick={() => createSimulated("Small and Medium Enterprise", "Smart Manufacturing", "Industrial automation and digital transformation")}><Plus size={13} />Smart Manufacturing SME</button>
            </div>
          </div>
          <div className="card">
            <div className="card-title-row"><div><h2>{zh ? "已儲存資料" : "Saved profiles"}</h2><p className="card-subtitle">{zh ? "資料會保存在本機資料庫" : "Stored in the local database"}</p></div><span className="card-icon"><UsersRound size={16} /></span></div>
            {loading ? <div className="loading"><span className="spinner" /></div> : rows.length ? <div className="profile-list">{rows.map((row) => <div className="profile-row" key={row.id}><span className="profile-row-avatar"><Building2 size={15} /></span><span className="profile-row-info"><strong>{row.organization_name}</strong><span>{row.applicant_type} · {row.industry}</span></span><span className={`badge ${row.is_simulated ? "badge-amber" : "badge-green"}`}>{row.is_simulated ? (zh ? "模擬" : "Demo") : (zh ? "已儲存" : "Saved")}</span></div>)}</div> : <div className="empty">{zh ? "尚無已儲存資料。" : "No saved profiles yet."}</div>}
            <Link href="/recommendations" className="text-link" style={{ marginTop: 13 }}>{zh ? "前往智慧配對" : "Continue to matching"} <MapPin size={12} /></Link>
          </div>
        </aside>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return <label className="field"><span className="field-label">{label}</span>{children}</label>;
}

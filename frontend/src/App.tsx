import React, { useState } from "react";
import {
  Activity,
  FileText,
  Globe,
  Mic,
  Pill,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
} from "lucide-react";
import { apiRequest } from "./lib/api";
import { copy, Lang } from "./lib/i18n";

type TabKey =
  | "meditrace"
  | "ruralcare"
  | "pharmaguard"
  | "predictcare"
  | "clinscribe"
  | "consent";

const DEMO_PATIENT_ID = "44444444-4444-4444-4444-444444444401";

export default function App() {
  const [tab, setTab] = useState<TabKey>("meditrace");
  const [lang, setLang] = useState<Lang>("en");
  const [role, setRole] = useState<"PATIENT" | "DOCTOR" | "SYS_ADMIN">("DOCTOR");
  const [lowBandwidth, setLowBandwidth] = useState(false);
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("dr.ananya@demo.healthos.local");
  const [password, setPassword] = useState("Demo@1234");
  const [statusMsg, setStatusMsg] = useState("");
  const [output, setOutput] = useState<Record<string, unknown> | null>(null);

  // Module inputs
  const [labText, setLabText] = useState(
    "HbA1c: 8.1 %\nHemoglobin: 115 g/L\nFasting Glucose: 8.0 mmol/L\nCreatinine: 1.5 mg/dL"
  );
  const [ruralQuery, setRuralQuery] = useState(
    "சர்க்கரை நோய் HbA1c பரிசோதனை எப்போது செய்ய வேண்டும்?"
  );
  const [rxText, setRxText] = useState("Dolo 650, Brufen 400, Amoxil 500");
  const [transcript, setTranscript] = useState(
    "Patient reports fever and cough for 3 days. BP 148/92. Discussed paracetamol and follow-up."
  );

  const t = copy[lang];

  async function handleLogin() {
    setStatusMsg("Signing in...");
    try {
      const data = await apiRequest<{ accessToken: string; roles: string[] }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(data.accessToken);
      setStatusMsg(`Signed in (${data.roles.join(", ")})`);
    } catch (e) {
      setStatusMsg(`Login failed: ${(e as Error).message}`);
    }
  }

  async function runModule(path: string, body: unknown) {
    setStatusMsg("Running AI pipeline...");
    setOutput(null);
    try {
      const data = await apiRequest<Record<string, unknown>>(
        path,
        { method: "POST", body: JSON.stringify(body) },
        token
      );
      setOutput(data);
      setStatusMsg("Completed (see structured output below)");
    } catch (e) {
      setStatusMsg(`Request failed: ${(e as Error).message}`);
    }
  }

  const navItems: { key: TabKey; label: string; icon: React.ReactNode }[] = [
    { key: "meditrace", label: t.meditrace, icon: <FileText className="w-4 h-4" /> },
    { key: "ruralcare", label: t.ruralcare, icon: <Globe className="w-4 h-4" /> },
    { key: "pharmaguard", label: t.pharmaguard, icon: <Pill className="w-4 h-4" /> },
    { key: "predictcare", label: t.predictcare, icon: <Activity className="w-4 h-4" /> },
    { key: "clinscribe", label: t.clinscribe, icon: <Mic className="w-4 h-4" /> },
    { key: "consent", label: t.consent, icon: <ShieldCheck className="w-4 h-4" /> },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-slate-900 text-white px-6 py-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight">{t.brand}</h1>
          <p className="text-xs text-slate-300">{t.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as typeof role)}
            className="bg-slate-800 border border-slate-700 rounded px-2 py-1"
          >
            <option value="PATIENT">Patient View</option>
            <option value="DOCTOR">Doctor View</option>
            <option value="SYS_ADMIN">SysAdmin View</option>
          </select>
          <button
            onClick={() => setLang(lang === "en" ? "ta" : "en")}
            className="bg-indigo-600 hover:bg-indigo-500 px-3 py-1 rounded font-medium"
          >
            {lang === "en" ? "தமிழ்" : "English"}
          </button>
          <label className="flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={lowBandwidth}
              onChange={(e) => setLowBandwidth(e.target.checked)}
            />
            {t.lowBandwidth}
          </label>
        </div>
      </header>

      <div className="bg-amber-50 border-b border-amber-200 px-6 py-2 text-xs text-amber-900 flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span>{t.disclaimer}</span>
      </div>

      <main className="max-w-6xl mx-auto p-6 space-y-6">
        <section className="bg-white border rounded-xl p-4 shadow-sm flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Demo Email</label>
            <input
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border rounded px-3 py-1.5 text-sm"
            />
          </div>
          <div className="w-40">
            <label className="block text-xs font-medium text-slate-600 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border rounded px-3 py-1.5 text-sm"
            />
          </div>
          <button
            onClick={handleLogin}
            className="bg-slate-900 text-white px-4 py-1.5 rounded text-sm font-medium hover:bg-slate-800"
          >
            {token ? "Re-authenticate" : "Sign In (JWT)"}
          </button>
          {statusMsg && (
            <span className="text-xs text-slate-600 flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              {statusMsg}
            </span>
          )}
        </section>

        <nav className="flex flex-wrap gap-2">
          {navItems.map((item) => (
            <button
              key={item.key}
              onClick={() => {
                setTab(item.key);
                setOutput(null);
              }}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
                tab === item.key
                  ? "bg-indigo-600 text-white shadow-sm"
                  : "bg-white border text-slate-700 hover:bg-slate-100"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </nav>

        <section className="bg-white border rounded-xl p-6 shadow-sm space-y-4">
          {tab === "meditrace" && (
            <>
              <h2 className="text-lg font-semibold">MediTrace AI — Lab Extraction & Unit Normalization</h2>
              <textarea
                rows={4}
                value={labText}
                onChange={(e) => setLabText(e.target.value)}
                className="w-full border rounded-lg p-3 text-sm font-mono"
              />
              <button
                onClick={() =>
                  runModule("/meditrace/analyze", {
                    patient_id: DEMO_PATIENT_ID,
                    report_text: labText,
                    previous_labs: [{ canonical_code: "HBA1C", normalized_value: 6.0 }],
                  })
                }
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium"
              >
                {t.runAnalysis}
              </button>
            </>
          )}

          {tab === "ruralcare" && (
            <>
              <h2 className="text-lg font-semibold">RuralCare AI — Bilingual EN/தமிழ் RAG Assistant</h2>
              <textarea
                rows={3}
                value={ruralQuery}
                onChange={(e) => setRuralQuery(e.target.value)}
                className="w-full border rounded-lg p-3 text-sm"
              />
              <button
                onClick={() =>
                  runModule("/ruralcare/query", {
                    query: ruralQuery,
                    preferred_lang: "auto",
                    district: "Chennai",
                    low_bandwidth: lowBandwidth,
                  })
                }
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium"
              >
                {t.runAnalysis}
              </button>
            </>
          )}

          {tab === "pharmaguard" && (
            <>
              <h2 className="text-lg font-semibold">PharmaGuard AI — Medication Reconciliation & Safety</h2>
              <textarea
                rows={3}
                value={rxText}
                onChange={(e) => setRxText(e.target.value)}
                className="w-full border rounded-lg p-3 text-sm font-mono"
              />
              <button
                onClick={() =>
                  runModule("/pharmaguard/check", {
                    patient_id: DEMO_PATIENT_ID,
                    prescription_text: rxText,
                    active_medications: ["Crocin 500", "Ecosprin 75"],
                    allergies: [{ substance: "Penicillin", drug_class: "beta-lactam", severity: "SEVERE" }],
                  })
                }
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium"
              >
                {t.runAnalysis}
              </button>
            </>
          )}

          {tab === "predictcare" && (
            <>
              <h2 className="text-lg font-semibold">PredictCare AI — Explainable Risk Estimation</h2>
              <p className="text-sm text-slate-600">
                Runs calibrated baseline model over synthetic patient vitals (HR 96, SBP 148, SpO2 95, RR 20, HbA1c 8.1, Creatinine 1.5).
              </p>
              <button
                onClick={() =>
                  runModule("/predictcare/assess", {
                    patient_id: DEMO_PATIENT_ID,
                    age: 54,
                    heart_rate: 96,
                    systolic_bp: 148,
                    spo2: 95,
                    respiratory_rate: 20,
                    hba1c: 8.1,
                    creatinine_mg_dl: 1.5,
                  })
                }
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium"
              >
                {t.runAnalysis}
              </button>
            </>
          )}

          {tab === "clinscribe" && (
            <>
              <h2 className="text-lg font-semibold">ClinScribe AI — Draft SOAP & HL7 FHIR R4 Bundle</h2>
              <textarea
                rows={3}
                value={transcript}
                onChange={(e) => setTranscript(e.target.value)}
                className="w-full border rounded-lg p-3 text-sm"
              />
              <button
                onClick={() =>
                  runModule("/clinscribe/structure", {
                    patient_id: DEMO_PATIENT_ID,
                    consultation_id: "demo-consult-001",
                    language: lang,
                    transcript_text: transcript,
                  })
                }
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium"
              >
                Generate Draft SOAP & FHIR Bundle
              </button>
            </>
          )}

          {tab === "consent" && (
            <>
              <h2 className="text-lg font-semibold">Consent Ledger & Audit Governance</h2>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={async () => {
                    try {
                      const data = await apiRequest<Record<string, unknown>>(
                        `/consents/${DEMO_PATIENT_ID}`,
                        { method: "GET" },
                        token
                      );
                      setOutput(data);
                      setStatusMsg("Loaded active consents");
                    } catch (e) {
                      setStatusMsg((e as Error).message);
                    }
                  }}
                  className="bg-slate-800 text-white px-4 py-2 rounded-lg text-sm"
                >
                  Load Patient Consents
                </button>
                <button
                  onClick={async () => {
                    try {
                      const data = await apiRequest<Record<string, unknown>>(
                        "/admin/audit-logs",
                        { method: "GET" },
                        token
                      );
                      setOutput(data);
                      setStatusMsg("Loaded audit logs");
                    } catch (e) {
                      setStatusMsg((e as Error).message);
                    }
                  }}
                  className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm"
                >
                  Load Admin Audit Logs
                </button>
              </div>
            </>
          )}

          {output && (
            <pre className="bg-slate-900 text-emerald-300 rounded-lg p-4 text-xs overflow-auto max-h-96">
              {JSON.stringify(output, null, 2)}
            </pre>
          )}
        </section>
      </main>
    </div>
  );
}
